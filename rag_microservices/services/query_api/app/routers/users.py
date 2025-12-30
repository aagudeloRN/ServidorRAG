"""
Users Router
Endpoints de gestión de usuarios (solo admin).
"""
from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
import psycopg2
import os

from services.query_api.app.models.auth import (
    CreateUserRequest,
    UpdateUserRequest,
    UserResponse
)
from services.query_api.app.auth import (
    hash_password,
    require_admin
)

router = APIRouter(prefix="/users", tags=["Users"], dependencies=[Depends(require_admin)])

def get_db_connection():
    """Obtiene conexión a la base de datos."""
    return psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host="postgres",
        port="5432"
    )

@router.get("", response_model=List[UserResponse])
async def list_users():
    """
    Lista todos los usuarios del sistema (solo admin).
    
    Returns:
        Lista de usuarios
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT user_id, username, email, full_name, role, is_active, created_at, last_login
                    FROM users
                    ORDER BY created_at DESC
                    """
                )
                users = cur.fetchall()
                
                return [
                    UserResponse(
                        user_id=str(user[0]),
                        username=user[1],
                        email=user[2],
                        full_name=user[3],
                        role=user[4],
                        is_active=user[5],
                        created_at=user[6],
                        last_login=user[7]
                    )
                    for user in users
                ]
                
    except psycopg2.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al listar usuarios",
        )

@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user_data: CreateUserRequest):
    """
    Crea un nuevo usuario (solo admin).
    
    - **username**: Nombre de usuario único
    - **email**: Email único
    - **password**: Contraseña (mínimo 6 caracteres)
    - **role**: 'admin' o 'invitado' (default: invitado)
    
    Returns:
        Usuario creado
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Verificar que username no exista
                cur.execute("SELECT 1 FROM users WHERE username = %s", (user_data.username,))
                if cur.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="El nombre de usuario ya existe",
                    )
                
                # Verificar que email no exista
                cur.execute("SELECT 1 FROM users WHERE email = %s", (user_data.email,))
                if cur.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="El email ya está registrado",
                    )
                
                # Hash de contraseña
                password_hash = hash_password(user_data.password)
                
                # Insertar usuario
                cur.execute(
                    """
                    INSERT INTO users (username, email, password_hash, full_name, role)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING user_id, username, email, full_name, role, is_active, created_at, last_login
                    """,
                    (user_data.username, user_data.email, password_hash, user_data.full_name, user_data.role)
                )
                user = cur.fetchone()
                conn.commit()
                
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
            detail="Error al crear usuario",
        )

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(user_id: str, user_data: UpdateUserRequest):
    """
    Actualiza un usuario existente (solo admin).
    
    Campos editables: email, full_name, role, is_active, password
    
    Returns:
        Usuario actualizado
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Verificar que el usuario existe
                cur.execute("SELECT 1 FROM users WHERE user_id = %s", (user_id,))
                if not cur.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Usuario no encontrado",
                    )
                
                # Construir query dinámicamente
                updates = []
                params = []
                
                if user_data.email is not None:
                    updates.append("email = %s")
                    params.append(user_data.email)
                
                if user_data.full_name is not None:
                    updates.append("full_name = %s")
                    params.append(user_data.full_name)
                
                if user_data.role is not None:
                    updates.append("role = %s")
                    params.append(user_data.role)
                
                if user_data.is_active is not None:
                    updates.append("is_active = %s")
                    params.append(user_data.is_active)
                
                if user_data.password is not None:
                    updates.append("password_hash = %s")
                    params.append(hash_password(user_data.password))
                
                if not updates:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="No hay campos para actualizar",
                    )
                
                params.append(user_id)
                
                query = f"""
                    UPDATE users
                    SET {', '.join(updates)}
                    WHERE user_id = %s
                    RETURNING user_id, username, email, full_name, role, is_active, created_at, last_login
                """
                
                cur.execute(query, params)
                user = cur.fetchone()
                conn.commit()
                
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
            detail="Error al actualizar usuario",
        )

@router.delete("/{user_id}")
async def delete_user(user_id: str):
    """
    Desactiva un usuario (soft delete, solo admin).
    
    No elimina físicamente el usuario, solo lo marca como inactivo.
    
    Returns:
        Mensaje de confirmación
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE users SET is_active = false WHERE user_id = %s RETURNING username",
                    (user_id,)
                )
                result = cur.fetchone()
                
                if not result:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Usuario no encontrado",
                    )
                
                conn.commit()
                
                return {"message": f"Usuario '{result[0]}' desactivado exitosamente"}
                
    except psycopg2.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al desactivar usuario",
        )
