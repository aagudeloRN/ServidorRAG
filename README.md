# ServidorRAG – Sistema RAG con MinerU y LightRAG

Plataforma avanzada de Ingesta y Consulta RAG (Retrieval-Augmented Generation) diseñada para procesar documentos complejos (PDFs masivos) y generar respuestas precisas con citas.

## 📚 Documentación Oficial

Toda la documentación técnica actualizada se encuentra en la carpeta `docs/`.

- **[Arquitectura del Sistema](docs/system_architecture.md)**: Visión general, componentes (MinerU, LightRAG), flujo de datos y parches críticos.
- **[Guía de Despliegue](docs/production_deployment_guide.md)**: Instrucciones paso a paso para instalar el servicio MinerU externo y configurar Docker.
- **[Plan de Pruebas](docs/comprehensive_test_plan.md)**: Guía para validar ingesta, visualización y consultas.
- **[Solución de Problemas](docs/troubleshooting_logs.md)**: Catálogo de errores resueltos (Logs 500, GPU Crashes, JSON errors).
- **[Archivo Histórico](docs/archived_experiments.md)**: Enfoques descartados y lecciones aprendidas.

## 🚀 Inicio Rápido

### 1. Requisitos
- Docker y Docker Compose
- GPU NVIDIA (Recomendado para MinerU) con drivers instalados.
- Python 3.11+ (para scripts de utilidad)

### 2. Despliegue
```bash
cd rag_microservices
cp .env.example .env   # Configurar llaves (OpenAI, Postgres, etc.)

# Iniciar servicios Core
docker compose up -d

# Verificar estado
docker compose ps
```

### 3. Uso Básico

**Ingesta:**
Subir documentos a través del Frontend (http://localhost:5173) o endpoint `/documents/ingest`.

**Consulta (Chat):**
```bash
curl -X POST http://localhost:8100/query \
     -H "Content-Type: application/json" \
     -d '{
           "question": "¿Cuáles son las conclusiones principales?",
           "mode": "hybrid",
           "enable_rerank": true
         }'
```

## 🛠️ Estado Actual (v2.0 - Stabilized)
- ✅ **Ingesta Masiva**: Soporte para PDFs >300 págs vía MinerU Service externo.
- ✅ **Persistencia**: Volumen compartido `/app/data` para garantizar acceso a archivos.
- ✅ **LLM Híbrido**: Qwen (Local) para descomposición/metadatos + OpenAI para síntesis final.
- ✅ **Estabilidad**: Parches para Timeout de LightRAG y limpieza robusta de JSON local.

---

## 📚 Documentación Completa

### **Índice Principal**
📖 **[Índice de Documentación](docs/INDEX.md)** - Navegación completa de toda la documentación

### **Documentos Clave**
- 🏗️ [Arquitectura del Sistema](ARCHITECTURE.md) - Arquitectura técnica detallada
- 📋 [Base de Conocimiento](PROJECT_KB.md) - Historial completo y decisiones
- 🚀 [Plan de Optimización 2026](.gemini/brain/*/implementation_plan.md) - Plan ejecutivo activo

### **Guías y Referencia**
- [Deployment a Producción](docs/production_deployment_guide.md)
- [Plan de Testing](docs/comprehensive_test_plan.md)
- [Hardware Recomendado](HARDWARE_RECOMMENDATIONS.md)
- [Troubleshooting](docs/troubleshooting_logs.md)

---

## 🤝 Contribución

Consulta el [Índice de Documentación](docs/INDEX.md) para entender la estructura del proyecto y cómo contribuir.

---

**Última actualización:** 2026-01-06

