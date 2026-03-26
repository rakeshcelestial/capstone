from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from exceptions.custom_exceptions import ForbiddenError
from models.db_models import User
from models.enums import UserRole
from models.schemas import AnalyticsSummary
from services.analytics_service import AnalyticsService
from services.user_service import UserService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def get_summary(
    user_id: int = Query(...),
    db: Session = Depends(get_db),
):
    user = UserService(db).get_by_id(user_id)
    if user.role != UserRole.admin:
        raise ForbiddenError("Only admins can view analytics")
    return AnalyticsService(db).get_summary()
