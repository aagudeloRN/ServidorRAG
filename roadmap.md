# Roadmap de Mejoras RAG 2025

Este documento define la estrategia de evolución para el sistema ServidorRAG, basada en el estado del arte de 2025 (Agentic RAG, Self-Correction, GraphRAG).

## Fase 1: Evaluación y Métricas (Baseline)
*Objetivo: Dejar de "adivinar" si el sistema mejora y empezar a "medir" la calidad.*

- [ ] **Implementar RAGAS (RAG Assessment):**
    - Crear módulo `services/evaluation`.
    - Definir dataset de "Ground Truth" (Pregunta + Respuesta Esperada + Contexto Ideal).
    - Medir métricas clave:
        - **Faithfulness:** ¿La respuesta se inventa cosas no presentes en el texto?
        - **Answer Relevancy:** ¿La respuesta atiende a la pregunta del usuario?
        - **Context Precision:** ¿Cuánta "paja" o ruido estamos recuperando?

## Fase 2: Optimización de Retrieval (LightRAG++)
*Objetivo: Maximizar la precisión de lo que encontramos en el Grafo y Vector Store.*

- [ ] **Activar Modo "Mix":**
    - LightRAG soporta un modo `mix` que combina mejor el grafo global con la búsqueda local. Actualmente usamos `hybrid`.
- [ ] **Integrar HyDE (Hypothetical Document Embeddings):**
    - Antes de buscar, generar una "respuesta hipotética" con el LLM y usar su vector para buscar. Esto mejora drásticamente el retrieval cuando la pregunta es corta o ambigua.
- [ ] **Activar Reranking (Cohere):**
    - Asegurar que el paso de `rerank` esté activo y optimizado para filtrar resultados irrelevantes antes de pasarlos al LLM generador.

## Fase 3: Capa Agéntica (Agentic RAG)
*Objetivo: Convertir la API de consultas en un agente autónomo que "razona" y usa herramientas.*

- [ ] **Implementar Router (Orquestador):**
    - El sistema debe decidir: *"¿Esta pregunta se responde con el PDF (RAG)? ¿O necesito buscar en Google? ¿O es un saludo?"*
- [ ] **Opcional: Herramienta de Búsqueda Web:**
    - Integrar Tavily o Serper para preguntas fuera del contexto de los documentos.
- [ ] **Self-Correction (Self-RAG):**
    - Si el LLM detecta que los documentos recuperados no responden la pregunta, debe reescribir la query y volver a intentar automáticamente.

## Plan de Trabajo Inmediato (Propuesto)

1. **Crear Script de Evaluación (RAGAS):** Para tener una nota actual (ej: 7/10).
2. **Implementar HyDE:** Es un cambio de bajo esfuerzo y alto impacto en `rag_client.py`.
3. **Comparar Nota:** Ver si HyDE subió la nota (ej: 8/10).
