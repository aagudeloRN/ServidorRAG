from datetime import datetime
from typing import List, Optional
from fastapi import Depends, FastAPI, HTTPException, Header, status
from fastapi.middleware.cors import CORSMiddleware
from psycopg2 import sql

from .config import get_settings
from .db import get_connection
from .schemas import (
    CuratorDecision,
    DecisionPayload,
    DocumentDetail,
    DocumentSummary,
    ReopenPayload,
)

settings = get_settings()
TOKEN_MAP = {}
if settings.CURATION_API_KEYS:
    for pair in settings.CURATION_API_KEYS.split(","):
        pair = pair.strip()
        if not pair or ":" not in pair:
            continue
        user, token = pair.split(":", 1)
        TOKEN_MAP[token.strip()] = user.strip()

app = FastAPI(title="Curaduría HITL API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def require_token(x_api_key: Optional[str] = Header(None)) -> str:
    if TOKEN_MAP:
        if not x_api_key or x_api_key not in TOKEN_MAP:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API token")
        return TOKEN_MAP[x_api_key]
    expected = settings.CURATION_API_TOKEN
    if expected:
        if x_api_key != expected:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API token")
        return "curator"
    return "anonymous"


@app.get("/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@app.get("/documents", response_model=List[DocumentSummary])
def list_documents(status_filter: str = "en_revision", limit: int = 50, _: str = Depends(require_token)):
    allowed_status = {"pendiente", "en_revision", "validado", "rechazado"}
    if status_filter not in allowed_status:
        raise HTTPException(status_code=400, detail="Estado no válido")

    query = """
        SELECT doc_id, title, curation_status, ingest_timestamp,
               curated_by, curated_at, rag_ingested_at
        FROM documents
        WHERE curation_status = %s
        ORDER BY ingest_timestamp ASC
        LIMIT %s;
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(query, (status_filter, limit))
        rows = cur.fetchall()
    return rows


def _fetch_document(doc_id: str) -> Optional[dict]:
    query = """
        SELECT *
        FROM documents
        WHERE doc_id = %s;
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(query, (doc_id,))
        return cur.fetchone()


def _fetch_decisions(doc_id: str) -> List[CuratorDecision]:
    query = """
        SELECT decision_id, previous_status, new_status,
               curator_identifier, notes, created_at
        FROM curator_decisions
        WHERE doc_id = %s
        ORDER BY created_at DESC;
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(query, (doc_id,))
        rows = cur.fetchall()
    return [CuratorDecision(**row) for row in rows]


@app.get("/documents/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: str, _: str = Depends(require_token)):
    doc = _fetch_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    decisions = _fetch_decisions(doc_id)
    doc["decisions"] = decisions
    return DocumentDetail(**doc)


def _apply_decision(doc: dict, doc_id: str, new_status: str, notes: Optional[str], curator_identifier: str):
    previous_status = doc["curation_status"]

    decision_insert = """
        INSERT INTO curator_decisions (
            doc_id, previous_status, new_status, curator_identifier, notes
        ) VALUES (%s, %s, %s, %s, %s);
    """

    update_statement = """
        UPDATE documents
        SET curation_status = %s,
            curator_notes = %s,
            curated_by = %s,
            curated_at = NOW()
        WHERE doc_id = %s;
    """

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            decision_insert,
            (doc_id, previous_status, new_status, curator_identifier, notes),
        )
        combined_notes = notes or doc.get("curator_notes")
        cur.execute(
            update_statement,
            (new_status, combined_notes, curator_identifier, doc_id),
        )
        conn.commit()

    return {
        "doc_id": doc_id,
        "previous_status": previous_status,
        "new_status": new_status,
        "curator": curator_identifier,
        "notes": notes,
    }


@app.post("/documents/{doc_id}/decision")
def decide_document(doc_id: str, payload: DecisionPayload, curator_id: str = Depends(require_token)):
    doc = _fetch_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento no encontrado")

    previous_status = doc["curation_status"]
    new_status = payload.status

    allowed_transitions = {
        "pendiente": {"en_revision", "validado", "rechazado"},
        "en_revision": {"validado", "rechazado"},
        "rechazado": {"en_revision", "pendiente"},
        "validado": {"en_revision", "rechazado", "validado"},
    }

    if new_status not in allowed_transitions.get(previous_status, set()):
        raise HTTPException(status_code=400, detail=f"Transición {previous_status} -> {new_status} no permitida")

    curator_identifier = payload.curator or curator_id
    return _apply_decision(doc, doc_id, new_status, payload.notes, curator_identifier)


@app.post("/documents/{doc_id}/reopen")
def reopen_document(doc_id: str, payload: ReopenPayload, curator_id: str = Depends(require_token)):
    doc = _fetch_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    if doc["curation_status"] == "en_revision":
        raise HTTPException(status_code=400, detail="El documento ya está en revisión")
    return _apply_decision(doc, doc_id, "en_revision", payload.notes, curator_id)
