# Proyecto RAG Microservices – Base de Conocimiento

Este documento sustituye a los archivos Markdown anteriores (`Instrucciones_Codex.md`, `README_Tesauro.md`, bitácoras del proyecto previo) y actúa como fuente única de verdad. Cada fase concluye con una actualización aquí y en `rag_microservices/Project_Log.md`.

---

## Fase 7: Visualización de Conocimiento (Grafos) - Diciembre 2025

### Resumen
Implementación de "Galaxia de Conocimiento", un explorador de grafo interactivo que visualiza entidades y sus relaciones extraídas de documentos procesados por LightRAG. Integrado como tab en la página de Repositorio.

### Decisiones Arquitectónicas Clave

#### 1. **Migración de Neo4j a PostgreSQL**
**Problema Identificado:**
- Neo4j contenía 1,666 entidades de imágenes (extraídas por procesamiento visual)
- PostgreSQL (`lightrag_entity_chunks`) contenía 1,250 entidades de texto (extraídas por procesamiento semántico)
- Solo las entidades de texto tenían conexión a documentos vía chunks
- Las entidades de Neo4j NO estaban conectadas a `doc_id`

**Decisión:**
- Visualizar entidades de **PostgreSQL** en lugar de Neo4j
- Razón: Las entidades de texto son las que realmente se usan en RAG y tienen metadata útil

**Implementación:**
- Endpoint `/graph/overview`: Query a `lightrag_entity_chunks` (PostgreSQL)
- Endpoint `/graph/entity/{id}/documents`: Mapeo a través de `chunk_ids` → `lightrag_doc_chunks` → `documents`
- Endpoint `/graph/entity/{id}/related`: Co-entidades y tags OCDE

#### 2. **Normalización de Entidades**
**Problema:**
- Duplicados por variantes: "Medellín" vs "Medellin", "MEDELLIN" vs "medellin"
- Afectaba conteo de frecuencias y duplicaba nodos en el grafo

**Solución Implementada (Opción 1):**
```python
def normalize_entity_name(name: str) -> str:
    # 1. Quitar tildes: á→a, é→e, í→i, ó→o, ú→u
    normalized = unicodedata.normalize('NFD', name)
    normalized = ''.join(c for c in normalized if unicodedata.category(c) != 'Mn')
    # 2. Lowercase
    normalized = normalized.lower()
    # 3. Trim espacios múltiples
    normalized = ' '.join(normalized.split())
    return normalized
```

**Características:**
- Agrupa variantes manteniendo datos originales intactos
- Muestra versión más frecuente como nombre "canónico"
- Suma frecuencias: `Medellín(28) + Medellin(24) = Medellin(52)`
- Expone lista de `variants` en respuesta API

**Pendiente (Opción 2 - Futuro):**
- Tabla `entity_mappings` para merge manual por curator
- UI para fusionar entidades manualmente
- Sinónimos semánticos (ej: "DNP" → "Departamento Nacional de Planeación")

#### 3. **Enriquecimiento del Sidebar**
El panel de detalles de entidad muestra:
1. **Información Básica**: Nombre, tipo, frecuencia
2. **Entidades Relacionadas**: Top 10 co-entidades con # docs compartidos (clickeable para navegación)
3. **Tags OCDE**: Keywords de documentos relacionados
4. **Documentos Relacionados**: Lista de PDFs que mencionan la entidad

**Endpoints Creados:**
- `GET /graph/entity/{id}/related`: Retorna `{related_entities: [], tags: []}`
- Usa Python-side processing para calcular overlap de `chunk_ids`

#### 4. **Curación de Entidades Ruidosas**
**Problema:**
- LightRAG extrae todo: teléfonos, direcciones, números, etc.
- Genera ruido en la visualización

**Solución Planificada (A+B):**
- **A. Filtro Automático**: Regex patterns para eliminar obvios (teléfonos, números, etc.)
- **B. UI de Curación**: Botón "Ocultar entidad" para casos edge
- No modifica DB de LightRAG, solo visualización
- Completamente reversible

**Implementación Futura:**
- Tabla `entity_visibility` o columna `hidden` en metadata
- Patterns configurables por el curator

### Estructura de Datos

#### PostgreSQL - LightRAG Tables
```sql
-- Entidades individuales con referencias a chunks
lightrag_entity_chunks (
    id VARCHAR PRIMARY KEY,          -- Nombre de la entidad
    workspace VARCHAR,
    chunk_ids JSONB,                 -- Array de IDs de chunks donde aparece
    count INTEGER                    -- Frecuencia total
)

-- Chunks de documentos
lightrag_doc_chunks (
    id VARCHAR PRIMARY KEY,
    file_path TEXT,                  -- Nombre del archivo PDF
    content TEXT,
    workspace VARCHAR
)

-- Documentos con metadata
documents (
    doc_id UUID PRIMARY KEY,
    title TEXT,
    digital_object_path TEXT,        -- Ruta completa al PDF
    keywords_ocde JSONB,             -- Keywords para tags
    created_at TIMESTAMPTZ
)
```

### API Endpoints

