import os
import shutil
import json
import uuid
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pypdf import PdfReader

from ..schemas import IngestRequest
from ..auth import require_admin
from services.common.llm_utils import get_metadata_from_llm

router = APIRouter(prefix="/documents", tags=["ingestion"])

@router.post("/analyze")
async def analyze_document(file: UploadFile = File(...), current_user: dict = Depends(require_admin)):
    """
    Uploads a PDF, extracts metadata using LLM (simulated or direct call), 
    and returns the extracted metadata for user review.
    Does NOT save to DB yet.
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # 1. Save to temp location
    temp_id = str(uuid.uuid4())
    temp_filename = f"{temp_id}.pdf"
    temp_path = os.path.join("/app/watch", temp_filename) # Using watch folder but with unique ID to avoid premature ingestion?
    # Actually, if we put it in watch folder, ingestion service might pick it up.
    # We should use a separate temp folder or a naming convention that ingestion service ignores.
    # Let's use a .tmp extension which ingestion service ignores (it looks for .pdf)
    temp_path_safe = temp_path + ".tmp"

    try:
        with open(temp_path_safe, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # 2. Extract Text from PDF
        try:
            reader = PdfReader(temp_path_safe)
            text_content = ""
            for i in range(min(len(reader.pages), 3)): # First 3 pages
                text_content += reader.pages[i].extract_text() + "\n\n"
        except Exception as e:
            logging.error(f"Error extracting text from PDF: {e}")
            text_content = ""

        # 3. Extract Metadata using LLM
        if text_content:
            extracted_metadata = get_metadata_from_llm(text_content)
        else:
            extracted_metadata = None

        if not extracted_metadata:
            # Fallback if LLM fails
            extracted_metadata = {
                "title": file.filename.replace('.pdf', '').replace('_', ' ').title(),
                "corporate_author": "Unknown",
                "publication_year": datetime.now().year,
                "summary_abstract": "Could not extract metadata automatically.",
                "keywords_ocde": []
            }
        else:
            # Convert Pydantic model to dict
            extracted_metadata = extracted_metadata.dict()

        return {
            "message": "Analysis complete",
            "temp_file_id": temp_id,
            "metadata": extracted_metadata
        }

    except Exception as e:
        if os.path.exists(temp_path_safe):
            os.remove(temp_path_safe)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/ingest")
async def ingest_document(request: IngestRequest, current_user: dict = Depends(require_admin)):
    """
    Receives curated metadata and a reference to the temp file.
    Finalizes the ingestion by renaming the file and creating the sidecar metadata.
    """
    temp_filename = f"{request.temp_file_id}.pdf.tmp"
    temp_path = os.path.join("/app/watch", temp_filename)
    
    if not os.path.exists(temp_path):
        raise HTTPException(status_code=404, detail="Temporary file not found or expired")

    # 1. Create Sidecar Metadata JSON
    # Use the title from metadata as filename (sanitized) or keep UUID?
    # Keeping UUID is safer for uniqueness.
    final_filename = f"{request.metadata.title[:50].replace(' ', '_').lower()}_{request.temp_file_id[:8]}.pdf"
    # Sanitize filename
    final_filename = "".join([c for c in final_filename if c.isalnum() or c in ('._-')])
    
    final_pdf_path = os.path.join("/app/watch", final_filename)
    final_meta_path = final_pdf_path + ".meta.json"

    try:
        # Transform metadata to match ingestion_service's DocumentMetadata schema
        sidecar_metadata = {
            "title": request.metadata.title or "Untitled",
            "corporate_author": request.metadata.corporate_author,
            "individual_authors": [],  # Not collected in upload flow
            "publication_year": request.metadata.publication_year,
            "summary_abstract": request.metadata.summary_abstract or "No abstract provided",
            "keywords_ocde": request.metadata.keywords_ocde or []
        }
        
        # Write metadata sidecar
        with open(final_meta_path, "w", encoding="utf-8") as f:
            json.dump(sidecar_metadata, f, ensure_ascii=False, indent=2)
            
        # Rename/Move PDF to trigger ingestion
        # Important: Write metadata FIRST, then move PDF so ingestion service finds metadata
        shutil.move(temp_path, final_pdf_path)
        
        return {
            "message": "Document queued for ingestion",
            "filename": final_filename,
            "status": "processing"
        }

    except Exception as e:
        # Cleanup on error
        if os.path.exists(final_meta_path):
            os.remove(final_meta_path)
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")
