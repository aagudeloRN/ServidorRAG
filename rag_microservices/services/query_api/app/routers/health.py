from fastapi import APIRouter, HTTPException, status
from ..core.database import get_db_connection
import os
from neo4j import GraphDatabase

router = APIRouter(tags=["Health"])

@router.get("/health")
async def health_check():
    """
    Deep health check verifying database and neo4j connectivity.
    """
    health_status = {
        "status": "healthy",
        "postgres": "unknown",
        "neo4j": "unknown"
    }
    
    # Check Postgres
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        health_status["postgres"] = "connected"
    except Exception as e:
        health_status["postgres"] = str(e)
        health_status["status"] = "unhealthy"

    # Check Neo4j
    try:
        neo4j_uri = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
        neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        neo4j_password = os.getenv("NEO4J_PASSWORD", "password")
        
        driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        driver.verify_connectivity()
        driver.close()
        health_status["neo4j"] = "connected"
    except Exception as e:
        health_status["neo4j"] = str(e)
        health_status["status"] = "unhealthy"

    if health_status["status"] == "unhealthy":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=health_status
        )
        
    return health_status
