import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.model import Rider, User, Order, DeliveryArea, RiderCashEntry
from app.schemas import (
    RiderLoginRequest,
    RiderOut,
    OrderOut,
    RiderCashEntryOut,
    CollectionSummaryOut,
    RiderFinancialReport,
    PaymentTypeBreakdown,
)
from app.utils import verify_password, create_access_token

OTP_LIFETIME_MINUTES = 5
OTP_MAX_ATTEMPTS = 3


def login_rider(db: Session, payload: RiderLoginRequest):
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        return None

    rider = db.query(Rider).filter(Rider.user_id == user.id).first()
    if rider is None:
        return None

    if not rider.active:
        raise ValueError("inactive")

    token = create_access_token(user.id, "RIDER")
    return token, rider


def get_assigned_area_ids(db: Session, rider_id: int) -> list[int]:
    areas = db.query(DeliveryArea).filter(
        DeliveryArea.assigned_rider_id == rider_id
    ).all()
    return [area.id for area in areas]


def get_rider_profile(db: Session, rider: Rider) -> RiderOut:
    areas = db.query(DeliveryArea).filter(
        DeliveryArea.assigned_rider_id == rider.id
    ).all()
    return RiderOut(
        id=rider.id,
        name=rider.name,
        phone=rider.phone,
        active=rider.active,
        assigned_areas=[area.name for area in areas],
    )


def serialize_order(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        customer_id=order.customer_id,
        customer_name=order.customer.name if order.customer else None,
        address_id=order.address_id,
        delivery_address=order.address.address if order.address else None,
        area_id=order.area_id,
        area_name=order.area.name if order.area else None,
        rider_id=order.rider_id,
        order_status=order.order_status,
        payment_type=order.payment_type,
        payment_status=order.payment_status,
        subtotal=order.subtotal,
        delivery_charge=order.delivery_charge,
        total_amount=order.total_amount,
        created_at=order.created_at,
        picked_up_at=order.picked_up_at,
        out_for_delivery_at=order.out_for_delivery_at,
        delivered_at=order.delivered_at,
    )


class OrderForbiddenError(ValueError):
    pass


DONE_STATUSES = ["delivered", "cancelled"]


