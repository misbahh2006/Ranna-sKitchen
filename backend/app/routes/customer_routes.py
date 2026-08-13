from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.model import Customer , CustomerAddress, DeliveryArea, Order
from app.schemas import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse, CustomerAddressResponse, CustomerAddressCreate, CustomerAddressUpdate,
    CustomerOrderOut
)
from app.utils import get_current_customer, hash_password


router = APIRouter(prefix="/api/customers",tags=["customers"])


@router.post("/", response_model=CustomerResponse)
def create_customer(
    customer: CustomerCreate,
    db: Session = Depends(get_db),
   
):
    # Check duplicate email or phone
    existing_customer = db.query(Customer).filter(
        (Customer.email == customer.email) |
        (Customer.phone_number == customer.phone_number)
    ).first()

    if existing_customer:
        raise HTTPException(
            status_code=400,
            detail="Email or phone number already registered"
        )

    new_customer = Customer(
        name=customer.name,
        email=customer.email,
        phone_number=customer.phone_number,
        other_phone_number=customer.other_phone_number,
        password_hash=hash_password(customer.password)
    )

    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)

    return new_customer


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
    if address_data.area_id is not None:
        area = db.query(DeliveryArea).filter(
            DeliveryArea.id == address_data.area_id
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


@router.get("/me/orders/{order_id}", response_model=CustomerOrderOut)
def my_order(
    order_id: int,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.customer_id == customer.id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return CustomerOrderOut(
        id=order.id,
        customer_id=order.customer_id,
        delivery_address=order.address.address if order.address else None,
        area_name=order.area.name if order.area else None,
        order_status=order.order_status,
        payment_type=order.payment_type,
        payment_status=order.payment_status,
        subtotal=order.subtotal,
        delivery_charge=order.delivery_charge,
        total_amount=order.total_amount,
        created_at=order.created_at,
        delivery_otp=order.delivery_otp if order.delivery_otp_generated_at and not order.delivery_otp_used_at else None,
        delivery_otp_expiry=order.delivery_otp_expiry,
        picked_up_at=order.picked_up_at,
        out_for_delivery_at=order.out_for_delivery_at,
        delivered_at=order.delivered_at,
    )

