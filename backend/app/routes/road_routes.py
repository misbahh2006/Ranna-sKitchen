from fastapi import APIRouter , Depends , HTTPException
from app.schemas import RoadCreate,RoadResponse,RoadUpdate
from app.database import get_db
from sqlalchemy.orm import Session
from app.models import Roads

router = APIRouter(prefix="/api/admin/road", tags=["road"])

@router.post("/",response_model=RoadResponse)
def create_road(road:RoadCreate,db:Session = Depends(get_db)):


    new_road = Roads(
        road_name = road.road_name,
        is_active = road.is_active,
    )

    db.add(new_road)
    db.commit()
    db.refresh(new_road)



@router.get("/",response_model=list[RoadResponse])
def get_area(db: Session = Depends(get_db)):

    roads = db.query(Roads).all()

    return roads


@router.get("/{road_id}",response_model = list[RoadResponse])
def get_areas(road_id : int ,db: Session=Depends(get_db)):

    road = db.query(Roads).filter(Roads.road_id == road_id).first()

    if not road:
        raise HTTPException(
            status_code=400,
            detail="Road not found"
        )
    return road;

@router.patch("/{road_id}" , response_model = RoadResponse)
def update_area(road_id : int ,Ru : RoadUpdate, db: Session= Depends(get_db)):



    road = db.query(Roads).filter(Roads.road_id == road_id).first()

    if not road:
        raise HTTPException(
            status_code=400,
            detail="This road is not available"
        )

    road.road_name = Ru.road_name
    road.is_active = Ru.is_active


    db.commit()
    db.refresh(road)
    return road;
