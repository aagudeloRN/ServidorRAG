import shutil
import uuid
import os
from pathlib import Path
from fastapi import UploadFile, HTTPException
from pypdf import PdfReader

TEMP_DIR = Path("/app/data/temp")
DOCS_DIR = Path("/app/data/documents")
WATCH_DIR = Path("/app/watch") # Folder watched by Ingestion Service

TEMP_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)
WATCH_DIR.mkdir(parents=True, exist_ok=True)

async def save_upload_file(upload_file: UploadFile) -> str:
    """
    Saves uploaded file to a temporary directory.
    Returns the unique temporary ID (filename without extension).
    """
    file_id = str(uuid.uuid4())
    filename = f"{file_id}.pdf.tmp"
    file_path = TEMP_DIR / filename
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(upload_file.file, buffer)
    finally:
        upload_file.file.close()
        
    return file_id

def extract_pdf_metadata(temp_file_id: str):
    """
    Extracts basic metadata from the temporary PDF using pypdf.
    Detects if the file is likely a scanned document (no text layer).
    """
    file_path = TEMP_DIR / f"{temp_file_id}.pdf.tmp"
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Temporary file not found")
    
    try:
        reader = PdfReader(str(file_path))
        page_count = len(reader.pages)
        info = reader.metadata or {}
        
        # Check for text layer to detect scanned documents
        text_content = ""
        # Check first 5 pages max to save time
        check_pages = min(5, page_count)
        for i in range(check_pages):
            text = reader.pages[i].extract_text()
            if text:
                text_content += text
        
        has_text_layer = len(text_content.strip()) > 50  # Arbitrary threshold
        
        metadata = {
            "title": info.get("/Title", ""),
            "corporate_author": info.get("/Author", ""),
            "publication_year": None, # Difficult to extract reliably without complex logic
            "page_count": page_count,
            "has_text_layer": has_text_layer,
            "is_scanned": not has_text_layer
        }
        
        # Try to guess date from creation date if available
        # Format usually: D:YYYYMMDDHHmmSS...
        creation_date = info.get("/CreationDate", "")
        if creation_date and len(creation_date) >= 6:
             try:
                 year_str = creation_date[2:6]
                 if year_str.isdigit():
                     metadata["publication_year"] = int(year_str)
             except:
                 pass

        return metadata

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to analyze PDF: {str(e)}")

def ingest_file(temp_file_id: str, final_metadata: dict):
    """
    Moves file from temp to final documents location and returns final path.
    Also copies to watch folder if needed, but since we insert into DB with 'validado',
    the Worker should pick it up from DB, not watch folder.
    However, if we want to support 'watch folder' style, we might put it there.
    
    For this architecture:
    1. Move to /app/data/documents/{uuid}.pdf
    2. Document inserted into DB with status 'validado'
    3. Worker polls DB.
    """
    temp_path = TEMP_DIR / f"{temp_file_id}.pdf.tmp"
    
    if not temp_path.exists():
        raise HTTPException(status_code=404, detail="Temporary file expired or not found")
    
    # Generate a final filename
    # Use UUID to avoid collisions, but keep original name if possible or just UUID
    # Best practice: UUID.pdf
    final_filename = f"{temp_file_id}.pdf" # Reusing ID for simplicity
    target_path = DOCS_DIR / final_filename
    
    # Move file
    shutil.move(str(temp_path), str(target_path))
    
    # Return the relative path or absolute path as stored in DB
    # The worker mounts ./data:/app/data, so /app/data/documents/... is valid for both
    return str(target_path)
