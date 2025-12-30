# Plan de Trabajo - Opción B: Producción Lista

## Objetivo

Preparar el sistema para producción con énfasis en **eficiencia** y **gestión de errores** robusta.

## Cronograma: 1 Semana (40 horas)

### Día 1: Refactorización del Worker (8h)

#### Tarea 1.1: Modularizar worker/main.py

- [x] Crear estructura de módulos:

  ```
  services/worker/
  ├── main.py (orquestador principal)
  ├── processors/
  │   ├── __init__.py
  │   ├── rag_processor.py (lógica RAG)
  │   └── document_processor.py (procesamiento de docs)
  ├── utils/
  │   ├── __init__.py
  │   ├── db_helpers.py (conexiones DB)
  │   ├── error_handlers.py (manejo de errores)
  │   └── logger.py (logging estructurado)
  └── config.py (configuración centralizada)
  ```

#### Tarea 1.2: Implementar Logging Estructurado

- [ ] Configurar logging JSON
- [ ] Agregar correlation IDs
- [ ] Niveles de log apropiados (DEBUG, INFO, WARNING, ERROR)
- [ ] Log rotation

#### Tarea 1.3: Mejorar Gestión de Errores

- [ ] Implementar retry con backoff exponencial
- [ ] Clasificar errores (recuperables vs fatales)
- [ ] Agregar circuit breaker para LLM
- [ ] Timeout configurables por operación

**Entregables:**

- Worker modularizado
- Logging estructurado funcionando
- Gestión de errores robusta

---

### Día 2: Autenticación y Seguridad (8h)

#### Tarea 2.1: Implementar JWT en Query API

- [x] Instalar dependencias (`python-jose`, `passlib`)
- [x] Crear módulo `auth/`:

  ```
  services/query_api/app/auth/
  ├── __init__.py
  ├── jwt_handler.py
  ├── password.py
  └── dependencies.py
  ```

- [x] Endpoint `/auth/login` (POST)
- [x] Endpoint `/auth/refresh` (POST)
- [x] Middleware de autenticación

#### Tarea 2.2: Sistema de Roles

- [x] Definir roles: `admin`, `invitado`
- [x] Tabla `users` en PostgreSQL
- [x] Decoradores de autorización
- [x] Proteger endpoints según rol

#### Tarea 2.3: Validación de Entrada

- [x] Pydantic schemas para todos los endpoints
- [ ] Validar tamaño de archivos (max 50MB)
- [ ] Sanitizar inputs (XSS, SQL injection)

**Entregables:**

- Sistema de autenticación JWT
- Roles y permisos funcionando
- Validación robusta de entrada

---

### Día 3: Refactorización Query API (8h)

#### Tarea 3.1: Separar en Routers

- [ ] Crear estructura:

  ```
  services/query_api/app/
  ├── main.py (app principal)
  ├── routers/
  │   ├── __init__.py
  │   ├── documents.py
  │   ├── query.py
  │   ├── telemetry.py
  │   └── auth.py
  ├── schemas/
  │   ├── __init__.py
  │   ├── document.py
  │   ├── query.py
  │   └── user.py
  └── dependencies.py
  ```

#### Tarea 3.2: Implementar Paginación

- [ ] Paginación en `/documents`
- [ ] Paginación en `/documents/search`
- [ ] Cursor-based pagination (opcional)

#### Tarea 3.3: Cache con Redis

- [ ] Cache de consultas frecuentes (TTL: 5 min)
- [ ] Cache de metadatos de documentos (TTL: 1 hora)
- [ ] Invalidación de cache al actualizar

**Entregables:**

- Query API modularizada
- Paginación funcionando
- Cache implementado

---

### Día 4: Rate Limiting y Robustez (8h)

#### Tarea 4.1: Rate Limiting

- [ ] Instalar `slowapi`
- [ ] Configurar límites:
  - `/query`: 10 req/min por usuario
  - `/documents/analyze`: 5 req/min por usuario
  - `/documents`: 60 req/min por usuario
- [ ] Respuestas 429 con headers `Retry-After`

#### Tarea 4.2: Circuit Breaker para LLM

- [ ] Implementar patrón circuit breaker
- [ ] Estados: CLOSED, OPEN, HALF_OPEN
- [ ] Fallback cuando LLM falla
- [ ] Métricas de fallos

