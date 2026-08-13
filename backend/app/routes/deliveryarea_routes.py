from fastapi import APIRouter , Depends ,HTTPException
from datetime import datetime
from app.schemas import  DeliveryAreaBase,DeliveryAreaResponse,DeliveryAreaUpdate
from app.models import DeliveryArea
from app.database import get_db
from sqlalchemy.orm import Session




router = APIRouter(prefix="/api/admin/delivery_area" , tags=["delivery_area"])

@router.post("/",response_model=DeliveryAreaResponse)
def create_area_for_delivery(area:DeliveryAreaBase,db:Session = Depends(get_db)):

    new_area = DeliveryArea(
        name = area.name,
        city = area.city,
        state = area.state,
        pincode = area.pincode,
        max_radius_km = area.max_radius_km,
        serviceable = area.serviceable,
        delivery_charge = area.delivery_charge,
        estimated_delivery_time = area.estimated_delivery_time
    )



    db.add(new_area)
    db.commit()
    db.refresh(new_area)
    return new_area


@router.get("/",response_model=list[DeliveryAreaResponse])
def get_area(db: Session = Depends(get_db)):

    areas = db.query(DeliveryArea).all()

    return areas
    

@router.get("/{area_id}",response_model = DeliveryAreaResponse)
def get_areas(area_id: int ,db: Session=Depends(get_db)):

    dev_area = db.query(DeliveryArea).filter(DeliveryArea.id == area_id).first()

    if not dev_area:
        raise HTTPException(
            status_code=404,
            detail="This area is not available"
        )

    return dev_area;


@router.patch("/{area_id}", response_model=DeliveryAreaResponse)
def update_area(
    area_id: int,
    Au: DeliveryAreaUpdate,
    db: Session = Depends(get_db)
):

    area = db.query(DeliveryArea).filter(
        DeliveryArea.id == area_id
    ).first()

    if not area:
        raise HTTPException(
            status_code=404,
            detail="This area is not available"
        )

    if Au.max_radius_km is not None:
        area.max_radius_km = Au.max_radius_km

    if Au.delivery_charge is not None:
        area.delivery_charge = Au.delivery_charge

    if Au.serviceable is not None:
        area.serviceable = Au.serviceable


    db.commit()
    db.refresh(area)

    return area


    

