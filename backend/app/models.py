from sqlalchemy import Column, Integer, String, Text, Date, Time, DateTime, Float, Enum as SAEnum, Boolean, ForeignKey, Table
from datetime import datetime
from app.database import Base
from sqlalchemy.orm import relationship
import enum
import os


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True)
    description = Column(Text)
    backend_framework = Column(String(50))
    frontend_framework = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)


class UserRole(str,enum.Enum):
    ADMIN = "admin"
    CUSTOMER = "customer"
    RIDER = "rider"


class User(Base):
    __tablename__ = "user"
    id = Column(Integer,primary_key=True , index=True)
    name = Column(String(100),index=True)
    email = Column(String(100),index=True)
    role = Column(SAEnum(UserRole), default=UserRole.ADMIN)
    is_active = Column(Boolean(), default=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    rider = relationship("Rider", back_populates="user", uselist=False)



route_areas = Table(
    "route_areas",
    Base.metadata,

    Column(
        "route_id",
        Integer,
        ForeignKey("routes.id"),
        primary_key=True
    ),

    Column(
        "area_id",
        Integer,
        ForeignKey("delivery_areas.id"),
        primary_key=True
    )
) 




class Routes(Base):
    __tablename__ = "routes"

    id = Column(Integer,primary_key=True,index=True)
    route_name = Column(String(100),nullable=False,index=True, unique=True)
    is_active = Column(Boolean(), default=True)


    areas = relationship(
        "DeliveryArea",
        secondary=route_areas,
        back_populates="routes"
    )

    roads = relationship(
        "Roads",
        back_populates="route"
    )


class Roads(Base):
    __tablename__ = "roads"

    road_id = Column(Integer,primary_key=True,index=True)
    road_name = Column(String(100),nullable=False,index=True,unique=True)
    route_id = Column(Integer,ForeignKey("routes.id"),nullable=False,index=True)
    is_active = Column(Boolean(), default=True)


    route = relationship(
        "Routes",
        back_populates="roads"
    )
 



    





class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)

    email = Column(String(100), unique=True, index=True, nullable=False)

    password_hash = Column(String(255), nullable=False)

    auth_provider = Column(String(50), default="local", nullable=False)

    provider_id = Column(String(255), nullable=True)

    phone_number = Column(String(15), unique=True, index=True, nullable=False)

    other_phone_number = Column(String(15), nullable=True)

    wallet_balance = Column(Float, default=0, nullable=False)

    cod_eligibility = Column(String(10), default="Yes", nullable=False)

    trust_score = Column(Integer, default=0, nullable=False)

    account_status = Column(String(20), default="Active", nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    addresses = relationship("CustomerAddress", back_populates="customer", cascade="all, delete-orphan")

    orders = relationship("Order", back_populates="customer") 

    wallet_transactions = relationship("WalletTransaction", back_populates="customer", cascade="all, delete-orphan")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True
    )

    address_id = Column(
        Integer,
        ForeignKey("customer_addresses.id"),
        nullable=False,
        index=True
    )

    area_id = Column(
        Integer,
        ForeignKey("delivery_areas.id"),
        nullable=False,
        index=True
    )

    rider_id = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=True,
        index=True
    )
    route_order_index = Column(Integer, nullable=True)

    delivery_otp = Column(String(255), nullable=True)
    delivery_otp_generated_by = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=True,
        index=True
    )
    delivery_otp_generated_at = Column(DateTime, nullable=True)
    delivery_otp_expiry = Column(DateTime, nullable=True)
    delivery_otp_attempts = Column(Integer, default=0, nullable=False)
    delivery_otp_used_at = Column(DateTime, nullable=True)

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    payment_type = Column(String(20), nullable=False, default="COD")

    payment_status = Column(String(20), nullable=False, default="PENDING")

    order_status = Column(String(30), nullable=False, default="PENDING")

    delivery_distance_km = Column( Float,nullable=False,default=0.0)

    subtotal = Column(Float, default=0.0, nullable=False)

    delivery_charge = Column(Float, default=0.0, nullable=False)

    total_amount = Column(Float, default=0.0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="orders")

    address = relationship("CustomerAddress")

    area = relationship("DeliveryArea")

    rider = relationship("Rider", back_populates="orders", foreign_keys="Order.rider_id")
 

class DeliveryArea(Base):
    __tablename__ = "delivery_areas"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    pincode = Column(String(10), nullable=False, index=True)
    max_radius_km = Column(Float,nullable=False,default=7.0)
    serviceable = Column(Boolean, default=True, nullable=False)
    delivery_charge = Column(Float, default=0.0, nullable=False)
    estimated_delivery_time = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    addresses = relationship("CustomerAddress", back_populates="area") 
    routes = relationship("Routes",secondary=route_areas,back_populates="areas")



