#!/usr/bin/env python3
"""
Script to modify RAG-Anything parser.py to use external MinerU HTTP service
This script runs INSIDE the Docker container
"""

import re

PARSER_FILE = "/app/RAG-Anything-source/raganything/parser.py"

def modify_parser():
    print("[MODIFY] Reading parser.py...")
    with open(PARSER_FILE, 'r') as f:
        content = f.read()
    
    # Step 1: Add httpx import after existing imports
    print("[MODIFY] Adding httpx import...")
    import_section = """import json
import argparse
import base64
import subprocess
import tempfile
import logging"""
    
    new_import_section = """import json
import argparse
import base64
import subprocess
import tempfile
import logging
import httpx  # Added for external MinerU service"""
    
    content = content.replace(import_section, new_import_section)
    
    # Step 2: Find and replace parse_pdf method
    print("[MODIFY] Replacing parse_pdf method...")
    
    # Find the parse_pdf method (starts at line ~856)
    parse_pdf_pattern = r'(    def parse_pdf\(\s+self,\s+pdf_path: Union\[str, Path\],\s+output_dir: Optional\[str\] = None,\s+method: str = "auto",\s+lang: Optional\[str\] = None,\s+\*\*kwargs,\s+\) -> List\[Dict\[str, Any\]\]:)'
    
    # New parse_pdf implementation
    new_parse_pdf = '''    def parse_pdf(
        self,
        pdf_path: Union[str, Path],
        output_dir: Optional[str] = None,
        method: str = "auto",
        lang: Optional[str] = None,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """
        Parse PDF using EXTERNAL MinerU HTTP service
        
        MODIFIED: Now calls http://172.17.0.1:8200 instead of local mineru command
        This avoids BrokenProcessPool errors in Docker environment
        """
        try:
            # Extract parameters
            device = kwargs.get('device', 'cpu')
            table = kwargs.get('table', True)
            formula = kwargs.get('formula', True)
            
            logging.info(f"[EXTERNAL MINERU] Calling external service for: {pdf_path}")
            logging.info(f"[EXTERNAL MINERU] Parameters: method={method}, device={device}, table={table}, formula={formula}")
            
            # Call external MinerU service
            content_list = self._call_external_mineru(
                pdf_path=str(pdf_path),
                method=method,
                device=device,
                table=table,
                formula=formula,
                lang=lang
            )
            
            logging.info(f"[EXTERNAL MINERU] Received {len(content_list)} blocks from service")
            return content_list
            
        except Exception as e:
            logging.error(f"[EXTERNAL MINERU] Error: {e}", exc_info=True)
            raise'''
    
    # Find the method and replace until the next method definition
    # We'll search for the method signature and replace the entire method body
    pattern = r'    def parse_pdf\([^)]+\)[^:]+:[^}]+?(?=\n    def )'
    
    # Simpler approach: find the method start and replace up to parse_image
    start_marker = '    def parse_pdf('
    end_marker = '    def parse_image('
    
    start_idx = content.find(start_marker)
    end_idx = content.find(end_marker, start_idx)
    
    if start_idx == -1 or end_idx == -1:
        print("[ERROR] Could not find parse_pdf method boundaries")
        return False
    
    # Replace the method
    content = content[:start_idx] + new_parse_pdf + '\n\n' + content[end_idx:]
    
    # Step 3: Add _call_external_mineru method before parse_image
    print("[MODIFY] Adding _call_external_mineru method...")
    
    external_method = '''
    def _call_external_mineru(
        self,
        pdf_path: str,
        method: str = "auto",
        device: str = "cpu",
        table: bool = True,
        formula: bool = True,
        lang: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Call external MinerU HTTP service
        
        Service URL: http://172.17.0.1:8200
        (172.17.0.1 is Docker's default gateway to host)
        
        Returns:
            List of content blocks from MinerU
        """
        service_url = "http://172.17.0.1:8200/parse"
        
        try:
            with open(pdf_path, 'rb') as f:
                files = {'file': (Path(pdf_path).name, f, 'application/pdf')}
                data = {
                    'method': method,
                    'device': device,
                    'table': str(table).lower(),
                    'formula': str(formula).lower()
                }
                
                if lang:
                    data['lang'] = lang
                
                logging.info(f"[EXTERNAL MINERU] POST {service_url}")
                
                # Synchronous HTTP call (httpx.Client)
                with httpx.Client(timeout=600.0) as client:
                    response = client.post(service_url, files=files, data=data)
                    response.raise_for_status()
                    result = response.json()
                
                if not result.get('success'):
                    raise RuntimeError(f"MinerU service returned success=False")
                
                return result.get('content_list', [])
                
        except httpx.HTTPStatusError as e:
            error_detail = "Unknown error"
            try:
                error_detail = e.response.json().get('detail', str(e))
            except:
                error_detail = str(e)
            
            logging.error(f"[EXTERNAL MINERU] HTTP error: {error_detail}")
            raise RuntimeError(f"External MinerU service failed: {error_detail}")
        
        except httpx.RequestError as e:
            logging.error(f"[EXTERNAL MINERU] Connection error: {e}")
            raise RuntimeError(f"Cannot connect to MinerU service at {service_url}: {e}")
        
        except Exception as e:
            logging.error(f"[EXTERNAL MINERU] Unexpected error: {e}", exc_info=True)
            raise RuntimeError(f"External MinerU error: {e}")

'''
    
    # Insert before parse_image
    parse_image_idx = content.find('    def parse_image(')
    if parse_image_idx == -1:
        print("[ERROR] Could not find parse_image method")
        return False
    
    content = content[:parse_image_idx] + external_method + content[parse_image_idx:]
    
    # Write modified content
    print("[MODIFY] Writing modified parser.py...")
    with open(PARSER_FILE, 'w') as f:
        f.write(content)
    
    print("[MODIFY] ✅ Successfully modified parser.py")
    print("[MODIFY] Backup available at: /app/RAG-Anything-source/raganything/parser.py.backup")
    return True

if __name__ == "__main__":
    success = modify_parser()
    exit(0 if success else 1)
