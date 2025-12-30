"""
MinerU External Service
FastAPI server that exposes MinerU parsing as HTTP API
"""
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
import tempfile
import subprocess
import json
from pathlib import Path
import logging
import shutil
from typing import Optional, List, Dict, Any
from pypdf import PdfReader, PdfWriter

import torch

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Path to mineru executable in virtual environment
MINERU_PATH = str(Path.home() / "mineru_env" / "bin" / "mineru")
CHUNK_SIZE = 50  # Pages per chunk

def detect_best_device() -> str:
    """Detect the best available device for processing."""
    if torch.cuda.is_available():
        logger.info(f"CUDA detected. Using GPU: {torch.cuda.get_device_name(0)}")
        return "cuda"
    elif torch.backends.mps.is_available():
        logger.info("MPS detected. Using Apple Silicon GPU.")
        return "mps"
    else:
        logger.info("No GPU detected. Using CPU.")
        return "cpu"

app = FastAPI(
    title="MinerU Parsing Service",
    description="External MinerU service for PDF parsing",
    version="1.1.0"
)

def _split_pdf(input_path: str, chunk_size: int = CHUNK_SIZE) -> List[str]:
    """Split PDF into chunks and return paths to temporary files."""
    chunk_paths = []
    try:
        reader = PdfReader(input_path)
        total_pages = len(reader.pages)
        logger.info(f"Splitting PDF with {total_pages} pages into chunks of {chunk_size}")

        for i in range(0, total_pages, chunk_size):
            writer = PdfWriter()
            end_page = min(i + chunk_size, total_pages)
            
            for page_num in range(i, end_page):
                writer.add_page(reader.pages[page_num])
            
            # Create temp file for chunk
            chunk_fd, chunk_path = tempfile.mkstemp(suffix=f"_chunk_{i}_{end_page}.pdf")
            with open(chunk_path, "wb") as f_out:
                writer.write(f_out)
            
            chunk_paths.append(chunk_path)
            logger.info(f"Created chunk {len(chunk_paths)}: {chunk_path} (Pages {i+1}-{end_page})")
            
    except Exception as e:
        logger.error(f"Error splitting PDF: {e}")
        # Clean up any created chunks
        for p in chunk_paths:
            Path(p).unlink(missing_ok=True)
        raise e
        
    return chunk_paths

def _merge_results(results: List[List[Dict[str, Any]]], chunk_offsets: List[int]) -> List[Dict[str, Any]]:
    """Merge content lists from chunks and adjust page indices."""
    merged_content = []
    
    for i, content_list in enumerate(results):
        offset = chunk_offsets[i]
        for block in content_list:
            # Adjust page index if present
            if 'page_idx' in block and isinstance(block['page_idx'], int):
                block['page_idx'] += offset
            
            if 'layout_dets' in block:
                 for det in block['layout_dets']:
                      if 'page_info' in det and 'page_no' in det['page_info']:
                           try:
                               det['page_info']['page_no'] = int(det['page_info']['page_no']) + offset
                           except:
                               pass

            merged_content.append(block)
            
    return merged_content

