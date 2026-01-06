import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional, AsyncGenerator, List

from raganything import RAGAnything, RAGAnythingConfig
from lightrag.utils import EmbeddingFunc

BASE_DIR = Path(__file__).resolve().parents[3]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.worker.config import (
    build_lightrag_kwargs,
    EMBEDDING_DIM,
    LLM_PROVIDER,
)
from services.worker.processors.rag_processor import (
    openai_embedding_func,
    openai_llm_model_func,
    local_llm_model_func,
)
from services.common.query_decomposition import decompose_query, synthesize_results  # noqa: E402
from services.common.llm_telemetry import track_llm_usage  # noqa: E402

logger = logging.getLogger(__name__)

async def cohere_rerank_func(query: str, documents: List[str], top_k: int = 10, **kwargs) -> List[int]:
    """
    Rerank documents using Cohere's rerank API (multilingual v3.0).
    Returns a list of indices representing the reordered documents.
    """
    import cohere
    import os
    
    # Handle top_n vs top_k (LightRAG compatibility)
    limit = kwargs.get("top_n", top_k)

    cohere_api_key = os.getenv("COHERE_API_KEY")
    if not cohere_api_key:
        logger.warning("COHERE_API_KEY not configured, skipping rerank")
        return list(range(len(documents)))
    
    try:
        client = cohere.AsyncClient(api_key=cohere_api_key)
        result = await client.rerank(
            model="rerank-multilingual-v3.0",
            query=query,
            documents=documents,
            top_n=min(limit, len(documents))
        )
        return [r.index for r in result.results]
    except Exception as e:
        logger.error(f"Error calling Cohere Rerank: {e}")
        return list(range(len(documents)))

_rag_instance: Optional[RAGAnything] = None
_rag_lock = asyncio.Lock()


async def get_rag_instance() -> RAGAnything:
    global _rag_instance
    if _rag_instance is not None:
        return _rag_instance

    async with _rag_lock:
        if _rag_instance is not None:
            return _rag_instance

        config = RAGAnythingConfig()
        lightrag_kwargs = build_lightrag_kwargs()
        
        # Add rerank function if COHERE_API_KEY is configured
        import os
        if os.getenv("COHERE_API_KEY"):
            lightrag_kwargs["rerank_model_func"] = cohere_rerank_func
        
        embedding_wrapper = EmbeddingFunc(
            embedding_dim=EMBEDDING_DIM,
            func=openai_embedding_func,
        )

        rag = RAGAnything(
            config=config,
            llm_model_func=(local_llm_model_func if LLM_PROVIDER == "local" else openai_llm_model_func),
            embedding_func=embedding_wrapper,
            lightrag_kwargs=lightrag_kwargs,
        )
        _rag_instance = rag
        return rag


async def run_query(
    question: str,
    mode: str = "hybrid",
    chunk_top_k: int = 15,
    enable_rerank: bool = True,
    max_total_tokens: int = 6000,
    conversation_id: str = None,
) -> str:
    """
    Ejecuta query RAG básica con tracking de telemetría.
    """
    rag = await get_rag_instance()
    init_result = await rag._ensure_lightrag_initialized()
    if not init_result.get("success", True):
        raise RuntimeError(f"LightRAG initialization failed: {init_result}")

    # Track this as a LightRAG query operation
    with track_llm_usage(
        service_name="query_api",
        operation="lightrag_query",
        llm_provider="openai",  # LightRAG usa GPT-4o-mini
        llm_model="gpt-4o-mini",
        conversation_id=conversation_id,
    ) as tracker:
        try:
            result = await rag.aquery(
                question,
                mode=mode,
                chunk_top_k=chunk_top_k,
                enable_rerank=enable_rerank,
                max_total_tokens=max_total_tokens,
            )
            
            # Estimación de tokens (LightRAG no retorna usage directo)
            # Aproximación: Question ~= tokens_input, Result ~= tokens_output
            tracker["tokens_input"] = len(question) // 4
            tracker["tokens_output"] = len(result) // 4 if result else 0
            
            return result
        except Exception as e:
            tracker["success"] = False
            tracker["error_message"] = str(e)
            raise


