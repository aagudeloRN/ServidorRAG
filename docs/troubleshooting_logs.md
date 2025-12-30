# Registro de Problemas y Soluciones (Troubleshooting Log)

Este documento detalla los problemas críticos encontrados durante el desarrollo y estabilización del sistema RAG, junto con sus soluciones definitivas.

## 1. Error de Ingesta (500 Internal Server Error)

**Síntoma:**
El endpoint `/documents/ingest` fallaba sistemáticamente con un error 500, a veces sin logs claros o con trazas truncadas.

**Causa Raíz:**
1.  **Falta de Tabla de Logs:** El sistema de telemetría (`llm_telemetry.py`) intentaba escribir en la tabla `llm_usage_logs`, la cual no existía en la base de datos inicial.
2.  **Violación de Tipos de Datos:** El endpoint intentaba insertar listas directamente (ej. `individual_authors`, `keywords_ocde`) en columnas de texto sin serializarlas a JSON.
3.  **Valores Nulos:** El campo `corporate_author` llegaba como `None` o vacío, violando restricciones o lógica posterior.

**Solución:**
- **Base de Datos:** Se creó la tabla faltante `llm_usage_logs`.
- **Código (`documents.py`):** Se endureció el endpoint para:
    - Convertir listas a JSON (`json.dumps`) antes del INSERT.
    - Asignar un valor por defecto ("Unknown") a `corporate_author` si está vacío.
    - Manejar excepciones de telemetría sin romper el flujo principal.

## 2. Worker no procesaba archivos ("FileNotFoundError")

**Síntoma:**
El documento se subía exitosamente desde el Frontend, pero el Worker lo marcaba inmediatamente como `rechazado` con el error `FileNotFoundError: No se encontró el archivo...`.

**Causa Raíz:**
**Aislamiento de Contenedores:** El servicio `query_api` guardaba el archivo en su sistema de archivos local (`/app/data`), pero el contenedor `worker` no tenía acceso a ese volumen.

**Solución:**
- **Docker Compose:** Se añadió el montaje de volumen compartido `./data:/app/data` al servicio `query_api` en `docker-compose.yml`, permitiendo que ambos contenedores vean los mismos archivos físicos.

## 3. Fallo de JSON en LLM Local (Invalid JSON)

**Síntoma:**
Durante el procesamiento RAG (worker) y la descomposición de consultas (query api), el sistema fallaba o hacía fallback costoso a OpenAI porque el modelo local (Qwen) respondía con texto conversacional (ej. "Aquí está tu JSON: ...") en lugar de JSON puro.

**Causa Raíz:**
Los LLMs locales "chat" tienden a ser verbosos y no siempre respetan el `response_format={"type": "json_object"}` estrictamente, o incluyen bloques Markdown (```json ... ```) que `json.loads()` no puede parsear directamente.

**Solución:**
1.  **Limpieza Robusta (Regex):** Se implementó una función de extracción en `rag_processor.py` y `query_decomposition.py` que usa expresiones regulares para buscar el primer bloque `{...}` válido o el contenido dentro de etiquetas markdown code block, ignorando el texto circundante.
2.  **Prompts Estrictos:** Se actualizaron los prompts en `custom_prompts.py` y el sistema para prohibir explícitamente el uso de Markdown y explicaciones.

## 4. Colapso del Sistema por GPU (Reinicio de Host)

**Síntoma:**
El host (Windows) se reiniciaba abruptamente durante la fase de indexación (LightRAG).

**Causa Raíz:**
Sobrecarga de la GPU (RTX 3060/4060) al ejecutar simultáneamente el modelo de Embedding, el modelo de Generación (Qwen) y posiblemente la renderización gráfica del host, excediendo el presupuesto térmico o de energía.

**Solución:**
- **Monitorización:** Se identificó que el pico ocurría tras la fase de parseo de MinerU.
- **Mitigación:** Se recomienda limitar la concurrencia de lotes (batch size) en futuras configuraciones. El sistema se recuperó automáticamente tras el reinicio gracias a la persistencia de Docker, y el worker reanudó el trabajo pendiente.

## 5. Error de Base de Datos "column deleted_at does not exist"

**Síntoma:**
Las consultas a `/documents` fallaban tras actualizar el código para soportar "Soft Delete".

**Causa Raíz:**
El código Python esperaba una columna `deleted_at` que no había sido aplicada en la migración de la base de datos en ese entorno específico.

**Solución:**
- Se verificó y aplicó el esquema correcto. (Nota: En este caso particular, el error desapareció tras asegurar que el contenedor usaba el código y esquema sincronizados, o al corregir la query SQL).
