import time
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from decorators.timer import timer
from exceptions.custom_exceptions import ForbiddenError
from models.db_models import Loan, User
from models.enums import UserRole
from models.schemas import BulkCheckRequest, LoanResponse, LoanReview
from services.loan_service import LoanService
from services.user_service import UserService
from utils.notifications import notify_loan_reviewed

router = APIRouter(prefix="/admin", tags=["Admin - Loans"])


def require_admin(
    user_id: int = Query(..., description="Logged-in admin user ID"),
    db: Session = Depends(get_db),
) -> User:
    user = UserService(db).get_by_id(user_id)
    if user.role != UserRole.admin:
        raise ForbiddenError("Only admins can access this endpoint")
    return user


@router.get("/loans", response_model=List[LoanResponse])
def list_all_loans(
    status: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    purpose: Optional[str] = Query(None),
    employment_status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_by: str = Query("applied_at"),
    order: str = Query("desc"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    service = LoanService(db)
    return service.get_all_loans(
        status=status,
        user_id=user_id,
        purpose=purpose,
        employment_status=employment_status,
        page=page,
        limit=limit,
        sort_by=sort_by,
        order=order,
    )


@router.get("/loans/{loan_id}", response_model=LoanResponse)
def get_loan(
    loan_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return LoanService(db).get_loan_by_id(loan_id)


@router.patch("/loans/{loan_id}/review", response_model=LoanResponse)
def review_loan(
    loan_id: int,
    data: LoanReview,
    background_tasks: BackgroundTasks,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    service = LoanService(db)
    loan = service.review_loan(loan_id, data, admin)
    # Fetch the applicant username for the notification
    applicant = UserService(db).get_by_id(loan.user_id)
    background_tasks.add_task(
        notify_loan_reviewed, loan.id, applicant.username, loan.status.value
    )
    return loan


def _compute_eligibility(loan: Loan) -> dict:
    """Compute a simple eligibility score (income-to-loan ratio simulation)."""
    time.sleep(0.01)  # simulate I/O work
    score = round(loan.user.monthly_income / loan.amount * 100, 2) if loan.amount else 0
    return {
        "loan_id": loan.id,
        "amount": loan.amount,
        "monthly_income": loan.user.monthly_income if loan.user else 0,
        "eligibility_score": score,
        "eligible": score >= 5,
    }


@router.post("/loans/bulk-check")
@timer
def bulk_eligibility_check(
    payload: BulkCheckRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Use ThreadPoolExecutor for concurrent eligibility scoring (Threading)."""
    service = LoanService(db)
    loans = service.get_loans_for_bulk_check(payload.loan_ids)

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=min(10, len(loans) or 1)) as executor:
        results = list(executor.map(_compute_eligibility, loans))
    elapsed = round(time.perf_counter() - start, 4)

    return {
        "results": results,
        "processed": len(results),
        "elapsed_seconds": elapsed,
    }
