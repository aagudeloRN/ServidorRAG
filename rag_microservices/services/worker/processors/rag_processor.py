import os
import json
import time
import asyncio
import requests
import openai
import ast
from collections import defaultdict
from typing import Optional, List, Dict, Any, Tuple

# CRITICAL: Monkey-patch BEFORE importing raganything
# This replaces MineruParser with our local PyMuPDFParser
try:
    import sys
    # Import our local parser
    from services.worker.processors.pymupdf_parser import PyMuPDFParser
    
    # Adapter to make PyMuPDFParser look like MineruParser to RAGAnything
    class PyMuPDFAdapter:
        def __init__(self, *args, **kwargs):
            self.parser = PyMuPDFParser()
            logger.info("Initialized PyMuPDFAdapter (Replacing MineruParser)")
            
        def parse_pdf(self, pdf_path, **kwargs):
            """Adapter method matching MineruParser signature"""
            # NOTE: We don't have doc_metadata here, so we pass empty dict.
            # Ideally context should be passed, but for now we fallback to basic parsing.
            # The enrichment happened inside parse_document, which we call here.
            # We rely on pymupdf_parser handling missing metadata gracefully.
            logger.info(f"PyMuPDFAdapter: Parsing {pdf_path}")
            return self.parser.parse_document(str(pdf_path), {})

        def parse_image(self, *args, **kwargs):
             raise NotImplementedError("Image parsing not supported in PyMuPDFAdapter")
             
        def parse_office_doc(self, *args, **kwargs):
             raise NotImplementedError("Office parsing not supported in PyMuPDFAdapter")

    # Import raganything.parser module
    from raganything import parser as rag_parser
    
    # Replace MineruParser class BEFORE RAGAnything is imported
    rag_parser.MineruParser = PyMuPDFAdapter
    print("[PATCH] RAG-Anything patched to use local PyMuPDFParser")
    
except Exception as e:
    print(f"[PATCH ERROR] Could not patch RAG-Anything for PyMuPDFParser: {e}")
    # Fallback to original behavior (might fail if MinerU service is needed)

# CRITICAL: Monkey-patch LightRAG timeout to prevent 360s limit
try:
    import lightrag.utils
    original_priority_limit = lightrag.utils.priority_limit_async_func_call
    
    def patched_priority_limit(*args, **kwargs):
        # Force timeout to 1200s (20 mins) if not set or lower
        if 'max_execution_timeout' not in kwargs or kwargs['max_execution_timeout'] is None:
            kwargs['max_execution_timeout'] = 1200.0
        elif kwargs['max_execution_timeout'] < 1200.0:
            kwargs['max_execution_timeout'] = 1200.0
            
        return original_priority_limit(*args, **kwargs)
        
    lightrag.utils.priority_limit_async_func_call = patched_priority_limit
    print("[PATCH] LightRAG priority_limit_async_func_call patched for 1200s timeout")
except Exception as e:
    print(f"[PATCH ERROR] Could not patch LightRAG timeout: {e}")

# Now import RAGAnything (will use patched MineruParser and LightRAG)
from raganything import RAGAnything, RAGAnythingConfig
from raganything.modalprocessors import TableModalProcessor
from lightrag.utils import EmbeddingFunc

from services.worker.config import (
    LLM_PROVIDER, LOCAL_LLM_MODEL, LOCAL_LLM_BASE_URL, LOCAL_LLM_TIMEOUT,
    LOCAL_LLM_TEMPERATURE, ENABLE_MULTIMODAL_IMAGES, LLM_MODEL,
    MULTIMODAL_MODEL_PREFIXES, WORKING_DIR, PARSER, ENABLE_IMAGE_PROCESSING,
    ENABLE_TABLE_PROCESSING, ENABLE_EQUATION_PROCESSING, INCLUDE_CAPTIONS,
    CONTEXT_FILTER_CONTENT_TYPES, EMBEDDING_DIM, EMBEDDING_MODEL, OPENAI_API_KEY,
    ENABLE_TABLE_SIMPLIFICATION, TABLE_MAX_ROWS, TABLE_MAX_COLS, TABLE_MAX_CHARS,
    build_lightrag_kwargs
)
from services.worker.utils.logger import logger
from services.worker.utils.db_helpers import (
    update_rag_ingestion_status, clear_processing_error, record_processing_error, mark_document_rejected, get_db_connection
)
from services.worker.utils.error_handlers import with_backoff
from services.worker.processors.document_processor import resolve_document_path

