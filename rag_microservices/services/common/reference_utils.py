import os
import re
from typing import List, Dict, Any

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "dbname": os.getenv("POSTGRES_DB", "ragdb"),
    "user": os.getenv("POSTGRES_USER", "ragadmin"),
    "password": os.getenv("POSTGRES_PASSWORD", "ragpassword"),
    "host": os.getenv("POSTGRES_HOST", os.getenv("DB_HOST", "postgres")),
    "port": int(os.getenv("POSTGRES_PORT", os.getenv("DB_PORT", "5432"))),
}


def _get_connection():
    return psycopg2.connect(cursor_factory=RealDictCursor, **DB_CONFIG)


def _clean_keywords(text: str) -> List[str]:
    tokens = re.findall(r"[\wáéíóúñÁÉÍÓÚÑ]+", (text or "").lower())
    keywords = [t for t in tokens if len(t) >= 4]
    seen = []
    for kw in keywords:
        if kw not in seen:
            seen.append(kw)
    return seen[:6]


def _build_apa_entry(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Build APA reference as dict matching frontend Reference interface."""
    title = doc.get("title") or "Título no disponible"
    year = doc.get("publication_year") or "s.f."
    corporate = doc.get("corporate_author")
    individual = doc.get("individual_authors")
    authors = None
    if corporate:
        authors = corporate
    elif isinstance(individual, list) and individual:
        authors = ", ".join(individual[:3]) + (" et al." if len(individual) > 3 else "")
    if not authors:
        authors = "Autor desconocido"
    
    citation = f"{authors}. ({year}). {title}."
    
    return {
        "doc_id": doc.get("doc_id"),
        "title": title,
        "citation": citation,
        "abstract": doc.get("summary_abstract"),
        "url": doc.get("original_url"),  # URL original del documento
        "relevance_score": 1.0  # Default score, could be enhanced later
    }


def build_references(question: str, history: List[Dict[str, str]] | None = None, limit: int = 3) -> List[Dict[str, Any]]:
    """Busca documentos ingresados y genera referencias APA como objetos."""
    context_text = question or ""
    if history:
        context_text = " ".join([entry.get("question", "") for entry in history] + [question])
    keywords = _clean_keywords(context_text)

    # Estrategia: Buscar con keywords, si no hay coincidencias, retornar últimos docs
    sql = """
        SELECT doc_id, title, corporate_author, individual_authors, publication_year,
               summary_abstract, original_url
        FROM documents
        WHERE rag_ingested_at IS NOT NULL AND deleted_at IS NULL
    """
    params: List[Any] = []
    
    # Intentar búsqueda con keywords primero
    if keywords:
        clauses = []
        for kw in keywords:
            clauses.append("(title ILIKE %s OR CAST(keywords_ocde AS TEXT) ILIKE %s)")
            params.append(f"%{kw}%")
            params.append(f"%{kw}%")
        sql_with_keywords = sql + " AND (" + " OR ".join(clauses) + ")"
        sql_with_keywords += " ORDER BY rag_ingested_at DESC LIMIT %s"
        params.append(limit)
        
        with _get_connection() as conn, conn.cursor() as cur:
            cur.execute(sql_with_keywords, params)
            rows = cur.fetchall()
            
            if rows:
                # Encontró coincidencias con keywords
                references = [_build_apa_entry(doc) for doc in rows]
                return references

    # Fallback: Retornar últimos N documentos procesados
    with _get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT doc_id, title, corporate_author, individual_authors, publication_year, "
            "summary_abstract, original_url "
            "FROM documents WHERE rag_ingested_at IS NOT NULL AND deleted_at IS NULL ORDER BY rag_ingested_at DESC LIMIT %s",
            (limit,),
        )
        rows = cur.fetchall()

    references = [_build_apa_entry(doc) for doc in rows]
    return references
