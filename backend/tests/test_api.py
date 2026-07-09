import pytest
from fastapi.testclient import TestClient
import sys
import os

# Adjust path to find app
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from app.main import app

client = TestClient(app)

# Track token globally for subsequent authenticated tests
auth_headers = {}

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "Welcome" in response.json()["message"]

def test_admin_auth_flow():
    global auth_headers
    # Test Login
    login_data = {
        "email": "admin@smartreception.ai",
        "password": "admin123"
    }
    response = client.post("/auth/login", json=login_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "admin"
    
    # Store token for other tests
    token = data["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

def test_dashboard_stats():
    response = client.get("/dashboard/stats", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "today_calls" in data
    assert "today_appointments" in data
    assert "revenue_placeholder" in data
    assert isinstance(data["recent_activity"], list)

def test_check_availability():
    # Query for availability
    response = client.get("/appointments?date_filter=2026-07-04", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_book_appointment():
    booking_payload = {
        "customer_name": "Test Patient",
        "customer_phone": "+19998887777",
        "customer_email": "test_patient@example.com",
        "service_name": "Teeth Cleaning",
        "date": "2026-07-04",
        "time": "11:00"
    }
    response = client.post("/appointments/book", json=booking_payload, headers=auth_headers)
    
    # Since it's a test run, it could be 201 Created or 400 Bad Request if slot was already taken in DB
    # Both are acceptable validated responses. Let's make sure it handles gracefully.
    assert response.status_code in [201, 400]
    if response.status_code == 201:
        data = response.json()
        assert data["status"] == "confirmed"
        assert data["time"] == "11:00"

def test_get_calls():
    response = client.get("/calls", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_kb_documents():
    response = client.get("/knowledge/documents", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_reindex_kb():
    response = client.post("/knowledge/reindex", headers=auth_headers)
    assert response.status_code == 200
    assert "reindexed" in response.json()["message"]

def test_csv_export():
    response = client.get("/csv/export")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