# Global RAGAnything instance
rag_anything_instance = None

try:
    from services.worker.custom_prompts import CUSTOM_PROMPTS
except ImportError:
    # Fallback if custom_prompts is not found
    CUSTOM_PROMPTS = {}

def model_supports_images(model_name: str) -> bool:
    """Verifica si el modelo seleccionado permite mensajes con imágenes."""
    lower_name = (model_name or "").lower()
    return any(lower_name.startswith(prefix) for prefix in MULTIMODAL_MODEL_PREFIXES)

def ensure_json_hint(text: str) -> str:
    """Asegura que el prompt mencione explícitamente que la respuesta debe ser JSON."""
    if text and "json" not in text.lower():
        return f"{text}\n\nFormato de salida obligatorio: JSON."
    return text

# --- Table Processing Helpers ---
def _coerce_modal_table_content(modal_content: Any) -> Tuple[Dict[str, Any], bool]:
    if isinstance(modal_content, dict):
        return dict(modal_content), True
    if isinstance(modal_content, str):
        text = modal_content.strip()
        if text.lower().startswith("structure:"):
            text = text.split(":", 1)[1].strip()
        for parser in (json.loads, ast.literal_eval):
            try:
                parsed = parser(text)
                if isinstance(parsed, dict):
                    return dict(parsed), False
            except Exception:
                continue
        return {"table_body": text}, False
    return {"table_body": modal_content}, False

def _summarize_table_body(table_body: Any) -> Tuple[Optional[str], Dict[str, Any]]:
    if not table_body:
        return None, {}

    cells_data = None
    if isinstance(table_body, dict):
        cells_data = table_body.get("table_cells")
    elif isinstance(table_body, str):
        try:
            maybe_json = json.loads(table_body)
            if isinstance(maybe_json, dict):
                cells_data = maybe_json.get("table_cells")
        except Exception:
            try:
                maybe_dict = ast.literal_eval(table_body)
                if isinstance(maybe_dict, dict):
                    cells_data = maybe_dict.get("table_cells")
            except Exception:
                cells_data = None

    if isinstance(cells_data, list) and cells_data:
        rows = defaultdict(dict)
        for cell in cells_data:
            try:
                row = int(cell.get("start_row_offset_idx", 0))
                col = int(cell.get("start_col_offset_idx", 0))
            except Exception:
                continue
            text = str(cell.get("text", "")).strip()
            if not text:
                continue
            rows[row][col] = text

        if rows:
            sorted_rows = sorted(rows.items())
            total_rows = len(sorted_rows)
            trimmed_rows = sorted_rows[:TABLE_MAX_ROWS]
            parts = []
            for row_idx, cols in trimmed_rows:
                sorted_cols = [cols[c] for c in sorted(cols)[:TABLE_MAX_COLS] if cols.get(c)]
                row_text = " | ".join(sorted_cols) if sorted_cols else "(sin contenido)"
                parts.append(f"Fila {row_idx + 1}: {row_text}")

            if total_rows > TABLE_MAX_ROWS:
                parts.append(f"[Tabla truncada a {TABLE_MAX_ROWS} de {total_rows} filas]")

            summary = "\n".join(parts)
            truncated_note = ""
            if len(summary) > TABLE_MAX_CHARS:
                summary = (
                    summary[:TABLE_MAX_CHARS].rstrip()
                    + f"... [Truncado a {TABLE_MAX_CHARS} caracteres]"
                )
                truncated_note = "chars"
            return summary, {
                "source": "table_cells",
                "total_rows": total_rows,
                "kept_rows": len(trimmed_rows),
                "truncated_chars": truncated_note,
            }

    text_body = str(table_body).strip()
    if len(text_body) > TABLE_MAX_CHARS:
        return (
            text_body[:TABLE_MAX_CHARS].rstrip()
            + f"... [Truncado a {TABLE_MAX_CHARS} caracteres]",
            {"source": "raw", "truncated_chars": True},
        )
    return text_body, {"source": "raw"}

def simplify_table_modal_content(modal_content: Any) -> Any:
    if not ENABLE_TABLE_SIMPLIFICATION:
        return modal_content

    data, was_dict = _coerce_modal_table_content(modal_content)
    if not isinstance(data, dict) or data.get("_rag_table_simplified"):
        return modal_content

    simplified_body, info = _summarize_table_body(data.get("table_body"))
    if not simplified_body:
        return modal_content

    data["table_body"] = simplified_body
    data["_rag_table_simplified"] = True
    logger.debug(
        "Tabla simplificada",
        extra={
            "origin": info.get("source"),
            "total_rows": info.get("total_rows"),
            "kept_rows": info.get("kept_rows"),
            "chars": len(simplified_body)
        }
    )
    return data

