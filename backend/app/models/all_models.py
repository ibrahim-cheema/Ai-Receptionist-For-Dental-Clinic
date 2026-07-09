import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, Date, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="admin") # admin, receptionist, manager
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    phone = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, nullable=True)
    hubspot_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    appointments = relationship("Appointment", back_populates="customer", cascade="all, delete-orphan")
    calls = relationship("Call", back_populates="customer", cascade="all, delete-orphan")

class Doctor(Base):
    __tablename__ = "doctors"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    specialty = Column(String, nullable=False)
    email = Column(String, nullable=True)
    availability = Column(JSON, nullable=True) # JSON representation of schedule
    
    appointments = relationship("Appointment", back_populates="doctor")

class Service(Base):
    __tablename__ = "services"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, unique=True, index=True, nullable=False)
    duration_minutes = Column(Integer, default=30)
    price = Column(Float, default=0.0)
    description = Column(Text, nullable=True)
    
    appointments = relationship("Appointment", back_populates="service")

class Appointment(Base):
    __tablename__ = "appointments"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    customer_id = Column(String, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    doctor_id = Column(String, ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    service_id = Column(String, ForeignKey("services.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False) # Store appointment date
    time = Column(String, nullable=False) # e.g. "14:30"
    status = Column(String, default="confirmed") # confirmed, cancelled, pending, completed
    google_event_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    customer = relationship("Customer", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")
    service = relationship("Service", back_populates="appointments")

class Call(Base):
    __tablename__ = "calls"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    customer_id = Column(String, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    caller_phone = Column(String, nullable=False)
    duration_seconds = Column(Integer, default=0)
    transcript = Column(Text, nullable=True)
    recording_url = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    intent = Column(String, nullable=True) # e.g. Booking, FAQ, Check Availability
    sentiment = Column(String, nullable=True) # Positive, Neutral, Negative
    booking_status = Column(String, nullable=True) # e.g. Booked, Rescheduled, Cancelled, None
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    customer = relationship("Customer", back_populates="calls")

class Settings(Base):
    __tablename__ = "settings"
    
    key = Column(String, primary_key=True, index=True)
    value = Column(JSON, nullable=False) # Arbitrary JSON payload

class AuditLogs(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, nullable=True)
    action = Column(String, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    details = Column(JSON, nullable=True)
