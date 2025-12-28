from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from app.models.user import UserRole

# Base
class UserBase(BaseModel):
    full_name: str
    email: EmailStr
    role: UserRole = UserRole.USER
    is_good_standing: bool = False

# Create
class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str

class UserCreateResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    is_good_standing: bool

# Login
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Response
class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    is_good_standing: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

# Update
class UserUpdate(BaseModel):
    is_good_standing: Optional[bool] = None