import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.model import Customer 
from app.schemas import (
    TokenResponse,
    RegisterRequest,
    LoginRequest,   

)
from app.utils import create_access_token, hash_password, verify_password, ACCESS_TOKEN_EXPIRE_MINUTES
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/api/auth", tags=["auth"])



@router.post("/register", response_model=TokenResponse)
def register_customer(
    register_request: RegisterRequest,
    db: Session = Depends(get_db)
):
    # Check if email or phone number already exists
    existing_customer = db.query(Customer).filter(
        (Customer.email == register_request.email) |
        (Customer.phone_number == register_request.phone_number)
    ).first()

    if existing_customer:
        raise HTTPException(
            status_code=400,
            detail="Email or phone number already registered"
        )

    # Create new customer
    new_customer = Customer(
        name=register_request.name,
        email=register_request.email,
        phone_number=register_request.phone_number,
        other_phone_number=register_request.other_phone_number,
        password_hash=hash_password(register_request.password),
        auth_provider=os.getenv("AUTH_PROVIDER_LOCAL", "local")
    )

    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)

    # Generate access token
    token = create_access_token(new_customer.id, "CUSTOMER")

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/login", response_model=TokenResponse)
def login_customer(
    login_request: LoginRequest,
    db: Session = Depends(get_db)
):
    # Verify email or phone and password
    customer = db.query(Customer).filter(
        (Customer.email == login_request.email_or_phone) |
        (Customer.phone_number == login_request.email_or_phone)
    ).first()

    if not customer or not verify_password(login_request.password, customer.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Generate access token
    token = create_access_token(customer.id, "CUSTOMER")

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )



