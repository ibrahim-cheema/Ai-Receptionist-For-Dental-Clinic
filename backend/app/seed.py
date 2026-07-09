from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models.all_models import User, Service, Doctor, Settings
import json

def seed_db():
    # Create all tables
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # 1. Seed Admin User
        admin_email = "admin@smartreception.ai"
        existing_admin = db.query(User).filter(User.email == admin_email).first()
        if not existing_admin:
            print("Seeding admin user...")
            admin_user = User(
                email=admin_email,
                hashed_password=get_password_hash("admin123"),
                role="admin"
            )
            db.add(admin_user)
            
        # 2. Seed Services
        services_data = [
            {"name": "Teeth Cleaning", "duration_minutes": 30, "price": 95.0, "description": "Professional dental hygiene treatment, scale and polish."},
            {"name": "Dental Checkup", "duration_minutes": 45, "price": 120.0, "description": "Comprehensive dental examination, dental X-rays, and consult."},
            {"name": "Root Canal", "duration_minutes": 60, "price": 450.0, "description": "Specialized endodontic therapy to repair and save a badly damaged or infected tooth."},
            {"name": "Teeth Whitening", "duration_minutes": 60, "price": 250.0, "description": "In-office cosmetic bleaching to brighten smile aesthetics."}
        ]
        
        for s in services_data:
            existing_service = db.query(Service).filter(Service.name == s["name"]).first()
            if not existing_service:
                print(f"Seeding service: {s['name']}...")
                db_service = Service(**s)
                db.add(db_service)
                
        # 3. Seed Doctors
        doctors_data = [
            {
                "name": "Dr. Sarah Jenkins",
                "specialty": "General Dentist",
                "email": "sarah.jenkins@smartreception.ai",
                "availability": {
                    "Monday": ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"],
                    "Tuesday": ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"],
                    "Wednesday": ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"],
                    "Thursday": ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"],
                    "Friday": ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"]
                }
            },
            {
                "name": "Dr. Michael Chen",
                "specialty": "Orthodontist",
                "email": "michael.chen@smartreception.ai",
                "availability": {
                    "Monday": ["09:30", "10:30", "11:30", "13:30", "14:30", "15:30"],
                    "Wednesday": ["09:30", "10:30", "11:30", "13:30", "14:30", "15:30"],
                    "Friday": ["09:30", "10:30", "11:30", "13:30", "14:30", "15:30"]
                }
            }
        ]
        
        for d in doctors_data:
            existing_doctor = db.query(Doctor).filter(Doctor.name == d["name"]).first()
            if not existing_doctor:
                print(f"Seeding doctor: {d['name']}...")
                db_doctor = Doctor(**d)
                db.add(db_doctor)
                
        # 4. Seed Settings
        settings_data = {
            "business_info": {
                "business_name": "Bright Smile Dental Clinic",
                "greeting_message": "Hello! Thank you for calling Bright Smile Dental Clinic. My name is Emma. How may I help you today?",
                "working_hours": {
                    "Monday": "09:00 - 17:00",
                    "Tuesday": "09:00 - 17:00",
                    "Wednesday": "09:00 - 17:00",
                    "Thursday": "09:00 - 17:00",
                    "Friday": "09:00 - 17:00",
                    "Saturday": "09:00 - 14:00",
                    "Sunday": "Closed"
                }
            },
            "voice_settings": {
                "voice_id": "emma",
                "provider": "vapi",
                "language": "en-US",
                "filler_words": True
            },
            "integrations": {
                "google_calendar_sync": False,
                "hubspot_crm_sync": False,
                "smtp_email_sync": False
            }
        }
        
        for k, v in settings_data.items():
            existing_setting = db.query(Settings).filter(Settings.key == k).first()
            if not existing_setting:
                print(f"Seeding setting: {k}...")
                db_setting = Settings(key=k, value=v)
                db.add(db_setting)
                
        db.commit()
        print("Database seeded successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
