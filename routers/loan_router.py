from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from exceptions.custom_exceptions import ForbiddenError
from models.db_models import User
from models.schemas import LoanCreate, LoanResponse
from services.loan_service import LoanService
from services.user_service import UserService
from utils.notifications import notify_loan_applied

router = APIRouter(prefix="/loans", tags=["Loans - User"])


def get_current_user(user_id: int, db: Session = Depends(get_db)) -> User:
    """Simple session-based dependency — user_id passed as header or query param."""
    svc = UserService(db)
    return svc.get_by_id(user_id)


@router.post("", response_model=LoanResponse, status_code=201)
def apply_loan(
    data: LoanCreate,
    background_tasks: BackgroundTasks,
    user_id: int = Query(..., description="Logged-in user ID"),
    db: Session = Depends(get_db),
):
    user = UserService(db).get_by_id(user_id)
    service = LoanService(db)
    loan = service.apply_loan(data, user)
    background_tasks.add_task(
        notify_loan_applied, loan.id, user.username, loan.purpose.value, loan.amount
    )
    return loan


@router.get("/my", response_model=List[LoanResponse])
def my_loans(
    user_id: int = Query(...),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    user = UserService(db).get_by_id(user_id)
    service = LoanService(db)
    return service.get_my_loans(user, status=status, page=page, limit=limit)


@router.get("/my/{loan_id}", response_model=LoanResponse)
def my_loan_detail(
    loan_id: int,
    user_id: int = Query(...),
    db: Session = Depends(get_db),
):
    user = UserService(db).get_by_id(user_id)
    service = LoanService(db)
    return service.get_my_loan(loan_id, user)
