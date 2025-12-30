# Plan de Pruebas Integral y Walkthrough (Nueva Sesión)

Este documento es la guía maestra para la fase de pruebas "Desde Cero" que se realizará en la nueva sesión de chat.

## 1. Preparación del Entorno (Reset Total)

Antes de iniciar, limpiaremos completamente el sistema para asegurar que no queden residuos de pruebas anteriores.

### 1.1 Limpieza de Datos
Ejecuta el siguiente comando en la terminal para detener los servicios y **borrar todos los volúmenes de datos** (Postgres, Neo4j, Redis):

```bash
cd /home/aagudelo/Test/ServidorRAG
# Detener y borrar volúmenes (-v)
docker compose down -v

# (Opcional) Limpiar directorios de datos locales si existen
# sudo rm -rf rag_microservices/data/rag_storage/*
```

### 1.2 Inicio en Limpio
Levanta los servicios nuevamente. El worker reconstruido ya contiene todos los parches necesarios.

```bash
# Iniciar servicios en background
docker compose up -d

# Verificar estado (esperar a que todos estén 'healthy' o 'running')
docker compose ps
```

### 1.3 Verificación de Logs
Abre dos terminales para monitorear los componentes clave durante las pruebas:

**Terminal 1 (MinerU Service - Host):**
```bash
tail -f mineru_service/mineru_service.log
```

**Terminal 2 (Worker - Docker):**
```bash
cd rag_microservices
docker compose logs worker -f
```

---

## 2. Set de Documentos de Prueba

Se recomienda preparar los siguientes 5 documentos para cubrir todos los escenarios de complejidad:

| Tipo | Descripción | Propósito de la Prueba | Archivo Sugerido |
|------|-------------|------------------------|------------------|
| **1. Pequeño** | Texto simple, 1-5 páginas. | Validar velocidad base y flujo de ingesta sin errores. | Contrato simple o Memo. |
| **2. Masivo** | +200 páginas (e.g., "Being Human"). | Validar estabilidad de memoria (Anti-OOM) y Timeout Patch. | *Being Human in 2035...* |
| **3. Visual** | Diapositivas o Brochure con muchas imágenes. | Validar OCR y descripción de imágenes por el modelo multimodal. | *Presentación Corporativa.pdf* |
| **4. Tabular** | Excel exportado a PDF o reporte financiero. | Validar extracción y estructuración precisa de tablas. | *Balance General.pdf* |
| **5. Complejo** | Layout de revista, múltiples columnas, notas al pie. | Validar coherencia de lectura y orden del texto. | *Paper Académico o Revista.* |

---

## 3. Walkthrough de Pruebas (Paso a Paso)

### Fase A: Ingesta y Procesamiento

1.  **Carga:** Sube el documento Tipo 1 (Pequeño) desde el Frontend.
    *   *Observa Terminal 2:* Deberías ver logs de "New document detected".
2.  **Parseo (MinerU):**
    *   *Observa Terminal 1:* El servicio MinerU debería recibir la petición POST y procesar rápidamente.
    *   *Verifica:* ¿Hubo errores 500 o Timeouts?
3.  **Grafo (LightRAG):**
    *   *Observa Terminal 2:* Mensajes de "Extracted X entities".
    *   *Verifica:* Que finalice con "Document processing completed".

*(Repite para los documentos 2, 3, 4 y 5. Para el documento Masivo, ten paciencia, tomará ~20-30 min).*

### Fase B: Visualización de Documentos

1.  Ve a la sección de **"Documentos"** en el Frontend.
2.  Abre el documento procesado.
3.  **Verifica:**
    *   ¿El texto extraído es legible?
    *   ¿Las tablas mantienen su estructura?
    *   ¿Las imágenes (si aplica) tienen descripciones generadas?

### Fase C: Pruebas RAG (QA)

Realiza preguntas específicas para cada documento cargado:

1.  **Búsqueda Literal:** Pregunta por un dato exacto (e.g., "Cuál es la fecha del contrato?").
2.  **Síntesis:** Pregunta por un resumen (e.g., "Resume los puntos clave del reporte financiero").
3.  **Multimodal:** Pregunta sobre un gráfico (e.g., "Qué tendencia muestra la gráfica de ventas en la página 5?").

**Criterio de Éxito:** La respuesta debe citar el fragmento correcto del documento.

### Fase D: Visualización de Relaciones (Grafo)

1.  Ve a la vista de **"Grafo de Conocimiento"** (si existe en el UI) o usa el explorador de Neo4j (`http://localhost:7474`).
2.  **Verifica:**
    *   ¿Existen nodos creados?
    *   ¿Las relaciones tienen sentido semántico? (e.g., `[Cliente] --FIRMA--> [Contrato]`)
    *   ¿Hay demasiado "ruido" o nodos irrelevantes? (Esto determinará si inhabilitamos este componente).

---

## 4. Notas para la Nueva Sesión
Cuando inicies el nuevo chat, copia y pega el siguiente prompt para dar contexto al asistente:

> "Hola, estoy iniciando la fase de pruebas integral del Proyecto RAG. El sistema ya cuenta con los parches de MinerU externo y Timeout de LightRAG. He realizado el reset de base de datos (`docker compose down -v`). Vamos a proceder con la carga del primer documento (Pequeño). Sigue el 'Plan de Pruebas Integral' definido anteriormente."
