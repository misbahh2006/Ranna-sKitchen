from fastapi import APIRouter, Depends, HTTPException

from collections import defaultdict
from math import ceil

from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload


from app.database import get_db
from app.models import (
    CustomerAddress,
    DeliveryArea,
    KitchenSettings,
    Order,
    OrderItem,
    Rider,
    RiderArea,
    User,
    UserRole,
)
from app.utils import (
    create_access_token,
    get_current_admin,
    get_current_rider,
    haversine_km,
    verify_password,
)
from app.schemas import (
    CashReceivedRequest,
    CashReceivedResponse,
    CollectionSummaryOut,
    LoginRequest,
    OTPGenerateResponse,
    OrderResponse,
    RiderAreaAssignRequest,
    RiderAreaResponse,
    RiderAssignRequest,
    RiderFinancialReport,
    RiderRouteResponse,
    TokenResponse,
)
from app.constants import (
    ORDER_STATUS_CONFIRMED,
    ORDER_STATUS_DELIVERED,
)
router = APIRouter(prefix="/api/admin/riders", tags=["Riders"])
rider_router = APIRouter(prefix="/api/rider", tags=["Rider"])


@router.post("/", response_model=list[OrderResponse])
def assign_rider_to_order(
    payload: RiderAssignRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    rider = db.query(Rider).filter(Rider.id == payload.rider_id).first()
    if not rider or not rider.is_active:
        raise HTTPException(status_code=404, detail="Rider not found")

    rows = (
        db.query(Order, CustomerAddress)
        .options(selectinload(Order.items).selectinload(OrderItem.food_package))
        .join(CustomerAddress, CustomerAddress.id == Order.address_id)
        .filter(Order.id.in_(payload.order_id))
        .all()
    )
    orders = [o for o, _ in rows]
    if len(orders) != len(set(payload.order_id)):
        raise HTTPException(status_code=404, detail="Some orders not found")

    def dist_km(o):
        addr = next(a for x, a in rows if x.id == o.id)
        return haversine_km(
            rider.current_latitude, rider.current_longitude,
            addr.latitude or 0.0, addr.longitude or 0.0,
        )

    orders.sort(key=dist_km)

    last_idx = (
        db.query(func.max(Order.route_order_index))
        .filter(Order.rider_id == rider.id).scalar()
    )
    idx = last_idx or 0
    
    for order in orders:
        
        if order.order_status != ORDER_STATUS_CONFIRMED:
            raise HTTPException(
                status_code=400,
                detail=f"Order {order.id} is not confirmed",
            )
        if order.rider_id is not None:
            raise HTTPException(
                status_code=400,
                detail=f"Order {order.id} is already assigned to a rider",
            )
        idx += 1
        order.rider_id = rider.id
        order.route_order_index = idx

    db.commit()
    return orders


@router.post("/login", response_model=TokenResponse)
def login_rider(
    login_request: LoginRequest,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.role == UserRole.RIDER,
        (User.email == login_request.email_or_phone)
        | (User.name == login_request.email_or_phone),
    ).first()

    if not user or not verify_password(login_request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    rider = db.query(Rider).filter(Rider.user_id == user.id).first()
    if not rider or not rider.is_active:
        raise HTTPException(status_code=403, detail="Rider not found or inactive")

    return TokenResponse(**create_access_token(rider.id))


@rider_router.get("/me/deliveries", response_model=list[OrderResponse])
def my_deliveries(
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    orders = (
        db.query(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food_package))
        .filter(
            Order.rider_id == rider.id,
            Order.order_status != ORDER_STATUS_DELIVERED,
        )
        .order_by(Order.route_order_index)
        .all()
    )
    return orders


@rider_router.post("/deliveries/{order_id}/delivered", response_model=OrderResponse)
def mark_order_delivered(
    order_id: int,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food_package))
        .filter(Order.id == order_id, Order.rider_id == rider.id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Assigned order not found")

    order.order_status = ORDER_STATUS_DELIVERED
    db.commit()
    db.refresh(order)
    return order


@router.post("/{rider_id}/areas", response_model=list[RiderAreaResponse])
def assign_areas_to_rider(
    rider_id: int,
    payload: RiderAreaAssignRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    rider = db.query(Rider).filter(Rider.id == rider_id).first()
    if not rider or not rider.is_active:
        raise HTTPException(status_code=404, detail="Rider not found")

    for area_id in payload.area_ids:
        area = db.query(DeliveryArea).filter(DeliveryArea.id == area_id).first()
        if not area:
            raise HTTPException(status_code=404, detail=f"Area not found: {area_id}")

        existing = (
            db.query(RiderArea)
            .filter(RiderArea.rider_id == rider.id, RiderArea.area_id == area_id)
            .first()
        )
        if not existing:
            db.add(RiderArea(rider_id=rider.id, area_id=area_id))

    db.commit()
    return (
        db.query(RiderArea)
        .filter(RiderArea.rider_id == rider.id)
        .order_by(RiderArea.id)
        .all()
    )











