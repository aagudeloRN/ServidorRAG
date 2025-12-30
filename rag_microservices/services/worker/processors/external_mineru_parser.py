"""
External MinerU Parser Wrapper
Replaces local MinerU execution with HTTP calls to external service
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional, Union
from pathlib import Path

# Import the MinerU client
import sys
sys.path.insert(0, '/app/services/worker/processors')
from mineru_client import MinerUClient

logger = logging.getLogger(__name__)

class ExternalMinerUParser:
    """
    Wrapper for MinerU parser that uses external HTTP service
    Compatible with RAG-Anything's MineruParser interface
    """
    
    def __init__(self, base_url: str = "http://172.17.0.1:8200"):
        self.client = MinerUClient(base_url=base_url)
        logger.info(f"ExternalMinerUParser initialized with service at {base_url}")
    
    def parse_pdf(
        self,
        pdf_path: Union[str, Path],
        output_dir: Optional[str] = None,
        method: str = "auto",
        lang: Optional[str] = None,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """
        Parse PDF using external MinerU service
        
        Args:
            pdf_path: Path to PDF file
            output_dir: Output directory (ignored for external service)
            method: Parsing method
            lang: Language
            **kwargs: Additional parameters (device, table, formula, etc.)
        
        Returns:
            List of content blocks
        """
        try:
            # Extract parameters
            device = kwargs.get('device', 'cpu')
            table = kwargs.get('table', True)
            formula = kwargs.get('formula', True)
            
            logger.info(f"Parsing PDF via external service: {pdf_path}")
            logger.info(f"Parameters: method={method}, device={device}, table={table}, formula={formula}")
            
            # Call external service (sync wrapper for async call)
            content_list = asyncio.run(
                self.client.parse_pdf(
                    pdf_path=str(pdf_path),
                    method=method,
                    device=device,
                    table=table,
                    formula=formula,
                    lang=lang
                )
            )
            
            logger.info(f"External MinerU service returned {len(content_list)} blocks")
            return content_list
            
        except Exception as e:
            logger.error(f"External MinerU service failed: {e}", exc_info=True)
            raise RuntimeError(f"External MinerU parsing failed: {e}")
    
    def parse_image(self, *args, **kwargs):
        """Not implemented for external service"""
        raise NotImplementedError("Image parsing not implemented for external MinerU service")
    
    def parse_office_doc(self, *args, **kwargs):
        """Not implemented for external service"""
        raise NotImplementedError("Office doc parsing not implemented for external MinerU service")
    
    def parse_document(self, *args, **kwargs):
        """Not implemented for external service"""
        raise NotImplementedError("Generic document parsing not implemented for external MinerU service")
