# Guía de Implementación Técnica - Fase 1

**Fecha:** 2026-01-06  
**Objetivo:** Quick Wins - Mejoras de alto impacto  
**Duración:** 27 horas | **Costo:** $0.00

---

## 📋 Resumen de Tareas

| # | Tarea | Horas | Status |
|---|-------|-------|--------|
| T1 | PyMuPDF4LLM Parser | 4h | ⬜ |
| T2 | Parser Adaptativo | 6h | ⬜ |
| T3 | Embeddings OpenAI | 2h | ⬜ |
| T4 | Hybrid Search | 6h | ⬜ |
| T5 | Reranking | 3h | ⬜ |
| T6 | Mix LLM Gemini+GPT | 4h | ⬜ |
| T7 | Docker | 2h | ⬜ |

---

## 🚀 T1: PyMuPDF4LLM Parser (4h)

### 1. Actualizar Dockerfile

```dockerfile
# rag_microservices/services/worker/Dockerfile
RUN pip install pymupdf4llm
```

### 2. Crear parser

**Archivo:** `services/worker/processors/pymupdf_parser.py`

[Ver código completo en docs/guides/PHASE1_IMPLEMENTATION.md en el repositorio]

### 3. Test

```bash
pytest tests/test_pymupdf_parser.py -v
```

---

## 🔀 T2: Parser Adaptativo (6h)

### Detector de complejidad

**Archivo:** `services/worker/processors/adaptive_parser.py`

Detecta:
- Tablas por página
- Multi-columna
- Tamaño de archivo

Recomienda: PyMuPDF (simple) vs Marker (complejo)

---

## 🔑 T3: Embeddings OpenAI (2h)

### Configuración

```env
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536
OPENAI_API_KEY=<key>
```

**Costo:** $0.02/1M tokens

---

## 🔍 T4: Hybrid Search (6h)

BM25 (keyword) + Vector (semantic) con RRF fusion

```python
alpha = 0.7  # 70% semantic, 30% keyword
```

---

## 📊 T5: Reranking (3h)

Cross-encoder para mejorar precisión

```python
model = "cross-encoder/ms-marco-MiniLM-L-6-v2"
```

---

## 🤖 T6: Mix LLM (4h)

- **Decomposition:** GPT-4o-mini
- **Synthesis:** Gemini-2.0-flash (FREE)
- **Fallback:** Qwen local

---

## 🐳 T7: Docker (2h)

```bash
docker compose build
docker compose up -d
```

---

**Documentación completa:** Ver archivos individuales por tarea en `/docs/guides/tasks/`
