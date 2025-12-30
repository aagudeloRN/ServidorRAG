# Recomendaciones de Hardware para Sistema RAG Multimodal

Este documento detalla los requisitos de hardware para operar el sistema RAG (RAG-Anything + LightRAG + Ollama) de manera eficiente, minimizando costos de API y maximizando la velocidad.

## 1. Análisis de Carga Actual

El sistema ejecuta los siguientes componentes simultáneamente:

- **Base de Datos:** PostgreSQL (pgvector) + Neo4j (Grafos).
- **Backend:** 3-4 contenedores Python (Ingestion, Worker, API Curaduría, API Query).
- **LLM Local (Ollama):** Qwen 2.5 7B o Llama 3.1 8B (requiere ~5-6 GB VRAM/RAM).
- **Cache:** Redis.

**Cuello de Botella Actual:**

- **RAM (16 GB):** Es insuficiente. Neo4j y Postgres compiten por la memoria con el sistema operativo y los modelos de Ollama (si no caben en VRAM). Esto causa *swapping* (uso de disco como RAM), lo que degrada severamente el rendimiento.
- **VRAM (8 GB):** Limita el tamaño de los modelos locales a versiones "pequeñas" (7B/8B cuantizados). Modelos más capaces (14B, 32B, 70B) para mejorar la calidad del RAG requieren más memoria de video.

---

## 2. Escenarios de Configuración

### Escenario A: Mínimo (Optimización del Equipo Actual)

*Objetivo: Estabilidad sin inversión mayor.*

- **CPU:** Intel Core Ultra 9 185H (Existente - Excelente).
- **RAM:** **Upgrade a 32 GB DDR5** (Prioridad Alta).
- **GPU:** RTX 2000 Ada 8GB (Existente).
- **Almacenamiento:** NVMe SSD (Existente).

**Limitaciones:**

- Solo modelos pequeños (7B/8B).
- Procesamiento secuencial (un documento a la vez).
- Neo4j y Postgres con configuración de memoria restringida.

### Escenario B: Recomendado (Producción Local / Workstation)

*Objetivo: RAG 100% Local de alta calidad y velocidad.*

- **CPU:** Intel Core i9-13900K / AMD Ryzen 9 7950X (o mantener el actual si es laptop y solo ampliar RAM/eGPU).
- **RAM:** **64 GB DDR5**. Permite tener todo el grafo en memoria y múltiples servicios.
- **GPU:** **NVIDIA RTX 4090 (24 GB VRAM)**.
  - Permite correr **Llama 3.1 70B (4-bit quant)** o **Mixtral 8x7B**.
  - Calidad comparable a GPT-4 para extracción de entidades.
  - Velocidad de inferencia muy superior.
- **Almacenamiento:** 2TB NVMe Gen4 (1TB Sistema/Apps + 1TB Datos RAG).

### Escenario C: Ideal (Servidor / Enterprise)

*Objetivo: Múltiples usuarios concurrentes y reentrenamiento.*

- **CPU:** Threadripper o Dual Xeon/Epyc.
- **RAM:** **128 GB+ ECC**.
- **GPU:** **2x RTX 4090 (48 GB VRAM total)** o **1x RTX 6000 Ada (48 GB)**.
  - Permite modelos sin cuantizar o múltiples modelos especializados en paralelo.
  - Batch processing masivo para ingestión rápida.

---

## 3. Recomendación Específica para su Equipo Actual

Dado que cuenta con un **Intel Core Ultra 9 185H** (procesador móvil de gama alta), su equipo es probablemente una Laptop Workstation (ej. Dell Precision, HP ZBook, Lenovo ThinkPad P1).

**Pasos recomendados:**

1. **Inmediato (Costo Bajo):** Aumentar la memoria RAM a **32 GB o 64 GB**.
    - *Por qué:* Es la actualización más barata con mayor impacto. Eliminará el swapping y permitirá asignar más heap a Neo4j.
2. **Mediano Plazo (Si requiere más potencia de LLM):** Adquirir una **eGPU (GPU Externa)** con una RTX 3090/4090 si su laptop tiene Thunderbolt 4.
    - *Por qué:* Le dará 24GB de VRAM para correr modelos grandes sin cambiar todo el equipo.

## 4. Configuración de Software Sugerida (Docker)

Para el equipo actual (16GB RAM), aplicaremos estos límites en `docker-compose.yml`:

```yaml
services:
  neo4j:
    environment:
      - NEO4J_server_memory_heap_initial_size=1G
      - NEO4J_server_memory_heap_max_size=2G
      - NEO4J_server_memory_pagecache_size=1G
  postgres:
    shm_size: 1gb
  worker:
    deploy:
      resources:
        limits:
          memory: 4G
```

*Nota: Estos límites son conservadores para evitar colapsar el sistema, pero limitan el rendimiento.*
