from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models.schemas import LoginResponse, UserCreate, UserLogin, UserResponse
from services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    service = UserService(db)
    user = service.register(data)
    return user


@router.post("/login", response_model=LoginResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    service = UserService(db)
    user = service.login(data)
    return LoginResponse(
        message="Login successful",
        user_id=user.id,
        username=user.username,
        role=user.role.value,
    )
