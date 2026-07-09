from fastapi import APIRouter, Depends, HTTPException, status, Header, Request
from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import List, Optional, Dict, Any
import csv
import io

from app.core.database import get_db
from app.core.config import settings
from app.models.all_models import Call, Customer, Appointment, Service
from app.schemas.all_schemas import CallResponse
from app.routers.auth import get_current_user
from app.services.calendar_service import CalendarService
from app.services.crm_service import CRMService
from app.services.email_service import EmailService
from app.services.rag_service import RagService

router = APIRouter(tags=["Call Management & Webhooks"])

@router.get("/calls", response_model=List[CallResponse])
def get_calls(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    return db.query(Call).order_by(Call.created_at.desc()).all()

# The assistant/tool config sets a custom "x-webhook-secret" header (via Vapi's server.headers
# field), which Vapi forwards verbatim on every webhook call so we can verify the request origin.
@router.post("/call/vapi-webhook")
async def vapi_webhook(
    request: Request,
    db: Session = Depends(get_db),
    x_webhook_secret: Optional[str] = Header(None, alias="x-webhook-secret"),
):
    secret_configured = bool(settings.VAPI_SECRET_KEY) and "your_vapi_webhook_secret" not in settings.VAPI_SECRET_KEY
    if secret_configured and x_webhook_secret != settings.VAPI_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing webhook secret."
        )

    payload = await request.json()
    message = payload.get("message", {})
    msg_type = message.get("type")
    
    # 1. Handle Tool Calls
    if msg_type == "tool-calls":
        tool_calls = message.get("toolCalls", [])
        results = []
        
        for tool in tool_calls:
            tool_id = tool.get("id")
            func_name = tool.get("function", {}).get("name")
            args = tool.get("function", {}).get("arguments", {})
            
            print(f"[Vapi Tool Call] Executing: {func_name} with args: {args}")
            
            result_str = ""
            if func_name == "check_availability":
                result_str = handle_check_availability(args, db)
            elif func_name == "book_appointment":
                result_str = handle_book_appointment(args, db)
            elif func_name == "search_knowledge_base":
                result_str = handle_search_kb(args)
            else:
                result_str = f"Error: Unknown tool function '{func_name}'."
                
            results.append({
                "toolCallId": tool_id,
                "result": result_str
            })
            
        return {"results": results}
        
    # 2. Handle Status Updates (Call ended)
    elif msg_type == "status-update":
        status_val = message.get("status")
        if status_val == "ended" or payload.get("type") == "call.ended":
            # Extract call analytics
            recording_url = message.get("recordingUrl")
            duration = message.get("durationSeconds", 0)
            transcript = message.get("transcript", "")
            
            customer_phone = message.get("customer", {}).get("number", "Unknown Phone")
            
            # Extract analyses
            analysis = message.get("analysis", {})
            summary = analysis.get("summary", "No summary provided.")
            intent = analysis.get("intent", "General Inquiry")
            sentiment = analysis.get("sentiment", "Neutral")
            
            # Resolve customer
            customer = db.query(Customer).filter(Customer.phone == customer_phone).first()
            customer_id = customer.id if customer else None
            
            # Determine booking status
            booking_status = "None"
            if customer_id:
                # Check if they have an appointment created in the last 15 minutes
                recent_app = db.query(Appointment).filter(
                    Appointment.customer_id == customer_id,
                    Appointment.status == "confirmed"
                ).order_by(Appointment.created_at.desc()).first()
                if recent_app and (datetime.utcnow() - recent_app.created_at.replace(tzinfo=None)).total_seconds() < 900:
                    booking_status = "Booked"
            
            # Save call record
            call_log = Call(
                customer_id=customer_id,
                caller_phone=customer_phone,
                duration_seconds=int(duration),
                transcript=transcript,
                recording_url=recording_url,
                summary=summary,
                intent=intent,
                sentiment=sentiment,
                booking_status=booking_status
            )
            db.add(call_log)
            db.commit()
            
            # Sync to CRM
            if customer_id and customer.hubspot_id:
                # Update CRM timeline with transcript summary
                CRMService.log_appointment_engagement(
                    hubspot_contact_id=customer.hubspot_id,
                    service_name="Phone Conversation",
                    date_str=datetime.now().strftime("%Y-%m-%d"),
                    time_str=datetime.now().strftime("%H:%M"),
                    status=f"completed call (Duration: {duration}s). Summary: {summary}"
                )
                
            print(f"[Vapi Webhook] Stored Call log for {customer_phone}")
            
        return {"status": "success"}
        
    return {"status": "ignored_message_type"}

