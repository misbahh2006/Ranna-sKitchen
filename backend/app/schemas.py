from pydantic import BaseModel , ConfigDict
from datetime import datetime

class ProjectBase(BaseModel):
    name: str
    description: str
    backend_framework: str
    frontend_framework: str

class ProjectCreate(ProjectBase):
    pass

class ProjectResponse(ProjectBase):
    id: int
    created_at: datetime

    class Config:
        model_config = ConfigDict(from_attributes=True)


# register customer

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    phone_number: str
    other_phone_number: str | None = None  

class LoginRequest(BaseModel):
    email_or_phone: str
    password: str   

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


     



class CustomerBase(BaseModel):
    name: str
    email: str
    phone_number: str
    other_phone_number: str | None = None
    wallet_balance: float = 0.0
    cod_eligibility: str = "Yes"
    trust_score: int = 0
    account_status: str = "Active"

class CustomerCreate(CustomerBase):
    name: str
    email: str
    phone_number: str
    other_phone_number: str | None = None
    password: str

class CustomerResponse(CustomerBase):
    id: int
    name: str
    email: str
    phone_number: str
    other_phone_number: str | None = None
    wallet_balance: float
    cod_eligibility: str
    trust_score: int
    account_status: str
    created_at: datetime

    class Config:
        model_config = ConfigDict(from_attributes=True)

class CustomerUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    phone_number: str | None = None
    other_phone_number: str | None = None



# address create 
class CustomerAddressCreate(BaseModel):
    address: str
    area_id: int | None = None
    address_area: str | None = None
    landmark: str | None = None
    city: str
    state: str
    pin_code: str
    latitude: float | None = None
    longitude: float | None = None
    default_address: bool = False



#  address update
class CustomerAddressUpdate(BaseModel):
    address: str | None = None
    area_id: int | None = None
    address_area: str | None = None
    landmark: str | None = None
    city: str | None = None
    state: str | None = None
    pin_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    default_address: bool | None = None

# address response
class CustomerAddressResponse(BaseModel):
    id: int
    customer_id: int
    area_id: int | None = None
    address: str
    address_area: str | None = None
    landmark: str | None = None
    city: str
    state: str
    pin_code: str
    latitude: float | None = None
    longitude: float | None = None
    default_address: bool
    created_at: datetime


# delivery area
class DeliveryAreaBase(BaseModel):
    name: str
    city: str
    state: str
    pincode: str
    serviceable: bool = True
    delivery_charge: float = 0.0
    estimated_delivery_time: int | None = None

class DeliveryAreaResponse(DeliveryAreaBase):
    id: int
    created_at: datetime

    class Config:
        model_config = ConfigDict(from_attributes=True)


class ServiceabilityCheckRequest(BaseModel):
    area_id: int


class ServiceabilityCheckResponse(BaseModel):
    serviceable: bool
    area_name: str | None = None
    delivery_charge: float | None = None
    estimated_delivery_time: int | None = None

  