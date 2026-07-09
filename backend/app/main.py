from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import csv
import io

from app.core.database import get_db, engine, Base
from app.models.all_models import Appointment, Call
from app.routers import auth, appointments, customers, calls, kb, dashboard

# Initialize tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Smart Reception AI API",
    description="Backend service for Smart Reception AI receptionist system.",
    version="1.0.0"
)

# Configure CORS for Frontend dev and production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins for dev simplicity
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(appointments.router)
app.include_router(customers.router)
app.include_router(calls.router)
app.include_router(kb.router)
app.include_router(dashboard.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to Smart Reception AI Backend API!"}

@app.get("/csv/export")
def export_csv(db: Session = Depends(get_db)):
    """Generates a real-time CSV of all appointments and caller metadata."""
    appointments = db.query(Appointment).all()
    
    # Write into memory buffer
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write Columns
    writer.writerow([
        "Customer", 
        "Phone", 
        "Email", 
        "Appointment Date", 
        "Appointment Time", 
        "Service", 
        "Status", 
        "Summary"
    ])
    
    for app_obj in appointments:
        # Get the latest call summary for this customer to map to their details
        latest_call = db.query(Call).filter(
            Call.customer_id == app_obj.customer_id
        ).order_by(Call.created_at.desc()).first()
        
        summary = latest_call.summary if latest_call else "No calls logged yet."
        
        writer.writerow([
            app_obj.customer.name,
            app_obj.customer.phone,
            app_obj.customer.email or "N/A",
            app_obj.date.isoformat(),
            app_obj.time,
            app_obj.service.name,
            app_obj.status,
            summary
        ])
        
    output.seek(0)
    
    # Stream the file content
    response = StreamingResponse(
        iter([output.getvalue().encode("utf-8")]),
        media_type="text/csv"
    )
    response.headers["Content-Disposition"] = "attachment; filename=appointments_export.csv"
    return response
