# Arquitectura del Sistema RAG - Documentación Técnica

## 1. Visión General

El sistema RAG (Retrieval-Augmented Generation) es una arquitectura de microservicios que permite:

- Ingesta automática de documentos PDF
- Extracción de metadatos con LLM
- Curaduría humana (HITL - Human-in-the-Loop)
- Procesamiento RAG multimodal con LightRAG
- Consultas conversacionales con referencias APA
- Telemetría y tracking de costos

## 2. Arquitectura de Microservicios

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React)                         │
│                  http://localhost:3000                      │
│         (Repositorio, Curaduría, Chat, Telemetría)         │
└────────────────┬────────────────────────────────────────────┘
                 │
                 │ HTTP/REST
                 │
┌────────────────▼────────────────────────────────────────────┐
│              Query API (FastAPI)                            │
│                http://localhost:8100                        │
│  - Endpoints de documentos (/documents)                    │
│  - Endpoints de consultas RAG (/query)                     │
│  - Endpoints de telemetría (/telemetry)                    │
└─────┬──────────────────────┬─────────────────┬─────────────┘
      │                      │                 │
      │                      │                 │
┌─────▼──────┐    ┌─────────▼──────┐   ┌─────▼──────────┐
│ PostgreSQL │    │   Neo4j        │   │    Redis       │
│ (pgvector) │    │   (Grafo)      │   │  (Historial)   │
│  :5432     │    │    :7474       │   │    :6379       │
└────────────┘    └────────────────┘   └────────────────┘
      ▲                    ▲                   ▲
      │                    │                   │
      │                    │                   │
┌─────┴──────────┬─────────┴───────┬───────────┴────────────┐
│                │                 │                        │
│   Worker       │  Ingestion      │  Curation API         │
│   (Background) │  Service        │  (HITL)               │
│                │  (Watcher)      │  :8000                │
└────────────────┴─────────────────┴────────────────────────┘
                 │
                 │
        ┌────────▼────────┐
        │  Dashboard      │
        │  (Streamlit)    │
        │  :8501 (Admin)  │
        └─────────────────┘