#### Graph Overview
```
GET /graph/overview?limit=50
Public (sin auth)

Response: {
    nodes: [{
        id: "Medellin",
        name: "Medellin",
        degree: 52,
        type: "entity",
        variants: ["Medellin", "Medellín"]  // Si hay duplicados
    }],
    edges: [{
        source: "Medellin",
        target: "Colombia",
        relationship: "located_in"
    }],
    total_nodes: 50,
    total_edges: 12
}
```

#### Entity Documents
```
GET /graph/entity/{entity_name}/documents
Public (sin auth)
URL-encoded entity name

Response: {
    documents: [{
        doc_id: "uuid",
        title: "...",
        file_path: "documents/file.pdf",
        relationship: "mentions",
        created_at: "2025-12-11T..."
    }],
    total: 2
}
```

#### Entity Related Info
```
GET /graph/entity/{entity_name}/related
Public (sin auth)

Response: {
    related_entities: [{
        name: "Medellín",
        frequency: 24,
        shared_docs: 10
    }],
    tags: ["Innovación", "Economía Digital", ...]
}
```

### Frontend - GraphExplorer Component

**Ubicación:** `/curation` → Tab "Galaxia de Conocimiento"

**Stack Técnico:**
- `react-cytoscapejs` para visualización de grafo
- Cytoscape.js para layout y interacciones
- Tailwind CSS + Ruta N brand colors

**Características:**
- Layout automático tipo `cose` (physics-based)
- Búsqueda de entidades con highlighting
- Sidebar de detalles con información enriquecida
- Navegación entre entidades relacionadas
- Links directos a PDFs

**Bugs Corregidos:**
- Modal de documentos duplicado → Integrado en sidebar
- Error 404 con espacios → `encodeURIComponent()`
- PDF links rotos → URL completa a backend

### Mejoras Futuras Identificadas

1. **Curación de Entidades**
   - Filtros automáticos (regex)
   - UI para ocultar/mostrar entidades
   - Lista negra configurable

2. **Normalización Avanzada**
   - Tabla de mapeo manual `entity_mappings`
   - UI para fusionar entidades
   - Sinónimos semánticos

3. **Visualización**
   - Filtros por tipo de entidad
   - Clustering visual
   - Exportar grafo (imagen, JSON)
   - Timeline si hay fechas

4. **Búsqueda**
   - Ruta más corta entre entidades
   - Subgrafo por filtros
   - Integración con búsqueda global
   
### Lecciones Aprendidas

1. **Duplicación de Datos**: LightRAG mantiene entidades en Neo4j (imágenes) y PostgreSQL (texto) sin sincronización
2. **Normalización Crítica**: Sin normalización, entidades duplicadas fragmentan el conocimiento
3. **Ruido en Extracción**: NER automática requiere post-procesamiento
4. **Visualización vs Datos**: Normalizar en visualización es más seguro que modificar datos originales

---

## 0. Cómo usar este documento

- **Qué es:** guía funcional + operativa + historial de decisiones para el stack `rag_microservices`.
- **Qué contiene:** visión, estado actual, arquitectura, manual operativo, pipeline del tesauro, roadmap, incidentes y próximos pasos.
- **Cómo se actualiza:** al cerrar cada fase consolidamos hallazgos (qué funcionó / qué falló) y anotamos el plan siguiente antes de continuar.

---

## 1. Visión y Alcance

- Construir un sistema RAG multimodal basado en microservicios (ingesta, worker RAG, API de curaduría/consulta) usando **RAG-Anything + LightRAG**.
- Ingerir informes en un watch folder, extraer metadatos con LLM, validar con curadores (HITL) y habilitar consultas conversacionales con citas APA verificables.
- Mantener la infraestructura 100 % contenedorizada para desplegarla en el servidor reservado sin cambios.

---

## 2. Estado actual (nov-2025)

- **Servicios listos:** Postgres (pgvector) + Neo4j + Redis + `ingestion_service` + worker (RAG-Anything integrado). Scripts y dependencias viven en `rag_microservices/`.
- **Ingesta:** el watcher mueve PDFs de `data/watch` a `data/documents`, extrae texto (pypdf) y pide metadatos a GPT-3.5, guardando versiones y estado `en_revision`.
- **Worker (Local LLM):** Migrado exitosamente a `qwen2.5:7b` (Ollama local).
  - **Optimización:** Prompts personalizados inyectados para reducir tokens y mejorar la extracción de entidades.
  - **Hardware:** Limitado a 8GB VRAM. Procesamiento de tablas e imágenes desactivado (`ENABLE_TABLE_PROCESSING=false`, `ENABLE_IMAGE_PROCESSING=false`) para evitar OOM.
  - **Tracking:** Se implementó lógica para registrar contenido saltado (tablas/imágenes) en `curator_notes` (`[PARTIAL_INGESTION]`), permitiendo re-procesamiento futuro.
  - **NPU/iGPU:** Detectado Intel Core Ultra 9. NPU (Meteor Lake) es experimental; la ruta de aceleración futura es la iGPU Intel Arc vía oneAPI.
- **Consultas:** `scripts/rag_query.py` permite hacer preguntas directamente contra LightRAG y obliga a incluir citas APA; se añadieron parámetros para acotar tokens.
- **Configuración:** se eliminó el `.env` con llaves reales y se introdujo `rag_microservices/.env.example`. Cada operador debe copiarlo a `.env` (ignorando el archivo real en git) y rellenar `OPENAI_API_KEY`, `GOOGLE_API_KEY`, `COHERE_API_KEY`.
- **Documentación:** todo el material legacy se consolidó aquí; `rag_microservices/Project_Log.md` queda como bitácora diaria granular.

