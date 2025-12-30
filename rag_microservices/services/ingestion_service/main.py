import time
import os
import shutil
import logging
import json
import sys
import requests
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import Json
from pypdf import PdfReader
from pydantic import BaseModel, ValidationError, field_validator

# --- Configuración ---
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

# --- Constantes y Variables de Entorno ---
WATCH_PATH = "/app/watch"
PROCESSED_PATH = "/app/documents"
RELATIVE_DOCUMENTS_ROOT = "documents"

# Local LLM config (Qwen for metadata extraction)
LOCAL_LLM_BASE_URL = os.getenv("LOCAL_LLM_BASE_URL", "http://172.17.0.1:11434")
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "qwen2.5:7b")
LOCAL_LLM_TIMEOUT = int(os.getenv("LOCAL_LLM_TIMEOUT", "60"))

# Database config
DB_NAME = os.getenv("POSTGRES_DB")
DB_USER = os.getenv("POSTGRES_USER")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")
DB_HOST = "postgres" # El nombre del servicio en docker-compose
DB_PORT = "5432"

# Add path for telemetry import
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from common.schemas import DocumentMetadata
from common.llm_utils import get_metadata_from_llm

# --- Conexión a la Base de Datos ---
def get_db_connection(retries=5, delay=5):
    """Establece y devuelve una conexión a la base de datos con reintentos."""
    for i in range(retries):
        try:
            conn = psycopg2.connect(
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
                host=DB_HOST,
                port=DB_PORT
            )
            logging.info("Conexión a la base de datos establecida.")
            return conn
        except psycopg2.OperationalError as e:
            logging.warning(f"Intento {i+1}/{retries}: Falló la conexión a la base de datos. Reintentando en {delay} segundos... ({e})")
            time.sleep(delay)
    raise Exception("No se pudo establecer conexión con la base de datos después de varios reintentos.")




# --- Lógica de Procesamiento de Documentos ---
def extract_text_from_pdf(file_path, num_pages=3):
    """Extrae texto de las primeras N páginas de un PDF."""
    try:
        reader = PdfReader(file_path)
        text = ""
        for i in range(min(len(reader.pages), num_pages)):
            text += reader.pages[i].extract_text() + "\n\n"
        return text
    except Exception as e:
        logging.error(f"Error al leer el PDF {file_path}: {e}")
        return None



def insert_document_to_db(metadata: DocumentMetadata, storage_path, ingest_source, curation_status, legacy_paths=None):
    """Inserta los metadatos de un nuevo documento en la base de datos, evitando duplicados y normalizando rutas."""
    legacy_paths = legacy_paths or []
    candidate_paths = []
    for candidate in [storage_path] + legacy_paths:
        if candidate and candidate not in candidate_paths:
            candidate_paths.append(candidate)
    check_sql = """
        SELECT doc_id, digital_object_path
        FROM documents
        WHERE digital_object_path = ANY(%s)
        LIMIT 1;
    """
    insert_sql = """
        INSERT INTO documents (
            title, corporate_author, individual_authors, publication_year, 
            summary_abstract, keywords_ocde, digital_object_path, ingest_source, curation_status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING doc_id;
    """
    doc_id = None
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(check_sql, (candidate_paths,))
                existing_doc = cur.fetchone()
                if existing_doc:
                    existing_doc_id, existing_path = existing_doc
                    if existing_path != storage_path:
                        logging.info(f"Normalizando ruta del documento {existing_doc_id}: {existing_path} -> {storage_path}")
                        cur.execute(
                            "UPDATE documents SET digital_object_path = %s WHERE doc_id = %s;",
                            (storage_path, str(existing_doc_id)),
                        )
                        conn.commit()
                    else:
                        logging.warning(f"El documento en la ruta {storage_path} ya existe en la base de datos con doc_id: {existing_doc_id}. Se omite la inserción.")
                    return None

                cur.execute(insert_sql, (
                    metadata.title,
                    metadata.corporate_author,
                    Json(metadata.individual_authors),
                    metadata.publication_year,
                    metadata.summary_abstract,
                    Json(metadata.keywords_ocde),
                    storage_path,
                    ingest_source,
                    curation_status
                ))
                doc_id = cur.fetchone()[0]
                conn.commit()
        logging.info(f"Documento insertado en la base de datos con doc_id: {doc_id} (Status: {curation_status})")
        return doc_id
    except Exception as e:
        logging.error(f"Error al insertar en la base de datos: {e}")
        return None

