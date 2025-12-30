# Estado Actual del Proyecto - Pre-Refactorización

**Fecha:** 28 de noviembre de 2025  
**Versión:** v0.5 (Post-Fase 5)  
**Branch:** main (crear `refactor/production-ready` para trabajo)

## ✅ Lo que Funciona

### Servicios Operativos

- ✅ **PostgreSQL** (pgvector) - Base de datos principal
- ✅ **Neo4j** - Grafo de conocimiento
- ✅ **Redis** - Historial conversacional
- ✅ **Query API** (puerto 8100) - API principal
- ✅ **Worker** - Procesamiento RAG con LLM local
- ✅ **Ingestion Service** - Ingesta automática
- ✅ **Dashboard Streamlit** (puerto 8501) - Telemetría admin
- ✅ **Frontend React** - UI completa

### Funcionalidades Implementadas

- ✅ Ingesta de PDFs (automática y manual)
- ✅ Extracción de metadatos con LLM
- ✅ Curaduría humana (HITL)
- ✅ Procesamiento RAG con LightRAG
- ✅ Consultas conversacionales
- ✅ Referencias APA
- ✅ Telemetría completa
- ✅ LLM local (qwen2.5:7b) funcionando
- ✅ Embeddings locales (nomic-embed-text)

### Métricas Actuales

- Tiempo de ingestión: ~533s por documento
- Costo por documento: $0.00 (local)
- Ahorro vs OpenAI: 93.27%
- Documentos procesados: 1 (prueba)

## ⚠️ Problemas Conocidos

### Críticos

1. **Timeout de 360s en LightRAG** - Mitigado con CHUNK_SIZE=300
2. **Sin autenticación** - Todos los endpoints abiertos
3. **Sin rate limiting** - Vulnerable a abuso
4. **Worker monolítico** - main.py tiene 817 líneas

### Importantes

5. **Multimodal desactivado** - Limitación de VRAM (8GB)
6. **Sin tests** - 0% coverage
7. **Logs dispersos** - No estructurados
8. **Sin manejo robusto de errores** - Errores no clasificados

### Menores

9. **Sin paginación** - Endpoints devuelven todo
10. **Sin cache** - Queries repetidas no se cachean
11. **Sin health checks** - Difícil monitorear estado
12. **Documentación incompleta** - Falta OPERATIONS.md

## 📂 Estructura Actual del Código

### Worker (services/worker/)

```
services/worker/
├── main.py (817 líneas) ⚠️ MONOLÍTICO
├── token_tracker.py (104 líneas)
├── custom_prompts.py (94 líneas)
├── requirements.txt
└── Dockerfile
```

**Problemas:**

- Todo en un archivo
- Lógica mezclada (DB, RAG, errores)
- Difícil de testear
- Difícil de mantener

### Query API (services/query_api/)

```
services/query_api/
├── app/
│   ├── main.py (779 líneas) ⚠️ MONOLÍTICO
│   ├── config.py
│   ├── schemas.py
│   ├── conversation.py
│   └── rag_client.py
├── requirements.txt
└── Dockerfile
```

**Problemas:**

- Todos los endpoints en un archivo
- Sin separación de concerns
- Sin autenticación
- Sin validación robusta

### Ingestion Service (services/ingestion_service/)

```
services/ingestion_service/
├── main.py (~400 líneas)
├── requirements.txt
└── Dockerfile
```

**Estado:** Relativamente bien estructurado

## 🎯 Objetivos de Refactorización

### Worker

**De:**

```
services/worker/
└── main.py (817 líneas)
```

**A:**

```
services/worker/
├── main.py (orquestador, ~150 líneas)
├── config.py (configuración centralizada)
├── processors/
│   ├── __init__.py
│   ├── rag_processor.py (lógica RAG)
│   └── document_processor.py (procesamiento docs)
├── utils/
│   ├── __init__.py
│   ├── db_helpers.py (conexiones DB)
│   ├── error_handlers.py (gestión errores)
│   └── logger.py (logging estructurado)
└── tests/
    ├── __init__.py
    ├── test_rag_processor.py
    └── test_document_processor.py
```

### Query API

**De:**

```
services/query_api/app/
└── main.py (779 líneas)
```

**A:**