---

## 3. Arquitectura resumida

| Componente | Rol | Notas |
|------------|-----|-------|
| `postgres` (pgvector) | Metadata + LightRAG KV/vector/doc status | Volumen `pgdata`, inicializado con `db_init/init.sql` + tablas `LIGHTRAG_*`. |
| `neo4j` | Graph storage de LightRAG | Volumen `neo4jdata`; credenciales en `.env`. |
| `redis` | Cola/cache auxiliar (LightRAG) | Config por defecto. |
| `services/ingestion_service` | Watch folder + metadatos | Python 3.11, watchdog + OpenAI. |
| `services/worker` | Procesamiento RAG | RAG-Anything, Docling/MinerU, integración con LightRAG. |
| `services/curation_api` | Endpoints HITL | FastAPI, consulta Postgres, registra decisiones de curador. |
| `services/query_api` | Consultas RAG conversacionales | FastAPI + LightRAG; agrega memoria corta vía Redis. |
| `scripts/rag_query.py` | CLI de consultas | Reutiliza helpers del worker (LLM/embeddings). |

Montajes clave: `data/watch`, `data/documents`, `data/rag_storage`, `data/parser_output`.

---

## 4. Manual operativo

### 4.1 Preparar el entorno

1. `cd rag_microservices`
2. `cp .env.example .env` y rellenar llaves / modelos.
3. Verificar puertos disponibles (`5432`, `6379`, `7474`, `7687`).

### 4.2 Levantar stack base

```bash
docker compose up -d postgres redis neo4j
```

Opcional: `docker compose logs -f postgres` hasta ver `database system is ready`.

### 4.3 Ingesta + worker

```bash
docker compose up -d ingestion_service worker
docker compose logs -f ingestion_service
docker compose logs -f worker
```

Confirmar que el worker registre `RAG-Anything inicializado` y que `ClientManager` cree las tablas `LIGHTRAG_*` la primera vez.

- Las rutas almacenadas en `documents.digital_object_path` se guardan como relativos al volumen (`documents/<archivo.pdf>`). El worker reconstruye la ruta bajo `/app/data/...`, y detecta entradas legacy (`/app/documents/...`) para mantener compatibilidad.
- Las tablas extensas se simplifican antes de llamar al LLM/embeddings (`ENABLE_TABLE_SIMPLIFICATION=true`). Sólo se conservan las primeras `TABLE_MAX_ROWS` filas y `TABLE_MAX_COLS` columnas, con un límite de `TABLE_MAX_CHARS` caracteres. Ajusta estos parámetros si necesitas más detalle, pero recuerda que aumentarlos puede reintroducir errores `context_length_exceeded`.
- El servicio de ingesta valida la respuesta del LLM contra un modelo Pydantic (`DocumentMetadata`), reintenta hasta tres veces ante errores y conserva rutas/duplicados normalizados. Si después de los reintentos no se obtienen metadatos válidos, el documento queda registrado en logs y no se inserta en la tabla.

### 4.4 Reingestar documentos

1. Copiar PDFs originales a `data/watch`.
2. Revisar logs del ingestion service; se moverán a `data/documents`.
3. Consultar `SELECT doc_id, title, curation_status FROM documents ORDER BY ingest_timestamp DESC LIMIT 5;`.
4. Forzar `curation_status='validado'` manualmente hasta que exista el endpoint HITL.

### 4.5 Ejecutar ingestión RAG manual (temporal)

```bash
docker compose exec postgres psql -U ragadmin -d ragdb \
  -c "UPDATE documents SET curation_status='validado' WHERE doc_id='<uuid>';"
docker compose logs -f worker
```

El worker debe tomar el documento, chunkearlo y al finalizar actualizar `rag_ingested_at`. Si LightRAG queda en “multimodal pending”, revisar `notes` en `Project_Log.md`.

### 4.6 Reset completo

```bash
docker compose down
docker volume rm rag_microservices_pgdata rag_microservices_neo4jdata
rm -rf data/rag_storage data/parser_output data/documents data/watch
```

Luego repetir pasos 4.1–4.4 y volver a copiar los PDFs de prueba.

### 4.7 Política “sin procesamiento de imágenes/tabla” (temporal)

- Objetivo: reducir costos de LLM y evitar bloqueos por multimodal hasta definir el plan definitivo. Todos los servicios operan sólo con texto lineal.
- Configuración obligatoria (ya definida en `.env.example`):
  - `ENABLE_IMAGE_PROCESSING=false`, `ENABLE_MULTIMODAL_IMAGES=false`, `INCLUDE_CAPTIONS=false`, `CONTEXT_FILTER_CONTENT_TYPES=text`.
  - `ENABLE_TABLE_PROCESSING=false` (nuevo 18-nov-2025). Las tablas se omiten completamente; documenta cualquier pérdida de contexto crítico para priorizar la futura optimización.
  - `ENABLE_EQUATION_PROCESSING=true/false` según necesidad (default true).
