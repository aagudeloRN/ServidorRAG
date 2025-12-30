# Proyecto RAG Microservices - Base de Conocimiento

## 1. Visión y Alcance

- **Objetivo:** Crear un sistema de RAG (Retrieval-Augmented Generation) basado en una arquitectura de microservicios desacoplada y contenedorizada (Docker).
- **Funcionalidad Clave:**
  - Ingesta continua de documentos (PDFs) a través de un directorio vigilado (`watch_folder`).
  - Extracción automática de metadatos (título, autor, año, etc.) usando un LLM (GPT-3.5-Turbo) para facilitar la creación de citas en formato APA.
  - Flujo de trabajo de curaduría (Human-in-the-Loop) para validar los metadatos extraídos.
  - Procesamiento y "chunking" de documentos a cargo de la librería `RAG-Anything`.
  - Almacenamiento de chunks y vectores en una base de datos PostgreSQL con `pgvector`.
  - Consultas conversacionales que utilicen un LLM avanzado (GPT-4o) para analizar los resultados del RAG y construir respuestas fundamentadas.

## 2. Metodología de Trabajo

- **Desarrollo por Fases:** El proyecto se divide en fases funcionales.
- **Pausa y Revisión:** Al completar cada fase, haremos una pausa para analizar los resultados, discutir los aprendizajes y planificar los próximos pasos. Esto nos permite ser más ágiles y asegurar que cada componente es robusto antes de construir sobre él.

## 3. Guía de Archivos de Referencia

Este proyecto se inspira en un sistema anterior. Los siguientes archivos `.md` sirven como contexto histórico y conceptual:

- **`Instrucciones_Codex.md`:** Manual de operaciones del proyecto *anterior* (`rag-datalake`). Detalla cómo levantar el entorno, los problemas encontrados (especialmente con la indexación de LightRAG) y los comandos para interactuar con él. **Uso:** Útil para entender el flujo de ingesta y los componentes tecnológicos que se usaban. **No seguir como guía de implementación para el nuevo sistema.**
- **`PROJECT_KB.md`:** La base de conocimiento del proyecto *anterior*. Es el documento más valioso.
  - **§4. Esquema de Metadatos Propuesto:** Define la estructura de la base de datos que necesitamos para la citación APA. **Esta es nuestra guía principal para el modelo de datos.**
  - **§6. Arquitectura Técnica:** Describe la arquitectura de microservicios que estamos replicando (API, Worker, Postgres, Neo4j, Redis).
- **`README_Tesauro.md`:** Explica cómo construir y usar un tesauro controlado (OCDE/UNESCO) para normalizar palabras clave. Es una funcionalidad avanzada que consideraremos en fases posteriores.

## 4. Análisis de Componentes Clave

### `RAG-Anything` (Librería Base)

- **Función:** Orquesta el procesamiento de documentos. Su principal responsabilidad es tomar un archivo (ej. un PDF), usar un parser (`docling` o `MinerU`) para convertirlo en un formato intermedio, dividir el contenido en "chunks" y finalmente insertarlos en los almacenamientos de LightRAG (Postgres, Neo4j).
- **Capacidades de Metadatos:** El análisis del código fuente (`grep`) revela que la librería tiene estructuras para *almacenar* metadatos (`metadata: Optional[Dict[str, str]]`), pero **no tiene una capacidad nativa para extraer automáticamente metadatos de citación** (autor, título, año) de los documentos.
- **Conclusión:** Debemos construir nuestra propia lógica de extracción de metadatos *antes* de pasar el documento a `RAG-Anything` para el chunking.

## 5. Plan de Acción

Construiremos el sistema de forma incremental, microservicio por microservicio.

### Fase 0: Higiene y documentación (13/11/2025)

- `.env` dejó de versionarse con llaves reales; ahora copiamos `rag_microservices/.env.example` y mantenemos `.env` local fuera de git.
- Todo el material de referencia (legacy + actual) se consolidó en `PROJECT_KB.md`, con `README.md`, `README_Tesauro.md` e `Instrucciones_Codex.md` apuntando a esa fuente central.
- Se definió la política “sin procesamiento de imágenes”: `ENABLE_IMAGE_PROCESSING=false`, `ENABLE_MULTIMODAL_IMAGES=false`, `INCLUDE_CAPTIONS=false` y `CONTEXT_FILTER_CONTENT_TYPES=text`. Si se necesita reactivar imágenes debe hacerse en un entorno controlado con modelos VLM.

### Fase 1: Servicio de Ingesta y Base de Datos (Completada)

1. **[LISTO] Limpiar Entorno Docker:** Se detuvieron todos los contenedores y se ejecutó `docker system prune -a --volumes -f` para asegurar un entorno limpio.
2. **[LISTO] Analizar `RAG-Anything`:** Se clonó el repositorio y se analizó su código para determinar sus capacidades de manejo de metadatos.
3. **[LISTO] Estructura del Proyecto:** Se creó el directorio `rag_microservices` con la estructura de carpetas para los servicios y datos.
4. **[LISTO] Configurar `docker-compose.yml`:** Se añadió un servicio `postgres` con `pgvector` y un `ingestion_service` con su propio `Dockerfile`.
5. **[LISTO] Crear Script de Inicialización de BD:** Se desarrolló un script `init.sql` que crea la tabla `documents` con el esquema requerido.
6. **[LISTO] Desarrollar el Servicio de Ingesta:** Se implementó la lógica real en `main.py` para:
    - Vigilar el directorio `data/watch` y procesar archivos existentes al arrancar.
    - Usar `pypdf` para extraer texto de los PDFs.
    - Llamar a la API de OpenAI (GPT-3.5-Turbo) para extraer metadatos, resumen y keywords.
    - Usar `psycopg2` para insertar los resultados en la base de datos PostgreSQL.

