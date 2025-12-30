#!/usr/bin/env python
"""
Ejecutor de consultas RAG sobre los contenidos ya ingeridos en LightRAG.

Se apoya en la misma configuración del worker y obliga a las respuestas a incluir
referencias APA usando los metadatos disponibles.
"""

import argparse
import asyncio
import os
import sys
import json
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from raganything import RAGAnything, RAGAnythingConfig
from lightrag.utils import EmbeddingFunc

# Asegurar que las variables de entorno estén cargadas y que el paquete `services` sea importable
BASE_DIR = Path(__file__).resolve().parents[1]
HISTORY_DIR = Path.home() / ".rag_conversations"
load_dotenv(BASE_DIR / ".env")
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.worker.main import (  # noqa: E402
    build_lightrag_kwargs,
    EMBEDDING_DIM,
    openai_embedding_func,
    openai_llm_model_func,
    local_llm_model_func,
)
from services.common.reference_utils import build_references  # noqa: E402

# Configuración APA por defecto
APA_INSTRUCTIONS = """
Responde en español y limita la respuesta a máximo cinco párrafos resumidos.
Incluye al final una sección titulada "Citas APA" con una lista numerada.
Cada cita debe seguir este formato:
Autor(es). (Año). Título. Editorial o fuente. doi/url. doc_id=<ID>.
Si falta algún dato indica "Datos incompletos".
No inventes información que no provenga de los fragmentos recuperados.
""".strip()


def _get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host=os.getenv("DB_HOST", "postgres"),
        port=os.getenv("DB_PORT", "5432"),
    )


def list_documents(limit: int = 10):
    query = """
        SELECT doc_id, title, curation_status, rag_ingested_at
        FROM documents
        ORDER BY ingest_timestamp DESC
        LIMIT %s;
    """
    with _get_db_connection() as conn, conn.cursor() as cur:
        cur.execute(query, (limit,))
        rows = cur.fetchall()
    print(f"{'doc_id':36}  {'status':12}  {'rag_ingested_at':25}  title")
    for doc_id, title, status, ingested_at in rows:
        print(
            f"{doc_id}  {status:<12}  "
            f"{(ingested_at.isoformat() if ingested_at else '-'):25}  {title}"
        )


def _select_llm_func():
    provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
    if provider == "local":
        return local_llm_model_func
    return openai_llm_model_func


def build_rag_instance() -> RAGAnything:
    config = RAGAnythingConfig()
    lightrag_kwargs = build_lightrag_kwargs()
    embedding_wrapper = EmbeddingFunc(
        embedding_dim=EMBEDDING_DIM,
        func=openai_embedding_func,
    )
    return RAGAnything(
        config=config,
        llm_model_func=_select_llm_func(),
        embedding_func=embedding_wrapper,
        lightrag_kwargs=lightrag_kwargs,
    )


async def execute_query(
    question: str,
    mode: str,
    disable_apa_hint: bool,
    chunk_top_k: int,
    enable_rerank: bool,
) -> str:
    rag = build_rag_instance()
    init_result = await rag._ensure_lightrag_initialized()
    if not init_result.get("success"):
        raise RuntimeError(
            f"No fue posible inicializar LightRAG: {init_result.get('error')}"
        )
    query_text = question if disable_apa_hint else f"{question}\n\n{APA_INSTRUCTIONS}"
    return await rag.aquery(
        query_text,
        mode=mode,
        chunk_top_k=chunk_top_k,
        enable_rerank=enable_rerank,
        max_total_tokens=6000,
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Ejecuta consultas RAG usando LightRAG + RAG-Anything"
    )
    parser.add_argument(
        "--question",
        "-q",
        help="Pregunta a realizar. Si se omite se solicita por stdin.",
    )
    parser.add_argument(
        "--mode",
        choices=["local", "global", "hybrid", "mix", "naive", "bypass"],
        default="hybrid",
        help="Modo de consulta LightRAG (default: hybrid).",
    )
    parser.add_argument(
        "--no-apa",
        action="store_true",
        help="No añade el recordatorio de formatear la respuesta con citas APA.",
    )
    parser.add_argument(
        "--list-docs",
        action="store_true",
        help="Lista los últimos documentos disponibles y termina.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Número de documentos a listar con --list-docs (default: 10).",
    )
    parser.add_argument(
        "--chunk-top-k",
        type=int,
        default=15,
        help="Máximo de chunks textuales que se incluirán en la respuesta (default: 15).",
    )
    parser.add_argument(
        "--disable-rerank",
        action="store_true",
        help="Desactiva el rerank interno de LightRAG para reducir tokens.",
    )
    parser.add_argument(
        "--provider",
        choices=["auto", "openai", "local"],
        default="auto",
        help="Sobrescribe LLM_PROVIDER para la consulta actual.",
    )
    parser.add_argument(
        "--conversation-id",
        help="Identificador para mantener contexto conversacional (almacenado localmente).",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if args.list_docs:
        list_documents(limit=args.limit)
        return

    if args.provider != "auto":
        os.environ["LLM_PROVIDER"] = args.provider

    question = args.question or input("Pregunta: ").strip()
    if not question:
        raise SystemExit("Se requiere una pregunta para ejecutar la consulta.")

    history = []
    history_text = ""
    if args.conversation_id:
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        history_file = HISTORY_DIR / f"{args.conversation_id}.json"
        if history_file.exists():
            history = json.loads(history_file.read_text())
        if history:
            history_snippets = [
                f"Pregunta: {entry['question']}\nRespuesta: {entry['answer']}"
                for entry in history[-5:]
            ]
            history_text = (
                "Contexto conversacional previo:\n"
                + "\n\n".join(history_snippets)
                + "\n\nNueva pregunta: "
                + question
            )
    effective_question = history_text or question

    raw_result = asyncio.run(
        execute_query(
            effective_question,
            mode=args.mode,
            disable_apa_hint=args.no_apa,
            chunk_top_k=args.chunk_top_k,
            enable_rerank=not args.disable_rerank,
        )
    )
    try:
        payload = json.loads(raw_result)
    except json.JSONDecodeError:
        payload = {"response": raw_result}

    payload["references"] = build_references(question, history=history)
    print("\n=== RESPUESTA ===")
    print(json.dumps(payload, ensure_ascii=False, indent=4))

    if args.conversation_id:
        history.append({"question": question, "answer": payload.get("response") or payload.get("answer")})
        history_file = HISTORY_DIR / f"{args.conversation_id}.json"
        history_file.write_text(json.dumps(history, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