- Protocolo temporal:
  - Si un documento requiere urgentemente tablas o imágenes, habilitar las banderas sólo en un entorno controlado y usando un modelo multimodal (p. ej. `gpt-4o`). Registrar el costo antes/después en `Project_Log`.
  - Las advertencias `No suitable processor found for image/table content` son esperadas y sirven como trazabilidad para retomarlas en la optimización.

### 4.8 API de curaduría (HITL)

- Servicio `curation_api` (FastAPI, puerto 8000). Se levanta con `docker compose up -d curation_api`.
- Autenticación mediante header `X-API-Key`: puedes definir un único token (`CURATION_API_TOKEN`) o varios pares `usuario:token` en `CURATION_API_KEYS=ana:tok1,beto:tok2`. El curador autenticado se registra automáticamente en `curated_by` y en la tabla de decisiones.
- Endpoints principales:
  - `GET /documents?status=en_revision` → lista de pendientes (params `status`, `limit`).
  - `GET /documents/{doc_id}` → metadatos completos + historial de decisiones.
  - `POST /documents/{doc_id}/decision` → body `{"status": "...", "notes": "..."}` (el usuario autenticado se usa como curador). Registra entrada en `curator_decisions` y actualiza `documents.curated_by/curated_at`.
  - `POST /documents/{doc_id}/reopen` → regresa el documento a `en_revision`, registrando la decisión.
- Las decisiones permiten transiciones controladas (`pendiente→en_revision|validado|rechazado`, etc.). Al marcar `validado` queda listo para el worker.

---

### 4.9 API de consultas conversacionales

- Servicio `query_api` (FastAPI en puerto 8100). Se levanta con `docker compose up -d query_api`.
- Reutiliza la configuración del worker para conectarse a LightRAG/RAG-Anything y guarda la memoria reciente en Redis (`CONV_HISTORY_MAX_TURNS`, `CONV_HISTORY_TTL`).
- Autenticación opcional mediante `QUERY_API_TOKEN` (`X-API-Key`).
- **Query Decomposition:** queries complejas (con "y", "vs", "comparar") se descomponen en sub-queries usando Qwen2.5 local, se ejecutan en paralelo vía RAG y se sintetizan con GPT-4o-mini. Ahorro de costos demostrado: 80% vs usar solo GPT-4o-mini.
- Endpoint `POST /query`:

  ```json
  {
    "question": "¿Qué conclusiones trae Jobs of Tomorrow?",
    "conversation_id": "opcional",
    "mode": "hybrid",
    "chunk_top_k": 15,
    "enable_rerank": true,
    "enable_decomposition": true
  }
  ```

  Devuelve `conversation_id`, `answer`, `references`, `history`, `sub_queries_used` (si decomposition activo) y `usage` (tokens GPT-4o-mini).

- Las referencias APA ahora se calculan automáticamente consultando la tabla `documents`.

### 4.10 Ollama - LLM Local (Qwen2.5 7B)

**Configuración inicial (WSL Ubuntu):**

Ollama corre via Snap en WSL. Por defecto escucha solo en `127.0.0.1:11434`, bloqueando acceso desde Docker. Se configuró mediante systemd override:

```bash
# Crear override
sudo mkdir -p /etc/systemd/system/snap.ollama.listener.service.d/
echo '[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"' | sudo tee /etc/systemd/system/snap.ollama.listener.service.d/override.conf

# Aplicar
sudo systemctl daemon-reload
sudo systemctl restart snap.ollama.listener.service
```

**Verificación:**

```bash
# Debe mostrar :::11434 (IPv6, todas las interfaces)
sudo netstat -tlnp | grep 11434

# Probar desde Docker
docker compose run --rm worker curl http://172.17.0.1:11434/api/tags
```

**Configuración en `.env`:**

```
LOCAL_LLM_BASE_URL=http://172.17.0.1:11434
LOCAL_LLM_MODEL=qwen2.5:7b
LOCAL_LLM_TIMEOUT=30
```

**Mantenimiento:**

- Verificar estado: `systemctl status snap.ollama.listener.service`
- Reiniciar: `sudo systemctl restart snap.ollama.listener.service`
- Ver modelos: `ollama list`
- Descargar modelo: `ollama pull <modelo>`
- La configuración **persiste tras reboot** automáticamente

Ver documentación completa en `ollama_setup_plan.md`.

---

### 4.10 Plan operativo para cerrar la Fase 3 (worker + LightRAG)

- **Desbloquear la corrida completa:**  
  1. Vaciar colas pendientes ejecutando `ClientManager.get_client()` y revisando `lightrag_doc_status`.  
  2. Confirmar que todas las banderas anti-multimodal siguen en `false` y que `ENABLE_TABLE_SIMPLIFICATION=true`.  
  3. Forzar la ingestión del PDF de prueba (`doc_id` con `en_revision`→`validado`) y monitorear `docker compose logs -f worker` hasta ver “LightRAG insert completed”.
- **Refactor del loop del worker:** consolidar el `while True` en una sola corrutina con `asyncio`, añadir `asyncio.sleep(backoff)` ante filas vacías/errores y persistir `last_error/last_error_at` antes de reintentar. El objetivo es que la corrida se autorrecupere sin reiniciar el contenedor.
- **Normalización de metadatos en chunks:** propagar `DocumentMetadata` al llamar `process_document_complete(...)` y validar que cada chunk en `LIGHTRAG_*` conserve `doc_id`, `title`, `corporate_author` y `publication_year` para que las citas APA no dependan sólo de Postgres.
- **Pruebas mínimas obligatorias:**  
  - Smoke test `./scripts/smoke_test.sh` (ingesta → worker → `rag_ingested_at`).  
  - Consulta CLI `docker compose run --rm worker python scripts/rag_query.py --question ...` verificando referencias APA completas.  
  - Revisión manual de logs para asegurar que no quedan mensajes “multimodal pending”.
