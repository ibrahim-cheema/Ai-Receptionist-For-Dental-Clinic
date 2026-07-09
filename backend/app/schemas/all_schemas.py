from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import date, datetime
from typing import List, Optional, Any, Dict

# Common ORM config for Pydantic V2
class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

# AUTH / USER SCHEMAS
class UserBase(BaseSchema):
    email: EmailStr
    role: str = "admin"

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: str
    created_at: datetime

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    email: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

# CUSTOMER SCHEMAS
class CustomerBase(BaseSchema):
    name: str
    phone: str
    email: Optional[EmailStr] = None
    hubspot_id: Optional[str] = None

class CustomerCreate(CustomerBase):
    pass

class CustomerResponse(CustomerBase):
    id: str
    created_at: datetime

# DOCTOR SCHEMAS
class DoctorBase(BaseSchema):
    name: str
    specialty: str
    email: Optional[EmailStr] = None
    availability: Optional[Dict[str, Any]] = None

class DoctorCreate(DoctorBase):
    pass

class DoctorResponse(DoctorBase):
    id: str

# SERVICE SCHEMAS
class ServiceBase(BaseSchema):
    name: str
    duration_minutes: int
    price: float
    description: Optional[str] = None

class ServiceCreate(ServiceBase):
    pass

class ServiceResponse(ServiceBase):
    id: str

# APPOINTMENT SCHEMAS
class AppointmentBase(BaseSchema):
    customer_id: str
    doctor_id: Optional[str] = None
    service_id: str
    date: date
    time: str # e.g. "14:30"
    status: str = "confirmed" # confirmed, cancelled, pending, completed
    google_event_id: Optional[str] = None

class AppointmentCreate(BaseModel):
    customer_phone: str
    customer_name: str
    customer_email: Optional[EmailStr] = None
    service_name: str
    date: date
    time: str
    doctor_id: Optional[str] = None

class AppointmentReschedule(BaseModel):
    date: date
    time: str

class AppointmentResponse(AppointmentBase):
    id: str
    created_at: datetime
    customer: CustomerResponse
    doctor: Optional[DoctorResponse] = None
    service: ServiceResponse

# CALL LOG SCHEMAS
class CallBase(BaseSchema):
    customer_id: Optional[str] = None
    caller_phone: str
    duration_seconds: int = 0
    transcript: Optional[str] = None
    recording_url: Optional[str] = None
    summary: Optional[str] = None
    intent: Optional[str] = None
    sentiment: Optional[str] = None
    booking_status: Optional[str] = None

class CallCreate(CallBase):
    pass

class CallResponse(CallBase):
    id: str
    created_at: datetime
    customer: Optional[CustomerResponse] = None

# SETTINGS SCHEMAS
class SettingsUpdate(BaseModel):
    key: str
    value: Dict[str, Any]

class SettingsResponse(BaseSchema):
    key: str
    value: Dict[str, Any]

# DASHBOARD SCHEMAS
class DashboardStatsResponse(BaseModel):
    today_calls: int
    today_appointments: int
    missed_calls: int
    new_customers: int
    revenue_placeholder: float
    recent_activity: List[Dict[str, Any]]
    weekly_calls: List[Dict[str, Any]]
    appointment_trends: List[Dict[str, Any]]
    service_popularity: List[Dict[str, Any]]
