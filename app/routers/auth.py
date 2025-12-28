from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User, UserRole
from app.schemas.user import (
    UserCreate, UserCreateResponse, UserResponse, 
    LoginRequest, Token
)
from app.schemas.common import ErrorResponse, ErrorDetail

router = APIRouter()

@router.post("/register", response_model=UserCreateResponse)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user (always as regular user)"""
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="USER_EXISTS",
                    message="User with this email already exists"
                )
            ).dict()
        )
    
    # Create new user
    user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        role=UserRole.USER,
        is_good_standing=False
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return UserCreateResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_good_standing=user.is_good_standing
    )

@router.post("/login", response_model=Token)
def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    """Login user and return JWT token"""
    user = db.query(User).filter(User.email == login_data.email).first()
    
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="INVALID_CREDENTIALS",
                    message="Invalid email or password"
                )
            ).dict()
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(user.id), 
        expires_delta=access_token_expires
    )
    
    return Token(access_token=access_token)

@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return UserResponse(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        role=current_user.role,
        is_good_standing=current_user.is_good_standing,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )