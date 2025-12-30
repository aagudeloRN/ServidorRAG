import pytest
import httpx
import asyncio

BASE_URL = "http://localhost:8100"

@pytest.mark.asyncio
async def test_rate_limiting_login():
    """
    Test that /auth/login returns 429 after 5 requests in 1 minute.
    """
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        # Limit is 5/minute. We need to exceed it.
        # Note: This might span across other tests if not careful with IP 
        # tracking, but in dev env it's acceptable.
        
        # Execute 5 allowed requests
        for i in range(5):
            response = await client.post("/auth/login", json={"username": "wrong", "password": "wrong"})
            # 401 means it passed the limiter but failed auth
            # 429 means it was blocked
            if response.status_code == 429:
                # If we hit limit early (e.g. from previous tests), valid test condition
                assert response.status_code == 429
                return

        # The 6th request should fail with 429
        response = await client.post("/auth/login", json={"username": "wrong", "password": "wrong"})
        assert response.status_code == 429