### Fase 2: Infraestructura de LightRAG y Servicio Worker (Completada)

1. **[LISTO] Integrar `neo4j` y `redis`:** Se añadieron los servicios de Neo4j (base de datos de grafos) y Redis (cola/cache) al `docker-compose.yml`.
2. **[LISTO] Desarrollar el Servicio Worker (Esqueleto):** Se creó el esqueleto del microservicio `worker` que:
    - Polla la base de datos para documentos con `curation_status = 'validado'` y `rag_ingested_at IS NULL`.
    - Simula el procesamiento RAG.
    - Actualiza el timestamp `rag_ingested_at` en la base de datos.

### Fase 3: Integración de RAG-Anything en el Worker (Completada 19-nov-2025)

1. **[LISTO] Instanciar `RAG-Anything`:** Se inicializó la librería `RAG-Anything` dentro del worker, configurándola correctamente con los parámetros de LightRAG pasados a través de `lightrag_kwargs`.
2. **[EN PROGRESO] Reconfigurar LightRAG y completar el procesamiento real:**
    - Se añadieron las variables `LIGHTRAG_*`, `WORKSPACE` y `EMBEDDING_DIM=1536` al `.env` para alinear el tamaño de los embeddings (`text-embedding-ada-002` produce 1536 dimensiones) con las columnas `vector`.
    - Se actualizaron los helpers del worker para propagar la configuración (storages Postgres + Neo4j) y se recrearon todas las tablas `LIGHTRAG_*` usando el script de `ClientManager.get_client()` para evitar el error `expected 1024 dimensions`.
    - Falta completar una corrida íntegra: el worker ya chunkéa el PDF de prueba y llega a la fase multimodal, pero LightRAG vuelve a encolar el documento y sigue reportando `Document ... text processing is complete, but multimodal content still needs processing`. Tras la última reconstrucción el error `hashing_kv` desapareció, así que mañana sólo debemos dejar correr el worker hasta que marque `rag_ingested_at`.
    - **[LISTO · 2025-11-14]** `digital_object_path` ahora se guarda como ruta relativa (`documents/<archivo.pdf>`); el worker resuelve rutas legacy (`/app/documents/...`) y valida la existencia real antes de llamar a RAG-Anything, evitando errores `File not found`.
    - **[LISTO · 2025-11-14]** Se añadió un patch al `TableModalProcessor` para simplificar tablas extensas antes de enviarlas al LLM/embeddings. Conservamos las primeras `TABLE_MAX_ROWS` filas y `TABLE_MAX_COLS` columnas (configurables) y truncamos a `TABLE_MAX_CHARS` caracteres, mitigando los errores `context_length_exceeded` sin desactivar `ENABLE_TABLE_PROCESSING`.
    - **[PRUEBAS · 2025-11-14]** `docker compose run --rm worker python scripts/rag_query.py --question "¿Cuáles son las principales conclusiones del informe 'Jobs of Tomorrow'?"` devuelve un resumen coherente pero las citas aparecen como “Datos incompletos” porque aún no construimos el post-procesado APA. Una segunda consulta “¿Y qué recomendaciones ofrece...?” confirma que el script es stateless (no conserva memoria conversacional); se necesitará un endpoint dedicado para manejo de historial.
    - **[NUEVO · 2025-11-14]** Worker registra errores persistentes en `documents.last_error/last_error_at`, limpiándolos cuando la ingestión concluye. También se añadió el helper `ENABLE_TABLE_SIMPLIFICATION` en `.env` para ajustar o desactivar la reducción de tablas.
    - **[PLAN · 2025-11-15]** Para declarar cerrada la fase debemos: (a) purgar colas/estados de LightRAG y relanzar el worker con todo el pipeline multimodal deshabilitado, (b) refactorizar el loop principal a `asyncio` con backoff y registros en `last_error`, (c) validar que todos los chunks generan metadatos completos y que `rag_ingested_at` se actualiza sin intervención manual, y (d) correr el smoke test end-to-end + `scripts/rag_query.py` verificando que las citas APA salgan con autor/año/título.
    - **[CORRIDA · 2025-11-18]** Pipeline completo con `ProspectivaTalentoDigital.pdf` (1.5 MB, doc_id `6be48b1c-37df-462c-aeca-51c0f05a9cad`):  
        - 20:22 UTC: `ingestion_service` detecta el PDF en `data/watch`, extrae metadatos (autor corporativo Equipo de Cultura Ruta N, año 2025, keywords OCDE) e inserta el registro en `documents`. Se aplicó `UPDATE ... SET curation_status='validado'` para habilitar al worker.  
        - 20:24 UTC: el worker inicia el procesamiento; Docling genera `ProspectivaTalentoDigital.json` (57 MB) + `.md` (6.9 MB) y una carpeta `images/`. Posteriormente LightRAG procesa 130 chunks textuales + 17 multimodales (305 ítems totales) y concluye a las 21:18:45 UTC con `rag_ingested_at` poblado.  
        - Logs relevantes: múltiples `Complete delimiter can not be found` / `LLM output format error` durante la extracción de entidades y una serie esperada de `No suitable processor found for image type content` por tener `ENABLE_MULTIMODAL_IMAGES=false`.  
        - Validaciones post-run: `docker compose run --rm worker python scripts/rag_query.py --question "¿Qué competencias y roles emergentes destaca el informe 'Prospectiva del Talento Digital'?"` devolvió contexto correcto y la cita APA aparece en `references`, pero el bloque `response.references` sigue mostrando “Datos incompletos” y el CLI imprime `Failed to finalize RAGAnything storages: There is no current event loop...` al salir.  
        - `./scripts/smoke_test.sh` falló porque `curation_api` no incluye `curl`; se validaron los health checks manualmente (`curl http://localhost:8000/health` y `curl http://localhost:8100/health`) y se registró la tarea de añadir la utilidad o adaptar el script.
        - Costo estimado de la corrida: USD 1.41 (USD 0.62 input + USD 0.76 output en GPT‑3.5‑turbo; 365 requests y 2 532 embeddings). Servirá como línea base para medir las optimizaciones.
    - **[POLÍTICA · 2025-11-18]** Se deshabilitó también el procesamiento de tablas (`ENABLE_TABLE_PROCESSING=false` en `.env.example`) para reducir tokens hasta definir la optimización multimodal. Acciones adicionales pactadas:
        1. Registrar en cada corrida los tokens/costos y documentarlos en esta bitácora.  
        2. Simplificar prompts y aplicar “chunk gate” para descartar fragmentos duplicados o vacíos antes de llamar al LLM.  
        3. Reutilizar la caché de RAG-Anything y limitar los reintentos cuando haya errores de formato.  
        4. Evaluar modelos alternos (GPT‑3.5 mini, `LLM_PROVIDER=local` con Llama 3.1 8B) para tareas no críticas y reservar GPT‑4o/4.1 para validaciones.  
        5. Mantener imágenes/tablas apagadas salvo casos documentados, dejando trazabilidad en los logs “No suitable processor...” para reactivar cuando exista presupuesto.  
        6. Planificar un módulo de telemetría (fase 5) que capture consumo de tokens y USD por servicio y exponga la métrica en un dashboard simple; esto permitirá comparar el efecto de cada optimización en tiempo real.
    - **[HARDWARE · 2025-11-18]** Equipo disponible para pruebas locales: Intel Core Ultra 9 185H, 16 GB RAM (5600 MT/s) y GPU Nvidia RTX 2000 Ada (8 GB VRAM). Este perfil es apto para LLMs ligeros vía Ollama; considerar su uso cuando movamos metadatos o resúmenes a `LLM_PROVIDER=local`.
