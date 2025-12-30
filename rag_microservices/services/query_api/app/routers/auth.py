"""
Authentication Router
Endpoints de autenticación: login, refresh, logout, me.
"""
from ..core.limiter import limiter
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime
import os
import psycopg2

from ..core.database import get_db_connection
from ..schemas.auth import (
    LoginRequest,
    TokenSchema,
    RefreshRequest,
    UserResponse
)
from ..auth.jwt_handler import (
    create_access_token,
    create_refresh_token,
    decode_token,
)
from ..auth.password import verify_password
from ..auth.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenSchema)
@limiter.limit("5/minute")
async def login(request: Request, credentials: LoginRequest):
    """
    Autentica un usuario y retorna tokens JWT.
    
    - **username**: Nombre de usuario
    - **password**: Contraseña
    
    Returns:
        access_token: Token de acceso (30 min)
        refresh_token: Token de renovación (7 días)
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Buscar usuario
                cur.execute(
                    """
                    SELECT user_id, username, password_hash, role, is_active
                    FROM users
                    WHERE username = %s
                    """,
                    (credentials.username,)
                )
                user = cur.fetchone()
                
                if not user:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Usuario o contraseña incorrectos",
                    )
                
                user_id, username, password_hash, role, is_active = user
                
                # Verificar que el usuario esté activo
                if not is_active:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Usuario desactivado",
                    )
                
                # Verificar contraseña
                if not verify_password(credentials.password, password_hash):
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Usuario o contraseña incorrectos",
                    )
                
                # Actualizar last_login
                cur.execute(
                    "UPDATE users SET last_login = NOW() WHERE user_id = %s",
                    (user_id,)
                )
                conn.commit()
                
                # Crear tokens
                token_data = {
                    "sub": str(user_id),
                    "username": username,
                    "role": role
                }
                
                access_token = create_access_token(token_data)
                refresh_token = create_refresh_token(token_data)
                
                return TokenSchema(
                    access_token=access_token,
                    refresh_token=refresh_token
                )
                
    except psycopg2.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al autenticar usuario",
        )

@router.post("/refresh", response_model=TokenSchema)
async def refresh(request: RefreshRequest):
    """
    Renueva el access token usando un refresh token válido.
    
    - **refresh_token**: Token de renovación
    
    Returns:
        Nuevos access_token y refresh_token
    """
    # Verificar refresh token
    payload = verify_token(request.refresh_token)
    
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de tipo incorrecto",
        )
    
    user_id = payload.get("sub")
    
    # Verificar que el usuario sigue activo
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT username, role, is_active
                    FROM users
                    WHERE user_id = %s
                    """,
                    (user_id,)
                )
                user = cur.fetchone()
                
                if not user or not user[2]:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Usuario no encontrado o inactivo",
                    )
                
                username, role, _ = user
                
                # Crear nuevos tokens
                token_data = {
                    "sub": user_id,
                    "username": username,
                    "role": role
                }
                
                access_token = create_access_token(token_data)
                refresh_token = create_refresh_token(token_data)
                
                return TokenSchema(
                    access_token=access_token,
                    refresh_token=refresh_token
                )
                
    except psycopg2.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al renovar token",
        )

@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """
    Cierra sesión del usuario actual.
    
    Nota: En una implementación completa, esto agregaría el token
    a la lista de tokens revocados.
    """
    # TODO: Implementar revocación de tokens si es necesario
    return {"message": "Sesión cerrada exitosamente"}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    """
    Obtiene información del usuario autenticado actual.
    
    Returns:
        Información completa del usuario
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT user_id, username, email, full_name, role, is_active, created_at, last_login
                    FROM users
                    WHERE user_id = %s
                    """,
                    (current_user["user_id"],)
                )
                user = cur.fetchone()
                
                if not user:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Usuario no encontrado",
                    )
                
                return UserResponse(
                    user_id=str(user[0]),
                    username=user[1],
                    email=user[2],
                    full_name=user[3],
                    role=user[4],
                    is_active=user[5],
                    created_at=user[6],
                    last_login=user[7]
                )
                
    except psycopg2.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener información del usuario",
        )
