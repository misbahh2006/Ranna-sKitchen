import os

from sqlalchemy import Column, Integer, String, Text, DateTime , Float, ForeignKey, Boolean
from datetime import datetime
from app.database import Base
from sqlalchemy.orm import relationship
from dotenv import load_dotenv

load_dotenv()

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True)
    description = Column(Text)
    backend_framework = Column(String(50))
    frontend_framework = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(100), unique=True, index=True, nullable=False)
    phone = Column(String(15), nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="RIDER")
    created_at = Column(DateTime, default=datetime.utcnow)

    rider = relationship("Rider", back_populates="user", uselist=False, cascade="all, delete-orphan")


class Rider(Base):
    __tablename__ = "riders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(15), unique=True, index=True, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="rider")
    areas = relationship("DeliveryArea", back_populates="assigned_rider")
    orders = relationship("Order", back_populates="rider", foreign_keys="Order.rider_id")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)

    email = Column(String(100), unique=True, index=True, nullable=False)

    password_hash = Column(String(255), nullable=False)

    auth_provider = Column(String(50), default=os.getenv("AUTH_PROVIDER_LOCAL", "local"), nullable=False)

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

    payment_type = Column(String(20), nullable=False, default="COD")
    payment_status = Column(String(20), nullable=False, default="PENDING")
    order_status = Column(String(30), nullable=False, default="PENDING")

    subtotal = Column(Float, default=0.0, nullable=False)
    delivery_charge = Column(Float, default=0.0, nullable=False)
    total_amount = Column(Float, default=0.0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    picked_up_at = Column(DateTime, nullable=True)
    out_for_delivery_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)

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
    serviceable = Column(Boolean, default=True, nullable=False)
    delivery_charge = Column(Float, default=0.0, nullable=False)
    estimated_delivery_time = Column(Integer, nullable=True)
    assigned_rider_id = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=True,
        index=True
    )
    created_at = Column(DateTime, default=datetime.utcnow)

    addresses = relationship("CustomerAddress", back_populates="area")
    assigned_rider = relationship("Rider", back_populates="areas")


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


class Setting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, index=True, nullable=False)
    value = Column(String(255), nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)