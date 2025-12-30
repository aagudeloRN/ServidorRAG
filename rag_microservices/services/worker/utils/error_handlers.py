import logging
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from services.worker.utils.logger import logger

class ProcessingError(Exception):
    """Error base para fallos en el procesamiento."""
    pass

class RecoverableError(ProcessingError):
    """Errores transitorios que pueden reintentarse (ej. timeout de red)."""
    pass

class FatalError(ProcessingError):
    """Errores irrecuperables que no deben reintentarse (ej. archivo corrupto)."""
    pass

def log_retry_attempt(retry_state):
    """Callback para loguear intentos de retry."""
    logger.warning(
        f"Reintentando operación... Intento {retry_state.attempt_number}",
        extra={
            "attempt": retry_state.attempt_number,
            "delay": retry_state.next_action.sleep if retry_state.next_action else 0
        }
    )

# Decorador estándar para operaciones inestables (LLM, DB, Network)
with_backoff = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    retry=retry_if_exception_type((RecoverableError, TimeoutError, ConnectionError)),
    before_sleep=log_retry_attempt,
    reraise=True
)
