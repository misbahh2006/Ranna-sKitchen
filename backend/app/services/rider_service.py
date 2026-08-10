from sqlalchemy.orm import Session

from app import models, security, schemas


def login_rider(db: Session, payload: schemas.RiderLoginRequest):
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if user is None or not security.verify_password(payload.password, user.password_hash):
        return None

    rider = db.query(models.Rider).filter(models.Rider.user_id == user.id).first()
    if rider is None:
        return None

    if not rider.active:
        raise ValueError("inactive")

    token = security.create_access_token(user.id, "RIDER")
    return token, rider


def get_assigned_area_ids(db: Session, rider_id: int) -> list[int]:
    areas = db.query(models.DeliveryArea).filter(
        models.DeliveryArea.assigned_rider_id == rider_id
    ).all()
    return [area.id for area in areas]


def get_rider_profile(db: Session, rider: models.Rider) -> schemas.RiderOut:
    areas = db.query(models.DeliveryArea).filter(
        models.DeliveryArea.assigned_rider_id == rider.id
    ).all()
    profile = schemas.RiderOut(
        id=rider.id,
        name=rider.name,
        phone=rider.phone,
        active=rider.active,
        assigned_areas=[area.name for area in areas],
    )
    return profile


def get_visible_orders(db: Session, rider: models.Rider, status_filter: str | None = None):
    area_ids = get_assigned_area_ids(db, rider.id)
    query = db.query(models.Order).filter(models.Order.area_id.in_(area_ids))
    if status_filter:
        query = query.filter(models.Order.status == status_filter)
    return query.order_by(models.Order.created_at.desc()).all()


def get_visible_order(db: Session, rider: models.Rider, order_id: int) -> models.Order | None:
    area_ids = get_assigned_area_ids(db, rider.id)
    return (
        db.query(models.Order)
        .filter(models.Order.id == order_id, models.Order.area_id.in_(area_ids))
        .first()
    )


VALID_TRANSITIONS = {
    "accepted": ["picked_up"],
    "assigned": ["picked_up"],
    "picked_up": ["out_for_delivery"],
    "out_for_delivery": ["delivered"],
}


def update_order_status(db: Session, order: models.Order, new_status: str) -> models.Order:
    allowed = VALID_TRANSITIONS.get(order.status, [])
    if new_status not in allowed:
        raise ValueError(f"invalid transition from {order.status} to {new_status}")
    order.status = new_status
    db.commit()
    db.refresh(order)
    return order


def verify_delivery_otp(db: Session, order: models.Order, otp: str) -> models.Order:
    if order.status != "out_for_delivery":
        raise ValueError("order not out for delivery")
    if not order.delivery_otp or order.delivery_otp != otp:
        raise ValueError("invalid otp")
    order.status = "delivered"
    order.delivery_otp = None
    db.commit()
    db.refresh(order)
    return order
