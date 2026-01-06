# Usar una imagen base de Python
FROM python:3.11-slim

# Instalar dependencias del sistema necesarias para parsers (Docling/MinerU)
RUN apt-get update && apt-get install -y \
    git \
    libgl1 \
    libglib2.0-0t64 \
    libglib2.0-bin \
    libsm6 \
    libxrender1 \
    libxext6 \
    ffmpeg \
    poppler-utils \
 && rm -rf /var/lib/apt/lists/*

# Establecer el directorio de trabajo en /app
WORKDIR /app

# Copiar el archivo de requerimientos e instalar las dependencias
COPY services/worker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install "mineru[core]"
RUN pip install "docling"
RUN pip install pymupdf4llm

# Copiar el resto del código de la aplicación
COPY . .

# Comando por defecto para ejecutar el servicio
CMD ["python", "services/worker/main.py"]
