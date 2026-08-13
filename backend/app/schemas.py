from pydantic import BaseModel , ConfigDict, Field
from datetime import datetime, date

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

    model_config = ConfigDict(from_attributes=True)


# register customer

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=6)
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
    profile_pic_url: str | None = None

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
    profile_pic_url: str | None = None
    created_at: datetime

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

    model_config = ConfigDict(from_attributes=True)


class ServiceabilityCheckRequest(BaseModel):
    area_id: int


class ServiceabilityCheckResponse(BaseModel):
    serviceable: bool
    area_name: str | None = None
    delivery_charge: float | None = None
    estimated_delivery_time: int | None = None


# category
class CategoryBase(BaseModel):
    name: str
    description: str | None = None
    is_active: bool = True

class CategoryCreate(CategoryBase):
    name: str
    description: str | None = None
    is_active: bool = True  

class CategoryUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None

class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# food item
class FoodItemBase(BaseModel):
    category_id: int
    name: str
    description: str | None = None
    image_url: str | None = None
    is_available: bool = True
    is_veg: bool = True

class FoodItemCreate(FoodItemBase):
    category_id: int
    name: str
    description: str | None = None
    image_url: str | None = None
    is_available: bool = True
    is_veg: bool = True

class FoodItemUpdate(BaseModel):
    category_id: int | None = None
    name: str | None = None
    description: str | None = None
    image_url: str | None = None
    is_available: bool | None = None
    is_veg: bool | None = None

class FoodItemResponse(FoodItemBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# food package / menu variant
class FoodPackageBase(BaseModel):
    food_item_id: int
    quantity_grams: int = Field(gt=0)
    price: float = Field(gt=0)
    is_available: bool = True

class FoodPackageCreate(FoodPackageBase):
    pass

class FoodPackageUpdate(BaseModel):
    quantity_grams: int | None = Field(default=None, gt=0)
    price: float | None = Field(default=None, gt=0)
    is_available: bool | None = None

class FoodPackageResponse(FoodPackageBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# package as shown to customer, includes live stock
class FoodPackageMenuResponse(FoodPackageResponse):
    item_name: str
    stock: int = 0

    model_config = ConfigDict(from_attributes=True)

class FoodItemMenuResponse(FoodItemBase):
    id: int
    created_at: datetime
    packages: list[FoodPackageMenuResponse] = []

    model_config = ConfigDict(from_attributes=True)


# daily production
class DailyProductionBase(BaseModel):
    food_item_id: int
    total_quantity_grams: int = Field(gt=0)
    production_date: date | None = None

class DailyProductionCreate(DailyProductionBase):
    pass

class DailyProductionUpdate(BaseModel):
    total_quantity_grams: int | None = Field(default=None, gt=0)
    production_date: date | None = None

class DailyProductionResponse(DailyProductionBase):
    id: int
    food_item_name: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# stock
class StockAllocateRequest(BaseModel):
    production_id: int
    food_package_id: int
    allocated_quantity_grams: int = Field(gt=0)

class StockResponse(BaseModel):
    id: int
    production_id: int
    food_package_id: int
    allocated_quantity_grams: int
    available_packages: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# order
class OrderItemRequest(BaseModel):
    food_package_id: int
    quantity: int = Field(gt=0)

class OrderCreateRequest(BaseModel):
    address_id: int
    payment_type: str = "COD"
    items: list[OrderItemRequest] = Field(min_length=1)

class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    food_package_id: int
    item_name: str
    quantity: int
    unit_quantity_grams: int
    price: float
    total: float

    model_config = ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    id: int
    customer_id: int
    address_id: int
    area_id: int
    payment_type: str
    payment_status: str
    order_status: str
    subtotal: float
    delivery_charge: float
    total_amount: float
    created_at: datetime
    items: list[OrderItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


# wallet
class WalletTransactionResponse(BaseModel):
    id: int
    customer_id: int
    type: str
    amount: float
    reason: str | None = None
    remaining_amount: float
    expiry_date: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class WalletCreditRequest(BaseModel):
    amount: float = Field(gt=0)
    reason: str | None = None

class WalletResponse(BaseModel):
    balance: float
    transactions: list[WalletTransactionResponse]

  