def patch_table_processor():
    """Monkey patch para interceptar tablas muy grandes antes de procesarlas."""
    original_generate = TableModalProcessor.generate_description_only
    original_process = TableModalProcessor.process_multimodal_content

    async def wrapped_generate(self, modal_content, *args, **kwargs):
        modal_content = simplify_table_modal_content(modal_content)
        return await original_generate(self, modal_content, *args, **kwargs)

    async def wrapped_process(self, modal_content, *args, **kwargs):
        modal_content = simplify_table_modal_content(modal_content)
        return await original_process(self, modal_content, *args, **kwargs)

    TableModalProcessor.generate_description_only = wrapped_generate
    TableModalProcessor.process_multimodal_content = wrapped_process

patch_table_processor()

# --- LLM Functions ---
async def openai_llm_model_func(prompt: str, system_prompt: Optional[str] = None, image_data: Optional[str] = None, **kwargs) -> str:
    client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
    safe_kwargs = dict(kwargs)
    for key in ["hashing_kv", "hash_func", "history_messages", "keyword_extraction", "enable_cot"]:
        safe_kwargs.pop(key, None)

    messages = []
    if system_prompt:
        system_prompt = ensure_json_hint(system_prompt)
        messages.append({"role": "system", "content": system_prompt})
    else:
        messages.append({"role": "system", "content": "Responde únicamente con un objeto JSON válido."})

    content_parts = [{"type": "text", "text": ensure_json_hint(prompt)}]
    include_images = (
        image_data
        and ENABLE_MULTIMODAL_IMAGES
        and model_supports_images(LLM_MODEL)
    )

    if image_data and not include_images:
        logger.info(
            "Contenido de imagen omitido",
            extra={"enable_multimodal": ENABLE_MULTIMODAL_IMAGES, "model": LLM_MODEL}
        )

    if include_images:
        content_parts.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}})

    messages.append({"role": "user", "content": content_parts})
    try:
        response = await client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            response_format={"type": "json_object"},
            **safe_kwargs
        )
        
        # Track usage (simplified for now, full telemetry in main flow)
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Error calling OpenAI LLM: {e}")
        return json.dumps({"error": str(e), "detailed_description": "LLM call failed", "entity_info": {"entity_name": "error", "entity_type": "error", "summary": "LLM call failed"}})