```

## 3. Servicios

### 3.1 Query API (Puerto 8100)

**Responsabilidad:** API principal para el frontend React

**Endpoints Principales:**

- `GET /documents` - Listar documentos
- `GET /documents/search` - Búsqueda avanzada
- `POST /documents/analyze` - Analizar PDF con LLM
- `POST /documents/ingest` - Confirmar ingesta
- `PATCH /documents/{id}/status` - Actualizar estado de curaduría
- `POST /query` - Consulta RAG
- `POST /query/stream` - Consulta RAG con SSE
- `GET /telemetry/overview` - Métricas de uso
- `GET /telemetry/costs-by-service` - Costos por servicio

**Tecnologías:**

- FastAPI
- psycopg2 (PostgreSQL)
- LightRAG (para consultas)

### 3.2 Worker (Background)

**Responsabilidad:** Procesamiento RAG de documentos validados

**Flujo:**

1. Polling de documentos con `curation_status='validado'` y `rag_ingested_at IS NULL`
2. Procesamiento con RAG-Anything + LightRAG
3. Extracción de entidades y relaciones
4. Generación de embeddings
5. Almacenamiento en PostgreSQL (vectores) + Neo4j (grafo)
6. Registro de telemetría en `usage_metrics`
7. Actualización de `rag_ingested_at`

**Tecnologías:**

- **Modularidad:**
    - `main.py`: Orquestador principal.
    - `processors/`: Lógica de negocio (RAG, Documentos).
    - `utils/`: Helpers (Logger JSON, Manejo de errores).
    - `config.py`: Configuración centralizada.
- RAG-Anything
- LightRAG
- Docling/MinerU (parsers)
- Ollama (LLM local: qwen2.5:7b)
- nomic-embed-text (embeddings locales)

**Configuración Clave:**

- `LLM_PROVIDER=local` (usa Ollama en lugar de OpenAI)
- `CHUNK_SIZE=300` (reducido para evitar timeouts)
- `ENABLE_TABLE_PROCESSING=false` (desactivado por limitación de VRAM)
- `ENABLE_IMAGE_PROCESSING=false` (desactivado por limitación de VRAM)

### 3.3 Ingestion Service (Watcher)

**Responsabilidad:** Ingesta automática desde watch folder

**Flujo:**

1. Monitorea `data/watch/` con watchdog
2. Detecta nuevos PDFs
3. Extrae texto con pypdf
4. Llama a OpenAI (GPT-3.5) para extraer metadatos
5. Inserta en DB con status `en_revision`
6. Mueve archivo a `data/documents/`

**Sidecar Metadata:**
Si existe `archivo.pdf.meta.json`, usa esos metadatos en lugar de llamar al LLM.

### 3.4 Curation API (Puerto 8000)

**Responsabilidad:** Endpoints de curaduría (legacy, ahora integrado en Query API)

### 3.5 Dashboard (Puerto 8501)

**Responsabilidad:** Dashboard administrativo con telemetría detallada

**Características:**

- Gráficos interactivos (Plotly)
- Métricas en tiempo real
- Desglose por servicio y modelo
- Análisis de ahorro (local vs hosted)
- **Acceso:** Solo administradores

**Tecnologías:**

- Streamlit
- Pandas
- Plotly

## 4. Base de Datos

### 4.1 PostgreSQL (pgvector)

**Tablas Principales:**

#### `documents`

```sql
CREATE TABLE documents (
    doc_id UUID PRIMARY KEY,
    title TEXT NOT NULL,
    corporate_author TEXT,
    individual_authors JSONB,
    publication_year INTEGER,
    summary_abstract TEXT,
    keywords_ocde JSONB,
    curation_status VARCHAR(20), -- 'pendiente', 'en_revision', 'validado', 'rechazado'
    digital_object_path TEXT,
    rag_ingested_at TIMESTAMP,
    curator_notes TEXT,
    curated_by TEXT,
    curated_at TIMESTAMP,
    deleted_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### `usage_metrics` (Telemetría)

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
    doc_id UUID,
    metadata JSONB
);
```

#### `users` (Autenticación)

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'invitado')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### Tablas LightRAG

- `lightrag_doc_status` - Estado de procesamiento RAG
- `lightrag_kv_store` - Almacén clave-valor
- `lightrag_chunks` - Chunks de texto con embeddings (vector)

### 4.2 Neo4j

**Propósito:** Almacenamiento de grafo de conocimiento

**Nodos:**

- Entidades extraídas de documentos
- Relaciones entre entidades

**Uso:**

- Búsqueda por grafo en consultas RAG
- Descubrimiento de conexiones entre documentos

### 4.3 Redis

**Propósito:** Historial conversacional

**Estructura:**

- Key: `conversation:{conversation_id}`
- Value: Lista de mensajes (pregunta/respuesta)

## 5. Frontend (React)

### 5.1 Estructura de Carpetas

```
rag-frontend/
├── src/
│   ├── components/
│   │   ├── common/        # Componentes reutilizables
│   │   ├── documents/     # Componentes de documentos
│   │   └── chat/          # Componentes de chat
│   ├── pages/
│   │   ├── Dashboard.tsx  # Dashboard de telemetría
│   │   ├── Repository.tsx # Repositorio de documentos
│   │   ├── Curation.tsx   # Interfaz de curaduría
│   │   └── Chat.tsx       # Chat RAG
│   ├── services/
│   │   └── api.ts         # Cliente de API (axios)
│   └── types/
│       └── index.ts       # TypeScript types
```

### 5.2 Tipos TypeScript

```typescript
interface Document {
  doc_id: string;
  title: string;
  corporate_author: string | null;
  individual_authors: string[];
  publication_year: number | null;
  summary_abstract: string;
  keywords_ocde: string[];
  curation_status: 'pendiente' | 'en_revision' | 'validado' | 'rechazado';
  digital_object_path: string;
  rag_ingested_at?: string;
  curator_notes?: string;
}

