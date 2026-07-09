from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.all_models import Customer, Call, Appointment
from app.schemas.all_schemas import CustomerResponse, CustomerBase
from app.routers.auth import get_current_user

router = APIRouter(prefix="/customers", tags=["Customers"])

@router.get("", response_model=List[CustomerResponse])
def get_customers(
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    query = db.query(Customer)
    if search:
        query = query.filter(
            (Customer.name.ilike(f"%{search}%")) |
            (Customer.phone.ilike(f"%{search}%")) |
            (Customer.email.ilike(f"%{search}%"))
        )
    return query.order_by(Customer.created_at.desc()).all()

@router.get("/{customer_id}")
def get_customer_details(
    customer_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found."
        )
        
    # We load associated calls and appointments
    calls_list = db.query(Call).filter(Call.customer_id == customer_id).order_by(Call.created_at.desc()).all()
    appointments_list = db.query(Appointment).filter(Appointment.customer_id == customer_id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    
    # Format responses
    calls = []
    for c in calls_list:
        calls.append({
            "id": c.id,
            "duration_seconds": c.duration_seconds,
            "transcript": c.transcript,
            "recording_url": c.recording_url,
            "summary": c.summary,
            "intent": c.intent,
            "sentiment": c.sentiment,
            "booking_status": c.booking_status,
            "created_at": c.created_at
        })
        
    appointments = []
    for a in appointments_list:
        appointments.append({
            "id": a.id,
            "service_name": a.service.name,
            "doctor_name": a.doctor.name if a.doctor else "Any Doctor",
            "date": a.date,
            "time": a.time,
            "status": a.status,
            "created_at": a.created_at
        })
        
    return {
        "id": customer.id,
        "name": customer.name,
        "phone": customer.phone,
        "email": customer.email,
        "hubspot_id": customer.hubspot_id,
        "created_at": customer.created_at,
        "calls": calls,
        "appointments": appointments
    }
