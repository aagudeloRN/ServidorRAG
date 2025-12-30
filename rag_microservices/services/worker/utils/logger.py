import logging
import sys
from pythonjsonlogger import jsonlogger

def setup_logger(name: str = "worker", level: int = logging.INFO) -> logging.Logger:
    """
    Configura un logger estructurado (JSON) para el servicio.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Evitar duplicar handlers si ya existen
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        
        # Formato JSON
        formatter = jsonlogger.JsonFormatter(
            '%(asctime)s %(name)s %(levelname)s %(message)s %(filename)s %(lineno)d'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        # Propagar a root logger para capturar logs de librerías
        logging.getLogger().addHandler(handler)
        logging.getLogger().setLevel(level)

    return logger

# Instancia global por defecto
logger = setup_logger()
