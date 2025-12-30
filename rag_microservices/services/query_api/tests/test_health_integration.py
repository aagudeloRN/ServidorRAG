import pytest
import httpx

BASE_URL = "http://localhost:8100"

@pytest.mark.asyncio
async def test_health_check_structure():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        
        # Verify schema
        assert "status" in data
        assert "postgres" in data
        assert "neo4j" in data
        
        # Verify values (assuming healthy environment)
        assert data["status"] == "healthy"
        assert data["postgres"] == "connected"
        assert data["neo4j"] == "connected"
