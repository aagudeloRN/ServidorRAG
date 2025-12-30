import psycopg2
import time
from services.worker.config import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT
from services.worker.utils.logger import logger

def get_db_connection():
    """Establece y devuelve una conexión a la base de datos."""
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    return conn

def get_validated_documents():
    """
    Consulta la base de datos para obtener documentos con curation_status = 'validado'
    que aún no han sido procesados por RAG-Anything, incluyendo todos sus metadatos.
    """
    sql = """
        SELECT 
            doc_id, title, corporate_author, individual_authors, publication_year, 
            publication_date, source_type, journal_name, journal_volume, journal_issue, 
            journal_pages, page_count, original_url, language, summary_abstract, 
            keywords_ocde, thematic_clusters, ingest_source, ingest_timestamp, 
            curation_status, curator_notes, digital_object_path
        FROM documents
        WHERE curation_status = 'validado' AND rag_ingested_at IS NULL;
    """
    documents = []
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                column_names = [desc[0] for desc in cur.description]
                for row in cur.fetchall():
                    documents.append(dict(zip(column_names, row)))
        return documents
    except Exception as e:
        logger.error(f"Error al obtener documentos validados de la base de datos: {e}")
        return []

def update_rag_ingestion_status(doc_id):
    """Actualiza el estado de ingestión RAG para un documento."""
    sql = """
        UPDATE documents
        SET rag_ingested_at = NOW()
        WHERE doc_id = %s;
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (str(doc_id),))
                conn.commit()
        logger.info(f"Estado de ingestión RAG actualizado", extra={"doc_id": doc_id})
    except Exception as e:
        logger.error(f"Error al actualizar el estado de ingestión RAG: {e}", extra={"doc_id": doc_id})

def record_processing_error(doc_id, message: str):
    """Records processing error and increments retry count."""
    sql = """
        UPDATE documents
        SET last_error = %s,
            last_error_at = NOW(),
            retry_count = COALESCE(retry_count, 0) + 1
        WHERE doc_id = %s
        RETURNING retry_count;
    """
    snippet = (message or "")[:500]
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(sql, (snippet, str(doc_id)))
            result = cur.fetchone()
            retry_count = result[0] if result else 0
            conn.commit()
            logger.warning(f"Error registrado. Reintentos: {retry_count}", extra={"doc_id": doc_id, "error": snippet})
            return retry_count
    except Exception as exc:
        logger.error("No se pudo registrar el error", extra={"doc_id": doc_id, "error": str(exc)})
        return 0

def clear_processing_error(doc_id):
    """Clears error state and resets retry count on successful processing."""
    sql = """
        UPDATE documents
        SET last_error = NULL,
            last_error_at = NULL,
            retry_count = 0
        WHERE doc_id = %s;
    """
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(sql, (str(doc_id),))
            conn.commit()
    except Exception as exc:
        logger.error("No se pudo limpiar el error", extra={"doc_id": doc_id, "error": str(exc)})

def mark_document_rejected(doc_id, reason: str):
    """Marks a document as 'rechazado' after max retries exceeded."""
    sql = """
        UPDATE documents
        SET curation_status = 'rechazado',
            curator_notes = COALESCE(curator_notes, '') || %s
        WHERE doc_id = %s;
    """
    note = f"\n[AUTO-REJECTED {time.strftime('%Y-%m-%d %H:%M:%S')}] {reason}"
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(sql, (note, str(doc_id)))
            conn.commit()
            logger.error(f"Documento marcado como 'rechazado'", extra={"doc_id": doc_id, "reason": reason})
    except Exception as exc:
        logger.error("No se pudo marcar como rechazado", extra={"doc_id": doc_id, "error": str(exc)})
