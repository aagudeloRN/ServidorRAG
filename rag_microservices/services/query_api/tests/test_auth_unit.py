import pytest
from services.query_api.app.auth.jwt_handler import create_access_token, verify_token, create_refresh_token
from services.query_api.app.auth.password import hash_password, verify_password

def test_password_hashing():
    password = "secretpassword"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrongpassword", hashed)

def test_jwt_creation_and_verification():
    data = {"sub": "user123", "role": "admin"}
    token = create_access_token(data)
    assert isinstance(token, str)
    
    payload = verify_token(token)
    assert payload["sub"] == "user123"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"

def test_refresh_token():
    data = {"sub": "user123"}
    token = create_refresh_token(data)
    payload = verify_token(token)
    assert payload["type"] == "refresh"
