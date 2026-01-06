# Índice de Documentación - Sistema RAG

**Última actualización:** 2026-01-06  
**Versión del sistema:** v2.0 (Post-optimización)

---

## 📋 Navegación Rápida

- [Documentos Oficiales](#documentos-oficiales) - Documentación activa del proyecto
- [Histórico](#historico) - Decisiones, experimentos y conocimiento acumulado
- [Guías Operativas](#guias-operativas) - HOWTOs y procedimientos

---

## 📘 Documentos Oficiales

### **Core del Proyecto**

#### [`README.md`](../README.md)
- **Propósito:** Introducción al proyecto, quick start, stack tecnológico
- **Audiencia:** Nuevos desarrolladores, stakeholders
- **Mantener actualizado:** Sí, con cada cambio mayor

#### [`ARCHITECTURE.md`](../ARCHITECTURE.md)
- **Propósito:** Arquitectura técnica detallada del sistema
- **Contenido:** Microservicios, flujos de datos, esquemas de BD
- **Audiencia:** Desarrolladores, arquitectos
- **Mantener actualizado:** Sí, con cambios arquitectónicos

#### [`PROJECT_KB.md`](../PROJECT_KB.md)
- **Propósito:** Base de conocimiento completa del proyecto
- **Contenido:** Historial de fases, decisiones técnicas, lecciones aprendidas
- **Audiencia:** Todo el equipo
- **Nota:** Documento vivo, se actualiza al cerrar cada fase

### **Configuración y Despliegue**

#### [`docs/production_deployment_guide.md`](production_deployment_guide.md)
- **Propósito:** Guía completa de deployment a producción
- **Contenido:** Pasos de instalación, configuración, troubleshooting
- **Audiencia:** DevOps, administradores de sistema

#### [`HARDWARE_RECOMMENDATIONS.md`](../HARDWARE_RECOMMENDATIONS.md)
- **Propósito:** Especificaciones de hardware para diferentes escenarios
- **Contenido:** Requisitos mínimos, recomendados, optimizaciones
- **Audiencia:** Infraestructura, presupuesto

#### [`WSL_OPTIMIZATION_GUIDE.md`](../WSL_OPTIMIZATION_GUIDE.md)
- **Propósito:** Optimizaciones específicas para entorno WSL
- **Contenido:** Configuración Ollama, GPU, networking
- **Audiencia:** Desarrolladores en Windows/WSL

### **Plan de Implementación Actual**

#### [`.gemini/brain/*/implementation_plan.md`](#)
- **Propósito:** Plan ejecutivo de optimización 2026
- **Contenido:** Stack final, roadmap por fases, presupuesto
- **Estado:** **ACTIVO** - Plan aprobado para ejecución
- **Archivo después de:** Mover a `/docs/plans/` cuando se complete

### **Testing y Calidad**

#### [`docs/comprehensive_test_plan.md`](comprehensive_test_plan.md)
- **Propósito:** Estrategia de testing completa
- **Contenido:** Unit tests, integration tests, RAGAS
- **Audiencia:** QA, desarrolladores

#### [`BENCHMARK.md`](../BENCHMARK.md)
- **Propósito:** Benchmarks de rendimiento del sistema
- **Contenido:** Métricas de velocidad, costos, comparativas
- **Audiencia:** Performance engineering, stakeholders

---

## 📚 Histórico

> **Propósito:** Preservar decisiones, experimentos y aprendizajes para gestión de conocimiento

### **Decisiones Arquitectónicas**

#### [`PRE_REFACTOR_STATE.md`](../PRE_REFACTOR_STATE.md)
- **Fecha:** Pre-Nov 2025
- **Contenido:** Estado del sistema antes de refactorización mayor
- **Valor:** Contexto histórico, qué problemas se resolvieron
- **Mantener:** Sí, como referencia

#### [`WORK_PLAN_OPTION_B.md`](../WORK_PLAN_OPTION_B.md)
- **Fecha:** Nov 2025
- **Contenido:** Plan de refactorización original (Opción B elegida)
- **Valor:** Decisiones de diseño, alternativas consideradas
- **Mantener:** Sí, para entender "por qué"

#### [`OPTIMIZATION_PLAN.md`](../OPTIMIZATION_PLAN.md)
- **Fecha:** Dic 2025
- **Contenido:** Plan de optimización pre-producción
- **Valor:** Tareas identificadas, priorización
- **Estado:** Reemplazado por `implementation_plan.md` (2026)
- **Acción:** Mover a `/docs/historical/`

### **Experimentos y Aprendizajes**

#### [`docs/archived_experiments.md`](archived_experiments.md)
- **Propósito:** Registro de experimentos fallidos o descartados
- **Contenido:** MinerU in-process, diferentes estrategias de chunking
- **Valor:** Evitar reinventar la rueda, aprender de errores

#### [`docs/troubleshooting_logs.md`](troubleshooting_logs.md)
- **Propósito:** Registro de problemas encontrados y soluciones
- **Contenido:** Errores comunes, workarounds, debugging tips
- **Valor:** Base de conocimiento para troubleshooting

### **Progreso del Proyecto**

#### [`rag_microservices/Project_Log.md`](../rag_microservices/Project_Log.md)
- **Propósito:** Bitácora diaria granular del desarrollo
- **Contenido:** Commits, experimentos, métricas diarias
- **Audiencia:** Equipo de desarrollo
- **Mantener:** Sí, actualizar diariamente durante desarrollo activo

#### [`roadmap.md`](../roadmap.md)
- **Propósito:** Evolución del roadmap del proyecto
- **Contenido:** Fases completadas, próximas features
- **Estado:** Verificar si está actualizado con implementation_plan.md

---

## 🛠️ Guías Operativas

### **Configuración Inicial**

#### `SETUP.md` *(Todo: Crear)*
- **Propósito:** Guía paso a paso para setup inicial
- **Contenido:** 
  - Clonar repo
  - Configurar `.env`
  - Levantar servicios Docker
  - Verificar health checks
- **Audiencia:** Nuevos desarrolladores

### **Operación Diaria**

#### `OPERATIONS.md` *(Todo: Crear)*
- **Propósito:** Procedimientos operativos estándar
- **Contenido:**
  - Backup y restore
  - Monitoreo de servicios
  - Manejo de errores comunes
  - Escalado de recursos
- **Audiencia:** DevOps, administradores

### **Contribución**

#### `CONTRIBUTING.md` *(Todo: Crear)*
- **Propósito:** Guía para contribuidores
- **Contenido:**
  - Estándares de código
  - Proceso de PR
  - Testing requirements
  - Documentación requerida
- **Audiencia:** Desarrolladores externos/internos

---

## 🗂️ Estructura de Directorios

```
ServidorRAG/
├── README.md                          # Entrada principal al proyecto
├── ARCHITECTURE.md                   # Arquitectura técnica
├── PROJECT_KB.md                     # Knowledge base completa
│
├── docs/                             # Documentación oficial
│   ├── INDEX.md                     # Este archivo
│   ├── production_deployment_guide.md
│   ├── comprehensive_test_plan.md
│   ├── system_architecture.md       # Resumen de arquitectura
│   ├── archived_experiments.md
│   ├── troubleshooting_logs.md
│   │
│   ├── guides/                      # Guías operativas (crear)
│   │   ├── SETUP.md
│   │   ├── OPERATIONS.md
│   │   └── CONTRIBUTING.md
│   │
│   ├── plans/                       # Planes de implementación (crear)
│   │   └── 2026-01-optimization-plan.md  # Mover aquí al completar
│   │
│   └── historical/                  # Documentos históricos (crear)
│       ├── PRE_REFACTOR_STATE.md
│       ├── WORK_PLAN_OPTION_B.md
│       └── OPTIMIZATION_PLAN.md
│
├── rag_microservices/
│   └── Project_Log.md               # Bitácora diaria
│
├── .gemini/brain/*/                 # Planes en progreso
│   ├── implementation_plan.md       # ACTIVO
│   └── task.md                      # Checklist de tareas
│
└── [otros archivos antiguos]        # Candidatos para limpieza
    ├── Instrucciones_Codex.md
    ├── README_Tesauro.md
    └── task.md (raíz)
```

---

## 🔄 Ciclo de Vida de Documentos

### **Documentos Activos**
- Se mantienen actualizados con cada cambio
- Viven en raíz o `/docs/`
- Ejemplos: README, ARCHITECTURE, PROJECT_KB

### **Planes en Ejecución**
- Viven en `.gemini/brain/` mientras se ejecutan
- Se mueven a `/docs/plans/` al completarse
- Ejemplo: `implementation_plan.md` (2026)

### **Documentos Históricos**
- Se mueven a `/docs/historical/` cuando quedan obsoletos
- Se mantienen para referencia y gestión de conocimiento
- Ejemplos: OPTIMIZATION_PLAN.md, PRE_REFACTOR_STATE.md

### **Guías Operativas**
- Se crean según necesidad
- Viven en `/docs/guides/`
- Se actualizan cuando cambian procedimientos

---

## ✅ Próximas Acciones de Documentación

### **Inmediato (Esta semana)**
- [x] Crear `docs/INDEX.md` (este archivo)
- [ ] Mover documentos históricos a `/docs/historical/`
- [ ] Actualizar `README.md` con enlaces a documentación clave
- [ ] Crear `docs/guides/SETUP.md`

### **Corto Plazo (Próximas 2 semanas)**
- [ ] Crear `docs/guides/OPERATIONS.md`
- [ ] Consolidar `ARCHITECTURE.md` y `docs/system_architecture.md`
- [ ] Mover `implementation_plan.md` a `/docs/plans/` al completar Fase 1
- [ ] Limpiar archivos obsoletos en raíz

### **Mediano Plazo (Mes)**
- [ ] Crear `docs/guides/CONTRIBUTING.md`
- [ ] Automatizar generación de changelog
- [ ] Crear README por servicio en `rag_microservices/services/`
- [ ] Documentación de API (OpenAPI/Swagger)

---

## 📖 Guías de Uso

### **Para Nuevos Desarrolladores**
1. Leer [`README.md`](../README.md)
2. Leer [`docs/guides/SETUP.md`](#) (crear)
3. Revisar [`ARCHITECTURE.md`](../ARCHITECTURE.md)
4. Consultar [`docs/production_deployment_guide.md`](production_deployment_guide.md) para deployment

### **Para Troubleshooting**
1. Consultar [`docs/troubleshooting_logs.md`](troubleshooting_logs.md)
2. Revisar logs de servicios: `docker compose logs -f <service>`
3. Ver health checks en [`docs/production_deployment_guide.md`](production_deployment_guide.md)

### **Para Entender Decisiones Pasadas**
1. Leer [`PROJECT_KB.md`](../PROJECT_KB.md) (knowledge base completa)
2. Consultar [`docs/historical/`](#) para contexto de decisiones
3. Revisar [`docs/archived_experiments.md`](archived_experiments.md) para qué NO hacer

### **Para Planear Nuevas Features**
1. Revisar [`roadmap.md`](../roadmap.md)
2. Consultar plan actual en `.gemini/brain/*/implementation_plan.md`
3. Archivar plan completado en `/docs/plans/` con fecha

---

## 🤝 Mantenimiento de esta Documentación

**Responsable:** Tech Lead / Arquitecto  
**Frecuencia de revisión:** Mensual  
**Criterios de actualización:**
- Cambios arquitectónicos mayores → Actualizar ARCHITECTURE.md
- Nuevas features → Actualizar README.md y roadmap.md
- Problemas resueltos → Agregar a troubleshooting_logs.md
- Decisiones importantes → Documentar en PROJECT_KB.md
- Plan completado → Mover de `.gemini/brain/` a `/docs/plans/`

---

**Última revisión:** 2026-01-06  
**Próxima revisión:** 2026-02-06
