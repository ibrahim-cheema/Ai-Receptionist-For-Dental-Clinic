from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import List, Optional

from app.core.database import get_db
from app.core.config import settings
from app.models.all_models import Appointment, Customer, Service, Doctor
from app.schemas.all_schemas import AppointmentResponse, AppointmentCreate, AppointmentReschedule
from app.routers.auth import get_current_user, require_role
from app.services.calendar_service import CalendarService
from app.services.crm_service import CRMService
from app.services.email_service import EmailService

router = APIRouter(prefix="/appointments", tags=["Appointments"])

@router.get("", response_model=List[AppointmentResponse])
def get_appointments(
    date_filter: Optional[date] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    query = db.query(Appointment)
    if date_filter:
        query = query.filter(Appointment.date == date_filter)
    if status_filter:
        query = query.filter(Appointment.status == status_filter)
    # Order by date ascending, time ascending
    return query.order_by(Appointment.date.asc(), Appointment.time.asc()).all()

@router.post("/book", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    # 1. Resolve or Create Customer
    customer = db.query(Customer).filter(Customer.phone == payload.customer_phone).first()
    if not customer:
        customer = Customer(
            name=payload.customer_name,
            phone=payload.customer_phone,
            email=payload.customer_email
        )
        db.add(customer)
        db.flush() # Populate ID
    else:
        # Update email if provided
        if payload.customer_email:
            customer.email = payload.customer_email
            
    # 2. Resolve Service
    service = db.query(Service).filter(Service.name == payload.service_name).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{payload.service_name}' not found."
        )
        
    # 3. Check availability
    available_slots = CalendarService.check_availability(payload.date, db)
    if payload.time not in available_slots:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Time slot {payload.time} is no longer available on {payload.date}."
        )
        
    # 4. Sync CRM Contact
    hubspot_id = CRMService.sync_customer(customer.name, customer.phone, customer.email)
    if hubspot_id:
        customer.hubspot_id = hubspot_id
        
    # 5. Create Google Calendar Event
    gcal_event_id = CalendarService.create_event(
        customer_name=customer.name,
        customer_email=customer.email,
        service_name=service.name,
        date_val=payload.date,
        time_str=payload.time,
        duration_minutes=service.duration_minutes
    )
    
    # 6. Save Appointment in Database
    appointment = Appointment(
        customer_id=customer.id,
        service_id=service.id,
        doctor_id=payload.doctor_id or None,
        date=payload.date,
        time=payload.time,
        status="confirmed",
        google_event_id=gcal_event_id
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    
    # 7. Log Note on HubSpot Contact
    if hubspot_id:
        CRMService.log_appointment_engagement(
            hubspot_contact_id=hubspot_id,
            service_name=service.name,
            date_str=payload.date.isoformat(),
            time_str=payload.time,
            status="confirmed"
        )
        
    # 8. Send Confirmation Email
    if customer.email:
        EmailService.send_booking_confirmation(
            to_email=customer.email,
            customer_name=customer.name,
            service_name=service.name,
            date_str=payload.date.strftime("%B %d, %Y"),
            time_str=payload.time
        )
        
    return appointment

@router.post("/{appointment_id}/cancel")
def cancel_appointment(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found.")
        
    if appointment.status == "cancelled":
        return {"message": "Appointment already cancelled."}
        
    appointment.status = "cancelled"
    
    # Cancel Google Calendar Event
    if appointment.google_event_id:
        CalendarService.cancel_event(appointment.google_event_id)
        
    db.commit()
    
    # Sync to CRM Note
    if appointment.customer.hubspot_id:
        CRMService.log_appointment_engagement(
            hubspot_contact_id=appointment.customer.hubspot_id,
            service_name=appointment.service.name,
            date_str=appointment.date.isoformat(),
            time_str=appointment.time,
            status="cancelled"
        )
        
    # Send email notification
    if appointment.customer.email:
        EmailService.send_booking_cancellation(
            to_email=appointment.customer.email,
            customer_name=appointment.customer.name,
            service_name=appointment.service.name,
            date_str=appointment.date.strftime("%B %d, %Y"),
            time_str=appointment.time
        )
        
    return {"message": "Appointment cancelled successfully."}

@router.post("/{appointment_id}/reschedule")
def reschedule_appointment(
    appointment_id: str,
    payload: AppointmentReschedule,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found.")
        
    # Check availability
    available_slots = CalendarService.check_availability(payload.date, db)
    if payload.time not in available_slots:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Time slot {payload.time} is no longer available on {payload.date}."
        )
        
    # Update Google Calendar Event
    if appointment.google_event_id:
        CalendarService.reschedule_event(
            google_event_id=appointment.google_event_id,
            new_date_val=payload.date,
            new_time_str=payload.time,
            duration_minutes=appointment.service.duration_minutes
        )
        
    old_date = appointment.date
    old_time = appointment.time
    
    appointment.date = payload.date
    appointment.time = payload.time
    appointment.status = "confirmed"
    
    db.commit()
    
    # Sync to CRM Note
    if appointment.customer.hubspot_id:
        CRMService.log_appointment_engagement(
            hubspot_contact_id=appointment.customer.hubspot_id,
            service_name=appointment.service.name,
            date_str=payload.date.isoformat(),
            time_str=payload.time,
            status=f"rescheduled (was {old_date} @ {old_time})"
        )
        
    # Send email notification
    if appointment.customer.email:
        EmailService.send_booking_confirmation(
            to_email=appointment.customer.email,
            customer_name=appointment.customer.name,
            service_name=appointment.service.name,
            date_str=payload.date.strftime("%B %d, %Y"),
            time_str=payload.time
        )
        
    return {"message": "Appointment rescheduled successfully."}
