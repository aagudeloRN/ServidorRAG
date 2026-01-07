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
  "title": "El título completo del documento (limpio)",
  "corporate_author": "AUTOR CORPORATIVO O INSTITUCIONAL EN MAYÚSCULAS o null",
  "individual_authors": [{{"name": "Nombre Apellido"}}],
  "publication_year": 2025,
  "summary_abstract": "Resumen ejecutivo conciso en español (máximo 400 palabras)",
  "keywords_ocde": ["frase clave 1", "frase clave 2", "frase clave 3"]
}}

Reglas CRÍTICAS de Calidad:
1. title: Título limpio. Elimina "Borrador", "Volumen", "Confidencial". Prioriza el título principal.
2. corporate_author: DEBE ser la organización principal dueña del documento. SIEMPRE EN MAYÚSCULAS SOSTENIDAS (ej: "BANCO MUNDIAL", "UNESCO", "MINISTERIO DE TIC").
3. individual_authors: Lista de objetos con nombres de personas reales. NO incluyas organizaciones aquí.
4. publication_year: Año de publicación (Copyright o fecha del texto). Entero 4 dígitos.
5. keywords_ocde: Extrae 5-8 conceptos clave usando vocabulario controlado tipo Macrotesauro OCDE/UNESCO. PREFIERE FRASES COMPUESTAS (ej: "INTELIGENCIA ARTIFICIAL GENERATIVA", "TRANSFORMACION DIGITAL", "POLITICA PUBLICA") sobre palabras sueltas.
6. summary_abstract: Resumen profesional en español.

Texto del documento:
---
{text_content[:4000]}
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