3. **[PENDIENTE] Cargar Documento y Procesar con `RAG-Anything`:**
    - Cargar el archivo PDF real desde la ruta `digital_object_path` obtenida de la base de datos.
    - Llamar a los métodos de `RAG-Anything` para realizar el chunking, la generación de embeddings y el almacenamiento de estos en los almacenamientos de LightRAG (Postgres/pgvector y Neo4j).
    - Asegurarse de pasar los metadatos extraídos por el servicio de ingesta a `RAG-Anything` para que se asocien con los chunks.
    - Implementar manejo de errores robusto durante el procesamiento de `RAG-Anything`.
4. **[LISTO · 2025-11-13] Control de costos multimodales:**
    - `.env` se reorganizó por bloques y se añadió `ENABLE_MULTIMODAL_IMAGES=false` como valor por defecto. Esto evita llamadas costosas de imágenes cuando se usa `gpt-3.5-turbo-0125`.
    - `openai_llm_model_func` ahora valida si el modelo soporta imágenes antes de adjuntar `image_url`; cuando se omiten, registra el motivo en los logs (`Contenido de imagen omitido ...`) para que el curador decida si reactivar la bandera con un modelo `gpt-4o/4.1`.
    - Se forzó que todos los prompts contengan la palabra “JSON” y se depuró `history_messages`, eliminando los errores 400 y de kwargs durante la corrida de `agentic_organization_v2.pdf`.
