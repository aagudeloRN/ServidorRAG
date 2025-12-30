import pytest
import httpx
import os

BASE_URL = "http://localhost:8100"

@pytest.mark.asyncio
async def test_login_success():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.post("/auth/login", json={"username": "admin", "password": "admin123"})
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_login_failure():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.post("/auth/login", json={"username": "admin", "password": "wrongpassword"})
        assert response.status_code == 401

@pytest.mark.asyncio
async def test_protected_endpoint_without_token():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.get("/telemetry/overview")
        assert response.status_code == 401

@pytest.mark.asyncio
async def test_protected_endpoint_with_token():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        # Login first
        login_res = await client.post("/auth/login", json={"username": "admin", "password": "admin123"})
        token = login_res.json()["access_token"]
        
        # Access protected endpoint
        response = await client.get("/telemetry/overview", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
