# Plan de Optimización y Preparación para Producción

## 1. Auditoría del Sistema Actual

### 1.1 Estado de Servicios

- [x] PostgreSQL (pgvector) - Funcionando
- [x] Neo4j - Funcionando
- [x] Redis - Funcionando
- [x] Query API - Funcionando
- [x] Worker - Funcionando con LLM local
- [x] Ingestion Service - Funcionando
- [x] Dashboard Streamlit - Funcionando
- [x] Frontend React - Funcionando

### 1.2 Problemas Conocidos

1. **Timeout de 360s en LightRAG** - Mitigado con CHUNK_SIZE=300
2. **Multimodal desactivado** - Por limitación de VRAM (8GB)
3. **Sin autenticación** - Dashboards y APIs sin protección
4. **Sin rate limiting** - APIs expuestas sin límites
5. **Logs dispersos** - No hay centralización de logs

## 2. Plan de Optimización (Pre-Producción)

### Fase A: Limpieza y Optimización de Código

#### A1. Worker Service

**Tareas:**

- [ ] Revisar y optimizar `main.py` (817 líneas - muy largo)
- [ ] Separar lógica en módulos:
  - `worker/processors/rag_processor.py`
  - `worker/processors/metadata_processor.py`
  - `worker/utils/db_helpers.py`
- [ ] Mejorar manejo de errores con retry exponencial
- [ ] Agregar logging estructurado (JSON)
- [ ] Implementar health check endpoint

**Estimación:** 4 horas

#### A2. Query API

**Tareas:**

- [ ] Separar endpoints en routers:
  - `routers/documents.py`
  - `routers/query.py`
  - `routers/telemetry.py`
- [ ] Agregar validación de entrada (Pydantic)
- [ ] Implementar paginación en `/documents`
- [ ] Agregar cache de Redis para consultas frecuentes
- [ ] Documentar API con OpenAPI/Swagger

**Estimación:** 3 horas

#### A3. Ingestion Service

**Tareas:**

- [ ] Revisar lógica de watchdog
- [ ] Agregar validación de PDFs (tamaño, formato)
- [ ] Implementar cola de prioridades
- [ ] Mejorar extracción de metadatos (fallback si LLM falla)

**Estimación:** 2 horas

### Fase B: Seguridad y Robustez

#### B1. Autenticación y Autorización

**Tareas:**

- [ ] Implementar JWT en Query API
- [ ] Crear middleware de autenticación
- [ ] Definir roles (admin, curator, viewer)
- [ ] Proteger endpoints sensibles
- [ ] Agregar autenticación básica a Dashboard Streamlit

**Estimación:** 4 horas

#### B2. Rate Limiting y Protección

**Tareas:**

- [ ] Implementar rate limiting (slowapi)
- [ ] Agregar CORS configuración estricta
- [ ] Validar tamaño de archivos subidos
- [ ] Implementar circuit breaker para LLM

**Estimación:** 2 horas

### Fase C: Monitoreo y Observabilidad

#### C1. Logging Centralizado

**Tareas:**

- [ ] Configurar logging estructurado (JSON)
- [ ] Agregar correlation IDs a todas las operaciones
- [ ] Implementar log rotation
- [ ] Considerar ELK stack (Elasticsearch, Logstash, Kibana) o Loki

**Estimación:** 3 horas

#### C2. Métricas y Alertas

**Tareas:**

- [ ] Agregar Prometheus metrics
- [ ] Crear alertas para:
  - Worker timeout
  - Costos excedidos
  - Errores de LLM
  - Disco lleno
- [ ] Dashboard de Grafana (opcional)

**Estimación:** 4 horas

### Fase D: Optimización de Rendimiento

#### D1. Base de Datos

**Tareas:**

- [ ] Revisar índices en PostgreSQL
- [ ] Optimizar queries lentas
- [ ] Implementar connection pooling
- [ ] Configurar vacuum automático

**Estimación:** 2 horas

#### D2. Caching

**Tareas:**

- [ ] Implementar cache de embeddings (evitar recalcular)
- [ ] Cache de consultas frecuentes en Redis
- [ ] Cache de metadatos de documentos

**Estimación:** 2 horas

#### D3. Worker Paralelo

**Tareas:**

- [ ] Evaluar procesamiento paralelo de documentos
- [ ] Implementar cola de trabajos (Celery o RQ)
- [ ] Configurar workers múltiples

**Estimación:** 4 horas

### Fase E: Testing y Validación

#### E1. Tests Unitarios

**Tareas:**

- [ ] Tests para worker (procesamiento RAG)
- [ ] Tests para query_api (endpoints)
- [ ] Tests para ingestion_service
- [ ] Coverage mínimo: 60%

**Estimación:** 6 horas

#### E2. Tests de Integración

**Tareas:**

- [ ] Test end-to-end: upload → curación → RAG → query
- [ ] Test de carga (locust o k6)
- [ ] Test de recuperación ante fallos

**Estimación:** 4 horas

### Fase F: Documentación y Operaciones

#### F1. Documentación Operativa

**Tareas:**

- [ ] Crear `OPERATIONS.md` con:
  - Procedimientos de backup
  - Procedimientos de restauración
  - Troubleshooting común
  - Escalado horizontal
- [ ] Documentar variables de entorno
- [ ] Crear scripts de mantenimiento

**Estimación:** 3 horas

