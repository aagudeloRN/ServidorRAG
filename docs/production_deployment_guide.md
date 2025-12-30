# Guía de Despliegue en Servidor de Producción
## Integración Servicio Externo MinerU

---

## 📋 Resumen Ejecutivo

Esta guía documenta el despliegue completo de la integración del servicio externo MinerU para resolver el error `BrokenProcessPool` en el procesamiento de documentos PDF.

**Arquitectura:**
- **MinerU Service**: Servicio HTTP FastAPI en el servidor host (puerto 8200)
- **Worker Docker**: Contenedor que llama al servicio MinerU vía HTTP
- **Comunicación**: HTTP a través del gateway de Docker

---

## 🖥️ Componentes del Sistema

### Componentes en el Servidor (Host)

**Instalar directamente en el servidor:**

1. **Python 3.11+** (sistema)
2. **MinerU v2.6.7** (entorno virtual)
3. **FastAPI + Uvicorn** (entorno virtual)
4. **Systemd service** (para auto-inicio)

### Componentes en Docker

**Mantener en Docker:**

1. **Worker service** (rag_microservices)
2. **PostgreSQL** (base de datos)
3. **Neo4j** (grafo)
4. **Redis** (caché)
5. **Otros servicios** (ingestion, query_api, etc.)

---

## 🔧 Instalación Paso a Paso

### PASO 1: Preparar el Servidor

#### 1.1 Requisitos del Sistema

```bash
# Verificar versión de Python
python3 --version  # Debe ser 3.11 o superior

# Verificar espacio en disco
df -h  # Mínimo 10GB libres

# Verificar memoria
free -h  # Mínimo 4GB RAM
```

#### 1.2 Instalar Dependencias del Sistema

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3-pip python3-venv git curl

# CentOS/RHEL
sudo yum install -y python3-pip python3-virtualenv git curl
```

---

### PASO 2: Instalar MinerU en el Host

#### 2.1 Crear Entorno Virtual

```bash
# Crear directorio para el servicio
mkdir -p ~/mineru_service
cd ~/mineru_service

# Crear entorno virtual
python3 -m venv ~/mineru_env

# Activar entorno virtual
source ~/mineru_env/bin/activate
```

#### 2.2 Instalar MinerU

```bash
# Instalar MinerU
pip install -U 'mineru[core]==2.6.7'

# Instalar dependencias del servicio
pip install fastapi uvicorn python-multipart httpx

# Verificar instalación
mineru --version
# Debe mostrar: mineru, version 2.6.7
```

#### 2.3 Copiar Servidor FastAPI

```bash
# Copiar mineru_server.py al servidor
# Desde tu máquina local:
scp ~/Test/ServidorRAG/mineru_service/mineru_server.py usuario@servidor:~/mineru_service/

# O crear el archivo directamente en el servidor
# (ver contenido en la sección "Archivos de Configuración" más abajo)
```

---

### PASO 3: Configurar Systemd Service

#### 3.1 Crear Archivo de Servicio

```bash
# Copiar archivo de servicio
sudo cp ~/mineru_service/mineru.service /etc/systemd/system/

# O crear manualmente
sudo nano /etc/systemd/system/mineru.service
```

**Contenido del archivo** (ajustar rutas según tu servidor):

```ini
[Unit]
Description=MinerU PDF Parsing Service
Documentation=https://github.com/opendatalab/MinerU
After=network.target

[Service]
Type=simple
User=TU_USUARIO
Group=TU_USUARIO
WorkingDirectory=/home/TU_USUARIO/mineru_service
Environment="PATH=/home/TU_USUARIO/mineru_env/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/home/TU_USUARIO/mineru_env/bin/python /home/TU_USUARIO/mineru_service/mineru_server.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=mineru

# Security settings
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

#### 3.2 Habilitar e Iniciar Servicio

```bash
# Recargar systemd
sudo systemctl daemon-reload

# Habilitar inicio automático
sudo systemctl enable mineru

# Iniciar servicio
sudo systemctl start mineru

# Verificar estado
sudo systemctl status mineru

# Ver logs
sudo journalctl -u mineru -f
```

---

### PASO 3.5: Configuración de Aceleración por Hardware (GPU)

Si el servidor cuenta con tarjeta gráfica NVIDIA, se recomienda activar el soporte CUDA para acelerar el procesamiento (~3x más rápido).