#### Tarea 4.3: Health Checks

- [ ] Endpoint `/health` en todos los servicios
- [ ] Verificar conexiones a DB
- [ ] Verificar conexión a LLM
- [ ] Formato estándar de respuesta

**Entregables:**

- Rate limiting activo
- Circuit breaker funcionando
- Health checks en todos los servicios

---

### Día 5: Testing y Documentación (8h)

#### Tarea 5.1: Tests Unitarios

- [ ] Tests para `rag_processor.py`
- [ ] Tests para `db_helpers.py`
- [ ] Tests para endpoints de autenticación
- [ ] Tests para routers principales
- [ ] Coverage mínimo: 60%

#### Tarea 5.2: Tests de Integración

- [ ] Test end-to-end: upload → curación → RAG → query
- [ ] Test de autenticación y autorización
- [ ] Test de rate limiting

#### Tarea 5.3: Documentación

- [ ] Actualizar `ARCHITECTURE.md`
- [ ] Crear `OPERATIONS.md`:
  - Procedimientos de backup
  - Troubleshooting
  - Escalado
- [ ] Documentar API con Swagger/OpenAPI
- [ ] README actualizado

**Entregables:**

- Suite de tests funcionando
- Documentación completa
- API documentada

---

## Checklist de Calidad

### Eficiencia

- [ ] Worker procesa documentos en < 10 min (promedio)
- [ ] Query API responde en < 5s
- [ ] Cache reduce latencia en 50%
- [ ] Logs no afectan rendimiento

### Gestión de Errores

- [ ] Todos los errores tienen logging apropiado
- [ ] Errores recuperables se reintentan automáticamente
- [ ] Errores fatales se reportan claramente
- [ ] Circuit breaker previene cascadas de fallos
- [ ] Timeouts configurables y documentados

### Seguridad

- [ ] Todos los endpoints sensibles requieren autenticación
- [ ] Roles y permisos funcionan correctamente
- [ ] Inputs validados y sanitizados
- [ ] Rate limiting activo
- [ ] Secrets no están en código

### Observabilidad

- [ ] Logs estructurados (JSON)
- [ ] Correlation IDs en todas las operaciones
- [ ] Health checks funcionando
- [ ] Métricas básicas disponibles

## Comandos de Verificación

```bash
# 1. Verificar estructura de módulos
tree services/worker/processors services/worker/utils
tree services/query_api/app/routers services/query_api/app/schemas

# 2. Ejecutar tests
pytest services/worker/tests/ -v --cov=services/worker
pytest services/query_api/tests/ -v --cov=services/query_api

# 3. Verificar health checks
curl http://localhost:8100/health
curl http://localhost:8000/health

# 4. Verificar autenticación
curl -X POST http://localhost:8100/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"test"}'

# 5. Verificar rate limiting
for i in {1..15}; do curl http://localhost:8100/query; done

# 6. Verificar documentación
open http://localhost:8100/docs
```

## Métricas de Éxito

| Métrica | Antes | Meta | Verificación |
|---------|-------|------|--------------|
| Tiempo de ingestión | ~533s | <600s | Logs de worker |
| Tiempo de query | ~3s | <5s | Logs de query_api |
| Errores no manejados | ~10% | <1% | Logs de errores |
| Coverage de tests | 0% | >60% | pytest --cov |
| Endpoints sin auth | 100% | 0% | Auditoría manual |

## Riesgos y Mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Refactorización rompe funcionalidad | Media | Alto | Tests antes y después |
| Autenticación bloquea usuarios | Baja | Alto | Crear usuario admin por defecto |
| Rate limiting muy estricto | Media | Medio | Configurar límites generosos inicialmente |
| Tests toman mucho tiempo | Media | Bajo | Priorizar tests críticos |

## Próximos Pasos Después de Opción B

1. **Limpieza de Datos**
   - Borrar bases de datos de prueba
   - Limpiar archivos temporales

2. **Datos Reales**
   - Preparar 17 documentos de prueba
   - Validar metadatos
   - Ejecutar ingestión completa

3. **Monitoreo**
   - Observar métricas
   - Ajustar configuraciones
   - Documentar problemas

4. **Iteración**
   - Optimizar según resultados
   - Agregar features faltantes
   - Planear Fase 6