def get_visible_orders(
    db: Session, rider: Rider, status_filter: str | None = None,
    offset: int = 0, limit: int = 10,
) -> list[OrderOut]:
    area_ids = get_assigned_area_ids(db, rider.id)
    query = db.query(Order).filter(Order.area_id.in_(area_ids))

    if status_filter:
        query = query.filter(Order.order_status == status_filter)
    else:
        query = query.filter(Order.order_status.notin_(DONE_STATUSES))

    orders = (
        query.order_by(Order.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [serialize_order(order) for order in orders]

def get_visible_order(db, rider, order_id):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        return None                                  
    area_ids = get_assigned_area_ids(db, rider.id)
    if order.area_id not in area_ids:
        raise ValueError
                    
    return order
    


VALID_TRANSITIONS = {
    "accepted": ["picked_up"],
    "assigned": ["picked_up"],
    "picked_up": ["out_for_delivery"],
}


def update_order_status(db: Session, order: Order, new_status: str) -> OrderOut:
    allowed = VALID_TRANSITIONS.get(order.order_status, [])
    if new_status not in allowed:
        raise ValueError(
            f"invalid transition from {order.order_status} to {new_status}"
        )
    order.order_status = new_status
    if new_status == "picked_up" and order.picked_up_at is None:
        order.picked_up_at = datetime.utcnow()
    elif new_status == "out_for_delivery" and order.out_for_delivery_at is None:
        order.out_for_delivery_at = datetime.utcnow()
    db.commit()
    db.refresh(order)
    return serialize_order(order)


def generate_delivery_otp(db: Session, order: Order, rider: Rider) -> dict:
    if order.order_status != "out_for_delivery":
        raise ValueError("order not out for delivery")

    otp = f"{random.randint(0, 999999):06d}"
    now = datetime.utcnow()

    order.delivery_otp = otp
    order.delivery_otp_generated_by = rider.id
    order.delivery_otp_generated_at = now
    order.delivery_otp_expiry = now + timedelta(minutes=OTP_LIFETIME_MINUTES)
    order.delivery_otp_attempts = 0
    order.delivery_otp_used_at = None
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "generated_at": now,
        "expires_at": order.delivery_otp_expiry,
    }


def verify_delivery_otp(db: Session, order: Order, otp: str) -> OrderOut:
    if order.order_status != "out_for_delivery":
        raise ValueError("order not out for delivery")

    if not order.delivery_otp or order.delivery_otp_used_at:
        raise ValueError("no otp generated")

    if order.delivery_otp_expiry and order.delivery_otp_expiry < datetime.utcnow():
        raise ValueError("otp expired")

    if (order.delivery_otp_attempts or 0) >= OTP_MAX_ATTEMPTS:
        raise ValueError("otp locked")

    if order.delivery_otp != otp:
        order.delivery_otp_attempts = (order.delivery_otp_attempts or 0) + 1
        db.commit()
        raise ValueError("invalid otp")

    order.delivery_otp_used_at = datetime.utcnow()
    order.delivery_otp = None
    order.order_status = "delivered"
    order.delivered_at = datetime.utcnow()
    db.commit()
    db.refresh(order)
    return serialize_order(order)


def mark_cash_received(db: Session, order: Order, amount: float) -> RiderCashEntryOut:
    if order.payment_type != "COD":
        raise ValueError("not a cod order")

    if order.order_status != "delivered":
        raise ValueError("order not delivered")

    existing = db.query(RiderCashEntry).filter(RiderCashEntry.order_id == order.id).first()
    if existing:
        raise ValueError("cash already recorded for this order")

    entry = RiderCashEntry(
        rider_id=order.rider_id,
        order_id=order.id,
        amount=amount,
        status="COLLECTED",
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return RiderCashEntryOut(
        id=entry.id,
        order_id=entry.order_id,
        amount=entry.amount,
        status=entry.status,
        collected_at=entry.collected_at,
        settled_at=entry.settled_at,
    )


def get_rider_collection(db: Session, rider: Rider) -> CollectionSummaryOut:
    entries = (
        db.query(RiderCashEntry)
        .filter(RiderCashEntry.rider_id == rider.id)
        .order_by(RiderCashEntry.collected_at.desc())
        .all()
    )

    total_collected = 0.0
    total_settled = 0.0
    for entry in entries:
        total_collected += entry.amount or 0.0
        if entry.status == "SETTLED":
            total_settled += entry.amount or 0.0

    return CollectionSummaryOut(
        total_collected=total_collected,
        total_settled=total_settled,
        total_pending=total_collected - total_settled,
        entries=[
            RiderCashEntryOut(
                id=entry.id,
                order_id=entry.order_id,
                amount=entry.amount,
                status=entry.status,
                collected_at=entry.collected_at,
                settled_at=entry.settled_at,
            )
            for entry in entries
        ],
    )


def get_rider_financial_report(db: Session, rider: Rider) -> RiderFinancialReport:
    area_ids = get_assigned_area_ids(db, rider.id)
    orders = db.query(Order).filter(Order.area_id.in_(area_ids)).all()

    total_orders = len(orders)
    total_amount = sum(order.total_amount or 0.0 for order in orders)

    cash_collected = 0.0
    for entry in db.query(RiderCashEntry).filter(RiderCashEntry.rider_id == rider.id).all():
        cash_collected += entry.amount or 0.0

    def _breakdown(payment_type: str) -> PaymentTypeBreakdown:
        type_orders = [o for o in orders if o.payment_type.upper() == payment_type]
        amount = sum(o.total_amount or 0.0 for o in type_orders)

        if payment_type == "COD":
            collected = cash_collected
            pending = max(amount - collected, 0.0)
        else:
            collected = amount
            pending = 0.0

        return PaymentTypeBreakdown(
            payment_type=payment_type,
            orders=len(type_orders),
            amount=amount,
            collected=collected,
            pending=pending,
        )

    cod = _breakdown("COD")
    online = _breakdown("ONLINE")
    upi = _breakdown("UPI")

    return RiderFinancialReport(
        total_orders=total_orders,
        total_amount=total_amount,
        cash_collected=cod.collected,
        cash_pending=cod.pending,
        online_amount=online.amount,
        upi_amount=upi.amount,
        total_collected=cod.collected + online.collected + upi.collected,
        total_pending=cod.pending + online.pending + upi.pending,
        breakdown=[cod, online, upi],
    )
