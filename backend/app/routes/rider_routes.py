from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.schemas import RiderLoginRequest,RiderOut,RiderTokenResponse,OrderOut,OrderStatusUpdate,DeliverRequest
from app.database import get_db
from app.deps import get_current_rider
from app.models import Rider, User, Order, DeliveryArea
from app.services import rider_service

router = APIRouter(prefix="/api/rider", tags=["Rider"])


@router.post("/auth/login", response_model=RiderTokenResponse)
def rider_login(payload: RiderLoginRequest, db: Session = Depends(get_db)):
    result = rider_service.login_rider(db, payload)
    if result is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token, rider = result
    profile = rider_service.get_rider_profile(db, rider)
    return {"access_token": token, "token_type": "bearer", "rider": profile}


@router.get("/me", response_model=RiderOut)
def rider_profile(rider: Rider = Depends(get_current_rider), db: Session = Depends(get_db)):
    return rider_service.get_rider_profile(db, rider)


@router.get("/orders", response_model=list[OrderOut])
def rider_orders(
    status_filter: str | None = None,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    return rider_service.get_visible_orders(db, rider, status_filter)


@router.get("/orders/{order_id}", response_model=OrderOut)
def rider_order(
    order_id: int,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = rider_service.get_visible_order(db, rider, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
def rider_update_status(
    order_id: int,
    payload:OrderStatusUpdate,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = rider_service.get_visible_order(db, rider, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    try:
        return rider_service.update_order_status(db, order, payload.status)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.post("/orders/{order_id}/deliver", response_model=OrderOut)
def rider_deliver(
    order_id: int,
    payload: DeliverRequest,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = rider_service.get_visible_order(db, rider, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    try:
        return rider_service.verify_delivery_otp(db, order, payload.otp)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
