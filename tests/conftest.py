"""
Shared pytest fixtures for LoanHub tests.
Uses an in-memory SQLite database so no live PostgreSQL connection is needed.
"""
import hashlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ── Override DATABASE_URL before any app import ────────────────────────────────
import os
os.environ["DATABASE_URL"] = "sqlite:///./test_loanhub.db"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "admin1234"
os.environ["ADMIN_EMAIL"] = "admin@loanhub.com"

from database import Base, get_db          # noqa: E402
from main import app                        # noqa: E402
from models.db_models import User, Loan     # noqa: E402
from models.enums import (                  # noqa: E402
    UserRole, LoanPurpose, EmploymentStatus, LoanStatus
)

SQLALCHEMY_TEST_URL = "sqlite:///./test_loanhub.db"

engine_test = create_engine(
    SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=engine_test
)


def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function", autouse=True)
def setup_db():
    """Drop and recreate all tables before each test for isolation."""
    Base.metadata.drop_all(bind=engine_test)
    Base.metadata.create_all(bind=engine_test)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine_test)
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def regular_user(db):
    """Create and return a regular user record."""
    user = User(
        username="testuser",
        email="testuser@mail.com",
        password=_hash("password123"),
        phone="9876543210",
        monthly_income=50000,
        role=UserRole.user,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_user(db):
    """Create and return an admin user record."""
    admin = User(
        username="admin",
        email="admin@loanhub.com",
        password=_hash("admin1234"),
        phone="0000000000",
        monthly_income=0,
        role=UserRole.admin,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


@pytest.fixture
def pending_loan(db, regular_user):
    """Create and return a pending loan for regular_user."""
    loan = Loan(
        user_id=regular_user.id,
        amount=200000,
        purpose=LoanPurpose.home,
        tenure_months=120,
        employment_status=EmploymentStatus.employed,
        status=LoanStatus.pending,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan
