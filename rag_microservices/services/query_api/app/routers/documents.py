import json
import psycopg2.extras
from fastapi import APIRouter, Depends, HTTPException

from ..core.database import get_db_connection
from ..auth import get_current_user, get_optional_user, require_admin
from services.common.similarity_utils import get_similar_documents

router = APIRouter(prefix="/documents", tags=["documents"])

@router.get("")
async def get_documents(curation_status: str = None, current_user: dict = Depends(get_optional_user)):
    """Get all documents, optionally filtered by status."""
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            if curation_status:
                cur.execute("""
                    SELECT doc_id, title, corporate_author, individual_authors, 
                           publication_year, summary_abstract, keywords_ocde, curation_status,
                           original_url, created_at, updated_at, curator_notes, curated_by, curated_at
                    FROM documents 
                    WHERE curation_status = %s AND deleted_at IS NULL
                    ORDER BY created_at DESC
                """, (curation_status,))
            else:
                cur.execute("""
                    SELECT doc_id, title, corporate_author, individual_authors, 
                           publication_year, summary_abstract, keywords_ocde, curation_status,
                           original_url, created_at, updated_at, curator_notes, curated_by, curated_at
                    FROM documents
                    WHERE deleted_at IS NULL
                    ORDER BY created_at DESC
                """)
            
            results = cur.fetchall()
            
            return [
                {
                    "doc_id": row[0],
                    "title": row[1],
                    "corporate_author": row[2],
                    "individual_authors": row[3] or [],
                    "publication_year": row[4],
                    "summary_abstract": row[5],
                    "keywords_ocde": row[6] or [],
                    "curation_status": row[7],
                    "original_url": row[8],
                    "created_at": row[9].isoformat() if row[9] else None,
                    "updated_at": row[10].isoformat() if row[10] else None,
                    "curator_notes": row[11],
                    "curated_by": row[12],
                    "curated_at": row[13].isoformat() if row[13] else None,
                }
                for row in results
            ]
    finally:
        conn.close()


@router.get("/search")
async def search_documents(
    title: str = None,
    author: str = None,
    year_from: int = None,
    year_to: int = None,
    keywords: str = None,  # Comma-separated
    status: str = None,
    page: int = 1,
    per_page: int = 20,
    current_user: dict = Depends(get_optional_user)
):
    """
    Advanced search for documents with multiple filter options.
    """
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            # Build WHERE clauses dynamically
            where_clauses = []
            params = []
            
            if title:
                where_clauses.append("title ILIKE %s")
                params.append(f"%{title}%")
            
            if author:
                where_clauses.append("(corporate_author ILIKE %s OR CAST(individual_authors AS TEXT) ILIKE %s)")
                params.append(f"%{author}%")
                params.append(f"%{author}%")
            
            if year_from:
                where_clauses.append("publication_year >= %s")
                params.append(year_from)
            
            if year_to:
                where_clauses.append("publication_year <= %s")
                params.append(year_to)
            
            if keywords:
                keyword_list = [kw.strip() for kw in keywords.split(",")]
                keyword_conditions = []
                for kw in keyword_list:
                    keyword_conditions.append("CAST(keywords_ocde AS TEXT) ILIKE %s")
                    params.append(f"%{kw}%")
                where_clauses.append("(" + " OR ".join(keyword_conditions) + ")")
            
            if status:
                where_clauses.append("curation_status = %s")
                params.append(status)
            
            # Always exclude soft-deleted documents
            where_clauses.append("deleted_at IS NULL")
            
            # Build query
            where_sql = " AND ".join(where_clauses) if where_clauses else "TRUE"
            
            # Count total
            count_sql = f"SELECT COUNT(*) FROM documents WHERE {where_sql}"
            cur.execute(count_sql, params)
            total = cur.fetchone()[0]
            
            # Get paginated results
            offset = (page - 1) * per_page
            search_sql = f"""
                SELECT doc_id, title, corporate_author, individual_authors, 
                       publication_year, summary_abstract, keywords_ocde, 
                       curation_status, digital_object_path, created_at, 
                       updated_at, curator_notes, curated_by, curated_at
                FROM documents 
                WHERE {where_sql}
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
            """
            params.extend([per_page, offset])
            cur.execute(search_sql, params)
            rows = cur.fetchall()
            
            # Convert datetime objects to ISO format for JSON serialization
            formatted_rows = []
            for row in rows:
                row_dict = dict(row)
                if row_dict.get("created_at"):
                    row_dict["created_at"] = row_dict["created_at"].isoformat()
                if row_dict.get("updated_at"):
                    row_dict["updated_at"] = row_dict["updated_at"].isoformat()
                if row_dict.get("curated_at"):
                    row_dict["curated_at"] = row_dict["curated_at"].isoformat()
                formatted_rows.append(row_dict)

            return {
                "results": formatted_rows,
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": (total + per_page - 1) // per_page
            }
    finally:
        conn.close()


@router.patch("/{doc_id}/status")
async def update_document_status(doc_id: str, payload: dict, current_user: dict = Depends(require_admin)):
    """Update document curation status."""
    curation_status = payload.get("curation_status")
    curator_notes = payload.get("curator_notes")
    
    if not curation_status:
        raise HTTPException(status_code=400, detail="curation_status is required")
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Get current status
            cur.execute("SELECT curation_status FROM documents WHERE doc_id = %s", (doc_id,))
            result = cur.fetchone()
            if not result:
                raise HTTPException(status_code=404, detail="Document not found")
            
            previous_status = result[0]
            
            # Update document
            cur.execute("""
                UPDATE documents 
                SET curation_status = %s, 
                    curator_notes = COALESCE(%s, curator_notes),
                    curated_by = 'admin',
                    curated_at = NOW()
                WHERE doc_id = %s
            """, (curation_status, curator_notes, doc_id))
            
            # Log decision
            cur.execute("""
                INSERT INTO curator_decisions 
                (doc_id, previous_status, new_status, curator_identifier, notes)
                VALUES (%s, %s, %s, %s, %s)
            """, (doc_id, previous_status, curation_status, 'admin', curator_notes))
            
            conn.commit()
            
            return {"message": "Document status updated", "doc_id": doc_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@router.get("/{doc_id}")
async def get_document_details(doc_id: str, current_user: dict = Depends(get_optional_user)):
    """Get full details of a single document."""
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("""
                SELECT doc_id, title, corporate_author, individual_authors, 
                       publication_year, publication_date, source_type,
                       journal_name, journal_volume, journal_issue, journal_pages,
                       page_count, original_url, language, summary_abstract, 
                       keywords_ocde, thematic_clusters, ingest_source, 
                       ingest_timestamp, curation_status, curator_notes, 
                       curated_by, curated_at, digital_object_path, 
                       rag_ingested_at, created_at, updated_at
                FROM documents 
                WHERE doc_id = %s
            """, (doc_id,))
            
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Document not found")
            
            # Convert to dict and format dates
            doc = dict(row)
            for date_field in ['publication_date', 'ingest_timestamp', 'curated_at', 
                             'rag_ingested_at', 'created_at', 'updated_at']:
                if doc.get(date_field):
                    doc[date_field] = doc[date_field].isoformat()
            
            return doc
    finally:
        conn.close()


@router.get("/{doc_id}/similar")
async def get_similar_documents_endpoint(doc_id: str, limit: int = 5, current_user: dict = Depends(get_optional_user)):
    """
    Find documents similar to the given document based on keyword overlap.
    """
    conn = get_db_connection()
    try:
        similar_docs = get_similar_documents(conn, doc_id, limit)
        
        return {
            "source_doc_id": doc_id,
            "similar_documents": similar_docs,
            "count": len(similar_docs)
        }
    finally:
        conn.close()


@router.patch("/{doc_id}/metadata")
async def update_document_metadata(doc_id: str, payload: dict, current_user: dict = Depends(require_admin)):
    """
    Update document metadata.
    """
    editor_name = payload.get("editor_name")
    edit_reason = payload.get("edit_reason")
    
    if not editor_name or not edit_reason:
        raise HTTPException(
            status_code=400, 
            detail="editor_name and edit_reason are required"
        )
    
    # Define editable fields
    editable_fields = {
        "title", "corporate_author", "individual_authors",
        "publication_year", "summary_abstract", "keywords_ocde",
        "thematic_clusters", "original_url", "curator_notes"
    }
    
    # Extract only editable fields from payload
    updates = {k: v for k, v in payload.items() if k in editable_fields}
    
    if not updates:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    # Validate title if being updated
    if "title" in updates and not updates["title"]:
        raise HTTPException(status_code=400, detail="Title cannot be empty")
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Build UPDATE query dynamically
            set_clauses = []
            values = []
            
            for field, value in updates.items():
                set_clauses.append(f"{field} = %s")
                # Convert lists to JSONB for array fields
                if field in ["individual_authors", "keywords_ocde", "thematic_clusters"]:
                    values.append(json.dumps(value) if value else None)
                else:
                    values.append(value)
            
            # Add updated_at timestamp
            set_clauses.append("updated_at = NOW()")
            
            # Build and execute query
            sql = f"""
                UPDATE documents 
                SET {', '.join(set_clauses)}
                WHERE doc_id = %s AND deleted_at IS NULL
                RETURNING doc_id
            """
            values.append(doc_id)
            
            cur.execute(sql, values)
            result = cur.fetchone()
            
            if not result:
                raise HTTPException(
                    status_code=404, 
                    detail="Document not found or already deleted"
                )
            
            conn.commit()
            
            return {
                "message": "Document metadata updated",
                "doc_id": doc_id,
                "updated_fields": list(updates.keys()),
                "editor": editor_name,
                "reason": edit_reason
            }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@router.delete("/{doc_id}")
async def delete_document(doc_id: str, payload: dict, current_user: dict = Depends(require_admin)):
    """
    Soft delete a document.
    """
    deleted_by = payload.get("deleted_by")
    delete_reason = payload.get("delete_reason")
    
    if not deleted_by or not delete_reason:
        raise HTTPException(
            status_code=400,
            detail="deleted_by and delete_reason are required"
        )
    
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            # Check if document exists and is not already deleted
            cur.execute(
                "SELECT doc_id, title FROM documents WHERE doc_id = %s AND deleted_at IS NULL",
                (doc_id,)
            )
            doc = cur.fetchone()
            
            if not doc:
                raise HTTPException(
                    status_code=404,
                    detail="Document not found or already deleted"
                )
            
            # Mark as deleted
            cur.execute("""
                UPDATE documents 
                SET deleted_at = NOW(),
                    curator_notes = COALESCE(curator_notes, '') || 
                                   E'\n[DELETED] By: ' || %s || 
                                   E'\nReason: ' || %s ||
                                   E'\nDate: ' || NOW()::text
                WHERE doc_id = %s
                RETURNING deleted_at
            """, (deleted_by, delete_reason, doc_id))
            
            result = cur.fetchone()
            conn.commit()
            
            return {
                "message": "Document deleted successfully",
                "doc_id": doc_id,
                "title": doc["title"],
                "deleted_at": result["deleted_at"].isoformat(),
                "deleted_by": deleted_by
            }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

# --- New Endpoints for Ingestion ---
from fastapi import UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from ..core.file_utils import save_upload_file, extract_pdf_metadata, ingest_file

class IngestRequest(BaseModel):
    temp_file_id: str
    metadata: Dict[str, Any]

@router.post("/analyze")
async def analyze_document_endpoint(file: UploadFile = File(...), current_user: dict = Depends(get_optional_user)):
    """
    Analyzes an uploaded PDF and returns extracted metadata.
    Saves file to temp storage.
    """
    try:
        temp_file_id = await save_upload_file(file)
        
        # 1. Basic Extraction (Fast)
        metadata = extract_pdf_metadata(temp_file_id)
        
        # 2. Enhanced Extraction with LLM (slower but richer)
        if metadata.get("has_text_layer"):
            try:
                from services.common.llm_utils import get_metadata_from_llm
                from pypdf import PdfReader
                
                # Extract text for LLM (first 5 pages)
                file_path = f"/app/data/temp/{temp_file_id}.pdf.tmp"
                reader = PdfReader(file_path)
                text_content = ""
                for i in range(min(5, len(reader.pages))):
                    text_content += reader.pages[i].extract_text()
                
                if text_content.strip():
                    llm_meta = get_metadata_from_llm(text_content)
                    if llm_meta:
                        # Update metadata with LLM results
                        # llm_meta is a Pydantic model (DocumentMetadata)
                        metadata.update({
                            "title": llm_meta.title or metadata["title"],
                            "corporate_author": llm_meta.corporate_author,
                            "individual_authors": llm_meta.individual_authors,
                            "publication_year": llm_meta.publication_year,
                            "summary_abstract": llm_meta.summary_abstract,
                            "keywords_ocde": llm_meta.keywords_ocde
                        })
            except Exception as e:
                # Log but continue
                print(f"LLM Enhancement failed: {e}")

        return {
            "temp_file_id": temp_file_id,
            "metadata": metadata
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ingest")
async def ingest_document_endpoint(request: IngestRequest, current_user: dict = Depends(get_optional_user)):
    """
    Finalizes ingestion: moves file to permanent storage and creates DB record.
    """
    conn = get_db_connection()
    try:
        # Move file
        final_path = ingest_file(request.temp_file_id, request.metadata)
        
        # Insert into DB
        meta = request.metadata
        
        # Ensure default author is 'Unknown' if empty or None
        corporate_author = meta.get("corporate_author")
        if not corporate_author or not str(corporate_author).strip():
             corporate_author = "Unknown"
        
        # Ensure individual_authors is a list and dump to JSON
        ind_authors = meta.get("individual_authors") or []
        if not isinstance(ind_authors, list):
            ind_authors = []
        
        # Ensure keywords is a list and dump to JSON
        keywords = meta.get("keywords_ocde") or []
        if not isinstance(keywords, list):
             keywords = []

        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO documents (
                    title, corporate_author, individual_authors, publication_year, 
                    page_count, curation_status, digital_object_path,
                    ingest_source, curator_notes, language, summary_abstract,
                    keywords_ocde, original_url
                ) VALUES (
                    %s, %s, %s, %s, 
                    %s, 'validado', %s, 
                    'manual_ui', %s, 'es', %s, 
                    %s, %s
                ) RETURNING doc_id
            """, (
                meta.get("title", "Untitled Document"),
                corporate_author,
                json.dumps(ind_authors),
                meta.get("publication_year"),
                
                meta.get("page_count", 0),
                final_path,
                
                f"Ingested by {current_user.get('username', 'user') if current_user else 'anonymous'}",
                meta.get("summary_abstract", ""),
                
                json.dumps(keywords),
                meta.get("original_url", "")
            ))
            
            doc_id = cur.fetchone()[0]
            conn.commit()
            
            return {"message": "Ingestion started", "doc_id": str(doc_id)}
            
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()
