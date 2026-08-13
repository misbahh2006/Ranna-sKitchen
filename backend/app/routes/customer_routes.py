from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer , CustomerAddress, DeliveryArea, KitchenSettings
from app.schemas import (
    CustomerUpdate,
    CustomerResponse, CustomerAddressResponse, CustomerAddressCreate, CustomerAddressUpdate, TokenResponse, LoginRequest
    )
from app.utils import get_current_customer, haversine_km, create_access_token, verify_password


router = APIRouter(prefix="/api/customers",tags=["customers"])


def validate_area(db: Session, area_id: int | None , latitude: float | None = None, longitude: float | None = None):
    if area_id is None:
        return

    area = db.query(DeliveryArea).filter(
        DeliveryArea.id == area_id
    ).first()

    if not area:
        raise HTTPException(
            status_code=404,
            detail="Delivery area not found"
        )

    if not area.serviceable:
        raise HTTPException(
            status_code=400,
            detail="We will soon start delivery in your area"
        )

    settings = db.query(KitchenSettings).first()
    if settings and settings.kitchen_latitude is not None and settings.kitchen_longitude is not None:
        if latitude is None or longitude is None:
            raise HTTPException(
                status_code=400,
                detail="Latitude and longitude are required to verify serviceability"
            )
        distance = haversine_km(
            settings.kitchen_latitude,
            settings.kitchen_longitude,
            latitude,
            longitude
        )
        if distance > settings.delivery_radius_km:
            raise HTTPException(
                status_code=400,
                detail="Delivery address is outside the serviceable area"
            )
    return area ,settings




@router.get("/me", response_model=CustomerResponse)
def get_my_customer(
    customer: Customer = Depends(get_current_customer)
):
    return customer


@router.patch("/me", response_model=CustomerResponse)
def update_customer(
    customer_update: CustomerUpdate,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    update_data = customer_update.model_dump(
        exclude_unset=True
    )

    # Check email/phone duplicate before updating
    if "email" in update_data or "phone_number" in update_data:

        email = update_data.get("email", customer.email)
        phone = update_data.get(
            "phone_number",
            customer.phone_number
        )

        existing_customer = db.query(Customer).filter(
            Customer.id != customer.id,
            (
                (Customer.email == email) |
                (Customer.phone_number == phone)
            )
        ).first()

        if existing_customer:
            raise HTTPException(
                status_code=400,
                detail="Email or phone number already registered"
            )

    for key, value in update_data.items():
        setattr(customer, key, value)

    db.commit()
    db.refresh(customer)

    return customer


@router.delete("/me")
def delete_customer(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    db.delete(customer)
    db.commit()

    return {"message": "Customer deleted successfully"}



@router.post("/me/addresses", response_model=CustomerAddressResponse)
def create_customer_address(
    address_data: CustomerAddressCreate,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    validate_area(db, address_data.area_id , address_data.latitude, address_data.longitude)

    if address_data.default_address:
        db.query(CustomerAddress).filter(
            CustomerAddress.customer_id == customer.id,
            CustomerAddress.default_address == True
        ).update({"default_address": False})

    new_address = CustomerAddress(
        customer_id=customer.id,
        area_id=address_data.area_id,
        address=address_data.address,
        address_area=address_data.address_area,
        landmark=address_data.landmark,
        city=address_data.city,
        state=address_data.state,
        pin_code=address_data.pin_code,
        latitude=address_data.latitude,
        longitude=address_data.longitude,
        default_address=address_data.default_address
    )

    db.add(new_address)
    db.commit()
    db.refresh(new_address)

    return new_address


@router.get("/me/addresses", response_model=list[CustomerAddressResponse])
def get_customer_addresses(
    customer: Customer = Depends(get_current_customer),
):
    return customer.addresses

@router.patch("/me/addresses/{address_id}", response_model=CustomerAddressResponse)
def update_customer_address(
    address_id: int,
    address_update: CustomerAddressUpdate,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    address = db.query(CustomerAddress).filter(
        CustomerAddress.id == address_id,
        CustomerAddress.customer_id == customer.id
    ).first()

    if not address:
        raise HTTPException(
            status_code=404,
            detail="Address not found"
        )

    update_data = address_update.model_dump(exclude_unset=True)

    validate_area(db, update_data.get("area_id"), update_data.get("latitude"), update_data.get("longitude"))

    if update_data.get("default_address") is True:
        db.query(CustomerAddress).filter(
            CustomerAddress.customer_id == customer.id,
            CustomerAddress.default_address == True,
            CustomerAddress.id != address.id
        ).update({"default_address": False})

    for key, value in update_data.items():
        setattr(address, key, value)

    db.commit()
    db.refresh(address)

    return address


@router.delete("/me/addresses/{address_id}")
def delete_customer_address(
    address_id: int,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    address = db.query(CustomerAddress).filter(
        CustomerAddress.id == address_id,
        CustomerAddress.customer_id == customer.id
    ).first()

    if not address:
        raise HTTPException(
            status_code=404,
            detail="Address not found"
        )

    db.delete(address)
    db.commit()

    return {"message": "Address deleted successfully"}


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
    token_data = create_access_token(user_id=customer.id)

    return TokenResponse(**token_data)