#### 3.5.1 Actualizar Entorno MinerU (Host)

```bash
# Activar entorno
source ~/mineru_env/bin/activate

# Desinstalar versión CPU
pip uninstall -y torch torchvision

# Instalar versión CUDA 12.1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Instalar dependencias adicionales de NVIDIA (opcional pero recomendado)
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
```

#### 3.5.2 Configurar Docker (Worker)

Para que el worker use la GPU en modelos locales (Ollama/LocalLLM), editar `docker-compose.yml`:

```yaml
  worker:
    # ...
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
```

**Nota sobre NPU:** Aunque soportada en teoría, Intel NPU requiere configuraciones experimentales (`intel-extension-for-pytorch`). Se recomienda priorizar NVIDIA GPU por estabilidad.

---

### PASO 4: Configurar Docker Worker

#### 4.1 Actualizar .env

Agregar al archivo `rag_microservices/.env`:

```bash
# --- MinerU External Service Configuration ---
MINERU_SERVICE_URL=http://172.18.0.1:8200/parse
MINERU_TIMEOUT=1800
MINERU_DEFAULT_DEVICE=cpu
```

**IMPORTANTE:** Verificar el gateway IP de Docker:

```bash
# Obtener gateway IP
docker network inspect rag_microservices_default | grep Gateway

# Si es diferente de 172.18.0.1, actualizar MINERU_SERVICE_URL
```

#### 4.2 Aplicar Patch a RAG-Anything

```bash
# Desde el directorio rag_microservices
cd ~/Test/ServidorRAG/rag_microservices

# Copiar script de patch
cp ~/Test/ServidorRAG/mineru_service/patch_production.py .

# Aplicar patch
docker compose run --rm --no-deps -v $(pwd):/scripts --entrypoint bash worker -c "python /scripts/patch_production.py"

# Verificar sintaxis
docker compose run --rm --no-deps --entrypoint bash worker -c "python -m py_compile /app/RAG-Anything-source/raganything/parser.py && echo '✅ OK'"
```

#### 4.3 Reiniciar Worker

```bash
docker compose restart worker

# Verificar logs
docker compose logs worker --tail 50 -f
```

---

## 📁 Archivos de Configuración

### mineru_server.py

```python
#!/usr/bin/env python3
"""
MinerU External Service
FastAPI server for PDF parsing using MinerU
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse
import tempfile
import subprocess
import json
import os
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="MinerU Parsing Service", version="1.0.0")

# MinerU executable path
MINERU_PATH = "/home/aagudelo/mineru_env/bin/mineru"

@app.get("/")
async def root():
    return {
        "service": "MinerU Parsing Service",
        "version": "1.0.0",
        "endpoints": {
            "parse": "POST /parse - Parse PDF files",
            "health": "GET /health - Health check"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        result = subprocess.run(
            [MINERU_PATH, "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        mineru_available = result.returncode == 0
        version = result.stdout.strip() if mineru_available else "Not available"
        
        return {
            "status": "healthy" if mineru_available else "degraded",
            "service": "mineru-parser",
            "mineru_version": version,
            "mineru_available": mineru_available
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )

@app.post("/parse")
async def parse_pdf(
    file: UploadFile = File(...),
    method: str = Form("auto"),
    device: str = Form("cpu"),
    table: str = Form("true"),
    formula: str = Form("true"),
    lang: str = Form(None)
):
    """
    Parse a PDF file using MinerU
    
    Parameters:
    - file: PDF file to parse
    - method: Parsing method (default: auto)
    - device: Device to use (cpu/cuda, default: cpu)
    - table: Enable table extraction (default: true)
    - formula: Enable formula extraction (default: true)
    - lang: Language code (optional)
    """
    
    temp_dir = None
    try:
        # Create temporary directory
        temp_dir = tempfile.mkdtemp(prefix="mineru_")
        input_path = Path(temp_dir) / file.filename
        output_dir = Path(temp_dir) / "output"
        
        # Save uploaded file
        pdf_content = await file.read()
        with open(input_path, 'wb') as f:
            f.write(pdf_content)
        
        logger.info(f"Processing PDF: {file.filename}, size: {len(pdf_content)} bytes")
        logger.info(f"Params: method={method}, device={device}, table={table}, formula={formula}")
        
        # Build mineru command
        cmd = [
            MINERU_PATH,
            str(input_path),
            "-o", str(output_dir),
            "--method", method,
            "--device", device
        ]
        
        if table.lower() == "true":
            cmd.append("--table")
        if formula.lower() == "true":
            cmd.append("--formula")
        if lang:
            cmd.extend(["--lang", lang])
        
        # Execute mineru
        logger.info(f"Executing: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes timeout
        )
        
        if result.returncode != 0:
            logger.error(f"MinerU failed: {result.stderr}")
            raise HTTPException(
                status_code=500,
                detail=f"MinerU processing failed: {result.stderr}"
            )
        
        # Read output JSON
        pdf_name = input_path.stem
        json_file = output_dir / pdf_name / method / f"{pdf_name}_content_list.json"
        
        if not json_file.exists():
            logger.error(f"Output file not found: {json_file}")
            raise HTTPException(
                status_code=500,
                detail="MinerU did not generate expected output file"
            )
        
        with open(json_file, 'r', encoding='utf-8') as f:
            content_list = json.load(f)
        
        logger.info(f"Successfully parsed {file.filename}: {len(content_list)} blocks")
        
        return {
            "success": True,
            "filename": file.filename,
            "blocks": len(content_list),
            "content_list": content_list
        }
        
    except subprocess.TimeoutExpired:
        logger.error(f"MinerU timeout for {file.filename}")
        raise HTTPException(status_code=504, detail="Processing timeout")
    
    except Exception as e:
        logger.error(f"Error processing {file.filename}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        # Cleanup
        if temp_dir and os.path.exists(temp_dir):
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8200, log_level="info")
```