async def run_query_with_decomposition(
    question: str,
    conversation_id: str,
    mode: str = "hybrid",
    chunk_top_k: int = 15,
    enable_rerank: bool = True,
    max_total_tokens: int = 6000,
    enable_decomposition: bool = True,
) -> Dict[str, Any]:
    """
    Ejecuta query con decomposition opcional.
    
    Si enable_decomposition=True:
      1. Descompone pregunta en sub-queries (Qwen local + telemetry)
      2. Ejecuta RAG para cada sub-query (+ telemetry individual)
      3. Sintetiza con GPT-4o-mini (+ telemetry)
    
    Si enable_decomposition=False:
      - Comportamiento normal (llamada directa a run_query + telemetry)
    
    Returns:
        Dict con keys: answer, sub_queries_used (si decomposition), usage (tokens)
    """
    if not enable_decomposition:
        # Query simple directa con tracking
        logger.info(f"Direct query (decomposition disabled): {question[:100]}")
        result = await run_query(
            question, mode, chunk_top_k, enable_rerank, max_total_tokens, conversation_id
        )
        return {
            "answer": result,
            "sub_queries_used": None,
            "usage": {"prompt_tokens": 0, "completion_tokens": 0}
        }
    
    logger.info(f"Using decomposition and synthesis: {question[:100]}")
    
    # Paso 1: Decomposition con Qwen local (ya tiene telemetry interno)
    sub_queries = await decompose_query(question)
    logger.info(f"Decomposed into {len(sub_queries)} sub-queries: {sub_queries}")
    
    # Paso 2: RAG retrieval paralelo (ahora con telemetry)
    sub_results = []
    for sq in sub_queries:
        try:
            result = await run_query(
                sq, mode, chunk_top_k, enable_rerank, max_total_tokens, conversation_id
            )
            sub_results.append(result)
        except Exception as e:
            logger.error(f"Sub-query failed: {sq} - {e}")
            sub_results.append(f"[Error retrieving: {str(e)[:100]}]")
    
    # Paso 3: Síntesis con GPT-4o-mini (ya tiene telemetry interno)
    synthesis = await synthesize_results(
        original_question=question,
        sub_queries=sub_queries,
        sub_results=sub_results
    )
    
    return {
        "answer": synthesis["answer"],
        "sub_queries_used": synthesis["sub_queries_used"],
        "usage": synthesis["usage"]
    }


async def run_query_with_decomposition_stream(
    question: str,
    conversation_id: str,
    mode: str = "hybrid",
    chunk_top_k: int = 15,
    enable_rerank: bool = True,
    max_total_tokens: int = 6000,
    enable_decomposition: bool = True,
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Generador asíncrono que emite eventos de progreso para SSE.
    """
    if not enable_decomposition:
        yield {"type": "status", "data": "Procesando consulta..."}
        result = await run_query(
            question, mode, chunk_top_k, enable_rerank, max_total_tokens, conversation_id
        )
        yield {
            "type": "done",
            "data": {
                "answer": result,
                "conversation_id": conversation_id,
                "references": [], # References built later in endpoint
                "usage": None
            }
        }
        return

    # Paso 1: Decomposition
    yield {"type": "status", "data": "Descomponiendo pregunta..."}
    sub_queries = await decompose_query(question)
    
    for i, sq in enumerate(sub_queries, 1):
        yield {"type": "sub_query", "data": sq, "extra": {"index": i, "total": len(sub_queries)}}
        await asyncio.sleep(0.5) # UX pacing

    # Paso 2: Retrieval
    sub_results = []
    for i, sq in enumerate(sub_queries, 1):
        yield {"type": "status", "data": f"Buscando información ({i}/{len(sub_queries)})..."}
        try:
            result = await run_query(
                sq, mode, chunk_top_k, enable_rerank, max_total_tokens, conversation_id
            )
            sub_results.append(result)
            # Estimate "results" found based on length
            yield {"type": "results", "data": f"Recuperados {len(result)} caracteres de contexto"}
        except Exception as e:
            logger.error(f"Sub-query failed: {sq} - {e}")
            sub_results.append(f"[Error: {str(e)}]")

    # Paso 3: Synthesis
    yield {"type": "status", "data": "Estructurando respuesta final..."}
    synthesis = await synthesize_results(
        original_question=question,
        sub_queries=sub_queries,
        sub_results=sub_results
    )

    yield {
        "type": "done",
        "data": {
            "answer": synthesis["answer"],
            "conversation_id": conversation_id,
            "sub_queries_used": synthesis["sub_queries_used"],
            "usage": synthesis["usage"]
        }
    }
