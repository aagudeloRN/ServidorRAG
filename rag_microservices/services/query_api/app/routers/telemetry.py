from fastapi import APIRouter, Depends

from ..core.database import get_db_connection
from ..auth.dependencies import require_admin

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

@router.get("/overview")
async def get_telemetry_overview(current_user: dict = Depends(require_admin)):
    """Get overview of telemetry metrics."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Total cost
            cur.execute("SELECT COALESCE(SUM(cost_estimated), 0) FROM usage_metrics")
            total_cost = cur.fetchone()[0]
            
            # Queries today
            cur.execute("""
                SELECT COUNT(*) FROM usage_metrics 
                WHERE service_name = 'query_api' 
                AND timestamp >= CURRENT_DATE
            """)
            queries_today = cur.fetchone()[0]
            
            # Docs processed
            cur.execute("""
                SELECT COUNT(DISTINCT doc_id) FROM usage_metrics 
                WHERE service_name = 'worker' AND doc_id IS NOT NULL
            """)
            docs_processed = cur.fetchone()[0]
            
            # Calculate avg savings (local vs hosted)
            # Local models (qwen, llama) have cost_estimated = 0
            cur.execute("""
                SELECT 
                    SUM(CASE WHEN cost_estimated = 0 THEN tokens_in + tokens_out ELSE 0 END) as local_tokens,
                    SUM(CASE WHEN cost_estimated > 0 THEN cost_estimated ELSE 0 END) as hosted_cost,
                    SUM(tokens_in + tokens_out) as total_tokens
                FROM usage_metrics
            """)
            result = cur.fetchone()
            local_tokens = float(result[0] or 0)
            hosted_cost = float(result[1] or 0)
            total_tokens = float(result[2] or 1)
            
            # Estimated savings: local tokens would cost ~$0.50 per 1M tokens
            estimated_local_cost = (local_tokens / 1000000.0) * 0.50
            total_estimated_cost = estimated_local_cost + hosted_cost
            avg_savings = estimated_local_cost / total_estimated_cost if total_estimated_cost > 0 else 0
            
            return {
                "total_cost": float(total_cost),
                "queries_today": queries_today,
                "docs_processed": docs_processed,
                "avg_savings": avg_savings,
            }
    finally:
        conn.close()


@router.get("/costs-by-service")
async def get_costs_by_service(current_user: dict = Depends(require_admin)):
    """Get costs broken down by service."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 
                    service_name as service,
                    COUNT(*) as calls,
                    COALESCE(SUM(cost_estimated), 0) as cost
                FROM usage_metrics
                GROUP BY service_name
                ORDER BY cost DESC
            """)
            results = cur.fetchall()
            
            return [
                {
                    "service": row[0],
                    "calls": row[1],
                    "cost": float(row[2]),
                }
                for row in results
            ]
    finally:
        conn.close()
