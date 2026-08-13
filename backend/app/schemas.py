from pydantic import BaseModel , ConfigDict,Field
from datetime import date, datetime, time
from typing import Optional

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

class AdminLoginRequest(BaseModel):
    username : str
    password : str


class AdminOrderAction(BaseModel):
    order_id : int
    action : str = Field(pattern="^(accept|reject)$")
    reason : Optional[str] = None

class LoginRequest(BaseModel):
    email_or_phone: str
    password: str

class TokenResponse(BaseModel):
    access_token : str
    token_type : str = "bearer"
    expires_in : int

class AdminInfo(BaseModel):
    id : int
    name: str
    email : Optional[str] = None
    

class UserResponse(BaseModel):
    id : int
    name : str
    email : str | None = None
    role : str
    is_active : bool
    created_at : datetime

    class Config:
         model_config = ConfigDict(from_attributes=True)



class RouteCreate(BaseModel):

    route_name : str
    is_active : bool = True

class RouteResponse(BaseModel):

    id : int
    route_name : str
    is_active : bool

    class Config: 
      model_config = ConfigDict(from_attributes=True)


class RouteUpdate(BaseModel):

    route_name : str 
    is_active : bool


class RoadCreate(BaseModel):

        road_name : str
        is_active : bool


class RoadResponse(RoadCreate):
    road_id : int

    class Config:
        model_config = ConfigDict(from_attributes=True)


class RoadUpdate(BaseModel):
    road_name : str | None = None
    is_active : bool | None = None

class CustomerBase(BaseModel):
    name: str
    email: str
    phone_number: str
    other_phone_number: str | None = None
    wallet_balance: float = 0.0
    cod_eligibility: str = "Yes"
    trust_score: int = 0
    account_status: str = "Active"

class CustomerResponse(CustomerBase):
    id: int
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

    class Config:
        model_config = ConfigDict(from_attributes=True)


# delivery area
class DeliveryAreaBase(BaseModel):
    name: str
    city: str
    state: str
    pincode: str
    max_radius_km : float = Field(gt=0)
    serviceable: bool = True
    delivery_charge: float = 0.0
    estimated_delivery_time: int | None = None

class DeliveryAreaResponse(DeliveryAreaBase):
    id: int
    created_at: datetime

    class Config:
        model_config = ConfigDict(from_attributes=True)


class DeliveryAreaUpdate(BaseModel):
    max_radius_km: float | None = Field(default=None, gt=0)
    delivery_charge: float | None = Field(default=None, ge=0)
    serviceable: bool | None = None
   



class ServiceabilityCheckRequest(BaseModel):
    area_id: int


class ServiceabilityCheckResponse(BaseModel):
    serviceable: bool
    area_name: str | None = None
    delivery_charge: float | None = None
    estimated_delivery_time: int | None = None



class KitchenSettingsBase(BaseModel):
    kitchen_latitude: float
    kitchen_longitude: float
    delivery_radius_km: float = Field(gt=0)
    
class KitchenSettingsResponse(BaseModel):
    kitchen_latitude: float
    kitchen_longitude: float
    delivery_radius_km: float
    order_cutoff_time: time | None = None

    class Config:
        model_config = ConfigDict(from_attributes=True) 



class KitchenSettingsUpdate(BaseModel):
    kitchen_latitude: float | None = None
    kitchen_longitude: float | None = None
    delivery_radius_km: float | None = Field(default=None, gt=0)
    order_cutoff_time: time | None = None


class RiderAssignRequest(BaseModel):
    rider_id: int
    order_id: list[int] = Field(min_length=1)


class RiderAreaAssignRequest(BaseModel):
    area_ids: list[int] = Field(min_length=1)


class RiderAreaResponse(BaseModel):
    id: int
    rider_id: int
    area_id: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class RiderRouteResponse(BaseModel):
    rider_id: int
    orders: list["OrderResponse"]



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

    
class OTPGenerateResponse(BaseModel):
    message: str
    order_id: int
    generated_at: datetime
    expires_at: datetime


class CashReceivedRequest(BaseModel):
    amount: float


class CashReceivedResponse(BaseModel):
    message: str
    order_id: int
    amount: float
    collected_at: datetime


class RiderCashEntryOut(BaseModel):
    id: int
    order_id: int
    amount: float
    status: str
    collected_at: datetime | None = None
    settled_at: datetime | None = None


class CollectionSummaryOut(BaseModel):
    total_collected: float
    total_settled: float
    total_pending: float
    entries: list[RiderCashEntryOut] = []


class PaymentTypeBreakdown(BaseModel):
    payment_type: str
    orders: int
    amount: float
    collected: float
    pending: float


class RiderFinancialReport(BaseModel):
    total_orders: int
    total_amount: float
    cash_collected: float
    cash_pending: float
    online_amount: float
    upi_amount: float
    total_collected: float
    total_pending: float
    breakdown: list[PaymentTypeBreakdown]

