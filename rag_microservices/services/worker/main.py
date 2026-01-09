import asyncio
import signal
import sys
import os

# Add project root to path for imports (to allow 'from services.worker...')
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
# Add RAG-Anything-source to path
rag_source_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../RAG-Anything-source'))
sys.path.insert(0, rag_source_path)

from services.worker.utils.logger import logger
from services.worker.utils.db_helpers import get_validated_documents
from services.worker.processors.rag_processor import process_document_with_rag, initialize_rag_anything
from services.worker.config import WORKER_BACKOFF_DELAYS, WORKER_DOC_DELAY

async def async_worker_loop():
    """Main worker loop with exponential backoff and graceful shutdown."""
    initialize_rag_anything()
    
    # Use centralized backoff delays from config
    backoff_delays = WORKER_BACKOFF_DELAYS  # From config instead of hardcoded
    current_backoff_index = 0
    
    logger.info("Worker iniciado. Buscando documentos validados para procesar con RAG...")
    
    while True:
        try:
            documents_to_process = get_validated_documents()
            
            if documents_to_process:
                logger.info(f"Encontrados {len(documents_to_process)} documentos validados para procesar.")
                current_backoff_index = 0  # Reset backoff on successful find
                
                for doc in documents_to_process:
                    await process_document_with_rag(doc)
                    # Use centralized document delay from config
                    await asyncio.sleep(WORKER_DOC_DELAY)  # From config instead of hardcoded 2
            else:
                delay = backoff_delays[min(current_backoff_index, len(backoff_delays) - 1)]
                logger.info(f"No hay documentos validados pendientes. Esperando {delay}s...")
                current_backoff_index += 1
                await asyncio.sleep(delay)
                
        except asyncio.CancelledError:
            logger.info("Worker recibió señal de cancelación. Finalizando...")
            break
        except Exception as e:
            logger.error(f"Error inesperado en el loop del worker: {e}", exc_info=True)
            await asyncio.sleep(30)

def start_worker():
    """Entry point for the worker with signal handling."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    worker_task = loop.create_task(async_worker_loop())
    
    def signal_handler(sig, frame):
        logger.info(f"Señal recibida: {sig}. Iniciando shutdown...")
        worker_task.cancel()
        
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        loop.run_until_complete(worker_task)
    except asyncio.CancelledError:
        pass
    finally:
        loop.close()
        logger.info("Worker finalizado.")

if __name__ == "__main__":
    start_worker()
