# Arquitectura del Sistema y Modificaciones Críticas

Este documento consolida la arquitectura técnica del sistema RAG, detallando los componentes, el flujo de datos y las modificaciones críticas realizadas para estabilizar la ingesta de documentos masivos y el correcto funcionamiento del LLM Local.

## 1. Resumen de Estabilidad

El sistema ha alcanzado un estado de madurez que permite:
- **Ingesta Robusta:** Procesamiento de documentos complejos sin errores 500 y con persistencia garantizada.
- **LLM Híbrido:** Uso eficiente de LLM Local (Qwen) para tareas rutinarias (Decomposition, Metadata) con fallback inteligente y extracción robusta de JSON.
- **Recuperación Avanzada:** Pipeline de RAG con descomposición de consultas y síntesis final usando OpenAI.

---

## 2. Arquitectura de Componentes

### 2.1 Servicios Principales

| Componente | Ruta | Función |
|------------|------|---------|
| **Query API** | `services/query_api` | Gateway principal. Maneja uploads, autenticación y orquesta la consulta (RAG + Decomposition). Comparte volumen `/app/data` con el Worker. |
| **Worker** | `services/worker` | Procesador asíncrono. Ejecuta OCR (MinerU), Embedding y Construcción de Grafo (LightRAG). |
| **MinerU Service** | `mineru_service/mineru_server.py` | Servidor externo que gestiona la GPU para parseo de PDFs pesados. |
| **MinerU Client** | `services/worker/processors/external_mineru_parser.py` | Adaptador que descarga la carga de procesamiento del Worker al Servicio MinerU. |

### 2.2 Flujo de Datos (Pipeline de Ingesta)

1.  **Frontend/API:** Usuario sube PDF. API guarda en disco compartido (`/app/data`).
2.  **Worker:** Detecta tarea. Valida acceso al archivo (gracias al volumen compartido).
3.  **MinerU Extraction:** Envía PDF al `MinerU Service` (Puerto 8200). Recibe JSON estructurado.
4.  **Graph Construction (LightRAG):**
    - Parche de Timeout (20 min) permite procesar documentos largos.
    - **Local LLM (Qwen):** Extrae entidades y relaciones.
    - **Regex Cleaner:** Intercepta la salida del LLM local para limpiar "ruido" conversacional y extraer JSON válido.
5.  **Persistencia:** Datos guardados en Neo4j (Grafo) y Postgres (Vectores + Metadatos).

### 2.3 Flujo de Consulta (Retrieval Pipeline)

1.  **Input:** Usuario envía pregunta compleja.
2.  **Decomposition:** API llama al LLM Local (con parche Regex) para dividir la pregunta en sub-queries atómicas.
3.  **Parallel Retrieval:** Se buscan fragmentos relevantes para cada sub-query en paralelo.
4.  **Synthesis:** OpenAI (GPT-4o) recibe todo el contexto y genera una respuesta final cohesiva.

---

## 3. Modificaciones Críticas ("Parches")

### 3.1 Parche de Estabilidad: LLM Local JSON (Regex + Prompts)

**Problema:** El modelo local (Qwen) añadía texto conversacional ("Aquí está tu JSON...") o bloques Markdown incorrectos, rompiendo el parseo `json.loads()`.

**Solución:**
- **Código:** Se implementó un extractor basado en **expresiones regulares (Regex)** en `rag_processor.py` y `query_decomposition.py` que ignora todo el texto fuera del primer objeto JSON válido.
- **Prompts:** Se endurecieron las instrucciones del sistema ("No Markdown", "No Explanations") en `custom_prompts.py`.

### 3.2 Volumen Compartido (Shared Storage)

**Problema:** El Worker no encontraba los archivos subidos por la API debido al aislamiento de contenedores.

**Solución:**
- Se configuró el volumen `./data:/app/data` en ambos servicios (`query_api` y `worker`) en `docker-compose.yml`, garantizando acceso físico al mismo archivo.

### 3.3 Parche Crítico: Timeout de LightRAG

**Problema:** `LightRAG` imponía un timeout de 360s insuficiente para indexar grafos grandes.

**Solución:** Money-patching en `rag_processor.py` para forzar `max_execution_timeout = 1200` (20 minutos).

### 3.4 Integración MinerU Externo (Anti-OOM)

**Problema:** Ejecutar MinerU dentro del worker causaba `Out Of Memory`.

**Solución:** Delegación a servicio externo dedicado (`mineru_service`) con particionamiento de páginas (chunks de 50 págs).

---

## 4. Archivo de Experimentos (Deprecated)

*Ver documento `archived_experiments.md` para detalles de enfoques descartados (como MinerU in-process).*

---

## 5. Referencias

- **[Guía de Despliegue](production_deployment_guide.md)**
- **[Plan de Pruebas](comprehensive_test_plan.md)**
- **[Registro de Problemas Solucionados](troubleshooting_logs.md)**
