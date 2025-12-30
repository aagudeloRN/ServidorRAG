"""
MinerU Client for Worker
HTTP client to communicate with external MinerU service
"""
import httpx
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

class MinerUClient:
    """Client for external MinerU parsing service"""
    
    def __init__(self, base_url: str = "http://172.17.0.1:8200"):
        """
        Initialize MinerU client
        
        Args:
            base_url: Base URL of MinerU service (default: Docker host gateway)
        """
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=600.0)  # 10 min timeout
        logger.info(f"MinerU client initialized with base_url: {base_url}")
    
    async def parse_pdf(
        self,
        pdf_path: str,
        method: str = "auto",
        device: str = "cpu",
        table: bool = True,
        formula: bool = True,
        lang: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Parse PDF using external MinerU service
        
        Args:
            pdf_path: Path to PDF file
            method: Parsing method (auto, txt, ocr)
            device: Device to use (cpu, cuda, mps)
            table: Enable table extraction
            formula: Enable formula extraction
            lang: Document language for OCR
        
        Returns:
            List of content blocks from MinerU
        
        Raises:
            RuntimeError: If MinerU service fails
        """
        try:
            logger.info(f"Sending PDF to MinerU service: {pdf_path}")
            logger.info(f"Parameters: method={method}, device={device}, table={table}, formula={formula}")
            
            # Open and send PDF file
            with open(pdf_path, 'rb') as f:
                files = {
                    'file': (Path(pdf_path).name, f, 'application/pdf')
                }
                
                data = {
                    'method': method,
                    'device': device,
                    'table': str(table).lower(),
                    'formula': str(formula).lower()
                }
                
                if lang:
                    data['lang'] = lang
                
                response = await self.client.post(
                    f"{self.base_url}/parse",
                    files=files,
                    data=data
                )
                
                response.raise_for_status()
                result = response.json()
                
                if not result.get('success'):
                    raise RuntimeError(f"MinerU service returned success=False")
                
                content_list = result.get('content_list', [])
                metadata = result.get('metadata', {})
                
                logger.info(f"MinerU service returned {metadata.get('blocks_count', 0)} blocks")
                return content_list
                
        except httpx.HTTPStatusError as e:
            error_detail = "Unknown error"
            try:
                error_detail = e.response.json().get('detail', str(e))
            except:
                error_detail = str(e)
            
            logger.error(f"MinerU service HTTP error: {error_detail}")
            raise RuntimeError(f"MinerU service failed: {error_detail}")
        
        except httpx.RequestError as e:
            logger.error(f"MinerU service connection error: {e}")
            raise RuntimeError(f"Cannot connect to MinerU service at {self.base_url}: {e}")
        
        except Exception as e:
            logger.error(f"Unexpected error calling MinerU service: {e}", exc_info=True)
            raise RuntimeError(f"MinerU service error: {e}")
    
    async def health_check(self) -> bool:
        """
        Check if MinerU service is available and healthy
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            response = await self.client.get(
                f"{self.base_url}/health",
                timeout=5.0
            )
            
            if response.status_code == 200:
                health_data = response.json()
                is_healthy = health_data.get('status') in ['healthy', 'degraded']
                
                if is_healthy:
                    logger.info(f"MinerU service health check: {health_data.get('status')}")
                else:
                    logger.warning(f"MinerU service unhealthy: {health_data}")
                
                return is_healthy
            else:
                logger.warning(f"MinerU service health check failed: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            logger.warning(f"MinerU service health check failed: {e}")
            return False
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