```
services/query_api/app/
├── main.py (app principal, ~100 líneas)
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
├── auth/
│   ├── __init__.py
│   ├── jwt_handler.py
│   └── dependencies.py
├── dependencies.py
└── tests/
    ├── __init__.py
    ├── test_documents.py
    └── test_auth.py
```

## 📋 Checklist Pre-Refactorización

### Preparación

- [ ] Crear branch `refactor/production-ready`
- [ ] Backup de bases de datos actuales
- [ ] Documentar configuración actual (.env)
- [ ] Exportar datos de prueba
- [ ] Commit de estado actual

### Durante Refactorización

- [ ] Tests antes de cada cambio mayor
- [ ] Commits frecuentes con mensajes descriptivos
- [ ] Verificar que servicios siguen funcionando
- [ ] Documentar cambios en CHANGELOG.md

### Post-Refactorización

- [ ] Suite de tests completa (>60% coverage)
- [ ] Todos los servicios funcionando
- [ ] Documentación actualizada
- [ ] Merge a main con PR review

## 🔄 Estrategia de Migración

### Fase 1: Worker (Día 1)

1. Crear estructura de carpetas
2. Extraer lógica a módulos (sin cambiar funcionalidad)
3. Implementar logging estructurado
4. Mejorar gestión de errores
5. Tests básicos
6. Verificar que sigue funcionando

### Fase 2: Autenticación (Día 2)

1. Crear tabla `users` en DB
2. Implementar JWT
3. Crear endpoints de auth
4. Proteger endpoints sensibles
5. Tests de autenticación
6. Crear usuario admin por defecto

### Fase 3: Query API (Día 3)

1. Separar en routers
2. Implementar paginación
3. Agregar cache de Redis
4. Validación con Pydantic
5. Tests de endpoints
6. Documentar con Swagger

### Fase 4: Robustez (Día 4)

1. Rate limiting
2. Circuit breaker
3. Health checks
4. Timeouts configurables
5. Tests de carga
6. Monitoreo básico

### Fase 5: Testing y Docs (Día 5)

1. Completar suite de tests
2. Tests de integración E2E
3. Actualizar ARCHITECTURE.md
4. Crear OPERATIONS.md
5. README actualizado
6. Merge a main

## 📊 Métricas de Éxito

| Métrica | Actual | Meta Post-Refactor |
|---------|--------|-------------------|
| Líneas en main.py (worker) | 817 | <200 |
| Líneas en main.py (query_api) | 779 | <150 |
| Test coverage | 0% | >60% |
| Endpoints sin auth | 100% | 0% |
| Errores no manejados | ~10% | <1% |
| Tiempo de ingestión | 533s | <600s |
| Tiempo de query | ~3s | <5s |

## 🚨 Riesgos

| Riesgo | Mitigación |
|--------|------------|
| Romper funcionalidad existente | Tests antes y después de cada cambio |
| Incompatibilidad con datos existentes | Backup completo antes de empezar |
| Tiempo excedido | Priorizar cambios críticos primero |
| Merge conflicts | Branch dedicado, commits frecuentes |

## 📦 Dependencias Nuevas a Agregar

### Worker

```txt
python-json-logger==2.0.7  # Logging estructurado
tenacity==8.2.3            # Retry con backoff
```

### Query API

```txt
python-jose[cryptography]==3.3.0  # JWT
passlib[bcrypt]==1.7.4             # Password hashing
slowapi==0.1.9                     # Rate limiting
```

### Tests

```txt
pytest==7.4.3
pytest-cov==4.1.0
pytest-asyncio==0.21.1
httpx==0.25.2  # Para tests de FastAPI
```

## 🔗 Referencias

- `WORK_PLAN_OPTION_B.md` - Plan detallado de trabajo
- `ARCHITECTURE.md` - Arquitectura actual
- `BENCHMARK.md` - Métricas de rendimiento
- `PROJECT_KB.md` - Base de conocimiento

## 📝 Notas Importantes

1. **No tocar la lógica de LightRAG** - Es compleja y funciona
2. **Mantener compatibilidad con datos existentes** - No cambiar esquemas de DB
3. **Priorizar estabilidad sobre features** - Mejor poco y robusto
4. **Documentar todo** - Facilitar mantenimiento futuro
5. **Tests primero** - Asegurar que no rompemos nada

---

**Próximo Paso:** Configurar VS Code en WSL y crear branch de refactorización.