interface TelemetryOverview {
  total_cost: number;
  queries_today: number;
  docs_processed: number;
  avg_savings: number;
}

interface CostByService {
  service: string;
  cost: number;
  calls: number;
}
```

## 6. Flujos de Datos Detallados

### 6.1 Flujo de Ingesta (Upload Manual)

```
1. Usuario sube PDF en frontend
   ↓
2. POST /documents/analyze
   ↓
3. Query API:
   - Guarda PDF temporalmente (.tmp)
   - Extrae texto (pypdf)
   - Llama a LLM para metadatos
   ↓
4. Frontend muestra metadatos para revisión
   ↓
5. Usuario confirma/edita
   ↓
6. POST /documents/ingest
   ↓
7. Query API:
   - Crea sidecar .meta.json
   - Mueve PDF a watch/
   ↓
8. Ingestion Service detecta archivo
   ↓
9. Inserta en DB con status 'en_revision'
   ↓
10. Curador valida en frontend
   ↓
11. PATCH /documents/{id}/status → 'validado'
   ↓
12. Worker detecta documento validado
   ↓
13. Procesa con RAG-Anything
   ↓
14. Guarda en PostgreSQL + Neo4j
   ↓
15. Registra telemetría en usage_metrics
   ↓
16. Actualiza rag_ingested_at
```

### 6.2 Flujo de Consulta RAG

```
1. Usuario escribe pregunta en chat
   ↓
2. POST /query
   ↓
3. Query API:
   - Recupera historial (Redis)
   - Descompone pregunta (si habilitado)
   ↓
4. LightRAG:
   - Búsqueda vectorial (pgvector)
   - Búsqueda en grafo (Neo4j)
   - Recupera chunks relevantes
   ↓
5. LLM genera respuesta con contexto
   ↓
6. Query API:
   - Construye referencias APA
   - Guarda en historial (Redis)
   ↓
7. Frontend muestra respuesta + referencias
```

## 7. Telemetría y Monitoring

### 7.1 Puntos de Captura

**Worker:**

- Cada procesamiento RAG registra:
  - Tokens de entrada/salida
  - Modelo usado (qwen2.5:7b)
  - Costo estimado ($0 para local)
  - Doc ID procesado

**Query API:**

- Cada consulta registra:
  - Tokens de entrada/salida
  - Modelo usado (gpt-4o-mini)
  - Costo estimado (calculado)

**Ingestion Service:**

- Cada extracción de metadatos registra:
  - Tokens usados
  - Modelo (gpt-3.5-turbo)
  - Costo estimado

### 7.2 Dashboards

**Dashboard React (8100):**

- KPIs básicos
- Gráfico de costos por servicio (pie chart)
- Tabla de servicios con llamadas y costos

**Dashboard Streamlit (8501):**

- Métricas detalladas
- Gráficos de tendencias (línea temporal)
- Desglose por modelo
- Análisis de ahorro (local vs hosted)
- Tabla de operaciones recientes

- Tabla de operaciones recientes

## 8. Robustez y Mantenibilidad

### 8.1 Rate Limiting (SlowAPI)
Se utiliza `slowapi` con storage en memoria (expandible a Redis) para limitar el abuso.

- **Global:** 100 req/min
- **/auth/login:** 5 req/min (prevención fuerza bruta)
- **/query (Anónimo):** 10 req/min
- **/query (Auth):** Límites más relajados (configurables)

### 8.2 Deep Health Checks
Endpoint `/health` verifica conectividad real, no solo respuesta HTTP.

- **Postgres:** Ejecuta `SELECT 1` mediante pool de conexiones.
- **Neo4j:** Verifica conectividad del driver `bolt`.
- **Respuesta:** 
    - 200 OK: Todo conectado.
    - 503 Service Unavailable: Si falla alguna dependencia (incluye detalles JSON).

## 9. Autenticación y Seguridad

### 8.1 Sistema de Roles

- **admin**: Acceso total (gestión de usuarios, documentos, telemetría, configuración).
- **invitado**: Acceso de solo lectura (búsqueda y visualización de documentos, chat RAG).

### 8.2 Flujo de Autenticación (JWT)

1. **Login**: `POST /auth/login` con credenciales. Retorna `access_token` (corto plazo) y `refresh_token` (largo plazo).
2. **Acceso**: Requests incluyen header `Authorization: Bearer <access_token>`.
3. **Renovación**: `POST /auth/refresh` usa el refresh token para obtener un nuevo access token sin re-login.
4. **Logout**: (Cliente) Elimina tokens locales.

### 8.3 Medidas de Seguridad

- **Hashing**: Contraseñas almacenadas con **bcrypt**.
- **Tokens**: JWT firmados con algoritmo HS256 y clave secreta.
- **Protección**: Dependencias de FastAPI (`require_admin`, `require_invitado`) en cada endpoint crítico.

## 10. Configuración y Variables de Entorno

### 8.1 Variables Clave

```ini
# LLM Provider
LLM_PROVIDER=local                    # 'local' o 'openai'
LOCAL_LLM_MODEL=qwen2.5:7b
LOCAL_LLM_BASE_URL=http://172.17.0.1:11434
LOCAL_LLM_TIMEOUT=600

