from fastapi import APIRouter , Depends , HTTPException
from app.schemas import RouteCreate , RouteResponse , RouteUpdate
from app.database import get_db
from sqlalchemy.orm import Session
from app.models import Routes

router = APIRouter(prefix="/api/admin/route", tags=["route"])


@router.post("/",response_model=RouteResponse)
def create_route(route: RouteCreate , db: Session = Depends(get_db)):


    new_route = Routes(
        route_name = route.route_name,
        is_active = route.is_active,
    )

    db.add(new_route)
    db.commit()
    db.refresh(new_route)

   
    return new_route


@router.get("/",response_model=list[RouteResponse])
def get_area(db: Session = Depends(get_db)):

    areas = db.query(Routes).all()

    return areas

@router.get("/{route_id}",response_model = list[RouteResponse])
def get_areas(route_id : int ,db: Session=Depends(get_db)):

    routes = db.query(Routes).filter(Routes.id == route_id).first()

    if not routes:
        raise HTTPException(
            status_code=400,
            detail="Route not found"
        )
    return routes;

@router.patch("/{route_id}" , response_model = RouteResponse)
def update_area(route_id : int ,Ru : RouteUpdate, db: Session= Depends(get_db)):



    routes = db.query(Routes).filter(Routes.id == route_id).first()

    if not routes:
        raise HTTPException(
            status_code=400,
            detail="This route is not available"
        )

    routes.route_name = Ru.route_name
    routes.is_active = Ru.is_active


    db.commit()
    db.refresh(routes)
    return routes;