class KitchenSettings(Base):
    __tablename__ = "kitchen_settings"

    id = Column(Integer, primary_key=True, index=True)
  
    kitchen_latitude = Column(Float, nullable=False)
    kitchen_longitude = Column(Float, nullable=False)
    delivery_radius_km = Column(Float, nullable=False, default=7.0)
    order_cutoff_time = Column(Time, nullable=True)



class CustomerAddress(Base):
    __tablename__ = "customer_addresses"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True
    )

    area_id = Column(
        Integer,
        ForeignKey("delivery_areas.id"),
        nullable=True,
        index=True
    )

    address = Column(String(255), nullable=False)
    address_area = Column(String(255), nullable=True)
    landmark = Column(String(255), nullable=True)

    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    pin_code = Column(String(10), nullable=False)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    default_address = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="addresses")
    area = relationship("DeliveryArea", back_populates="addresses") 


class Rider(Base):
    __tablename__ = "riders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("user.id"),
        nullable=False,
        unique=True
    )
    name = Column(String(100), nullable=False)
    phone = Column(String(15), unique=True, index=True, nullable=False)

    current_latitude = Column(Float, nullable=True)
    current_longitude = Column(Float, nullable=True)

    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    

    areas = relationship(
        "RiderArea",
        back_populates="rider",
        cascade="all, delete-orphan",
    )
    user = relationship("User", back_populates="rider")
    orders = relationship("Order", back_populates="rider", foreign_keys="Order.rider_id")





class RiderArea(Base):
    __tablename__ = "rider_areas"

    id = Column(Integer, primary_key=True, index=True)

    rider_id = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=False,
        index=True,
    )

    area_id = Column(
        Integer,
        ForeignKey("delivery_areas.id"),
        nullable=False,
        index=True,
    )

    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    rider = relationship("Rider", back_populates="areas")
    area = relationship("DeliveryArea")


class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, index=True)
    production_id = Column(
        Integer,
        ForeignKey("daily_productions.id"),
        nullable=False,
        index=True
    )
    food_package_id = Column(
        Integer,
        ForeignKey("food_packages.id"),
        nullable=False,
        index=True
    )
    allocated_quantity_grams = Column(Integer, nullable=False)
    available_packages = Column(Integer, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    production = relationship("DailyProduction", back_populates="stocks")
    food_package = relationship("FoodPackage")



class FoodItem(Base):
    __tablename__ = "food_items"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(255), nullable=True)
    is_available = Column(Boolean, default=True, nullable=False)
    is_veg = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    category = relationship("Category", back_populates="food_items")
    packages = relationship("FoodPackage", back_populates="food_item", cascade="all, delete-orphan")
    productions = relationship("DailyProduction", back_populates="food_item", cascade="all, delete-orphan")



class FoodPackage(Base):
    __tablename__ = "food_packages"

    id = Column(Integer, primary_key=True, index=True)
    food_item_id = Column(
        Integer,
        ForeignKey("food_items.id"),
        nullable=False,
        index=True
    )
    quantity_grams = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    food_item = relationship("FoodItem", back_populates="packages")



class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False,
        index=True
    )

    food_package_id = Column(
        Integer,
        ForeignKey("food_packages.id"),
        nullable=False,
        index=True
    )

    item_name = Column(String(150), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    unit_quantity_grams = Column(Integer, nullable=False, default=0)
    price = Column(Float, nullable=False, default=0.0)
    total = Column(Float, nullable=False, default=0.0)

    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="items")
    food_package = relationship("FoodPackage")




class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True
    )

    type = Column(String(20), nullable=False)
    amount = Column(Float, nullable=False, default=0.0)
    reason = Column(String(255), nullable=True)
    remaining_amount = Column(Float, nullable=False, default=0.0)
    expiry_date = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="wallet_transactions")



class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True, nullable=False)

    food_items = relationship("FoodItem", back_populates="category", cascade="all, delete-orphan")




class DailyProduction(Base):
    __tablename__ = "daily_productions"

    id = Column(Integer, primary_key=True, index=True)
    food_item_id = Column(
        Integer,
        ForeignKey("food_items.id"),
        nullable=False,
        index=True
    )
    total_quantity_grams = Column(Integer, nullable=False)
    production_date = Column(Date, nullable=False, default=datetime.now)

    created_at = Column(DateTime, default=datetime.utcnow)

    food_item = relationship("FoodItem", back_populates="productions")
    stocks = relationship("Stock", back_populates="production", cascade="all, delete-orphan")


class RiderCashEntry(Base):
    __tablename__ = "rider_cash_entries"

    id = Column(Integer, primary_key=True, index=True)
    rider_id = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=False,
        index=True
    )
    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False,
        unique=True,
        index=True
    )
    amount = Column(Float, nullable=False)
    status = Column(String(20), default="COLLECTED", nullable=False)
    collected_at = Column(DateTime, default=datetime.utcnow)
    settled_at = Column(DateTime, nullable=True)

    rider = relationship("Rider")
    order = relationship("Order")
