import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import get_password_hash
from app.models.all_models import User, Service
from app.main import app

# Tests run against an isolated in-memory database so they never read or
# write the developer's real smart_reception.db file.
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def seed_test_data():
    db = TestingSessionLocal()
    try:
        db.add(User(
            email="admin@smartreception.ai",
            hashed_password=get_password_hash("admin123"),
            role="admin",
        ))
        db.add(Service(name="Teeth Cleaning", duration_minutes=30, price=95.0))
        db.commit()
    finally:
        db.close()
    yield