#### F2. Scripts de Utilidad

**Tareas:**

- [ ] Script de backup de PostgreSQL
- [ ] Script de limpieza de datos antiguos
- [ ] Script de re-procesamiento de documentos
- [ ] Script de migración de datos

**Estimación:** 3 horas

## 3. Oportunidades de Mejora Identificadas

### 3.1 Corto Plazo (1-2 semanas)

1. **Batching de Embeddings** - Procesar múltiples chunks a la vez
2. **Cache de Embeddings** - Evitar recalcular vectores
3. **Autenticación Básica** - JWT + roles
4. **Logging Estructurado** - JSON logs con correlation IDs
5. **Health Checks** - Endpoints `/health` en todos los servicios

### 3.2 Mediano Plazo (1 mes)

1. **Queue System** - Celery/RQ para procesamiento asíncrono
2. **Monitoring Stack** - Prometheus + Grafana
3. **Tests Automatizados** - CI/CD con GitHub Actions
4. **Backup Automatizado** - Cron jobs para PostgreSQL/Neo4j
5. **Rate Limiting** - Protección contra abuso

### 3.3 Largo Plazo (3 meses)

1. **Aceleración con iGPU** - Intel Arc para inferencia
2. **Multimodal Reactivado** - Con GPU de 16GB VRAM
3. **Escalado Horizontal** - Kubernetes deployment
4. **ML Pipeline** - Fine-tuning de modelos locales
5. **Graph Analytics** - Exploración avanzada de Neo4j

## 4. Plan de Limpieza y Reinicio

### 4.1 Checklist Pre-Limpieza

- [ ] Exportar configuración actual (.env)
- [ ] Documentar documentos de prueba usados
- [ ] Backup de esquemas de BD (si hay cambios)
- [ ] Verificar que todos los servicios están en código

### 4.2 Comandos de Limpieza

```bash
# 1. Detener servicios
docker compose down

# 2. Limpiar bases de datos
docker volume rm rag_microservices_pgdata
docker volume rm rag_microservices_neo4jdata

# 3. Limpiar archivos de datos
rm -rf rag_microservices/data/documents/*
rm -rf rag_microservices/data/watch/*

# 4. Reconstruir servicios (con optimizaciones)
docker compose build --no-cache

# 5. Levantar servicios
docker compose up -d

# 6. Verificar salud
docker compose ps
curl http://localhost:8100/health
curl http://localhost:8000/health
```

### 4.3 Datos de Prueba Reales

**Criterios de Selección:**

- Documentos representativos del dominio
- Variedad de tamaños (pequeños, medianos, grandes)
- Diferentes formatos de PDF (texto, escaneos, mixtos)
- Metadatos completos para validación

**Cantidad Sugerida:**

- 10 documentos pequeños (<5 páginas)
- 5 documentos medianos (5-20 páginas)
- 2 documentos grandes (>20 páginas)

## 5. Métricas de Éxito

### 5.1 Rendimiento

- [ ] Tiempo de ingestión < 10 min por documento (promedio)
- [ ] Tiempo de respuesta de query < 5s
- [ ] Uptime > 99%

### 5.2 Calidad

- [ ] Precisión de metadatos > 90%
- [ ] Relevancia de respuestas RAG > 80% (evaluación humana)
- [ ] Errores de formato < 5%

### 5.3 Costos

- [ ] Costo por documento < $0.01 (con local)
- [ ] Ahorro vs OpenAI > 90%

## 6. Cronograma Propuesto

### Semana 1: Optimización Crítica

- Día 1-2: Fase A (Limpieza de código)
- Día 3-4: Fase B (Seguridad)
- Día 5: Fase C1 (Logging)

### Semana 2: Testing y Preparación

- Día 1-2: Fase E1 (Tests unitarios)
- Día 3: Fase E2 (Tests integración)
- Día 4: Fase F (Documentación)
- Día 5: Limpieza y reinicio

### Semana 3: Operación Real

- Día 1: Ingesta de documentos reales
- Día 2-3: Validación de resultados
- Día 4-5: Ajustes y optimización

## 7. Decisiones Pendientes

### 7.1 Arquitectura

- [ ] ¿Implementar Celery o mantener polling simple?
- [ ] ¿Agregar Elasticsearch para búsqueda full-text?
- [ ] ¿Migrar a Kubernetes o mantener Docker Compose?

### 7.2 Seguridad

- [ ] ¿Qué sistema de autenticación usar? (JWT, OAuth2, Basic Auth)
- [ ] ¿Implementar HTTPS con certificados?
- [ ] ¿Agregar firewall rules?

### 7.3 Monitoreo

- [ ] ¿Implementar ELK stack o usar solución más simple?
- [ ] ¿Agregar Grafana o solo Streamlit?
- [ ] ¿Alertas por email, Slack, o ambos?

## 8. Próximos Pasos Inmediatos

1. **Revisar este plan** - Validar prioridades
2. **Seleccionar optimizaciones críticas** - Fase A y B mínimo
3. **Implementar mejoras** - Según cronograma
4. **Limpiar y reiniciar** - Con datos reales
5. **Validar en producción** - Monitorear métricas

---

**Estimación Total de Esfuerzo:**

- Optimización completa: ~40 horas
- Optimización crítica (A+B): ~15 horas
- Mínimo viable: ~8 horas (A1, A2, B1 básico)
