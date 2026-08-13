from fastapi import FastAPI, APIRouter , Depends , HTTPException
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from app.constants import ORDER_STATUS_PENDING
from app.database import get_db
from app.schemas import AdminLoginRequest, OrderItemResponse, OrderResponse, TokenResponse , AdminInfo , KitchenSettingsResponse ,KitchenSettingsUpdate 
from app.models import Order, User ,UserRole,KitchenSettings,OrderItem,Customer
from sqlalchemy.orm import Session, selectinload
from app.utils import verify_access_token, create_access_token, verify_password , get_current_admin
from app.routes.order_routes import restock_order
security = HTTPBearer()




router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.post('/login', response_model=TokenResponse)
def admin_login(body: AdminLoginRequest , db: Session=Depends(get_db)):

    user = db.query(User).filter(
        User.name == body.username,
        User.role == UserRole.ADMIN,
    ).first()

    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Invalid credentials NOT USER") 

    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return create_access_token(user.id)

@router.get("/me", response_model=AdminInfo)
def admin_me(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token = credentials.credentials
    user_id = verify_access_token(token)
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admins only")

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,    
    }



@router.post("/settings" , response_model=KitchenSettingsResponse)
def create_kitchen_settings(settings: KitchenSettingsUpdate, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):

    existing_settings = db.query(KitchenSettings).first()
    if existing_settings:
        raise HTTPException(status_code=400, detail="Kitchen settings already exist. Use PUT to update.")

    kitchen_settings = KitchenSettings(**settings.model_dump())
    db.add(kitchen_settings)
    db.commit()
    db.refresh(kitchen_settings)
    return kitchen_settings

@router.put("/settings" , response_model=KitchenSettingsResponse)
def update_kitchen_settings(settings: KitchenSettingsUpdate, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    existing_settings = db.query(KitchenSettings).first()
    if not existing_settings:
        raise HTTPException(status_code=404, detail="Kitchen settings not found. Use POST to create.")

    for key, value in settings.model_dump(exclude_unset=True).items():
        setattr(existing_settings, key, value)

    db.commit()
    db.refresh(existing_settings)
    return existing_settings


@router.get("/settings", response_model=KitchenSettingsResponse)
def get_kitchen_settings(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    settings = db.query(KitchenSettings).first()
    if not settings:
        raise HTTPException(status_code=404, detail="Kitchen settings not found")
    return settings





@router.get("/orders", response_model=list[OrderResponse])
def get_all_orders(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    

    orders = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.order_status == ORDER_STATUS_PENDING)
        .all()
    )

    return orders


@router.post("/orders/{order_id}/accept", response_model=OrderResponse)
def accept_order(order_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    order = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.order_status != ORDER_STATUS_PENDING:
        raise HTTPException(status_code=400, detail="Only pending orders can be accepted")

    order.order_status = "CONFIRMED"  # Update the status to CONFIRMED
    db.commit()
    db.refresh(order)
    return order


@router.post("/orders/{order_id}/reject", response_model=OrderResponse)
def reject_order(order_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    order = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.order_status != ORDER_STATUS_PENDING:
        raise HTTPException(status_code=400, detail="Only pending orders can be rejected")

    if order.payment_type == "WALLET" and order.payment_status == "PAID":
        # Refund the wallet if the order was paid using wallet
        customer = db.query(Customer).filter(Customer.id == order.customer_id).first()
        if customer:
            customer.wallet_balance += order.total_amount
            db.commit()



    order.order_status = "CANCELLED"  # Update the status to CANCELLED
    restock_order(db, order)
    db.commit()
    db.refresh(order)
    return order