# --- Manejador de Eventos del Watchdog ---
class NewFileHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        
        file_path = event.src_path
        logging.info(f"Nuevo archivo detectado: {os.path.basename(file_path)}")
        time.sleep(1) # Esperar para asegurar que el archivo se ha copiado completamente
        self.process_file(file_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        
        file_path = event.dest_path
        if file_path.endswith(".pdf"):
            logging.info(f"Archivo renombrado/movido detectado: {os.path.basename(file_path)}")
            time.sleep(1)
            self.process_file(file_path)

    def process_file(self, file_path):
        """Orquesta el procesamiento de un nuevo archivo."""
        # Ignorar archivos .meta.json, solo procesar .pdf
        if file_path.endswith(".meta.json"):
            return

        try:
            logging.info(f"Iniciando procesamiento para: {os.path.basename(file_path)}")
            
            # 1. Verificar si existe metadata sidecar (inyectada por el usuario)
            sidecar_path = file_path + ".meta.json"
            metadata = None
            curation_status = 'en_revision' # Default status

            if os.path.exists(sidecar_path):
                try:
                    logging.info(f"Encontrado metadata sidecar para {file_path}")
                    with open(sidecar_path, 'r', encoding='utf-8') as f:
                        sidecar_data = json.load(f)
                        # Validar con el modelo Pydantic
                        metadata = DocumentMetadata(**sidecar_data)
                        curation_status = 'validado'  # Metadata curada por usuario = validado
                        logging.info("Metadata cargada desde sidecar exitosamente.")
                        
                        # Eliminar el sidecar después de leerlo para limpieza
                        try:
                            os.remove(sidecar_path)
                        except OSError as e:
                            logging.warning(f"No se pudo eliminar el archivo sidecar {sidecar_path}: {e}")
                            
                except (json.JSONDecodeError, ValidationError) as e:
                    logging.error(f"Error al leer/validar sidecar metadata: {e}. Se procederá con extracción automática.")
                    metadata = None

            # 2. Si no hay sidecar válido, usar LLM
            if not metadata:
                logging.info(f"Iniciando extracción automática con LLM para {file_path}")
                text_content = extract_text_from_pdf(file_path)
                if not text_content:
                    raise ValueError("No se pudo extraer texto del PDF.")
                
                metadata = get_metadata_from_llm(text_content)
                if not metadata:
                    raise ValueError("No se pudieron obtener metadatos del LLM.")

            # 3. Mover archivo a la carpeta de documentos procesados
            file_name = os.path.basename(file_path)
            new_path = os.path.join(PROCESSED_PATH, file_name)
            shutil.move(file_path, new_path)
            logging.info(f"Archivo movido a: {new_path}")

            # Generar ruta relativa para almacenamiento (ej. documents/archivo.pdf)
            relative_storage_path = os.path.join(RELATIVE_DOCUMENTS_ROOT, file_name)

            # 4. Insertar en la base de datos
            insert_document_to_db(
                metadata,
                storage_path=relative_storage_path,
                ingest_source='watch_folder',
                curation_status=curation_status,
                legacy_paths=[new_path],
            )

            logging.info(f"Procesamiento completado para: {file_name}")

        except Exception as e:
            logging.error(f"Error procesando el archivo {os.path.basename(file_path)}: {e}")

# --- Función Principal ---
def start_watcher():
    """Inicia el vigilante del directorio y procesa los archivos existentes."""
    if not os.path.exists(WATCH_PATH):
        os.makedirs(WATCH_PATH)
    if not os.path.exists(PROCESSED_PATH):
        os.makedirs(PROCESSED_PATH)

    event_handler = NewFileHandler()

    logging.info(f"Buscando archivos existentes en {WATCH_PATH}...")
    for filename in os.listdir(WATCH_PATH):
        file_path = os.path.join(WATCH_PATH, filename)
        if os.path.isfile(file_path):
            logging.info(f"Archivo existente encontrado: {filename}")
            event_handler.process_file(file_path)

    observer = Observer()
    observer.schedule(event_handler, WATCH_PATH, recursive=False)
    logging.info(f"Vigilando el directorio para nuevos archivos: {WATCH_PATH}")
    observer.start()
    
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

if __name__ == "__main__":
    start_watcher()
