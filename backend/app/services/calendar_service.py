import httpx
from datetime import datetime, date, time, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.all_models import Appointment

class CalendarService:
    @staticmethod
    def get_google_access_token() -> Optional[str]:
        """Refreshes and returns the Google OAuth access token."""
        if (
            not settings.GOOGLE_CALENDAR_CLIENT_ID or
            "your_gcal" in settings.GOOGLE_CALENDAR_CLIENT_ID or
            not settings.GOOGLE_CALENDAR_REFRESH_TOKEN or
            "your_gcal" in settings.GOOGLE_CALENDAR_REFRESH_TOKEN
        ):
            return None
            
        try:
            url = "https://oauth2.googleapis.com/token"
            data = {
                "client_id": settings.GOOGLE_CALENDAR_CLIENT_ID,
                "client_secret": settings.GOOGLE_CALENDAR_CLIENT_SECRET,
                "refresh_token": settings.GOOGLE_CALENDAR_REFRESH_TOKEN,
                "grant_type": "refresh_token",
            }
            response = httpx.post(url, data=data)
            if response.status_code == 200:
                return response.json().get("access_token")
            else:
                print(f"Failed to refresh Google token: {response.text}")
                return None
        except Exception as e:
            print(f"Google Token Refresh Exception: {e}")
            return None

    @classmethod
    def check_availability(cls, date_val: date, db: Session) -> List[str]:
        """
        Returns a list of free 30-minute time slots (e.g. ['09:00', '10:30']) on a given date.
        Combines local database bookings and Google Calendar free/busy slots.
        """
        # 1. Define standard working hours slots (9:00 AM to 5:00 PM)
        slots = [
            "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
            "12:00", "12:30", "13:00", "13:30", "14:00", "14:30",
            "15:00", "15:30", "16:00", "16:30"
        ]
        
        # 2. Get local DB appointments
        appointments = db.query(Appointment).filter(
            Appointment.date == date_val,
            Appointment.status != "cancelled"
        ).all()
        
        booked_slots = {app.time for app in appointments}
        
        # Filter available slots by local db
        available_slots = [slot for slot in slots if slot not in booked_slots]
        
        # 3. Check Google Calendar FreeBusy if token is active
        token = cls.get_google_access_token()
        if token:
            try:
                # Build timeMin and timeMax in ISO format
                time_min = datetime.combine(date_val, time(9, 0)).isoformat() + "Z"
                time_max = datetime.combine(date_val, time(17, 0)).isoformat() + "Z"
                
                headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
                payload = {
                    "timeMin": time_min,
                    "timeMax": time_max,
                    "items": [{"id": "primary"}]
                }
                
                url = "https://www.googleapis.com/calendar/v3/freeBusy"
                response = httpx.post(url, json=payload, headers=headers)
                if response.status_code == 200:
                    busy_intervals = response.json().get("calendars", {}).get("primary", {}).get("busy", [])
                    # Filter slots that overlap with busy intervals
                    gcal_filtered_slots = []
                    for slot in available_slots:
                        sh, sm = map(int, slot.split(":"))
                        slot_start = datetime.combine(date_val, time(sh, sm))
                        slot_end = slot_start + timedelta(minutes=30)
                        
                        overlap = False
                        for interval in busy_intervals:
                            busy_start = datetime.fromisoformat(interval["start"].replace("Z", "+00:00")).replace(tzinfo=None)
                            busy_end = datetime.fromisoformat(interval["end"].replace("Z", "+00:00")).replace(tzinfo=None)
                            
                            # Check overlap: (slot_start < busy_end) and (slot_end > busy_start)
                            if slot_start < busy_end and slot_end > busy_start:
                                overlap = True
                                break
                        
                        if not overlap:
                            gcal_filtered_slots.append(slot)
                    available_slots = gcal_filtered_slots
                else:
                    print(f"Google FreeBusy error: {response.text}")
            except Exception as e:
                print(f"Failed to fetch Google freebusy info: {e}")
                
        return available_slots

    @classmethod
    def create_event(
        cls, customer_name: str, customer_email: Optional[str],
        service_name: str, date_val: date, time_str: str, duration_minutes: int
    ) -> Optional[str]:
        """Creates a calendar event on Google Calendar, returns google_event_id."""
        token = cls.get_google_access_token()
        if not token:
            print(f"[GOOGLE CALENDAR MOCK] Creating event: {service_name} for {customer_name} on {date_val} @ {time_str}")
            return f"mock-gcal-id-{datetime.now().timestamp()}"
            
        try:
            sh, sm = map(int, time_str.split(":"))
            start_dt = datetime.combine(date_val, time(sh, sm))
            end_dt = start_dt + timedelta(minutes=duration_minutes)
            
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            payload = {
                "summary": f"{service_name} - {customer_name}",
                "description": f"Appointment booked via Smart Reception AI for {customer_name}.",
                "start": {
                    "dateTime": start_dt.isoformat(),
                    "timeZone": "UTC",
                },
                "end": {
                    "dateTime": end_dt.isoformat(),
                    "timeZone": "UTC",
                },
                "attendees": []
            }
            
            if customer_email:
                payload["attendees"].append({"email": customer_email, "displayName": customer_name})
                
            url = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
            response = httpx.post(url, json=payload, headers=headers)
            
            if response.status_code in [200, 201]:
                return response.json().get("id")
            else:
                print(f"Failed to create Google Event: {response.text}")
                return None
        except Exception as e:
            print(f"Google Calendar create event Exception: {e}")
            return None

    @classmethod
    def cancel_event(cls, google_event_id: str) -> bool:
        """Deletes a Google Calendar Event."""
        if not google_event_id or google_event_id.startswith("mock-gcal"):
            print(f"[GOOGLE CALENDAR MOCK] Cancelling event: {google_event_id}")
            return True
            
        token = cls.get_google_access_token()
        if not token:
            return False
            
        try:
            headers = {"Authorization": f"Bearer {token}"}
            url = f"https://www.googleapis.com/calendar/v3/calendars/primary/events/{google_event_id}"
            response = httpx.delete(url, headers=headers)
            if response.status_code in [200, 204]:
                return True
            else:
                print(f"Failed to delete Google Event: {response.text}")
                return False
        except Exception as e:
            print(f"Google Calendar cancel event Exception: {e}")
            return False

    @classmethod
    def reschedule_event(cls, google_event_id: str, new_date_val: date, new_time_str: str, duration_minutes: int) -> bool:
        """Updates a Google Calendar Event's start and end times."""
        if not google_event_id or google_event_id.startswith("mock-gcal"):
            print(f"[GOOGLE CALENDAR MOCK] Rescheduling event: {google_event_id} to {new_date_val} @ {new_time_str}")
            return True
            
        token = cls.get_google_access_token()
        if not token:
            return False
            
        try:
            sh, sm = map(int, new_time_str.split(":"))
            start_dt = datetime.combine(new_date_val, time(sh, sm))
            end_dt = start_dt + timedelta(minutes=duration_minutes)
            
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            payload = {
                "start": {
                    "dateTime": start_dt.isoformat(),
                    "timeZone": "UTC",
                },
                "end": {
                    "dateTime": end_dt.isoformat(),
                    "timeZone": "UTC",
                }
            }
            
            url = f"https://www.googleapis.com/calendar/v3/calendars/primary/events/{google_event_id}"
            response = httpx.patch(url, json=payload, headers=headers)
            if response.status_code == 200:
                return True
            else:
                print(f"Failed to reschedule Google Event: {response.text}")
                return False
        except Exception as e:
            print(f"Google Calendar reschedule event Exception: {e}")
            return False
