import httpx
from datetime import datetime
from typing import Optional, Dict, Any
from app.core.config import settings

class CRMService:
    @classmethod
    def get_headers(cls) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {settings.HUBSPOT_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }

    @classmethod
    def is_configured(cls) -> bool:
        return bool(
            settings.HUBSPOT_ACCESS_TOKEN and
            "your_hubspot" not in settings.HUBSPOT_ACCESS_TOKEN
        )

    @classmethod
    def sync_customer(cls, name: str, phone: str, email: Optional[str] = None) -> Optional[str]:
        """
        Creates or updates a contact in HubSpot CRM based on the phone number.
        Returns the HubSpot Contact ID.
        """
        if not cls.is_configured():
            print(f"[HUBSPOT CRM MOCK] Syncing contact: {name}, Phone: {phone}, Email: {email}")
            return f"mock-hs-contact-{abs(hash(phone))}"
            
        headers = cls.get_headers()
        
        # 1. Search for existing contact by phone number
        search_url = "https://api.hubapi.com/crm/v3/objects/contacts/search"
        search_body = {
            "filterGroups": [
                {
                    "filters": [
                        {
                            "propertyName": "phone",
                            "operator": "EQ",
                            "value": phone
                        }
                    ]
                }
            ],
            "limit": 1
        }
        
        try:
            # First search by phone
            response = httpx.post(search_url, json=search_body, headers=headers)
            results = []
            if response.status_code == 200:
                results = response.json().get("results", [])
                
            # If not found by phone, and email exists, search by email
            if not results and email:
                search_body["filterGroups"][0]["filters"][0] = {
                    "propertyName": "email",
                    "operator": "EQ",
                    "value": email
                }
                response = httpx.post(search_url, json=search_body, headers=headers)
                if response.status_code == 200:
                    results = response.json().get("results", [])
                    
            # 2. Update existing or create new contact
            # Parse names
            name_parts = name.split(" ", 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ""
            
            properties = {
                "firstname": first_name,
                "lastname": last_name,
                "phone": phone
            }
            if email:
                properties["email"] = email
                
            if results:
                contact_id = results[0]["id"]
                # Update existing contact
                update_url = f"https://api.hubapi.com/crm/v3/objects/contacts/{contact_id}"
                httpx.patch(update_url, json={"properties": properties}, headers=headers)
                print(f"Updated existing HubSpot Contact ID: {contact_id}")
                return contact_id
            else:
                # Create new contact
                create_url = "https://api.hubapi.com/crm/v3/objects/contacts"
                create_response = httpx.post(create_url, json={"properties": properties}, headers=headers)
                if create_response.status_code in [200, 201]:
                    contact_id = create_response.json().get("id")
                    print(f"Created new HubSpot Contact ID: {contact_id}")
                    return contact_id
                else:
                    print(f"Failed to create HubSpot contact: {create_response.text}")
                    return None
        except Exception as e:
            print(f"HubSpot sync_customer Exception: {e}")
            return None

    @classmethod
    def log_appointment_engagement(
        cls, hubspot_contact_id: str, service_name: str, date_str: str, time_str: str, status: str
    ) -> bool:
        """Logs a note summarizing the appointment and associates it with the contact."""
        if not cls.is_configured() or not hubspot_contact_id or hubspot_contact_id.startswith("mock-hs"):
            print(f"[HUBSPOT CRM MOCK] Logging note: Appointment for {service_name} on {date_str} @ {time_str} is {status} (Contact: {hubspot_contact_id})")
            return True
            
        headers = cls.get_headers()
        note_body = {
            "properties": {
                "hs_note_body": f"Smart Reception AI Log:<br/>Appointment scheduled for: {service_name}<br/>Date & Time: {date_str} at {time_str}<br/>Current Status: {status.upper()}",
                "hs_timestamp": datetime.utcnow().isoformat() + "Z"
            },
            "associations": [
                {
                    "to": {"id": hubspot_contact_id},
                    "types": [
                        {
                            "associationCategory": "HUBSPOT_DEFINED",
                            "associationTypeId": 202 # Note to Contact standard association id
                        }
                    ]
                }
            ]
        }
        
        try:
            url = "https://api.hubapi.com/crm/v3/objects/notes"
            response = httpx.post(url, json=note_body, headers=headers)
            if response.status_code in [200, 201]:
                print(f"Logged note in HubSpot associated with Contact ID: {hubspot_contact_id}")
                return True
            else:
                print(f"Failed to log HubSpot note: {response.text}")
                return False
        except Exception as e:
            print(f"HubSpot log_appointment_engagement Exception: {e}")
            return False