# Webhook Action Functions
def handle_check_availability(args: Dict[str, Any], db: Session) -> str:
    date_str = args.get("date")
    if not date_str:
        return "Please specify a valid date."
        
    try:
        # standard ISO format: YYYY-MM-DD
        date_val = datetime.strptime(date_str[:10], "%Y-%m-%d").date()
    except Exception:
        return f"Could not parse date '{date_str}'. Please specify in YYYY-MM-DD format."
        
    slots = CalendarService.check_availability(date_val, db)
    if not slots:
        return f"I'm sorry, we are fully booked on {date_val}. Please choose another day."
        
    return f"On {date_val}, we have availability at: {', '.join(slots)}. Which works better?"

def handle_book_appointment(args: Dict[str, Any], db: Session) -> str:
    name = args.get("name")
    phone = args.get("phone")
    email = args.get("email")
    date_str = args.get("date")
    time_str = args.get("time")
    service_name = args.get("service_name", "Teeth Cleaning")
    
    if not all([name, phone, date_str, time_str]):
        return "Error: Name, Phone, Date, and Time are required to schedule."
        
    try:
        date_val = datetime.strptime(date_str[:10], "%Y-%m-%d").date()
    except Exception:
        return f"Error: Could not parse date format for '{date_str}'."
        
    # Check if customer exists
    customer = db.query(Customer).filter(Customer.phone == phone).first()
    if not customer:
        customer = Customer(name=name, phone=phone, email=email)
        db.add(customer)
        db.flush()
    else:
        if email:
            customer.email = email
            
    service = db.query(Service).filter(Service.name.ilike(f"%{service_name}%")).first()
    if not service:
        # Create a default service slot if not present to avoid failing
        service = db.query(Service).first()
        if not service:
            return f"Error: No clinic services are registered in the system."
            
    # Verify slot availability
    available_slots = CalendarService.check_availability(date_val, db)
    if time_str not in available_slots:
        return f"I'm sorry, the slot at {time_str} is no longer available on {date_val}. Please select another time."
        
    # HubSpot Sync
    hubspot_id = CRMService.sync_customer(customer.name, customer.phone, customer.email)
    if hubspot_id:
        customer.hubspot_id = hubspot_id
        
    # Google Calendar event
    gcal_id = CalendarService.create_event(
        customer_name=customer.name,
        customer_email=customer.email,
        service_name=service.name,
        date_val=date_val,
        time_str=time_str,
        duration_minutes=service.duration_minutes
    )
    
    # Save appointment
    app = Appointment(
        customer_id=customer.id,
        service_id=service.id,
        date=date_val,
        time=time_str,
        status="confirmed",
        google_event_id=gcal_id
    )
    db.add(app)
    db.commit()
    
    # Log HubSpot Note
    if hubspot_id:
        CRMService.log_appointment_engagement(
            hubspot_contact_id=hubspot_id,
            service_name=service.name,
            date_str=date_val.isoformat(),
            time_str=time_str,
            status="confirmed"
        )
        
    # Send confirmation email
    if customer.email:
        EmailService.send_booking_confirmation(
            to_email=customer.email,
            customer_name=customer.name,
            service_name=service.name,
            date_str=date_val.strftime("%B %d, %Y"),
            time_str=time_str
        )
        
    return f"Perfect! Your appointment for {service.name} has been successfully booked for {date_val} at {time_str}."

def handle_search_kb(args: Dict[str, Any]) -> str:
    query = args.get("query")
    if not query:
        return "I'm sorry, I couldn't search the system because no query was provided."
        
    result = RagService.query_knowledge_base(query)
    if not result:
        return ""
        
    return result