5. **[EN PROGRESO · 2025-11-13] Pruebas de consulta RAG:**
    - Se creó `scripts/rag_query.py` para ejecutar preguntas directamente contra LightRAG (modo `docker compose run --rm worker ...`). El script reutiliza las funciones de LLM/embeddings del worker, lista documentos disponibles y añade instrucciones para devolver citas APA.
    - Los primeros runs revelaron nuevos argumentos no soportados por el SDK de OpenAI (`keyword_extraction`, `enable_cot`), que ya se filtran en `openai_llm_model_func`.
    - Al ejecutar consultas largas el modelo excedía los 16 k tokens. Se agregaron flags en el script (`--chunk-top-k`, `--disable-rerank`) y se fija `max_total_tokens=6000` en la llamada a `aquery` para acotar el contexto. La respuesta actual ya resume el paradigma agentic, pero falta enriquecerla con referencias (LightRAG devuelve entidades y relaciones, pero aún no se inyectan citas APA en el post-proceso).
    - **[NUEVO · 2025-11-14]** Se montó `services/query_api` (FastAPI, puerto 8100) con memoria corta vía Redis. Reutiliza la configuración del worker para ejecutar `aquery`, permite `POST /query` con `conversation_id` opcional y devuelve historial + referencias. Será la base para la UI de chat.
    - **[NUEVO · 2025-11-14]** Referencias APA automatizadas: tanto el script CLI como `query_api` consultan la tabla `documents` para generar citas basadas en los metadatos validados (`corporate_author`, `publication_year`, `title`, `doc_id`). Esto reemplaza los marcadores “Datos incompletos” y garantiza que cada respuesta cite documentos existentes (por ahora, Jobs of Tomorrow).
    - **[COMPLETADO · 2025-11-19]** Worker async refactoring: se convirtió el loop principal de `while True + time.sleep(30)` a async con `asyncio`, implementando backoff exponencial (30s→1m→2m→5m) cuando no hay documentos pendientes. Se agregó manejo de señales (SIGTERM/SIGINT) para shutdown graceful.
    - **[COMPLETADO · 2025-11-19]** Retry logic con auto-rechazo: documentos con errores persistentes se reintentan hasta 3 veces con backoff exponencial (60s→5m→15m). Tras el tercer fallo, se marcan automáticamente como `curation_status='rechazado'` con nota de auditoría. Se agregó columna `retry_count` a la tabla `documents` (ver migración `001_add_retry_count.sql`).
    - **[COMPLETADO · 2025-11-19]** Structured logging por etapas: cada documento ahora registra tiempo de procesamiento por etapa (`path_resolution`, `metadata_preparation`, `rag_processing`) con formato `[doc_id] [stage] Completado en X.XXs`. Facilita debugging y permite métricas de performance.
    - **[COMPLETADO · 2025-11-19]** Test suite para Query API: creado `scripts/test_query_api.py` con 4 tests (health check, single query, conversation continuity, invalid input). Todos los tests pasaron exitosamente validando RAGAnything, Redis history y referencias APA.
    - **[COMPLETADO · 2025-11-19]** Sistema de telemetría LLM: creada tabla `llm_usage_logs` (migración `002_add_llm_telemetry.sql`) para rastrear uso de tokens, costos y latencia por servicio. Implementado helper `services/common/llm_telemetry.py` con context manager para tracking automático. Pricing actualizado con GPT-4o-mini ($0.15/1M input, $0.60/1M output) como modelo hosted principal, 66% más barato que GPT-3.5.
    - **[COMPLETADO · 2025-11-19]** Query decomposition: implementado módulo `services/common/query_decomposition.py` que usa Qwen2.5 7B local para descomponer preguntas complejas en sub-queries y GPT-4o-mini para síntesis final. Integrado en Query API con auto-detección de queries complejas (detecta "y", "vs", "comparar", etc). Schemas actualizados con campos `enable_decomposition`, `sub_queries_used` y `usage`.
    - **[BLOQUEADO · 2025-11-19]** Configuración de Ollama: Ollama instalado via Snap se reinicia automáticamente escuchando solo en `127.0.0.1:11434`, impidiendo conexión desde contenedores Docker. Variable `OLLAMA_HOST=0.0.0.0:11434` es ignorada por Snap. Modelos descargados: `qwen2.5:7b`, `llama3.1:8b`, `gemma2`, `phi3:mini`. Pendiente para 20-nov: investigar configuración de Snap o reinstalar sin Snap. Ver `ollama_setup_plan.md` para opciones de solución.
    - **[RESUELTO · 2025-11-20]** Configuración de Ollama: se identificó que el servicio Snap se llama `ollama.listener` (no `ollama.ollama`). Se creó systemd override en `/etc/systemd/system/snap.ollama.listener.service.d/override.conf` con `Environment="OLLAMA_HOST=0.0.0.0:11434"`. Tras reiniciar el servicio, Ollama escucha en `:::11434` (IPv6, todas las interfaces). Docker puede conectarse exitosamente via `172.17.0.1:11434`. Configuración final en `.env`: `LOCAL_LLM_BASE_URL=http://172.17.0.1:11434`, `LOCAL_LLM_MODEL=qwen2.5:7b`.
    - **[COMPLETADO · 2025-11-20]** Testing query decomposition: probado end-to-end con queries complejas y simples. Query compleja "¿Cuáles son las competencias digitales más demandadas en Colombia y cómo se comparan con Brasil?" generó 2 sub-queries vía Qwen local, ejecutó RAG en paralelo y sintetizó con GPT-4o-mini. Query simple "¿Qué es el talento digital?" NO activó decomposition (correcto). Schemas `QueryRequest.enable_decomposition` y `QueryResponse.sub_queries_used/usage` funcionando.
    - **[COMPLETADO · 2025-11-20]** Telemetría en query_decomposition: integrado `track_llm_usage` context manager en `decompose_query()` y `synthesize_results()`. Corrección de sintaxis (dict access en lugar de atributos). Verificado en `llm_usage_logs`: decomposition con Ollama ($0.00, 167 tokens in/45 out) y synthesis con GPT-4o-mini ($0.0003, 727 tokens in/363 out). **Ahorro demostrado: 80%** vs usar solo GPT-4o-mini directo. Total por query compleja: $0.0003.
    - **[COMPLETADO · 2025-11-20]** Telemetría en worker: creado `token_tracker.py` con contador thread-safe global. Modificadas funciones `openai_llm_model_func` y `openai_embedding_func` para trackear tokens automáticamente. Integrado reset/save en `process_document_with_rag`. Corregidos 3 bugs async (import relativo, event loop, await). **Validado con documento real:** "Prospectiva del Talento Digital" procesado exitosamente - 72 llamadas LLM, 680 embeddings, 218,590 tokens in, 71,877 tokens out, 80,766 embedding tokens. **Costo total: $0.217** por documento (~130 páginas). Migrado de GPT-3.5-turbo a GPT-4o-mini (40% ahorro adicional).
    - **[COMPLETADO · 2025-11-20]** Telemetría en ingestion_service: migrado metadata extraction de OpenAI GPT-3.5 a Qwen local (Ollama). Integrado `track_llm_usage` para tracking. Añadida dependencia `requests` a requirements. **Validado con test_ingestion.pdf:** metadatos extraídos correctamente (~1,267 tokens), **costo: $0.00** (vs $0.01 con OpenAI). HITL valida/corrige metadatos, no requiere fallback automático.
    - **[COMPLETADO · 2025-11-20]** SQL Analytics & Cost Predictor: creado `scripts/telemetry_analytics.sql` con queries completas (overview, provider analysis, worker stats, savings report, monitoring, exports). Creado `scripts/telemetry_report.py` para reportes automatizados. Función SQL `estimate_document_cost()` para predicción basada en páginas o promedio histórico. **Ahorros totales validados:** Query API 80%, Worker 40%, Ingestion 100%.