- **Documentación al cierre:** capturar tiempos, errores y comandos exactos en `rag_microservices/Project_Log.md` y reflejar en esta sección qué condiciones determinan que la Fase 3 está terminada antes de pasar a curaduría/UI.
- **Corrida 18-nov-2025 – Prospectiva del Talento Digital:**  
  - `ingestion_service` capturó metadatos en ~3 s (doc_id `6be48b1c-37df-462c-aeca-51c0f05a9cad`, autor `Equipo de Cultura Ruta N`, año 2025) y movió el PDF (1.5 MB) al watch folder.  
  - `worker` tardó ~11 min en la etapa Docling (JSON 57 MB + Markdown 6.9 MB) y ~43 min adicionales en LightRAG (130 chunks textuales + 17 multimodales y 305 ítems procesados). Las advertencias recurrentes fueron: `Complete delimiter can not be found`/`LLM output format error` durante la extracción de entidades/relaciones y `No suitable processor found for image content` (esperado por la política sin imágenes).  
  - El pipeline concluyó a las 21:18:45 UTC dejando `rag_ingested_at` poblado y actualizando `LIGHTRAG_*`. El último bloque de logs mostró las fases de merge (`Phase 1/2/3`) y el mensaje `Procesamiento RAG completado`.  
  - `scripts/rag_query.py` respondió a “¿Qué competencias y roles emergentes…?” usando el nuevo documento y generó la cita APA correcta en la sección `references`, pero el bloque `response.references` aún imprime “Datos incompletos”. Además, la utilidad sigue mostrando `Failed to finalize RAGAnything storages: There is no current event loop...` al salir.  
  - `scripts/smoke_test.sh` falla en el check inicial porque la imagen de `curation_api` no trae `curl`; los health checks se verificaron manualmente via `curl http://localhost:8000/health` y `curl http://localhost:8100/health`. Acción pendiente: añadir `curl` (o `wget`) al contenedor o ajustar el script para usar `docker compose exec ... python -m http.client`.

### 4.11 Estrategia de optimización LLM (costos y tokens)

- **Costo actual de referencia:** la ingestión de `ProspectivaTalentoDigital.pdf` consumió ~USD 1.41 (USD 0.62 de input + USD 0.76 de output en GPT‑3.5‑turbo; 365 requests y 2 532 embeddings).
- **Acciones inmediatas (18-nov-2025):**
  1. **Reducir superficie:** mantener deshabilitados imágenes y tablas; sólo reactivarlas en casos críticos con registro de costo.  
  2. **Prompts compactos:** revisar los prompts de extracción/relación para eliminar texto redundante y limitar instrucciones a listas numeradas; documentar cada cambio en `Project_Log`.  
  3. **Filtro y batching de chunks:** habilitar un “chunk gate” que descarte fragmentos duplicados o con baja densidad antes de enviarlos al LLM, y evaluar agrupar tablas similares en un único prompt cuando se reintroduzcan.  
  4. **Reuso de caché:** auditar `LLM cache` para asegurarnos de que respuestas idénticas se reutilizan; limpiar claves obsoletas antes de una corrida para no recalcular.  
  5. **Modelos alternos:** preparar ajustes en `.env` para usar `LLM_PROVIDER=local` (Ollama `llama3.1:8b`) o modelos “mini” (GPT‑3.5‑turbo-mini, `text-embedding-3-small`) en pasos no críticos: metadatos iniciales, resúmenes intermedios o detección de ruido. Reservar GPT‑4o/4.1 sólo para validaciones especiales.  
  6. **Control de reintentos:** limitar a un intento los errores de formato (`Complete delimiter...`), marcando el chunk para curaduría manual en lugar de pagar reintentos.  
  7. **Telemetría:** registrar para cada corrida tokens gastados (input/output/embeddings) y costo estimado en `Project_Log` para medir el efecto de las optimizaciones. Priorizar un tablero o script que lea los logs de OpenAI e incruste las métricas en la fase 5.
- Estas medidas deben quedar reflejadas en la bitácora al cerrar cada fase y se consolidarán como parte de la Fase 5 (observabilidad + costos).

> Nota de hardware para LLM locales: contamos con un equipo Intel Core Ultra 9 185H, 16 GB RAM 5600 MT/s y GPU Nvidia RTX 2000 Ada (8 GB VRAM). Esta plataforma es suficiente para correr modelos ligeros (p. ej. Llama 3.1 8B) en Ollama; tenerla presente cuando definamos los escenarios “local only”.

### 4.12 Recuperación de tablas sin habilitar el pipeline multimodal