# Chunking
CHUNK_SIZE=300                        # Reducido para evitar timeouts
CHUNK_OVERLAP_SIZE=50

# Multimodal (Desactivado por VRAM)
ENABLE_TABLE_PROCESSING=false
ENABLE_IMAGE_PROCESSING=false

# Database
POSTGRES_DB=ragdb
POSTGRES_USER=ragadmin
POSTGRES_PASSWORD=<secret>
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Neo4j
LIGHTRAG_NEO4J_URI=bolt://neo4j:7687
LIGHTRAG_NEO4J_USERNAME=neo4j
LIGHTRAG_NEO4J_PASSWORD=<secret>
```

LIGHTRAG_NEO4J_PASSWORD=<secret>

# Auth
JWT_SECRET_KEY=<secret_random_string>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
```

## 11. Despliegue

### 9.1 Requisitos

**Hardware Mínimo:**

- CPU: 4 cores
- RAM: 16GB
- Disco: 50GB SSD
- GPU: 8GB VRAM (para LLM local)

**Hardware Recomendado:**

- CPU: Intel Core Ultra 9 (o similar)
- RAM: 32GB
- Disco: 100GB NVMe
- GPU: 16GB VRAM (para multimodal)

### 9.2 Comandos Docker

```bash
# Levantar servicios base
docker compose up -d postgres redis neo4j

# Levantar servicios de aplicación
docker compose up -d ingestion_service worker query_api dashboard

# Ver logs
docker compose logs -f worker

# Reconstruir servicios
docker compose build worker query_api
docker compose up -d worker query_api
```

docker compose up -d worker query_api
```

## 12. Troubleshooting

### 10.1 Worker no procesa documentos

- Verificar que `curation_status='validado'`
- Verificar que `rag_ingested_at IS NULL`
- Ver logs: `docker compose logs -f worker`

### 10.2 Timeout de 360s en LightRAG

- Reducir `CHUNK_SIZE` (actualmente 300)
- El timeout es interno de LightRAG y difícil de modificar
- Mitigación: chunks más pequeños procesan más rápido

### 10.3 Frontend no muestra documentos

- Verificar que query_api esté corriendo: `docker compose ps query_api`
- Verificar endpoint: `curl http://localhost:8100/documents`
- Ver logs: `docker compose logs -f query_api`

### 10.4 Telemetría vacía

- Verificar que worker esté guardando métricas
- Verificar tabla: `SELECT * FROM usage_metrics;`
- Verificar que el import de `token_tracker` funcione en worker
