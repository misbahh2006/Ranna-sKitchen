from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Customer, CustomerAddress, DeliveryArea, FoodPackage, KitchenSettings, Order, OrderItem, Stock
from app.schemas import OrderCreateRequest, OrderResponse
from app.utils import get_current_customer, haversine_km
from app.constants import (
    ORDER_STATUS_CONFIRMED,
    PAYMENT_TYPE_COD,
    PAYMENT_TYPE_WALLET,
    PAYMENT_STATUS_PENDING,
    PAYMENT_STATUS_PAID,
    ORDER_STATUS_PENDING,
    ORDER_STATUS_CANCELLED,
    ACTIVE_ORDER_STATUSES,
    CANCELLABLE_ORDER_STATUSES,
)
from app.wallet import debit_wallet, wallet_balance

router = APIRouter(prefix="/api/orders", tags=["Orders"])


def _get_own_order(db: Session, customer_id: int, order_id: int) -> Order:
    order = (
        db.query(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food_package))
        .filter(Order.id == order_id, Order.customer_id == customer_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


def _load_items(order: Order):
    if not order.items:
        order.items
    return order


def restock_order(db: Session, order: Order):
    for item in order.items:
        stocks = (
            db.query(Stock)
            .filter(
                Stock.food_package_id == item.food_package_id,
            )
            .order_by(Stock.id)
            .all()
        )
        remaining = item.quantity
        for stock in stocks:
            if remaining == 0:
                break
            stock.available_packages += remaining
            remaining = 0


@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(
    payload: OrderCreateRequest,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    address = (
        db.query(CustomerAddress)
        .filter(
            CustomerAddress.id == payload.address_id,
            CustomerAddress.customer_id == customer.id,
        )
        .first()
    )
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")

    area = db.query(DeliveryArea).filter(DeliveryArea.id == address.area_id).first()
    if not area or not area.serviceable:
        raise HTTPException(
            status_code=400,
            detail="We will soon start delivery in your area",
        )

    kitchen = db.query(KitchenSettings).first()
    if kitchen and kitchen.order_cutoff_time is not None:
        from datetime import datetime as _dt
        if _dt.utcnow().time() > kitchen.order_cutoff_time:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Orders are closed for today. "
                    f"Next order window opens from {kitchen.order_cutoff_time} tomorrow."
                ),
            )

    order_items = []
    subtotal = 0.0
    seen = set()

    for item in payload.items:
        if item.food_package_id in seen:
            raise HTTPException(
                status_code=400,
                detail=f"Duplicate food_package_id: {item.food_package_id}",
            )
        seen.add(item.food_package_id)

        package = (
            db.query(FoodPackage)
            .options(selectinload(FoodPackage.food_item))
            .filter(FoodPackage.id == item.food_package_id)
            .first()
        )
        if not package:
            raise HTTPException(
                status_code=404,
                detail=f"Food package not found: {item.food_package_id}",
            )
        if not package.is_available or not package.food_item.is_available:
            raise HTTPException(
                status_code=400,
                detail=f"Package is unavailable: {package.food_item.name}",
            )

        stocks = (
            db.query(Stock)
            .with_for_update()
            .filter(
                Stock.food_package_id == package.id,
                Stock.available_packages > 0,
            )
            .order_by(Stock.id)
            .all()
        )
        total_available = sum(s.available_packages for s in stocks)
        if total_available < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"SOLD OUT / insufficient stock: {package.food_item.name} ({package.quantity_grams}g) — only {total_available} left",
            )


        remaining = item.quantity
        for stock in stocks:
            if remaining == 0:
                break
            take = min(stock.available_packages, remaining)
            stock.available_packages -= take
            remaining -= take

        line_total = round(package.price * item.quantity, 2)
        subtotal += line_total

        order_items.append(
            OrderItem(
                food_package_id=package.id,
                item_name=f"{package.food_item.name} ({package.quantity_grams}g)",
                quantity=item.quantity,
                unit_quantity_grams=package.quantity_grams,
                price=package.price,
                total=line_total,
            )
        )

    delivery_charge = area.delivery_charge or 0.0
    total_amount = round(subtotal + delivery_charge, 2)

    payment_type = payload.payment_type if payload.payment_type else PAYMENT_TYPE_COD
    if payment_type not in (PAYMENT_TYPE_COD, PAYMENT_TYPE_WALLET):
        raise HTTPException(status_code=400, detail="Invalid payment type")

    payment_status = PAYMENT_STATUS_PENDING

    if payment_type == PAYMENT_TYPE_WALLET:
        if wallet_balance(db, customer) < total_amount:
            raise HTTPException(status_code=400, detail="Insufficient wallet balance")
        debit_wallet(db, customer, total_amount, reason=f"Payment for order")
        payment_status = PAYMENT_STATUS_PAID


    if payment_type == PAYMENT_TYPE_COD :
        order_status = ORDER_STATUS_PENDING
    else:
        order_status = ORDER_STATUS_CONFIRMED



    kitchen = db.query(KitchenSettings).first()
    if not kitchen or address.latitude is None or address.longitude is None:
        distance_km = 0.0   # ya error 400: "Address me location missing"
    
    else:
        distance_km = round(haversine_km(
        kitchen.kitchen_latitude, kitchen.kitchen_longitude,
        address.latitude, address.longitude,
    ), 2)

    

    order = Order(
        customer_id=customer.id,
        address_id=address.id,
        area_id=area.id,
        payment_type=payment_type,
        payment_status=payment_status,
        subtotal=round(subtotal, 2),
        delivery_charge=delivery_charge,
        total_amount=total_amount,
        order_status=order_status,
        delivery_distance_km = distance_km
        
    )

    db.add(order)
    db.flush()

    for item in order_items:
        item.order_id = order.id
        db.add(item)

    db.commit()

    order = _get_own_order(db, customer.id, order.id)
    return order


@router.get("/", response_model=list[OrderResponse])
def list_orders(
    status: str | None = Query(default=None, pattern="^(current|past|cancelled|delivered)$"),
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food_package))
        .filter(Order.customer_id == customer.id)
    )

    if status == "current":
        query = query.filter(Order.order_status.in_(ACTIVE_ORDER_STATUSES))
    elif status == "past":
        query = query.filter(Order.order_status == "DELIVERED")
    elif status == "cancelled":
        query = query.filter(Order.order_status == ORDER_STATUS_CANCELLED)
    elif status == "delivered":
        query = query.filter(Order.order_status == "DELIVERED")

    return query.order_by(Order.created_at.desc()).all()


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    return _get_own_order(db, customer.id, order_id)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(
    order_id: int,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    order = _get_own_order(db, customer.id, order_id)

    if order.order_status not in CANCELLABLE_ORDER_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="Order can no longer be cancelled",
        )

    order.order_status = ORDER_STATUS_CANCELLED
    restock_order(db, order)
    db.commit()
    db.refresh(order)

    return _get_own_order(db, customer.id, order_id)