**IMPORTANTE:** Ajustar la ruta `MINERU_PATH` según tu instalación.

---

## ✅ Verificación del Despliegue

### 1. Verificar Servicio MinerU

```bash
# Verificar que el servicio está corriendo
sudo systemctl status mineru

# Probar endpoint de salud
curl http://localhost:8200/health | jq .

# Debe retornar:
# {
#   "status": "healthy",
#   "service": "mineru-parser",
#   "mineru_version": "mineru, version 2.6.7",
#   "mineru_available": true
# }
```

### 2. Verificar Conectividad desde Docker

```bash
# Desde el worker
docker compose exec worker curl -s http://172.18.0.1:8200/health

# Debe retornar el mismo JSON de salud
```

### 3. Probar con Documento Real

```bash
# Resetear un documento para reprocesar
docker compose exec -T postgres psql -U ragadmin -d ragdb -c \
  "UPDATE documents SET curation_status = 'validado', retry_count = 0 WHERE doc_id = 'TU_DOC_ID';"

# Monitorear logs del worker
docker compose logs worker -f | grep "EXTERNAL MINERU"

# Deberías ver:
# [EXTERNAL MINERU] Calling service: http://172.18.0.1:8200/parse
# [EXTERNAL MINERU] Received X blocks
# [EXTERNAL MINERU] Command executed successfully
```

---

## 🔍 Troubleshooting

### Problema: Servicio MinerU no inicia

**Síntomas:**
```bash
sudo systemctl status mineru
# Estado: failed
```

**Soluciones:**

1. Verificar logs:
```bash
sudo journalctl -u mineru -n 50 --no-pager
```

2. Verificar permisos:
```bash
ls -la ~/mineru_service/
# Debe ser propiedad del usuario especificado en el service
```

3. Verificar ruta del entorno virtual:
```bash
~/mineru_env/bin/python --version
```

4. Probar manualmente:
```bash
source ~/mineru_env/bin/activate
python ~/mineru_service/mineru_server.py
# Debe iniciar sin errores
```

### Problema: Worker no puede conectarse al servicio

**Síntomas:**
```
[EXTERNAL MINERU] Connection error: timed out
```

**Soluciones:**

1. Verificar gateway IP:
```bash
docker network inspect rag_microservices_default | grep Gateway
# Actualizar MINERU_SERVICE_URL si es diferente
```

2. Verificar firewall:
```bash
sudo ufw status
# Asegurar que puerto 8200 está abierto para localhost
```

3. Probar conectividad:
```bash
docker compose exec worker curl -v http://172.18.0.1:8200/health
```

### Problema: Timeout con documentos grandes

**Síntomas:**
```
Cannot connect to MinerU service: timed out
```

**Soluciones:**

