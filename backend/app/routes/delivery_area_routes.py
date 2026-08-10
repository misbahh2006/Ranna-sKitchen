from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DeliveryArea, Customer
from app.schemas import DeliveryAreaResponse, ServiceabilityCheckRequest, ServiceabilityCheckResponse
from app.utils import get_current_customer


router = APIRouter(prefix="/api/delivery-areas", tags=["Delivery Areas"])


@router.get("/", response_model=list[DeliveryAreaResponse])
def list_delivery_areas(
    db: Session = Depends(get_db)
):
    return db.query(DeliveryArea).all()


@router.get("/{area_id}", response_model=DeliveryAreaResponse)
def get_delivery_area(
    area_id: int,
    db: Session = Depends(get_db)
):
    area = db.query(DeliveryArea).filter(
        DeliveryArea.id == area_id
    ).first()

    if not area:
        raise HTTPException(
            status_code=404,
            detail="Delivery area not found"
        )

    return area


@router.post("/check-serviceability", response_model=ServiceabilityCheckResponse)
def check_serviceability(
    payload: ServiceabilityCheckRequest,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    area = db.query(DeliveryArea).filter(
        DeliveryArea.id == payload.area_id
    ).first()

    if not area:
        raise HTTPException(
            status_code=404,
            detail="Delivery area not found"
        )

    return ServiceabilityCheckResponse(
        serviceable=area.serviceable,
        area_name=area.name,
        delivery_charge=area.delivery_charge,
        estimated_delivery_time=area.estimated_delivery_time,
    )
