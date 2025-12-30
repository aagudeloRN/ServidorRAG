"""
LLM Telemetry Helper - Context manager for tracking LLM usage

Automatically logs tokens, costs, latency and errors to Postgres.
"""
import os
import time
import psycopg2
from typing import Optional
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)

# Pricing (USD per 1M tokens) - Updated nov-2025
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-3.5-turbo-0125": {"input": 0.50, "output": 1.50},  # Legacy
    "text-embedding-3-small": {"embeddings": 0.02},
    "text-embedding-ada-002": {"embeddings": 0.10},
    "qwen2.5:7b": {"input": 0.0, "output": 0.0},  # Local Ollama
    "llama3.2:3b": {"input": 0.0, "output": 0.0},  # Local Ollama
}

DB_CONFIG = {
    "dbname": os.getenv("POSTGRES_DB", "ragdb"),
    "user": os.getenv("POSTGRES_USER", "ragadmin"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "host": os.getenv("POSTGRES_HOST", os.getenv("DB_HOST", "postgres")),
    "port": int(os.getenv("POSTGRES_PORT", os.getenv("DB_PORT", "5432"))),
}


@contextmanager
def track_llm_usage(
    service_name: str,
    operation: str,
    llm_provider: str,
    llm_model: str,
    doc_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    user_identifier: Optional[str] = None
):
    """
    Context manager para rastrear uso de LLM automáticamente.
    
    Uso:
        with track_llm_usage("query_api", "rag_query", "openai", "gpt-4o-mini") as metrics:
            response = await llm_call(...)
            metrics["tokens_input"] = response.usage.prompt_tokens
            metrics["tokens_output"] = response.usage.completion_tokens
    
    Args:
        service_name: 'ingestion', 'worker', 'query_api'
        operation: 'extract_metadata', 'decomposition', 'synthesis', etc
        llm_provider: 'openai', 'local_ollama'
        llm_model: 'gpt-4o-mini', 'qwen2.5:7b'
        doc_id: UUID del documento (opcional)
        conversation_id: UUID de conversación (opcional)
        user_identifier: Usuario que inició la operación (opcional)
    
    Yields:
        metrics: Dict con claves tokens_input, tokens_output, embeddings_count
    """
    start_time = time.time()
    metrics = {
        "tokens_input": 0,
        "tokens_output": 0,
        "embeddings_count": 0,
        "success": True,
        "error_message": None
    }
    
    try:
        yield metrics  # El código cliente actualiza metrics aquí
    except Exception as e:
        metrics["success"] = False
        metrics["error_message"] = str(e)[:500]
        raise
    finally:
        latency_ms = int((time.time() - start_time) * 1000)
        
        # Calcular costos
        pricing = PRICING.get(llm_model, PRICING.get("qwen2.5:7b", {}))  # Default a local
        cost_input = (metrics["tokens_input"] / 1_000_000) * pricing.get("input", 0)
        cost_output = (metrics["tokens_output"] / 1_000_000) * pricing.get("output", 0)
        cost_embeddings = (metrics["embeddings_count"] / 1_000_000) * pricing.get("embeddings", 0)
        
        # Guardar en BD
        try:
            _save_to_db(
                service_name=service_name,
                operation=operation,
                llm_provider=llm_provider,
                llm_model=llm_model,
                doc_id=doc_id,
                conversation_id=conversation_id,
                user_identifier=user_identifier,
                tokens_input=metrics["tokens_input"],
                tokens_output=metrics["tokens_output"],
                embeddings_count=metrics["embeddings_count"],
                cost_input_usd=cost_input,
                cost_output_usd=cost_output,
                cost_embeddings_usd=cost_embeddings,
                latency_ms=latency_ms,
                success=metrics["success"],
                error_message=metrics["error_message"]
            )
        except Exception as log_error:
            logger.error(f"Failed to log LLM usage: {log_error}")


def _save_to_db(
    service_name: str,
    operation: str,
    llm_provider: str,
    llm_model: str,
    tokens_input: int,
    tokens_output: int,
    embeddings_count: int,
    cost_input_usd: float,
    cost_output_usd: float,
    cost_embeddings_usd: float,
    latency_ms: int,
    success: bool,
    error_message: Optional[str],
    doc_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    user_identifier: Optional[str] = None
):
    """Guarda log en Postgres."""
    sql = """
        INSERT INTO llm_usage_logs (
            service_name, operation, llm_provider, llm_model,
            doc_id, conversation_id, user_identifier,
            tokens_input, tokens_output, embeddings_count,
            cost_input_usd, cost_output_usd, cost_embeddings_usd,
            latency_ms, success, error_message
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
    """
    
    try:
        with psycopg2.connect(**DB_CONFIG) as conn, conn.cursor() as cur:
            cur.execute(sql, (
                service_name, operation, llm_provider, llm_model,
                doc_id, conversation_id, user_identifier,
                tokens_input, tokens_output, embeddings_count,
                cost_input_usd, cost_output_usd, cost_embeddings_usd,
                latency_ms, success, error_message
            ))
            conn.commit()
    except Exception as e:
        logger.error(f"Error saving LLM telemetry to database: {e}")
