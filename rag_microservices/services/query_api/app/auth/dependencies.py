"""
Authentication Dependencies
Dependencias de FastAPI para autenticación y autorización.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import psycopg2
import os

from services.query_api.app.auth.jwt_handler import verify_token

# Security scheme
# Security scheme with auto_error=False to allow optional logic
security = HTTPBearer(auto_error=False)

def get_db_connection():
    """Obtiene conexión a la base de datos."""
    return psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host="postgres",
        port="5432"
    )

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Obtiene el usuario actual desde el token JWT.
    
    Args:
        credentials: Credenciales HTTP Bearer
    
    Returns:
        Diccionario con información del usuario
    
    Raises:
        HTTPException: Si el token es inválido o el usuario no existe
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales no proporcionadas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    payload = verify_token(token)
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
        )
    
    # Verificar que el usuario existe y está activo
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT user_id, username, email, full_name, role, is_active
                    FROM users
                    WHERE user_id = %s AND is_active = true
                    """,
                    (user_id,)
                )
                user = cur.fetchone()
                
                if not user:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Usuario no encontrado o inactivo",
                    )
                
                return {
                    "user_id": str(user[0]),
                    "username": user[1],
                    "email": user[2],
                    "full_name": user[3],
                    "role": user[4],
                    "is_active": user[5]
                }
    except psycopg2.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al verificar usuario",
        )

async def get_optional_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Optional[dict]:
    """
    Obtiene el usuario actual si existe token, sino retorna None.
    Permite acceso a usuarios no autenticados (invitados anónimos).
    """
    if not credentials:
        return None
        
    try:
        return await get_current_user(credentials)
    except HTTPException:
        # Si el token es inválido, tratamos como anónimo
        return None

def require_role(required_role: str):
    """
    Factory para crear dependencia que verifica rol específico.
    
    Args:
        required_role: Rol requerido ('admin' o 'invitado')
    
    Returns:
        Función de dependencia
    """
    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = current_user.get("role")
        
        # Admin tiene acceso a todo
        if user_role == "admin":
            return current_user
        
        # Verificar rol específico
        if user_role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requiere rol '{required_role}'. Tu rol es '{user_role}'",
            )
        
        return current_user
    
    return role_checker

# Alias comunes
require_admin = require_role("admin")
require_invitado = require_role("invitado")
