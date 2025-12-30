"""
Authentication Schemas
Pydantic models para requests y responses de autenticación.
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class LoginRequest(BaseModel):
    """Request para login"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)

class TokenResponse(BaseModel):
    """Response con tokens JWT"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshRequest(BaseModel):
    """Request para refresh token"""
    refresh_token: str

class UserResponse(BaseModel):
    """Response con información de usuario"""
    user_id: str
    username: str
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime]

class CreateUserRequest(BaseModel):
    """Request para crear usuario"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None
    role: str = Field(default="invitado", pattern="^(admin|invitado)$")

class UpdateUserRequest(BaseModel):
    """Request para actualizar usuario"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[str] = Field(None, pattern="^(admin|invitado)$")
    is_active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=6)