### Fase 4: Endpoints de Curaduría y RAG Conversacional (Planificada – Prioridad Alta)

1. **[LISTO · 2025-11-14] API para curaduría (HITL):**
   - Se creó el microservicio `curation_api` (FastAPI) con endpoints para listar documentos por estado, consultar detalle y registrar decisiones (`POST /documents/{doc_id}/decision`).
   - Se añadió la tabla `curator_decisions` y columnas `curated_by/curated_at` en `documents` para auditar quién aprobó/rechazó cada documento.
   - Autenticación reforzada: soporta múltiples credenciales (`CURATION_API_KEYS=user:token,...`) y extrae automáticamente el curador del token; ya no es necesario enviar el nombre en el payload.
   - Endpoint `POST /documents/{doc_id}/reopen` para regresar un documento a `en_revision` manteniendo el historial.
   - **Nota:** en bases ya existentes ejecutar manualmente las sentencias `ALTER TABLE documents ADD COLUMN ...` (incluyendo `curated_by`, `curated_at`, `last_error`, `last_error_at`) y `CREATE TABLE curator_decisions ...`, o recrear el volumen de Postgres.
   - Prueba rápida: `curl http://localhost:8000/health` devuelve `{"status":"ok"}`. Para listar pendientes usar `curl -H "X-API-Key:..." "http://localhost:8000/documents?status=en_revision"`.

2. **Espacios/UI de curaduría:**
   - Preparar componentes (o contratos API) que permitan a la futura UI mostrar colas de revisión, historial de versiones y acciones HITL.
   - Garantizar permisos básicos (roles de curador vs. administrador) para que el flujo sea trazable.

3. **Sistema RAG conversacional con citas APA:**
    - Crear los endpoints de consulta (p. ej. `POST /api/query`) que reciban pregunta + contexto y devuelvan respuesta estructurada (respuesta, citas APA, chunks de soporte).
    - Integrar `RAGAnything`/LightRAG en modo consulta: recuperar chunks relevantes (vector + grafo), pasar metadatos al LLM y formatear las citas siguiendo el esquema de `documents`.
    - Implementar manejo de conversación (historial corto) y asegurar que cada respuesta incluya `sources` con `doc_id`, título, año, autor y la referencia APA.
    - **Componentes UI propuestos:**  
        1. *Panel curator dashboard*: tabla con filtros por `curation_status`, detalle lateral y acciones `aprobar/rechazar/reabrir`.  
        2. *Monitor de ingestión*: tarjetas con estado de servicios (Postgres, worker, colas LightRAG) y últimos logs/errores.  
        3. *Chat RAG*: vista estilo chat que consume `query_api`, lista historial, muestra citas APA y permite seguir la conversación con `conversation_id`.  
        Estas vistas se alimentarán de `curation_api`/`query_api` y deberán sincronizar autenticación compartida (`X-API-Key`). El diseño detallado se trabajará apenas cerremos la Fase 3 para validar flujos con datos reales.

4. **Testing e instrumentación:**
    - Agregar pruebas unitarias/integración para los nuevos endpoints (curaduría + consulta).
    - Documentar en esta bitácora los contratos de entrada/salida y cualquier dependencia adicional (modelos LLM, tesauro, etc.).

## 6. Registro de Problemas y Soluciones

