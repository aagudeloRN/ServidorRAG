# Plan de Implementación: Refactorización del Worker y Manejo de Errores

## Objetivo
Transformar el servicio `worker` de un script monolítico a una arquitectura modular, robusta y observable, implementando logging estructurado y manejo de errores avanzado.

## User Review Required
> [!IMPORTANT]
> Este refactor implica cambios estructurales profundos en `services/worker`. Se requiere verificar que la ingestión de documentos siga funcionando correctamente después de los cambios.

## Proposed Changes

### Services/Worker

#### [MODIFY] `services/worker/main.py`
- Convertir en un orquestador ligero.
- Eliminar lógica de negocio directa (mover a procesadores).
- Integrar nuevo sistema de logging y manejo de errores.

#### [NEW] `services/worker/config.py`
- Centralizar configuración (variables de entorno).
- Validar configuración al inicio.

#### [NEW] `services/worker/utils/logger.py`
- Implementar logging estructurado (JSON).
- Configurar niveles de log y rotación.

#### [NEW] `services/worker/utils/error_handlers.py`
- Implementar decoradores para retry con backoff (usando `tenacity`).
- Definir excepciones personalizadas.

#### [NEW] `services/worker/processors/rag_processor.py`
- Encapsular lógica de LightRAG.
- Manejar timeouts y errores específicos de RAG.

#### [NEW] `services/worker/processors/document_processor.py`
- Encapsular lógica de procesamiento de documentos y metadatos.

#### [MODIFY] `services/worker/requirements.txt`
- Agregar `python-json-logger` y `tenacity`.

## Verification Plan

### Automated Tests
Como actualmente no hay tests, crearemos un script de verificación simple `verify_worker.py` que simule el procesamiento de un documento.

### Manual Verification
1. **Verificar Estructura**:
   ```bash
   tree services/worker
   ```
2. **Build y Start**:
   ```bash
   docker compose build worker
   docker compose up -d worker
   ```
3. **Verificar Logs**:
   - Confirmar que los logs salen en formato JSON.
   - Confirmar que no hay errores de inicio.
   ```bash
   docker compose logs -f worker
   ```
4. **Prueba de Ingestión**:
   - Subir un documento PDF de prueba.
   - Verificar que el worker lo procesa correctamente (logs de éxito).
   - Verificar que aparece en Neo4j y Postgres.
