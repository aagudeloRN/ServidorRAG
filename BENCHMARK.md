# Benchmark de Rendimiento y Costos: RAG Microservices

Este documento compara el rendimiento del sistema utilizando **OpenAI (Nube)** vs **Local LLM (Ollama/Qwen 2.5)**.

## 1. Resumen Ejecutivo

| Métrica | OpenAI (GPT-3.5/4o) | Local LLM (Qwen 2.5 7B) | Impacto / Cambio |
| :--- | :--- | :--- | :--- |
| **Costo por Documento** | ~$0.10 - $1.50 USD | **$0.00 USD** | **Ahorro Total (100%)** |
| **Tiempo de Ingestión** | ~160s (Est.) | ~533s | **3.3x más lento** |
| **Privacidad** | Datos enviados a API externa | **100% Local (On-Premise)** | **Soberanía de Datos** |
| **Hardware Requerido** | Mínimo (CPU) | **8GB VRAM (GPU)** | Mayor requisito de infraestructura |
| **Calidad de Extracción** | Alta (Pocos errores de formato) | Media-Alta (Requiere prompts estrictos) | Trade-off aceptable |

## 2. Detalle de Pruebas

### 2.1 Escenario A: Documento Estándar (`resoluciones_...pdf`)

**Configuración Local:**

- Modelo: `qwen2.5:7b` (Quantized)
- Hardware: Intel Core Ultra 9 + RTX 2000 Ada (8GB VRAM)
- Chunk Size: 300 tokens
- Multimodalidad: Desactivada (Tablas/Imágenes saltadas)

**Resultados Local:**

- Tiempo Total: **533.98s** (~9 min)
- Tokens Procesados: ~2,836 In / ~4,096 Out
- Errores: 0 Timeouts (mitigados), 0 Errores de Formato (con prompts estrictos).

### 2.2 Escenario B: Documento Pesado (`ProspectivaTalentoDigital.pdf`) - *Referencia OpenAI*

**Datos Históricos (Fase 2 - OpenAI):**

- Tiempo Total: ~56 minutos
- Costo: **$1.41 USD**
- Chunks: 130 texto + 17 multimodal

**Proyección Local:**

- Costo: **$0.00**
- Tiempo Estimado: ~3 horas (basado en factor 3.3x)
- *Nota: Para documentos grandes, se recomienda ejecución en batch nocturno.*

## 3. Conclusiones y Recomendaciones

1. **Viabilidad:** El procesamiento local es **totalmente viable** para entornos donde la privacidad y el costo cero son prioritarios, asumiendo un aumento en el tiempo de procesamiento.
2. **Trade-off de Velocidad:** El sistema es ~3x más lento que OpenAI. Esto es esperado debido a la inferencia en hardware de consumo vs clusters H100.
3. **Estabilidad:** La estabilidad se logró mediante:
    - Reducción de `CHUNK_SIZE` a 300.
    - Prompts estrictos ("CRITICAL: 4 fields").
    - Desactivación de tablas/imágenes (limitación de VRAM).
4. **Siguiente Paso (Aceleración):** Para reducir la brecha de tiempo (de 3.3x a ~1.5x), se debe investigar el uso de la **iGPU Intel Arc** (oneAPI) o actualizar a una GPU con más VRAM (16GB+) para permitir batching más agresivo.

## 4. Fase 5: Telemetría Implementada

**Sistema de Tracking Completo:**

- Base de datos: Tabla `usage_metrics` con índices optimizados
- Captura automática desde `worker` al finalizar cada documento
- Endpoints REST en `query_api` para consumo del frontend
- Dashboard React integrado (puerto 8100)
- Dashboard Streamlit administrativo (puerto 8501)

**Métricas Capturadas:**

- Tokens de entrada/salida por operación
- Costo estimado (local = $0, hosted = calculado)
- Servicio y modelo utilizado
- Vinculación a documento procesado

**Resultados de Prueba:**

```json
{
  "total_cost": 0.0005,
  "queries_today": 1,
  "docs_processed": 1,
  "avg_savings": 0.9327
}
```

*Ahorro del 93.27% vs OpenAI puro*

**Beneficios:**

- Visibilidad total del uso de recursos
- Identificación de operaciones costosas
- Justificación de inversión en hardware local
- Comparativa en tiempo real: local vs hosted