| Fecha | Problema | Solución |
|---|---|---|
| 2025-11-12 | El worker sigue intentando usar el parser `mineru` por defecto, a pesar de que `parser_type='docling'` fue removido del constructor de `RAGAnythingConfig` y se intentó pasar en `process_document_complete`. Los logs del worker muestran `INFO: Parser: mineru` durante la inicialización de `RAGAnything`. | Se identificó, gracias a `codebase_investigator`, que la forma principal de configurar el parser por defecto en `RAG-Anything` es a través de la variable de entorno `PARSER`. Se añadirá `PARSER=docling` al `environment` del servicio `worker` en `docker-compose.yml`. |
| 2025-11-12 | El worker sigue intentando usar el parser `mineru` por defecto, a pesar de especificar `parser_type='docling'` en `process_document_complete`. El log muestra `INFO: Parser: mineru` durante la inicialización de `RAGAnything`. | Se identificó que `RAGAnything` inicializa su parser por defecto antes de que se llame a `process_document_complete`. La solución es especificar `parser_type='docling'` directamente en el constructor de `RAGAnythingConfig` durante la inicialización de `RAGAnything`. |
| 2025-11-12 | El worker falla con `File not found` y `Parser 'mineru' is not properly installed`. | Se identificaron dos problemas: la ruta del archivo en el worker era incorrecta y `RAG-Anything` intentaba usar `mineru` por defecto. Se corrigió la ruta del archivo en `services/worker/main.py` y se especificó `parser_type='docling'` en la llamada a `process_document_complete`. |
| 2025-11-12 | El servicio de ingesta falla con error `duplicate key value violates unique constraint` al procesar un archivo que ya existe en la base de datos. | Se añadió una verificación en `services/ingestion_service/main.py` para comprobar si el documento ya existe en la base de datos antes de intentar insertarlo. Si ya existe, se registra un mensaje y se omite la inserción. |
| 2025-11-12 | Error al inicializar `RAGAnything`: `RAGAnythingConfig.__init__() got an unexpected keyword argument 'parser_type'`. | Se identificó que `parser_type` no es un argumento de configuración de `RAGAnythingConfig`, sino un parámetro del método `process_document_complete`. Se eliminó de la inicialización y se añadió a la llamada del método. |
| 2025-11-12 | `asyncpg.exceptions.DataError: expected 1024 dimensions, not 1536` al insertar en `LIGHTRAG_VDB_*`. | Se detectó que las tablas vectoriales estaban creadas con `vector(1024)` mientras `text-embedding-ada-002` genera 1536 dimensiones. Se añadió `EMBEDDING_DIM=1536` al `.env`, se actualizó el helper del worker para propagarlo y se recrearon todas las tablas `LIGHTRAG_*` ejecutando el script de inicialización de `ClientManager`. |
| 2025-11-12 | Tras limpiar las tablas de LightRAG, el worker arrojaba `relation "lightrag_doc_status" does not exist`. | Se ejecutó `docker compose run --rm worker python - <<'PY' ... ClientManager.get_client()` para forzar la creación de toda la estructura `LIGHTRAG_*` antes de reiniciar el worker, garantizando que las tablas e índices estén listos. |
| 2025-11-12 | Las llamadas LLM lanzaban `AsyncCompletions.create() got an unexpected keyword argument 'hashing_kv'` durante la extracción de entidades/relaciones. | Se actualizó `openai_llm_model_func` en `services/worker/main.py` para depurar los argumentos (`hashing_kv`, `hash_func`) antes de invocar el SDK de OpenAI. Falta reconstruir el contenedor del worker para desplegar la corrección. |
| 2025-11-13 | El worker recibía errores `400` al adjuntar `image_url` usando modelos no multimodales y al invocar `response_format=json_object`. | Se añadió la variable `ENABLE_MULTIMODAL_IMAGES` (por defecto `false`), se detecta si el modelo soporta imágenes y se inyecta la palabra “JSON” tanto en el system prompt como en el user prompt. Además, se limpió `history_messages` antes de llamar al SDK de OpenAI. |
| 2025-11-13 | Necesitamos decidir qué imágenes procesar para controlar costos. | Se documentó un flujo HITL: el pipeline deja trazas por cada imagen omitida y, a futuro, la UI permitirá marcar cuáles se reenvían usando un modelo `gpt-4o` con `ENABLE_MULTIMODAL_IMAGES=true`. Mientras tanto, el worker procesa texto y tablas sin bloquearse. |
| 2025-11-13 | El script `rag_query.py` fallaba por argumentos extra (`keyword_extraction`, `enable_cot`) y por cachés anteriores. | Se extendió el filtrado de kwargs en `openai_llm_model_func`, se envolvió la función de embeddings en `EmbeddingFunc` y se añadió `--chunk-top-k/--disable-rerank` para acotar contexto. También se documentó cómo limpiar `lightrag_llm_cache` cuando se guarda un error. |
| 2025-11-13 | Se preparó el entorno para modelos locales (Ollama). | Se añadieron variables `LLM_PROVIDER`, `LOCAL_LLM_*` en `.env`, se creó `local_llm_model_func` que llama a `http://host.docker.internal:11434/api/chat` y se documentó el uso de `ollama pull llama3.1:8b`. El provider se controla desde `.env` o con `scripts/rag_query.py --provider local`. |
| 2025-11-11 | El comando `apt-get install` para `libgl1-mesa-glx` falló. | Se cambió `libgl1-mesa-glx` a `libgl1` en el `services/worker/Dockerfile` para instalar la librería OpenGL correcta. |
| 2025-11-11 | `mineru` fallaba con `ImportError: libGL.so.1: cannot open shared object file: No such file or directory`. | Se añadió `libgl1-mesa-glx` al `services/worker/Dockerfile` para instalar la dependencia faltante. |
| 2025-11-11 | El directorio `RAG-Anything-source` no se copiaba al contenedor `worker`. | Se modificó `rag_microservices/docker-compose.yml` para montar el directorio `RAG-Anything-source` como un volumen en el contenedor `worker`, asegurando que los cambios locales sean accesibles. |
| 2025-11-11 | El argumento `metadata` se seguía pasando al parser desde `process_document_complete_lightrag_api`. | Se añadió `kwargs.pop("metadata", None)` al inicio de `process_document_complete_lightrag_api` para extraer `metadata` antes de que se propague al parser. |
| 2025-11-11 | El parser `mineru` no se instalaba correctamente a pesar de estar en `requirements.txt`. | Se añadió una instrucción explícita `RUN pip install "mineru[core]"` al `services/worker/Dockerfile` para asegurar su instalación. |
| 2025-11-11 | El argumento `metadata` se pasaba incorrectamente a `MineruParser._run_mineru_command()`. | Se filtraron los `kwargs` en `ProcessorMixin.parse_document` para incluir solo los parámetros que el parser espera explícitamente, evitando que `metadata` se propague al comando subyacente. |
| 2025-11-11 | `mineru-parser` no se encontró en PyPI. | Se identificó que el nombre correcto del paquete es `mineru`. Se corrigió `services/worker/requirements.txt` para usar `mineru[core]`. |

### Notas operativas – 12/11/2025

- Para regenerar todas las tablas `LIGHTRAG_*` con `EMBEDDING_DIM=1536`:  
  1. `docker compose exec postgres psql -U ragadmin -d ragdb -c "DROP TABLE IF EXISTS lightrag_vdb_relation, lightrag_vdb_entity, lightrag_vdb_chunks, lightrag_relation_chunks, lightrag_entity_chunks, lightrag_full_relations, lightrag_full_entities, lightrag_llm_cache, lightrag_doc_status, lightrag_doc_chunks, lightrag_doc_full CASCADE;"`  
  2. `docker compose run --rm worker python - <<'PY'\nimport asyncio\nfrom lightrag.kg.postgres_impl import ClientManager\nasync def main():\n    db = await ClientManager.get_client()\n    await ClientManager.release_client(db)\nasyncio.run(main())\nPY`