- **Contexto:** al desactivar `ENABLE_TABLE_PROCESSING`, las tablas ya no aparecen en los chunks y las respuestas pierden cifras exactas. Para minimizar ese impacto mientras controlamos costos:
  1. **Traducción local**: antes de descartar la tabla, generar un resumen textual usando `LLM_PROVIDER=local` (p. ej. Llama 3.1 8B) o un modelo “mini”. El flujo sería Docling → CSV → prompt tipo “Describe brevemente la tabla…” → texto adjunto al chunk original.  
  2. **Plantillas heurísticas**: para tablas regulares (Año/Indicador/Valor), convertirlas mediante código a frases del estilo “En 2023 el indicador X fue Y”. No requiere LLM y conserva números clave.  
  3. **Almacenamiento auxiliar**: persistir cada tabla como JSON/CSV asociado al `doc_id`. En la API de consultas o la futura UI podemos leer esos archivos para responder preguntas numéricas específicas, incluso si el LLM no lo vio.  
  4. **Procesamiento selectivo**: etiquetar tablas críticas en `Project_Log` y correrlas bajo demanda con un modelo hosted (gpt‑4o) en un entorno controlado, registrando el costo adicional.  
  5. **UI / HITL**: mostrar los archivos originales (PDF/imagen) o la tabla CSV en la interfaz para que curadores/usuarios revisen números cuando el bot devuelva una respuesta cualitativa.
- Estas opciones se pueden combinar según el caso: por ejemplo, mantener el pipeline principal sin tablas pero traducirlas localmente para adjuntar resúmenes, mientras guardamos los CSV para consultas exactas. Documentar cada experimento/costo antes de reactivar el procesamiento completo.

---

## 5. Tesauro OCDE / UNESCO

1. **Descarga manual:** obtener el macrotesauro OCDE (CSV/JSON) y el tesauro UNESCO (SKOS/CSV) y guardarlos en `data/thesaurus/raw/`.
2. **Normalización:** ejecutar  

   ```bash
   cd rag_microservices
   python scripts/thesaurus_builder.py --raw-dir data/thesaurus/raw --output data/thesaurus/processed
   ```  

   Salidas: `processed/thesaurus_combined.jsonl` y `processed/thesaurus_seed.sql`.
3. **Carga en BD:** importar `thesaurus_seed.sql` cuando el servicio HITL esté operativo.
4. **Fallback LLM:** si un término no existe en la tabla, se consulta GPT-4o con instrucciones de mapeo OCDE y se deja como “pendiente de curaduría”.

> Los archivos originales pueden tener restricciones de licencia: mantenlos fuera de git y documenta su procedencia.

---

## 6. Roadmap y progreso por fases

| Fase | Estado | Resumen |
|------|--------|---------|
| **1. Ingesta + BD** | ✅ | Watch folder en producción, tabla `documents` con trigger `updated_at`, validación anti-duplicados. |
| **2. Infra LightRAG + worker base** | ✅ | Servicios Postgres/Neo4j/Redis listos, worker consulta `documents` y actualiza `rag_ingested_at`. |
| **3. Integración real RAG-Anything** | ✅ *19-nov* | Worker async con backoff exponencial (30s→5m), retry logic (max 3 intentos + auto-rechazo), structured logging por etapas. Test suite completo (4/4 passed). |
| **4. Curaduría HITL + API consultas** | ✅ | API de curaduría lista (FastAPI) con endpoints `/documents`. Query API operativa con Redis history y referencias APA automáticas. **Autenticación JWT implementada (admin/invitado).** |
| **5. Observabilidad + costos** | ✅ *20-nov* | **Backend telemetry 100% completo:** Query API (80% ahorro), Worker ($0.13/doc con GPT-4o-mini), Ingestion ($0.00 con Qwen). SQL analytics, predictor de costos, reportes automatizados. Tracking automático en `llm_usage_logs`. |
| **6. UI y despliegue servidor** | ⚪ | UI curadores, portal de consultas, hardening para entorno productivo. |

`rag_microservices/Project_Log.md` detalla tareas diarias; cada cierre de fase traerá un resumen aquí.

---

## 7. Registro de incidentes destacados

| Fecha | Incidente | Estado |
|-------|-----------|--------|
| 2025-11-12 | `expected 1024 dimensions, not 1536` al insertar embeddings | Resuelto fijando `EMBEDDING_DIM=1536` y recreando tablas `LIGHTRAG_*`. |
| 2025-11-12 | `lightrag_doc_status` inexistente tras limpiar tablas | Resuelto ejecutando `ClientManager.get_client()` antes de reiniciar el worker. |
| 2025-11-12 | SDK OpenAI rechazaba kwargs (`hashing_kv`, `enable_cot`) | Se filtraron los parámetros en `openai_llm_model_func`. |
| 2025-11-11 | Parser `mineru` fallaba por dependencias del sistema | Dockerfile del worker instala libs (libgl, ffmpeg, poppler). |
| 2025-11-11 | Worker no encontraba rutas de documentos | Se normalizó la ruta interna a `/app/data/documents`. |
| 2025-11-11 | Migraciones LightRAG bloqueadas en índice paginado | Procedimiento documentado en §4.6 para resetear volúmenes e índices. |
| 2025-11-19 | Ollama Snap escucha solo en `127.0.0.1:11434` | **Resuelto (20-nov):** Systemd override en `snap.ollama.listener.service` con `OLLAMA_HOST=0.0.0.0:11434`. Ahora accesible en `:::11434` (IPv6). Docker conecta via `172.17.0.1:11434`. |

