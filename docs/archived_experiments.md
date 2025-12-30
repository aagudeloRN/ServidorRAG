# Archivo de Experimentos y Enfoques Descartados

Este documento preserva la memoria técnica del proyecto, documentando enfoques que fueron probados pero descartados en favor de soluciones más robustas.

## 1. Procesamiento MinerU In-Process (Dentro del Worker)

**Enfoque Inicial:**
Se intentó importar y ejecutar la librería `mineru` directamente dentro del código del `worker` (`rag_processor.py`).

**Resultado: FALLIDO**
- **Causa:** La librería MinerU carga modelos pesados en la GPU/CPU y utiliza `multiprocessing`. Esto entraba en conflicto con el entorno asíncrono de Celery/Worker y el límite de memoria del contenedor Docker.
- **Síntoma:** Errores `BrokenProcessPool` y `OOM Killed` sistemáticos con documentos >10 páginas.
- **Solución Actual:** Servicio externo `mineru_service` vía HTTP.

## 2. Inserción Directa de Arrays en PostgreSQL

**Enfoque Inicial:**
Se intentó insertar listas de Python (e.g., `["Autor 1", "Autor 2"]`) directamente en columnas de tipo `JSONB` usando SQLAlchemy/Psycopg2 sin serialización explícita.

**Resultado: FALLIDO**
- **Causa:** Incompatibilidad de tipos en la capa de adaptación.
- **Síntoma:** Error 500 `ProgrammingError: can't adapt type 'list'`.
- **Solución Actual:** Uso de `json.dumps()` para convertir listas a strings JSON antes de la inserción.

## 3. Parseo Ingenuo de JSON (LLM Local)

**Enfoque Inicial:**
Se asumió que el LLM (Qwen/Llama) respetaría estrictamente la instrucción de "Responder solo JSON" y se usó `json.loads(response)` directamente.

**Resultado: FALLIDO**
- **Causa:** Los modelos "Instruct" tienden a ser amables y añaden introducciones ("Claro, aquí está el JSON...") o bloques de código markdown.
- **Síntoma:** `JSONDecodeError` y fallbacks costosos a OpenAI.
- **Solución Actual:** Extractor basado en Regex que busca el patrón `{...}` o ````json ... ``` ` e ignora el resto.

## 4. Almacenamiento Local Aislado

**Enfoque Inicial:**
Cada contenedor (`query_api`, `worker`) guardaba archivos en su propio sistema de archivos efímero (`/tmp` o `/app/data` local).

**Resultado: FALLIDO**
- **Causa:** Docker aísla los sistemas de archivos. El worker no podía ver el archivo que la API acababa de guardar.
- **Síntoma:** `FileNotFoundError` en el worker.
- **Solución Actual:** Volumen compartido Docker (`./data:/app/data`).