1. Aumentar timeout en `.env`:
```bash
MINERU_TIMEOUT=3600  # 1 hora
```

2. Reiniciar worker:
```bash
docker compose restart worker
```

3. Monitorear procesamiento:
```bash
# En una terminal
sudo journalctl -u mineru -f

# En otra terminal
docker compose logs worker -f
```

### Problema: "No content was extracted"

**Síntomas:**
```
Parsing failed: No content was extracted
```

**Soluciones:**

1. Verificar formato del archivo JSON:
```bash
# En el servidor
ls -la ~/mineru_service/
# Buscar archivos temporales

# Verificar estructura esperada
# Debe ser: output/{pdf_name}/{method}/{pdf_name}_content_list.json
```

2. Verificar logs del servicio MinerU:
```bash
sudo journalctl -u mineru -n 100 --no-pager | grep ERROR
```

3. Probar MinerU directamente:
```bash
source ~/mineru_env/bin/activate
mineru test.pdf -o output --method auto --device cpu --table --formula
ls -R output/
```

---

## 📊 Monitoreo en Producción

### Logs del Servicio MinerU

```bash
# Ver logs en tiempo real
sudo journalctl -u mineru -f

# Ver logs de las últimas 24 horas
sudo journalctl -u mineru --since "24 hours ago"

# Buscar errores
sudo journalctl -u mineru | grep ERROR
```

### Logs del Worker

```bash
# Filtrar solo mensajes de MinerU
docker compose logs worker -f | grep "EXTERNAL MINERU"

# Ver procesamiento completo
docker compose logs worker --tail 200 | grep -A5 -B5 "EXTERNAL MINERU"
```

### Métricas Recomendadas

1. **Tiempo de procesamiento por documento**
2. **Tasa de éxito/fallo**
3. **Uso de CPU/memoria del servicio MinerU**
4. **Tamaño promedio de documentos procesados**

---

## 🔐 Seguridad

### Recomendaciones

1. **Firewall**: Asegurar que puerto 8200 solo sea accesible desde localhost
```bash
sudo ufw allow from 127.0.0.1 to any port 8200
sudo ufw allow from 172.18.0.0/16 to any port 8200
```

2. **Usuario dedicado**: Crear usuario específico para el servicio
```bash
sudo useradd -r -s /bin/false mineru
# Actualizar User/Group en mineru.service
```

3. **Límites de recursos**: Agregar a mineru.service
```ini
[Service]
MemoryLimit=4G
CPUQuota=200%
```

4. **Logs rotation**: Configurar logrotate
```bash
sudo nano /etc/logrotate.d/mineru
```

---

## 📝 Checklist de Despliegue

### Pre-Despliegue
- [ ] Python 3.11+ instalado
- [ ] Espacio en disco suficiente (10GB+)
- [ ] Memoria RAM suficiente (4GB+)
- [ ] Docker y Docker Compose instalados

### Instalación
- [ ] Entorno virtual creado
- [ ] MinerU v2.6.7 instalado
- [ ] FastAPI/Uvicorn instalados
- [ ] mineru_server.py copiado y configurado
- [ ] Servicio systemd creado y habilitado

### Configuración
- [ ] Variables agregadas a .env
- [ ] Gateway IP verificado
- [ ] Patch aplicado a RAG-Anything
- [ ] Worker reiniciado

### Verificación
- [ ] Servicio MinerU corriendo
- [ ] Health check responde OK
- [ ] Worker puede conectarse
- [ ] Documento de prueba procesado exitosamente

### Post-Despliegue
- [ ] Monitoreo configurado
- [ ] Logs rotation configurado
- [ ] Firewall configurado
- [ ] Documentación actualizada

---

## 🎯 Próximos Pasos

1. **Probar con "Being Human"** (próxima semana)
2. **Optimizar timeout** según resultados
3. **Configurar alertas** de monitoreo
4. **Backup de configuración**

---

## 📚 Referencias

- **MinerU**: https://github.com/opendatalab/MinerU
- **FastAPI**: https://fastapi.tiangolo.com/
- **Systemd**: https://www.freedesktop.org/software/systemd/man/systemd.service.html
- **Docker Networking**: https://docs.docker.com/network/

---

**Versión**: 1.0  
**Fecha**: 2025-12-12  
**Autor**: Equipo RAG  
**Estado**: Producción Ready ✅