@app.post("/parse")
async def parse_pdf(
    file: UploadFile = File(...),
    method: str = Form("auto"),
    device: str = Form("auto"),
    table: str = Form("true"),
    formula: str = Form("true"),
    lang: Optional[str] = Form(None)
):
    """
    Parse PDF using MinerU with Partitioning Strategy
    """
    main_pdf_path = None
    chunk_paths = []
    
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        # Resolve device
        if device.lower() == "auto":
            device = detect_best_device()
            logger.info(f"Auto-detected device: {device}")
        
        # Save uploaded PDF
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_pdf:
            content = await file.read()
            tmp_pdf.write(content)
            main_pdf_path = tmp_pdf.name
        
        logger.info(f"Processing PDF: {file.filename} ({len(content)} bytes)")
        
        # Split PDF
        chunk_paths = _split_pdf(main_pdf_path, CHUNK_SIZE)
        logger.info(f"PDF split into {len(chunk_paths)} chunks")
        
        chunk_results = []
        chunk_offsets = []
        
        # Process each chunk
        for i, chunk_path in enumerate(chunk_paths):
            current_offset = i * CHUNK_SIZE
            chunk_offsets.append(current_offset)
            
            logger.info(f"--- Processing Chunk {i+1}/{len(chunk_paths)} (Offset: {current_offset}) ---")
            
            with tempfile.TemporaryDirectory() as output_dir:
                cmd = [
                    MINERU_PATH,
                    "-p", chunk_path,
                    "-o", output_dir,
                    "-m", method,
                    "-d", device
                ]
                
                if table.lower() == "false":
                    cmd.extend(["-t", "false"])
                if formula.lower() == "false":
                    cmd.extend(["-f", "false"])
                if lang:
                    cmd.extend(["-l", lang])
                
                logger.info(f"Executing MinerU on chunk: {' '.join(cmd)}")
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=1800  # 30 min per chunk
                )
                
                if result.returncode != 0:
                    error_msg = result.stderr or result.stdout
                    logger.error(f"MinerU failed on chunk {i+1}: {error_msg}")
                    raise HTTPException(
                        status_code=500, 
                        detail=f"MinerU processing failed on chunk {i+1}: {error_msg}"
                    )
                
                # Find output JSON
                json_files = list(Path(output_dir).rglob("*.json"))
                target_file = None
                for f in json_files:
                    if f.name.endswith('_content_list.json'):
                        target_file = f
                        break
                
                if not target_file and json_files:
                    target_file = json_files[0]
                
                if target_file:
                    logger.info(f"Reading chunk result from: {target_file}")
                    with open(target_file, 'r', encoding='utf-8') as f:
                        content_list = json.load(f)
                    
                    # Normalize chunk content
                    normalized = []
                    for item in content_list:
                         if isinstance(item, dict):
                            # Layout detection extraction logic
                            if 'layout_dets' in item:
                                page_no = item.get('page_info', {}).get('page_no', 0)
                                # Ensure extracted text blocks are added
                                page_text = ""
                                for det in item.get('layout_dets', []):
                                     if 'text' in det and det['text']:
                                          page_text += det['text'] + "\n"
                                
                                if page_text.strip():
                                     normalized.append({
                                          "type": "text", 
                                          "text": page_text, 
                                          "page_idx": page_no
                                     })
                                continue

                            # Standard block normalization
                            if 'type' not in item:
                                if 'text' in item: item['type'] = 'text'
                                elif 'img_path' in item: item['type'] = 'image'
                                elif 'table_body' in item: item['type'] = 'table'
                                elif 'latex' in item: item['type'] = 'equation'
                                else: item['type'] = 'unknown'
                            
                            normalized.append(item)
                    
                    chunk_results.append(normalized)
                else:
                    logger.warning(f"No JSON output for chunk {i+1}")
                    chunk_results.append([])
        
        # Merge results
        final_content_list = _merge_results(chunk_results, chunk_offsets)
        logger.info(f"Successfully fused {len(chunk_results)} chunks into {len(final_content_list)} blocks")
        
        return JSONResponse(content={
            "success": True,
            "content_list": final_content_list,
            "metadata": {
                "filename": file.filename,
                "blocks_count": len(final_content_list),
                "chunks_processed": len(chunk_paths),
                "method": method,
                "device": device
            }
        })

    except subprocess.TimeoutExpired:
        logger.error("MinerU processing timeout on chunk")
        raise HTTPException(status_code=504, detail="Processing timeout")
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        # Cleanup
        if main_pdf_path and Path(main_pdf_path).exists():
            Path(main_pdf_path).unlink(missing_ok=True)
        for p in chunk_paths:
            if Path(p).exists():
                Path(p).unlink(missing_ok=True)

@app.get("/health")
async def health_check():
    """Health check"""
    try:
        result = subprocess.run([MINERU_PATH, "--version"], capture_output=True, timeout=5)
        return {"status": "healthy", "mineru_available": result.returncode == 0}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

@app.get("/")
async def root():
    return {"service": "MinerU Service with Partitioning", "version": "1.1.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8200)
