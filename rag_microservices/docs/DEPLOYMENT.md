# 🚀 Deployment Guide - RAG Microservices

## 📋 Tabla de Contenidos
- [Requisitos Previos](#requisitos-previos)
- [Primera Instalación](#primera-instalación)
- [Migración desde OpenAI a Gemini](#migración-desde-openai-a-gemini)
- [Configuración Avanzada](#configuración-avanzada)
- [Troubleshooting](#troubleshooting)

---

## Requisitos Previos

### Software
- **Docker** >= 20.10
- **Docker Compose** >= 2.0
- **Git**

### Claves API Requeridas
- **Gemini API Key** (obligatorio) - [Obtener en Google AI Studio](https://aistudio.google.com/)
- **OpenAI API Key** (opcional, solo como fallback)
- **Groq API Key** (opcional, pero tiene límites estrictos - NO recomendado)

---

## Primera Instalación

### 1. Clonar Repositorio
```bash
git clone <repository-url>
cd rag_microservices
```

### 2. Configurar Variables de Entorno
```bash
# Copiar template
cp .env.example .env

# Editar .env con tus claves
nano .env  # o tu editor preferido
```

**Variables CRÍTICAS a configurar:**
```env
# OBLIGATORIO
GEMINI_API_KEY=<tu_clave_aqui>

# Verificar estas están correctas
EMBEDDING_PROVIDER=gemini
EMBEDDING_MODEL=models/text-embedding-004
EMBEDDING_DIM=768
LLM_PROVIDER=gemini
```

Ver `.env.example` para documentación completa de cada variable.

### 3. Levantar Servicios
```bash
# Build y levantar todos los servicios
docker-compose up -d --build

# Verificar que están corriendo
docker-compose ps
```

### 4. Verificar Logs
```bash
# Todos los servicios
docker-compose logs -f

# Solo worker (importante para ver ingesta)
docker-compose logs worker -f

# Solo query_api
docker-compose logs query_api -f
```

### 5. Acceder a la Aplicación
- **Frontend:** http://localhost:5173
- **API:** http://localhost:8100
- **API Docs:** http://localhost:8100/docs

---

## Migración desde OpenAI a Gemini

**¿Cuándo necesitas esto?**
- Si ya tienes un deployment existente con embeddings de OpenAI (1536 dims)
- Quieres cambiar a Gemini para reducir costos (768 dims)

**ADVERTENCIA:** Este proceso eliminará todos los vectores y grafos existentes. Haz backup primero.

### Paso 1: Backup de Base de Datos
```bash
# Crear backup
docker-compose exec postgres pg_dump -U ragadmin ragdb > backup_$(date +%Y%m%d_%H%M%S).sql
```

### Paso 2: Detener Worker
```bash
docker-compose stop worker
```

### Paso 3: Ejecutar Migración de Schema
```bash
# Ejecutar script de migración
docker-compose exec postgres psql -U ragadmin -d ragdb -f /docker-entrypoint-initdb.d/migration_768dims.sql
```

El script hará:
1. Drop HNSW indexes existentes
2. Alterar columnas de `vector(1536)` a `vector(768)`
3. Recrear indexes HNSW con parámetros de `.env`

### Paso 4: Limpiar Datos Incompatibles
```bash
# Truncar vectores y grafo antiguo
docker-compose run --rm worker python /app/services/worker/reset_kb.py
```

### Paso 5: Actualizar .env
```env
# Verificar estas están configuradas
EMBEDDING_PROVIDER=gemini
EMBEDDING_DIM=768
GEMINI_API_KEY=<tu_clave>
```

### Paso 6: Reiniciar Servicios
```bash
# Rebuild worker con nueva config
docker-compose up -d --build worker

# Verificar logs
docker-compose logs worker -f
```

**Validación:** Deberías ver en logs:
```
INFO: Processing d-id: <uuid>
INFO: Embedding func: 8 new workers initialized
```

---

## Configuración Avanzada

### Parámetros de LLM Personalizados

Todas las variables están en `.env`. Ejemplos de ajustes comunes:

#### Aumentar Creatividad en Respuestas
```env
LLM_TEMPERATURE_SYNTHESIS=0.9  # Default: 0.7, Max: 1.0
```

#### Respuestas Más Largas
```env
LLM_MAX_TOKENS_SYNTHESIS=1000  # Default: 500
```

#### Ajustar Rate Limits Worker
```env
WORKER_BACKOFF_DELAYS=10,30,60,120  # Más agresivo (default: 30,60,120,300)
MAX_RETRIES=5  # Default: 3
```

#### Tuning de HNSW Indexes (Performance vs Memoria)
```env
# Mejor recall, más memoria
HNSW_M=32  # Default: 16
HNSW_EF_CONSTRUCTION=128  # Default: 64

# Más rápido, menos precisión
HNSW_M=8
HNSW_EF_CONSTRUCTION=32
```

**IMPORTANTE:** Cambios en `HNSW_*` requieren recrear indexes:
```bash
docker-compose down
# Editar .env
docker-compose up -d postgres
docker-compose exec postgres psql -U ragadmin -d ragdb -f /docker-entrypoint-initdb.d/migration_768dims.sql
docker-compose up -d
```

### Multi-Stage Deployment (Dev → Staging → Prod)

#### Development
```env
# .env.dev
LLM_PROVIDER=gemini
WORKER_BACKOFF_BASE=10  # Más rápido para testing
```

#### Staging
```env
# .env.staging
LLM_PROVIDER=gemini
# Usar Gemini Pro para validación de calidad
WORKER_LLM_MODEL=gemini-1.5-pro
```

#### Production
```env
# .env.prod
LLM_PROVIDER=gemini
WORKER_LLM_MODEL=gemini-1.5-flash  # Balance costo/velocidad
HNSW_M=24  # Mejor que default
```

---

## Troubleshooting

### Error: "Rate limit reached for Groq"
**Solución:**
```bash
# Opción 1: Deshabilitar Groq completamente
# En .env:
GROQ_API_KEY=
LLM_PROVIDER=gemini

# Opción 2: Esperar 24h (reset diario de Groq)
```

### Error: "expected 1536 dimensions, not 768"
**Causa:** Tablas DB tienen schema antiguo (OpenAI 1536 dims).

**Solución:** Ejecutar migración completa (ver sección arriba).

### Worker No Procesa Documentos
**Checklist:**
1. Verificar documento está en estado `validado`:
   ```sql
   SELECT doc_id, title, curation_status FROM documents;
   ```

2. Verificar logs del worker:
   ```bash
   docker-compose logs worker --tail 100
   ```

3. Verificar claves API:
   ```bash
   docker-compose run --rm worker python -c "import os; print('GEMINI_API_KEY:', os.getenv('GEMINI_API_KEY')[:10] + '...')"
   ```

### Frontend No Conecta con API
**Verificar .env:**
```env
VITE_API_URL=http://localhost:8100
```

**Rebuild frontend:**
```bash
docker-compose up -d --build frontend
```

### Postgres "relation does not exist"
**Causa:** Tablas no inicializadas.

**Solución:**
```bash
# Recrear DB desde cero
docker-compose down -v  # ADVERTENCIA: Elimina todos los datos
docker-compose up -d postgres
# Esperar 10 segundos
docker-compose up -d
```

---

## Actualización de Servicios

### Update Code (Git Pull)
```bash
git pull origin main
docker-compose up -d --build  # Rebuild solo servicios modificados
```

### Update .env Variables
```bash
nano .env  # Editar
docker-compose restart  # Aplicar cambios
```

### Rollback a Versión Anterior
```bash
git checkout <commit-hash>
docker-compose up -d --build
```

---

## Monitoreo

### Logs en Tiempo Real
```bash
# Todos los servicios
docker-compose logs -f

# Con filtrado (solo errores)
docker-compose logs -f | grep ERROR
```

### Verificar Salud de Servicios
```bash
# Health check endpoints
curl http://localhost:8100/health
curl http://localhost:8100/telemetry/metrics
```

### Uso de Recursos
```bash
# CPU/Memoria por servicio
docker stats

# Espacio en disco
docker system df
```

---

## Backup y Restore

### Backup Manual
```bash
# Database
docker-compose exec postgres pg_dump -U ragadmin ragdb > backup.sql

# Documents y thumbnails
tar -czf documents_backup.tar.gz \
  ./data/documents \
  ./data/thumbnails
```

### Restore
```bash
# Database
docker-compose exec -T postgres psql -U ragadmin -d ragdb < backup.sql

# Documents
tar -xzf documents_backup.tar.gz
```

---

## Checklist Pre-Deploy a Servidor

- [ ] `.env` configurado con claves de producción
- [ ] `GEMINI_API_KEY` from tier **Paid** (no Free)
- [ ] Firewall configurado (puertos 8100, 5173)
- [ ] SSL/HTTPS configurado (nginx reverse proxy)
- [ ] Backup automático configurado (cron)
- [ ] Logs rotación configurada
- [ ] Monitoreo externo (UptimeRobot, etc)
- [ ] Dominio DNS configurado

---

## Soporte

- **Logs:** Revisar `/var/log/docker/` o `docker-compose logs`
- **Documentación:** Ver `/docs` para arquitectura
- **Variables:** Ver `.env.example` para referencia completa