---

## 8. Utilidades y scripts

- `services/ingestion_service/main.py`: watcher + extracción metadatos + inserción en BD.
- `services/worker/main.py`: polling de `documents`, integración RAG-Anything, propagación de metadatos a LightRAG.
- `scripts/rag_query.py`: CLI para preguntas con citas APA (opciones `--mode`, `--chunk-top-k`, `--disable-rerank`).
- `db_init/init.sql`: DDL base (`documents`, enums, trigger `updated_at`).
- Próximas utilidades: scripts de reset LightRAG, smoke tests de ingestión y consultas.

---

## 9. Decisiones abiertas y próximos pasos inmediatos

1. **Procesamiento de imágenes:** consolidar decisión de deshabilitarlo globalmente (parser, worker, LightRAG) para reducir costo/errores antes de reintentar fase 3.
2. **Refactor del worker:** mover a loop asíncrono único, reintentos con backoff, trazabilidad de errores (`last_error_at`, `last_error`).  
3. **API de curaduría:** diseñar endpoints `GET /documents/pending`, `POST /documents/{id}/decision` y auditar cambios.  
4. **Consultas RAG:** endpoint conversacional que use LightRAG + `scripts/rag_query.py` y retorne respuesta estructurada + citas APA + chunks. Corregir la discrepancia entre `response.references` (hoy imprime "Datos incompletos") y la lista `references`, y eliminar el warning `Failed to finalize RAGAnything storages...` al cerrar el CLI.  
5. **Observabilidad:** logging estructurado, métricas básicas (tiempos de ingestión, tokens LLM), límites para evitar costos inesperados.  
6. **Tesauro:** cargar datasets procesados y conectar la validación HITL para keywords y clusters temáticos.  
7. **Diseño de la app web:** bosquejar los componentes base (panel de curaduría, monitor de ingestión, chat RAG) y definir contratos con `curation_api/query_api` para que el desarrollo visual arranque apenas cerremos la Fase 3.
8. **Smoke test CLI:** la imagen de `curation_api` no trae `curl`, por lo que `scripts/smoke_test.sh` falla en el primer check; añadir la utilidad en el Dockerfile o modificar el script para usar otro método de health check.  
9. **Telemetría de costos/consumos:** instrumentar un contador unificado (tokens input/output/embeddings, USD estimados por servicio) para comparar corridas y validar el impacto de cada optimización. Este trabajo será parte de la Fase 5 pero debemos reservar tiempo desde ahora.

---

## 10. Documentación legacy

- `README.md`, `README_Tesauro.md` e `Instrucciones_Codex.md` ahora son apuntadores al presente documento. Mantenerlos sólo si algún enlace externo depende de ellos; de lo contrario, consultar siempre `PROJECT_KB.md`.

## 6. Oportunidades Futuras (Fase 5+)

Ideas clave para maximizar el valor del grafo (Neo4j) y la infraestructura:

1. **Visualización de Grafos (Neo4j Bloom / Browser):**
    - Usar `http://localhost:7474` para explorar visualmente conexiones entre documentos.
    - Query ejemplo: `MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 50`.
    - Permite identificar "hubs" de conocimiento (entidades muy conectadas).

2. **Descubrimiento de Conocimiento:**
    - **Entidades Puente:** Encontrar qué entidades conectan dos documentos aparentemente no relacionados.
    - **Enriquecimiento de Keywords:** Usar vecinos de primer grado en el grafo para expandir términos de búsqueda (ej. si usuario busca "IA", incluir "Machine Learning" si están conectados).

3. **Aceleración por Hardware:**
    - **Intel Arc (iGPU):** Migrar de CPU a iGPU usando contenedores con soporte oneAPI/OpenVINO para inferencia local masiva.
    - **NPU:** Explorar soporte futuro de NPU para tareas de fondo de bajo consumo.

4. **Post-Procesamiento Diferido:**
    - Usar `curator_notes` para identificar documentos con tablas/imágenes saltadas y re-procesarlos en batch cuando haya recursos disponibles.

## 7. Limitaciones Conocidas y Deuda Técnica

1. **Timeout de LightRAG (360s):**
    - **Problema:** LightRAG tiene un timeout interno de 360s para tareas asíncronas (`wait_func`) que es difícil de configurar externamente sin modificar la librería.
    - **Mitigación actual:** Se redujo `CHUNK_SIZE` a 300 y se optimizaron prompts para que el procesamiento local sea más rápido y no alcance el límite.
    - **Solución Futura:** Parchear la librería `lightrag` directamente o migrar a una implementación de cola personalizada que permita timeouts más largos para hardware modesto.

2. **Multimodalidad Desactivada:**
    - Tablas e imágenes se saltan (`ENABLE_TABLE_PROCESSING=false`) por limitaciones de VRAM (8GB). Se marcan en `curator_notes` para futuro reprocesamiento.

---  
Última actualización: *27 nov 2025* (Fase 3 completada).

## 8. Reporte Final de Optimización (Fases 1-5)

**Estado:** Completado (28-nov-2025).

**Logros:**