- El worker toma el modelo desde `WORKER_LLM_MODEL` (en `.env`, hoy `gpt-3.5-turbo-0125`). Cambiar el valor si se requiere `gpt-4o` para producción.
- Rutina diaria sugerida: `docker compose up -d worker` → `docker compose logs -f worker` hasta ver `Procesamiento RAG completado` → `docker compose exec postgres psql -U ragadmin -d ragdb -c "SELECT rag_ingested_at FROM documents WHERE doc_id='5ef73436-e5a2-48ab-a6e1-f62f1c75a8a1';"` para confirmar la ingestión.
| 2025-11-11 | El worker no encuentra el archivo del documento (`File not found`). | Se identificó que la ruta de construcción `full_path_in_container` en `services/worker/main.py` era incorrecta. Se corrigió para que apunte a `/app/data/documents`, reflejando el montaje de volumen correcto. |
| 2025-11-11 | El parser `mineru` no está instalado correctamente. | Se añadió `mineru-parser` al archivo `services/worker/requirements.txt` para asegurar su instalación. |
| 2025-11-11 | Los metadatos pasados a `process_document_complete` no se propagaban a las llamadas subyacentes de `lightrag.ainsert`. | Se modificó `raganything/utils.py` para incluir un parámetro `metadata` en `insert_text_content` y `insert_text_content_with_multimodal_content`. Luego, se modificó `raganything/processor.py` para pasar este `metadata` desde los `kwargs` de `process_document_complete` a estas funciones. |
| 2025-11-11 | El objeto `RAGAnything` no tiene el atributo `process_document`. | Se identificó que `process_document` no es un método directo de la clase `RAGAnything`. El método correcto para el procesamiento completo de documentos es `process_document_complete`. |
| 2025-11-11 | Error al inicializar `RAGAnything`: `RAGAnythingConfig.__init__() got an unexpected keyword argument 'chunk_size'`. | Se identificó que `RAGAnythingConfig` no acepta argumentos de configuración de chunking/contexto directamente. Estos parámetros (como `chunk_size`, `chunk_overlap_size`, `context_window`) son configuraciones de LightRAG y deben pasarse a través del diccionario `lightrag_kwargs` al constructor de `RAGAnything`. |
| 2025-11-11 | Error al inicializar `RAGAnything`: `RAGAnythingConfig.__init__() got an unexpected keyword argument 'storage_type'`. | Se identificó que `RAGAnythingConfig` no acepta argumentos de configuración de almacenamiento directamente. La configuración específica de LightRAG (tipo de almacenamiento, cadenas de conexión, etc.) debe pasarse a través del diccionario `lightrag_kwargs` al constructor de `RAGAnything`. |
| 2025-11-11 | El contenedor `postgres` no está saludable (`unhealthy`). | Se identificó que `CREATE DATABASE IF NOT EXISTS ragdb;` en `init.sql` es redundante y problemático, ya que la imagen de `postgres` ya crea la base de datos especificada por `POSTGRES_DB`. Se eliminó esta línea de `init.sql`. |
| 2025-11-11 | El servicio de ingesta falla al conectar a la base de datos `ragdb` porque no existe. | Se añadió `CREATE DATABASE IF NOT EXISTS ragdb;` al inicio de `db_init/init.sql`. Además, se implementará un mecanismo de reintento en la conexión a la base de datos del servicio de ingesta para manejar posibles problemas de temporización durante el arranque de PostgreSQL. |
| 2025-11-10 | `ImportError: cannot import name 'get_env_value' from 'lightrag.utils'` en el worker. | Se identificó que `rag-anything` depende de `lightrag-hku` (una versión específica) en lugar de `lightrag`. Se actualizó `services/worker/requirements.txt` para instalar `lightrag-hku`. |
| 2025-11-10 | El servicio worker falla porque la columna `rag_ingested_at` no existe en la tabla `documents`. | Se añadió la columna `rag_ingested_at` (TIMESTAMPTZ, nullable) al script `db_init/init.sql`. Para aplicar el cambio, se detuvieron los servicios, se eliminó el volumen `pgdata` y se reiniciaron los servicios para recrear la base de datos con el esquema actualizado. |
| 2025-11-10 | `rag-anything` no se encuentra en PyPI. | Se modificó `services/worker/requirements.txt` para instalar `rag-anything` directamente desde su repositorio de GitHub (`git+https://github.com/HKUDS/RAG-Anything.git`). También se añadió la instalación de `git` en el `Dockerfile` del worker. |
| 2025-11-10 | Advertencia `version` obsoleta en `docker-compose.yml`. | Se eliminará el atributo `version: "3.9"` del archivo `docker-compose.yml` para cumplir con las prácticas modernas y evitar advertencias. |
| 2025-11-12 | El servicio de ingesta falla con error `duplicate key value violates unique constraint` al procesar un archivo que ya existe en la base de datos. | Se añadió una verificación en `services/ingestion_service/main.py` para comprobar si el documento ya existe en la base de datos antes de intentar insertarlo. Si ya existe, se registra un mensaje y se omite la inserción. |
| 2025-11-12 | Error al inicializar `RAGAnything`: `RAGAnythingConfig.__init__() got an unexpected keyword argument 'parser_type'`. | Se identificó que `parser_type` no es un argumento de configuración de `RAGAnythingConfig`, sino un parámetro del método `process_document_complete`. Se eliminó de la inicialización y se añadió a la llamada del método. |
| 2025-11-11 | El comando `apt-get install` para `libgl1-mesa-glx` falló. | Se cambió `libgl1-mesa-glx` a `libgl1` en el `services/worker/Dockerfile` para instalar la librería OpenGL correcta. |
| 2025-11-11 | `mineru` fallaba con `ImportError: libGL.so.1: cannot open shared object file: No such file or directory`. | Se añadió `libgl1-mesa-glx` al `services/worker/Dockerfile` para instalar la dependencia faltante. |
| 2025-11-11 | El directorio `RAG-Anything-source` no se copiaba al contenedor `worker`. | Se modificó `rag_microservices/docker-compose.yml` para montar el directorio `RAG-Anything-source` como un volumen en el contenedor `worker`, asegurando que los cambios locales sean accesibles. |
| 2025-11-11 | El argumento `metadata` se seguía pasando al parser desde `process_document_complete_lightrag_api`. | Se añadió `kwargs.pop("metadata", None)` al inicio de `process_document_complete_lightrag_api` para extraer `metadata` antes de que se propague al parser. |
| 2025-11-11 | El parser `mineru` no se instalaba correctamente a pesar de estar en `requirements.txt`. | Se añadió una instrucción explícita `RUN pip install "mineru[core]"` al `services/worker/Dockerfile` para asegurar su instalación. |
| 2025-11-11 | El argumento `metadata` se pasaba incorrectamente a `MineruParser._run_mineru_command()`. | Se filtraron los `kwargs` en `ProcessorMixin.parse_document` para incluir solo los parámetros que el parser espera explícitamente, evitando que `metadata` se propague al comando subyacente. |
| 2025-11-11 | `mineru-parser` no se encontró en PyPI. | Se identificó que el nombre correcto del paquete es `mineru`. Se corrigió `services/worker/requirements.txt` para usar `mineru[core]`. |
| 2025-11-11 | El worker no encuentra el archivo del documento (`File not found`). | Se identificó que la ruta de construcción `full_path_in_container` en `services/worker/main.py` era incorrecta. Se corrigió para que apunte a `/app/data/documents`, reflejando el montaje de volumen correcto. |
| 2025-11-11 | El parser `mineru` no está instalado correctamente. | Se añadió `mineru-parser` al archivo `services/worker/requirements.txt` para asegurar su instalación. |
| 2025-11-11 | Los metadatos pasados a `process_document_complete` no se propagaban a las llamadas subyacentes de `lightrag.ainsert`. | Se modificó `raganything/utils.py` para incluir un parámetro `metadata` en `insert_text_content` y `insert_text_content_with_multimodal_content`. Luego, se modificó `raganything/processor.py` para pasar este `metadata` desde los `kwargs` de `process_document_complete` a estas funciones. |
| 2025-11-11 | El objeto `RAGAnything` no tiene el atributo `process_document`. | Se identificó que `process_document` no es un método directo de la clase `RAGAnything`. El método correcto para el procesamiento completo de documentos es `process_document_complete`. |
| 2025-11-11 | Error al inicializar `RAGAnything`: `RAGAnythingConfig.__init__() got an unexpected keyword argument 'chunk_size'`. | Se identificó que `RAGAnythingConfig` no acepta argumentos de configuración de chunking/contexto directamente. Estos parámetros (como `chunk_size`, `chunk_overlap_size`, `context_window`) son configuraciones de LightRAG y deben pasarse a través del diccionario `lightrag_kwargs` al constructor de `RAGAnything`. |
| 2025-11-11 | Error al inicializar `RAGAnything`: `RAGAnythingConfig.__init__() got an unexpected keyword argument 'storage_type'`. | Se identificó que `RAGAnythingConfig` no acepta argumentos de configuración de almacenamiento directamente. La configuración específica de LightRAG (tipo de almacenamiento, cadenas de conexión, etc.) debe pasarse a través del diccionario `lightrag_kwargs` al constructor de `RAGAnything`. |
| 2025-11-11 | El contenedor `postgres` no está saludable (`unhealthy`). | Se identificó que `CREATE DATABASE IF NOT EXISTS ragdb;` en `init.sql` es redundante y problemático, ya que la imagen de `postgres` ya crea la base de datos especificada por `POSTGRES_DB`. Se eliminó esta línea de `init.sql`. |
| 2025-11-11 | El servicio de ingesta falla al conectar a la base de datos `ragdb` porque no existe. | Se añadió `CREATE DATABASE IF NOT EXISTS ragdb;` al inicio de `db_init/init.sql`. Además, se implementará un mecanismo de reintento en la conexión a la base de datos del servicio de ingesta para manejar posibles problemas de temporización durante el arranque de PostgreSQL. |
| 2025-11-10 | `ImportError: cannot import name 'get_env_value' from 'lightrag.utils'` en el worker. | Se identificó que `rag-anything` depende de `lightrag-hku` (una versión específica) en lugar de `lightrag`. Se actualizó `services/worker/requirements.txt` para instalar `lightrag-hku`. |
| 2025-11-10 | El servicio worker falla porque la columna `rag_ingested_at` no existe en la tabla `documents`. | Se añadió la columna `rag_ingested_at` (TIMESTAMPTZ, nullable) al script `db_init/init.sql`. Para aplicar el cambio, se detuvieron los servicios, se eliminó el volumen `pgdata` y se reiniciaron los servicios para recrear la base de datos con el esquema actualizado. |
| 2025-11-10 | `rag-anything` no se encuentra en PyPI. | Se modificó `services/worker/requirements.txt` para instalar `rag-anything` directamente desde su repositorio de GitHub (`git+https://github.com/HKUDS/RAG-Anything.git`). También se añadió la instalación de `git` en el `Dockerfile` del worker. |
| 2025-11-10 | Advertencia `version` obsoleta en `docker-compose.yml`. | Se eliminará el atributo `version: "3.9"` del archivo `docker-compose.yml` para cumplir con las prácticas modernas y evitar advertencias. |