async def local_llm_model_func(prompt: str, system_prompt: Optional[str] = None, image_data: Optional[str] = None, **kwargs) -> str:
    messages = []
    if system_prompt:
        system_prompt = ensure_json_hint(system_prompt)
        messages.append({"role": "system", "content": system_prompt})
    else:
        messages.append({"role": "system", "content": "You are a precise JSON generator. Output ONLY a valid JSON object. Do not use Markdown blocks. Do not add explanations."})

    messages.append({"role": "user", "content": ensure_json_hint(prompt)})

    payload = {
        "model": LOCAL_LLM_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": LOCAL_LLM_TEMPERATURE,
        },
    }

    async def _try_local():
        def _call_local():
            url = f"{LOCAL_LLM_BASE_URL}/api/chat"
            resp = requests.post(url, json=payload, timeout=LOCAL_LLM_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            if isinstance(data, dict):
                if "message" in data and isinstance(data["message"], dict):
                    return data["message"].get("content", "")
                return data.get("output", "")
            return ""
        return await asyncio.to_thread(_call_local)

    try:
        logger.debug(f"Intentando LLM Local ({LOCAL_LLM_MODEL})...")
        content = await _try_local()
        
        try:
            # Robust JSON extraction using Regex
            import re
            cleaned_content = content.strip()
            
            # 1. Try to find JSON block code (```json ... ```)
            json_block_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', cleaned_content, re.DOTALL)
            if json_block_match:
                cleaned_content = json_block_match.group(1)
            else:
                # 2. Try to find the first outer-most JSON object
                # Matches from first { to last }
                json_match = re.search(r'(\{.*\})', cleaned_content, re.DOTALL)
                if json_match:
                    cleaned_content = json_match.group(1)
            
            # Attempt to parse
            json.loads(cleaned_content)
            return cleaned_content # Return the CLEANED content, not the raw one with chat text
        except json.JSONDecodeError:
            logger.warning("LLM Local devolvió JSON inválido. Iniciando fallback a OpenAI.")
            raise ValueError("Invalid JSON from local LLM")

    except Exception as e:
        logger.error(f"Fallo en LLM Local: {e}. Ejecutando fallback a OpenAI...")
        return await openai_llm_model_func(prompt, system_prompt, image_data, **kwargs)

async def openai_embedding_func(texts: List[str]) -> List[List[float]]:
    """
    OpenAI Embeddings with configurable model
    Default: text-embedding-3-small (1536 dims, $0.02/1M tokens)
    """
    from services.worker.config import EMBEDDING_MODEL
    
    client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
    try:
        response = await client.embeddings.create(
            input=texts,
            model=EMBEDDING_MODEL  # Configurable: text-embedding-3-small or ada-002
        )
        
        # Track embedding usage for telemetry
        total_tokens = sum(len(text.split()) for text in texts)  # Approximate
        from services.worker.token_tracker import add_embedding_usage
        add_embedding_usage(total_tokens)
        
        return [d.embedding for d in response.data]
    except Exception as e:
        logger.error(f"Error calling OpenAI Embedding: {e}")
        return [[] for _ in texts]

async def cohere_rerank_func(query: str, documents: List[str], top_k: int = 10, **kwargs) -> List[int]:
    """
    Rerank documents using Cohere's rerank API.
    Returns a list of indices representing the reordered documents.
    """
    import cohere
    from services.worker.config import COHERE_API_KEY

    # Handle top_n vs top_k (LightRAG compatibility)
    limit = kwargs.get("top_n", top_k)
    
    if not COHERE_API_KEY:
        logger.warning("COHERE_API_KEY not configured, skipping rerank")
        # Return original order
        return list(range(len(documents)))
    
    try:
        client = cohere.AsyncClient(api_key=COHERE_API_KEY)
        result = await client.rerank(
            model="rerank-multilingual-v3.0",  # Multilingual support for Spanish and other languages
            query=query,
            documents=documents,
            top_n=min(limit, len(documents))
        )
        # Return indices in the reranked order
        return [r.index for r in result.results]
    except Exception as e:
        logger.error(f"Error calling Cohere Rerank: {e}")
        # Return original order on error
        return list(range(len(documents)))

def initialize_rag_anything():
    global rag_anything_instance
    
    if LLM_PROVIDER == "local":
        try:
            from lightrag.prompt import PROMPTS
            logger.info("Aplicando prompts optimizados para LLM Local...")
            PROMPTS.update(CUSTOM_PROMPTS)
        except ImportError:
            logger.warning("No se pudo importar lightrag.prompt para actualizar prompts.")

    if rag_anything_instance is None:
        logger.info("Inicializando RAG-Anything...")
        try:
            config = RAGAnythingConfig(
                working_dir=WORKING_DIR,
                parser=PARSER,
                enable_image_processing=ENABLE_IMAGE_PROCESSING,
                enable_table_processing=ENABLE_TABLE_PROCESSING,
                enable_equation_processing=ENABLE_EQUATION_PROCESSING,
                include_captions=INCLUDE_CAPTIONS,
                context_filter_content_types=CONTEXT_FILTER_CONTENT_TYPES,
            )

            lightrag_kwargs = build_lightrag_kwargs()
            # INCREASE TIMEOUT FOR LOCAL LLM (Qwen)
            # Fixes: Worker execution timeout after 360s
            logger.info("Configuring Extended Timeout for LightRAG (20 min)...")
            if "addon_params" not in lightrag_kwargs:
                lightrag_kwargs["addon_params"] = {}
            lightrag_kwargs["addon_params"]["timeout"] = 1200

            if LLM_PROVIDER == "local":
                selected_llm_func = local_llm_model_func
                logger.info("LLM provider configurado como LOCAL", extra={"model": LOCAL_LLM_MODEL})
            else:
                selected_llm_func = openai_llm_model_func
                logger.info("LLM provider configurado como OPENAI", extra={"model": LLM_PROVIDER})

            rag_anything_instance = RAGAnything(
                config=config,
                llm_model_func=selected_llm_func,
                embedding_func=EmbeddingFunc(
                    embedding_dim=EMBEDDING_DIM,
                    func=openai_embedding_func,
                ),
                lightrag_kwargs=lightrag_kwargs
            )
            logger.info("RAG-Anything inicializado correctamente.")
        except Exception as e:
            logger.error(f"Error al inicializar RAG-Anything: {e}")
            rag_anything_instance = None

@with_backoff
async def process_document_with_rag(document_data):
    """
    Procesa un documento con RAG-Anything.
    """
    MAX_RETRIES = 3
    
    if rag_anything_instance is None:
        # Try to re-initialize
        initialize_rag_anything()
        if rag_anything_instance is None:
             raise RuntimeError("RAG-Anything no está inicializado.")

    doc_id = document_data['doc_id']
    file_path = document_data['digital_object_path']
    retry_count = document_data.get('retry_count', 0)
    
    stage = "initialization"
    start_time = time.time()
    
    # Import locally to avoid circular imports or early init issues
    from services.worker.token_tracker import reset_counter, get_counter, persist_to_db
    reset_counter()
    
    logger.info(f"Iniciando procesamiento RAG", extra={"doc_id": doc_id, "retry": retry_count + 1})
    
    try:
        # Stage 1: Path resolution
        stage = "path_resolution"
        full_path_in_container = resolve_document_path(file_path)
        
        # Stage 2: Metadata preparation
        stage = "metadata_preparation"
        rag_metadata = {k: v for k, v in document_data.items() if k not in ['doc_id', 'digital_object_path', 'retry_count']}
        rag_metadata['source_doc_id'] = str(doc_id)
        
        for key, value in rag_metadata.items():
            if not isinstance(value, (str, int, float, bool, list, dict, type(None))):
                rag_metadata[key] = str(value)
        
        # Stage 3: RAG processing
        stage = "rag_processing"
        await rag_anything_instance.process_document_complete(
            file_path=full_path_in_container,
            doc_id=str(doc_id),
            metadata=rag_metadata,
            device="auto", # Usar detección automática (GPU si disponible)
            table=True,    # Habilita tablas
            formula=True   # Habilita ecuaciones
        )
        
        # Success
        total_time = time.time() - start_time
        logger.info(f"Procesamiento completado", extra={"doc_id": doc_id, "duration": total_time})
        
        # Telemetry
        try:
            counter = get_counter()
            token_data = counter.to_dict()
            
            model_display = LOCAL_LLM_MODEL if LLM_PROVIDER == "local" else LLM_MODEL
            persist_to_db(
                service_name="worker",
                model_name=model_display,
                operation_type="rag_ingestion",
                doc_id=str(doc_id),
                cost_estimated=0.0
            )
            logger.info("Telemetría guardada", extra={"doc_id": doc_id, "tokens": token_data})
        except Exception as tel_error:
            logger.warning(f"No se pudo guardar telemetría: {tel_error}", extra={"doc_id": doc_id})
        
        # Skipped content tracking
        skipped_content = []
        if not ENABLE_TABLE_PROCESSING:
            skipped_content.append("tables")
        if not ENABLE_IMAGE_PROCESSING:
            skipped_content.append("images")
        
        if skipped_content:
            note = f"\n[PARTIAL_INGESTION] Skipped content: {', '.join(skipped_content)}. Requires post-processing."
            try:
                with get_db_connection() as conn, conn.cursor() as cur:
                    cur.execute("UPDATE documents SET curator_notes = COALESCE(curator_notes, '') || %s WHERE doc_id = %s", (note, str(doc_id)))
                    conn.commit()
            except Exception as e:
                logger.warning(f"Could not update curator_notes: {e}", extra={"doc_id": doc_id})

        update_rag_ingestion_status(doc_id)
        clear_processing_error(doc_id)
        
    except Exception as e:
        error_msg = f"[Stage: {stage}] {str(e)}"
        logger.error(f"Error durante procesamiento", extra={"doc_id": doc_id, "error": error_msg}, exc_info=True)
        
        new_retry_count = record_processing_error(doc_id, error_msg)
        
        if new_retry_count >= MAX_RETRIES:
            rejection_reason = f"Máximo de reintentos ({MAX_RETRIES}) excedido. Último error: {error_msg}"
            mark_document_rejected(doc_id, rejection_reason)
            # Do not re-raise if we rejected it, to stop retries
        else:
            # Re-raise to trigger tenacity retry if it's a recoverable error
            # For now we just re-raise everything as we don't have fine-grained classification yet
            raise e
