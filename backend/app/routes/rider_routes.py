from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.schemas import (
    RiderLoginRequest,
    RiderOut,
    RiderTokenResponse,
    OrderOut,
    OrderStatusUpdate,
    DeliverRequest,
    OTPGenerateResponse,
    CashReceivedRequest,
    CashReceivedResponse,
    CollectionSummaryOut,
    RiderFinancialReport,
)
from app.database import get_db
from app.utils import get_current_rider
from app.model import Rider,  Order 

from app.services import rider_service
 
router = APIRouter(prefix="/api/rider", tags=["Rider"])


def _get_visible_order(db: Session, rider: Rider, order_id: int) -> Order:
    try:
        order = rider_service.get_visible_order(db, rider, order_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Order not in your assigned area",
        )
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )
    return order


@router.post("/auth/login", response_model=RiderTokenResponse)
def rider_login(payload: RiderLoginRequest, db: Session = Depends(get_db)):
    try:
        result = rider_service.login_rider(db, payload)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Rider account inactive",
        )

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
    offset: int = 0,
    limit: int = 10,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    return rider_service.get_visible_orders(db, rider, status_filter, offset, limit)


@router.get("/orders/{order_id}", response_model=OrderOut)
def rider_order(
    order_id: int,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = _get_visible_order(db, rider, order_id)
    return rider_service.serialize_order(order)


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
def rider_update_status(
    order_id: int,
    payload: OrderStatusUpdate,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = _get_visible_order(db, rider, order_id)

    try:
        return rider_service.update_order_status(db, order, payload.status)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.post("/orders/{order_id}/generate-otp", response_model=OTPGenerateResponse)
def rider_generate_otp(
    order_id: int,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = _get_visible_order(db, rider, order_id)

    try:
        result = rider_service.generate_delivery_otp(db, order, rider)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    return OTPGenerateResponse(
        message="OTP generated. Customer can see it in My Order.",
        order_id=result["order_id"],
        generated_at=result["generated_at"],
        expires_at=result["expires_at"],
    )


@router.post("/orders/{order_id}/deliver", response_model=OrderOut)
def rider_deliver(
    order_id: int,
    payload: DeliverRequest,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = _get_visible_order(db, rider, order_id)

    try:
        return rider_service.verify_delivery_otp(db, order, payload.otp)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/orders/{order_id}/cash-received", response_model=CashReceivedResponse)
def rider_cash_received(
    order_id: int,
    payload: CashReceivedRequest,
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    order = _get_visible_order(db, rider, order_id)

    try:
        entry = rider_service.mark_cash_received(db, order, payload.amount)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    return CashReceivedResponse(
        message="Cash collected",
        order_id=entry.order_id,
        amount=entry.amount,
        collected_at=entry.collected_at,
    )


@router.get("/collection", response_model=CollectionSummaryOut)
def rider_collection(
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    return rider_service.get_rider_collection(db, rider)


@router.get("/financial-report", response_model=RiderFinancialReport)
def rider_financial_report(
    rider: Rider = Depends(get_current_rider),
    db: Session = Depends(get_db),
):
    return rider_service.get_rider_financial_report(db, rider)
