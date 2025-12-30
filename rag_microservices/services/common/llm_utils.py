import os
import json
import time
import logging
import requests
from pydantic import ValidationError
from .schemas import DocumentMetadata
from .llm_telemetry import track_llm_usage

# Local LLM config (Qwen for metadata extraction)
LOCAL_LLM_BASE_URL = os.getenv("LOCAL_LLM_BASE_URL", "http://172.17.0.1:11434")
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "qwen2.5:7b")
LOCAL_LLM_TIMEOUT = int(os.getenv("LOCAL_LLM_TIMEOUT", "60"))

def get_metadata_from_llm(text_content, max_retries=3, delay=5):
    """
    Llama a Qwen local (via Ollama) para extraer metadatos, generar un resumen y keywords.
    Incluye telemetría y validación del payload con Pydantic.
    """
    prompt = f"""
Analiza el siguiente texto extraído de las primeras páginas de un documento académico o informe. 
Actúa como un bibliotecario experto y devuelve ÚNICAMENTE un objeto JSON con esta estructura:

{{
  "title": "El título completo del documento",
  "corporate_author": "Autor corporativo o institucional (ej. 'McKinsey & Company') o null",
  "individual_authors": ["Autor 1", "Autor 2"],
  "publication_year": 2025,
  "summary_abstract": "Resumen ejecutivo conciso en español (máximo 400 palabras)",
  "keywords_ocde": ["keyword1", "keyword2", "keyword3"]
}}

Reglas:
- title: título completo del documento
- corporate_author: autor corporativo/institución o null
- individual_authors: lista de autores o lista vacía []
- publication_year: año como número entero (1800-2100)
- summary_abstract: resumen en español, máximo 400 palabras
- keywords_ocde: 5-10 keywords en inglés basadas en Macrotesauro OCDE

Texto del documento:
---
{text_content[:3000]}
---

Responde SOLO con el JSON, sin texto adicional.
"""

    payload = {
        "model": LOCAL_LLM_MODEL,
        "messages": [
            {"role": "system", "content": "Eres un asistente experto en catalogación de documentos. Respondes únicamente con JSON válido."},
            {"role": "user", "content": prompt}
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1}
    }

    last_error = None
    
    with track_llm_usage(
        service_name="common", # Changed to common as it can be used by multiple services
        operation="metadata_extraction",
        llm_provider="ollama",
        llm_model=LOCAL_LLM_MODEL
    ) as tracker:
        for attempt in range(1, max_retries + 1):
            try:
                response = requests.post(
                    f"{LOCAL_LLM_BASE_URL}/api/chat",
                    json=payload,
                    timeout=LOCAL_LLM_TIMEOUT
                )
                response.raise_for_status()
                data = response.json()
                
                # Track tokens (estimation for Ollama)
                content = data.get("message", {}).get("content", "")
                tracker["tokens_input"] = len(prompt) // 4
                tracker["tokens_output"] = len(content) // 4
                
                # Parse and validate JSON
                raw = json.loads(content)
                validated = DocumentMetadata(**raw)
                
                logging.info(f"Metadatos extraídos con Qwen local: {validated.title}")
                return validated
                
            except (requests.RequestException, json.JSONDecodeError, ValidationError) as e:
                last_error = e
                logging.warning("Intento %s/%s fallido obteniendo metadatos (%s). Raw content: %s", attempt, max_retries, e, content if 'content' in locals() else 'N/A')
                if attempt < max_retries:
                    time.sleep(delay)
            except Exception as e:
                last_error = e
                logging.error("Error inesperado llamando a Qwen local: %s", e)
                if attempt < max_retries:
                    time.sleep(delay)
        
        # Failed after all retries
        tracker["success"] = False
        tracker["error_message"] = str(last_error)
        logging.error("No se pudieron obtener metadatos del LLM: %s", last_error)
        return None
