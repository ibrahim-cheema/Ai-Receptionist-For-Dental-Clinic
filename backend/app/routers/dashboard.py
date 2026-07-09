from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timedelta, timezone
from typing import List, Dict, Any

from app.core.database import get_db
from app.models.all_models import Call, Appointment, Customer, Service, Doctor, Settings, AuditLogs
from app.routers.auth import get_current_user

router = APIRouter(tags=["Dashboard & Settings"])

@router.get("/dashboard/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    
    # 1. Today's Calls
    today_calls = db.query(Call).filter(Call.created_at >= today_start).count()
    
    # 2. Today's Appointments
    today_appointments = db.query(Appointment).filter(
        Appointment.date == today,
        Appointment.status == "confirmed"
    ).count()
    
    # 3. Missed Calls (Calls shorter than 15 seconds)
    missed_calls = db.query(Call).filter(
        Call.created_at >= today_start,
        Call.duration_seconds < 15
    ).count()
    
    # 4. New Customers today
    new_customers = db.query(Customer).filter(Customer.created_at >= today_start).count()
    
    # 5. Revenue placeholder (sum of prices of confirmed appointments today)
    revenue = db.query(func.sum(Service.price)).join(
        Appointment, Appointment.service_id == Service.id
    ).filter(
        Appointment.date == today,
        Appointment.status == "confirmed"
    ).scalar() or 0.0
    
    # 6. Recent Activity list
    recent_activity = []
    # Fetch recent appointments
    recent_apps = db.query(Appointment).order_by(Appointment.created_at.desc()).limit(5).all()
    for app in recent_apps:
        recent_activity.append({
            "id": f"app_{app.id}",
            "type": "appointment",
            "message": f"Appointment booked: {app.customer.name} - {app.service.name} with {app.doctor.name if app.doctor else 'Any Doctor'}",
            "time": app.created_at.strftime("%I:%M %p"),
            "timestamp": app.created_at
        })
        
    # Fetch recent calls
    recent_calls = db.query(Call).order_by(Call.created_at.desc()).limit(5).all()
    for call in recent_calls:
        cust_name = call.customer.name if call.customer else call.caller_phone
        recent_activity.append({
            "id": f"call_{call.id}",
            "type": "call",
            "message": f"Phone Call from {cust_name} completed. Summary: {call.summary}",
            "time": call.created_at.strftime("%I:%M %p"),
            "timestamp": call.created_at
        })
        
    # Sort recent activity by timestamp desc
    recent_activity.sort(key=lambda x: x["timestamp"], reverse=True)
    recent_activity = recent_activity[:6]
    for act in recent_activity:
        act.pop("timestamp", None)
        
    # 7. Weekly Calls Chart Data (Last 7 Days)
    weekly_calls = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        count = db.query(Call).filter(Call.created_at >= day_start, Call.created_at <= day_end).count()
        weekly_calls.append({
            "name": day.strftime("%a"),
            "calls": count
        })
        
    # 8. Appointment Trends (Last 7 Days)
    appointment_trends = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = db.query(Appointment).filter(
            Appointment.date == day,
            Appointment.status == "confirmed"
        ).count()
        appointment_trends.append({
            "date": day.strftime("%m/%d"),
            "appointments": count
        })
        
    # 9. Most Requested Services Chart Data
    service_counts = db.query(Service.name, func.count(Appointment.id)).join(
        Appointment, Appointment.service_id == Service.id
    ).filter(
        Appointment.status == "confirmed"
    ).group_by(Service.name).all()
    
    service_popularity = []
    for item in service_counts:
        service_popularity.append({
            "name": item[0],
            "value": item[1]
        })
        
    if not service_popularity:
        service_popularity = [{"name": "Teeth Cleaning", "value": 0}]
        
    return {
        "today_calls": today_calls,
        "today_appointments": today_appointments,
        "missed_calls": missed_calls,
        "new_customers": new_customers,
        "revenue_placeholder": float(revenue),
        "recent_activity": recent_activity,
        "weekly_calls": weekly_calls,
        "appointment_trends": appointment_trends,
        "service_popularity": service_popularity
    }

# General Settings Routes
@router.get("/settings")
def get_settings(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    all_settings = db.query(Settings).all()
    return {s.key: s.value for s in all_settings}

@router.post("/settings/{key}")
def update_settings(
    key: str,
    value: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    setting = db.query(Settings).filter(Settings.key == key).first()
    if not setting:
        setting = Settings(key=key, value=value)
        db.add(setting)
    else:
        # Deep update
        setting.value = value
        
    db.commit()
    return {"message": f"Setting '{key}' successfully updated.", "value": value}

# Metadata Helpers for Dropdowns
@router.get("/services")
def get_services(db: Session = Depends(get_db)):
    return db.query(Service).order_by(Service.name.asc()).all()

@router.get("/doctors")
def get_doctors(db: Session = Depends(get_db)):
    return db.query(Doctor).order_by(Doctor.name.asc()).all()
