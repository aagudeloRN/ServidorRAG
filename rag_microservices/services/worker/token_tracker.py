"""
Token tracker global para worker.
Acumula tokens durante procesamiento de documento.
"""
from dataclasses import dataclass
from typing import Dict
import threading

@dataclass
class TokenCounter:
    """Contador global de tokens para un documento."""
    llm_tokens_input: int = 0
    llm_tokens_output: int = 0
    embedding_tokens: int = 0
    llm_calls: int = 0
    embedding_calls: int = 0
    
    def reset(self):
        """Reset contadores para nuevo documento."""
        self.llm_tokens_input = 0
        self.llm_tokens_output = 0
        self.embedding_tokens = 0
        self.llm_calls = 0
        self.embedding_calls = 0
    
    def to_dict(self) -> Dict:
        return {
            "tokens_input": self.llm_tokens_input,
            "tokens_output": self.llm_tokens_output,
            "embeddings_count": self.embedding_tokens,
            "llm_calls": self.llm_calls,
            "embedding_calls": self.embedding_calls
        }

# Instancia global con lock para thread safety
_global_counter = TokenCounter()
_counter_lock = threading.Lock()

def get_counter() -> TokenCounter:
    """Get current token counter."""
    with _counter_lock:
        return _global_counter

def reset_counter():
    """Reset counter for new document."""
    with _counter_lock:
        _global_counter.reset()

def add_llm_usage(prompt_tokens: int, completion_tokens: int):
    """Register LLM call."""
    with _counter_lock:
        _global_counter.llm_tokens_input += prompt_tokens
        _global_counter.llm_tokens_output += completion_tokens
        _global_counter.llm_calls += 1

def add_embedding_usage(token_count: int):
    """Register embedding call."""
    with _counter_lock:
        _global_counter.embedding_tokens += token_count
        _global_counter.embedding_calls += 1

def persist_to_db(service_name: str, model_name: str, operation_type: str, doc_id: str = None, cost_estimated: float = 0.0):
    """
    Persist current counter to usage_metrics table.
    Should be called after document processing completes.
    """
    import psycopg2
    import os
    from uuid import UUID
    
    with _counter_lock:
        data = _global_counter.to_dict()
    
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "postgres"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            user=os.getenv("POSTGRES_USER", "ragadmin"),
            password=os.getenv("POSTGRES_PASSWORD"),
            database=os.getenv("POSTGRES_DB", "ragdb")
        )
        
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO usage_metrics 
                (service_name, model_name, operation_type, tokens_in, tokens_out, cost_estimated, doc_id, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                service_name,
                model_name,
                operation_type,
                data["tokens_input"],
                data["tokens_output"],
                cost_estimated,
                doc_id if doc_id else None,
                None  # metadata (can be extended later)
            ))
            conn.commit()
        conn.close()
    except Exception as e:
        # Log but don't fail the main process
        print(f"Warning: Failed to persist metrics to DB: {e}")