1. **Migración a Local:** Sistema 100% funcional con `qwen2.5:7b` y `nomic-embed-text`.
2. **Costo Cero:** Eliminada la dependencia de OpenAI para ingestión estándar.
3. **Estabilidad:** Ingestión robusta (aunque lenta) mediante prompts estrictos y reducción de chunks.
4. **Telemetría Completa:** Sistema de tracking de tokens y costos integrado en frontend y backend.

**Entregables:**

- `BENCHMARK.md`: Comparativa detallada de rendimiento.
- `services/worker/custom_prompts.py`: Librería de prompts optimizados.
- `services/worker/token_tracker.py`: Sistema de telemetría con persistencia en DB.
- `services/dashboard/`: Dashboard administrativo (Streamlit) en puerto 8501.
- `task.md`: Trazabilidad completa de la ejecución.

**Próximos Pasos (Roadmap):**

- Futuro: Aceleración con Intel Arc (iGPU).
- Futuro: Reactivar procesamiento multimodal (tablas/imágenes) con más VRAM.

## 9. Arquitectura Frontend-Backend

### 9.1 Stack Tecnológico

**Backend (Puerto 8100 - Query API):**
- Framework: FastAPI
- Base de Datos: PostgreSQL (pgvector) + Neo4j
- Servicios:
  - `query_api`: API principal para consultas RAG y gestión de documentos
  - `worker`: Procesamiento RAG en background
  - `ingestion_service`: Ingesta automática desde watch folder
  - `curation_api`: Endpoints de curaduría (puerto 8000)
  - `dashboard`: Dashboard administrativo Streamlit (puerto 8501)

**Frontend (React + TypeScript):**
- Framework: React 18 + Vite
- UI: TailwindCSS + Headless UI
- Estado: React Query (para cache de API)
- Routing: React Router v6
- Gráficos: Recharts

### 9.2 Estructura de Endpoints

#### Documentos (`/documents`)
- `GET /documents` - Listar documentos (con filtro por status)
- `GET /documents/search` - Búsqueda avanzada con filtros
- `GET /documents/{doc_id}` - Detalle de documento
- `PATCH /documents/{doc_id}/status` - Actualizar estado de curaduría
- `PATCH /documents/{doc_id}/metadata` - Editar metadatos
- `DELETE /documents/{doc_id}` - Soft delete
- `GET /documents/{doc_id}/similar` - Documentos similares (Jaccard)
- `POST /documents/analyze` - Analizar PDF y extraer metadatos (LLM)
- `POST /documents/ingest` - Finalizar ingesta con metadatos curados

#### Consultas RAG (`/query`)
- `POST /query` - Consulta RAG con descomposición opcional
- `POST /query/stream` - Consulta RAG con streaming SSE

#### Telemetría (`/telemetry`)
- `GET /telemetry/overview` - Resumen de costos y uso
- `GET /telemetry/costs-by-service` - Desglose por servicio
- `GET /telemetry/trend` - Tendencias de uso (días)

### 9.3 Esquema de Base de Datos (Telemetría)

```sql
CREATE TABLE usage_metrics (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    service_name VARCHAR(50),      -- 'ingestion', 'worker', 'query_api'
    model_name VARCHAR(50),         -- 'qwen2.5:7b', 'gpt-4o-mini'
    operation_type VARCHAR(50),     -- 'rag_ingestion', 'query', 'metadata_extraction'
    tokens_in INT DEFAULT 0,
    tokens_out INT DEFAULT 0,
    cost_estimated DECIMAL(10, 6) DEFAULT 0,
    doc_id UUID,                    -- Vinculación opcional a documento
    metadata JSONB                  -- Datos adicionales
    doc_id UUID,                    -- Vinculación opcional a documento
    metadata JSONB                  -- Datos adicionales
);

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'invitado')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE revoked_tokens (
    jti VARCHAR(255) PRIMARY KEY,
    revoked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 9.4 Flujo de Datos

**Ingesta de Documentos:**
1. Usuario sube PDF vía frontend → `POST /documents/analyze`
2. Query API extrae metadatos con LLM → Devuelve para revisión
3. Usuario confirma/edita metadatos → `POST /documents/ingest`
4. Archivo se mueve a `watch/` con sidecar `.meta.json`
5. `ingestion_service` detecta archivo → Inserta en DB con status `en_revision`
6. Curador valida → `PATCH /documents/{id}/status` → Status `validado`
7. `worker` detecta documento validado → Procesa con RAG-Anything
8. Worker guarda telemetría en `usage_metrics` → Actualiza `rag_ingested_at`

**Consulta RAG:**
1. Usuario envía pregunta → `POST /query`
2. Query API descompone pregunta (si está habilitado)
3. LightRAG busca en vectores + grafo
4. LLM genera respuesta con referencias APA
5. Respuesta se guarda en historial conversacional (Redis)
6. Frontend muestra respuesta con referencias citadas

### 9.5 Dashboards

**Dashboard Principal (Puerto 8100 - React):**
- Repositorio de documentos con búsqueda avanzada
- Interfaz de curaduría (validar/rechazar)
- Chat RAG conversacional
- Telemetría básica (KPIs, costos por servicio)

**Dashboard Administrativo (Puerto 8501 - Streamlit):**
- Telemetría detallada con gráficos interactivos
- Análisis de tendencias de uso
- Desglose de tokens por modelo
- Métricas de ahorro (local vs hosted)
- **Acceso:** Solo para administradores (sin autenticación por ahora)

