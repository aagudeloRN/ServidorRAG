#!/bin/bash
# Script to directly patch the correct MinerU parse_pdf method (line 938)

PARSER_FILE="/app/RAG-Anything-source/raganything/parser.py"

# First, add httpx import if not present
if ! grep -q "import httpx" "$PARSER_FILE"; then
    sed -i '20a import httpx  # Added for external MinerU service' "$PARSER_FILE"
    echo "[PATCH] Added httpx import"
fi

# Create a Python script to do the replacement
cat > /tmp/patch_mineru.py << 'PYTHON_SCRIPT'
import re

PARSER_FILE = "/app/RAG-Anything-source/raganything/parser.py"

with open(PARSER_FILE, 'r') as f:
    content = f.read()

# Find the MineruParser class parse_pdf method (the one around line 938)
# We'll replace from "def parse_pdf" to the next "def " method
# Looking for the pattern after line 900

# Split by class definitions to isolate MineruParser
pattern = r'(class MineruParser\(Parser\):.*?)(def parse_pdf\(.*?self,.*?pdf_path:.*?\) -> List\[Dict\[str, Any\]\]:.*?)((?=\n    def [a-z_]+\()|(?=\nclass ))'

def replacement(match):
    class_start = match.group(1)
    
    new_parse_pdf = '''def parse_pdf(
        self,
        pdf_path: Union[str, Path],
        output_dir: Optional[str] = None,
        method: str = "auto",
        lang: Optional[str] = None,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """
        Parse PDF using EXTERNAL MinerU HTTP service
        
        MODIFIED: Calls http://172.17.0.1:8200 instead of local mineru
        """
        try:
            device = kwargs.get('device', 'cpu')
            table = kwargs.get('table', True)
            formula = kwargs.get('formula', True)
            
            logging.info(f"[EXTERNAL MINERU] Calling service for: {pdf_path}")
            logging.info(f"[EXTERNAL MINERU] Params: method={method}, device={device}, table={table}, formula={formula}")
            
            # Call external service
            service_url = "http://172.17.0.1:8200/parse"
            
            with open(str(pdf_path), 'rb') as f:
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
                
                with httpx.Client(timeout=600.0) as client:
                    response = client.post(service_url, files=files, data=data)
                    response.raise_for_status()
                    result = response.json()
                
                if not result.get('success'):
                    raise RuntimeError("MinerU service returned success=False")
                
                content_list = result.get('content_list', [])
                logging.info(f"[EXTERNAL MINERU] Received {len(content_list)} blocks")
                return content_list
                
        except httpx.HTTPStatusError as e:
            error_detail = str(e)
            try:
                error_detail = e.response.json().get('detail', str(e))
            except:
                pass
            logging.error(f"[EXTERNAL MINERU] HTTP error: {error_detail}")
            raise RuntimeError(f"External MinerU failed: {error_detail}")
        
        except httpx.RequestError as e:
            logging.error(f"[EXTERNAL MINERU] Connection error: {e}")
            raise RuntimeError(f"Cannot connect to MinerU service: {e}")
        
        except Exception as e:
            logging.error(f"[EXTERNAL MINERU] Error: {e}", exc_info=True)
            raise

    '''
    
    rest = match.group(3)
    return class_start + new_parse_pdf + rest

# Use a simpler approach: find and replace the specific method
# Find line numbers first
lines = content.split('\n')
mineru_class_start = None
parse_pdf_start = None
parse_pdf_end = None

for i, line in enumerate(lines):
    if 'class MineruParser(Parser):' in line:
        mineru_class_start = i
    elif mineru_class_start and parse_pdf_start is None and 'def parse_pdf(' in line and i > 900:
        parse_pdf_start = i
    elif parse_pdf_start and parse_pdf_end is None:
        # Find the next method definition at the same indentation level
        if line.strip().startswith('def ') and 'def parse_pdf' not in line:
            parse_pdf_end = i
            break

if parse_pdf_start and parse_pdf_end:
    print(f"[PATCH] Found MineruParser.parse_pdf at lines {parse_pdf_start+1}-{parse_pdf_end+1}")
    
    # Replace the method
    new_method = '''    def parse_pdf(
        self,
        pdf_path: Union[str, Path],
        output_dir: Optional[str] = None,
        method: str = "auto",
        lang: Optional[str] = None,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """Parse PDF using EXTERNAL MinerU HTTP service"""
        try:
            device = kwargs.get('device', 'cpu')
            table = kwargs.get('table', True)
            formula = kwargs.get('formula', True)
            logging.info(f"[EXTERNAL MINERU] Calling service for: {pdf_path}")
            service_url = "http://172.17.0.1:8200/parse"
            with open(str(pdf_path), 'rb') as f:
                files = {'file': (Path(pdf_path).name, f, 'application/pdf')}
                data = {'method': method, 'device': device, 'table': str(table).lower(), 'formula': str(formula).lower()}
                if lang:
                    data['lang'] = lang
                with httpx.Client(timeout=600.0) as client:
                    response = client.post(service_url, files=files, data=data)
                    response.raise_for_status()
                    result = response.json()
                if not result.get('success'):
                    raise RuntimeError("MinerU service failed")
                content_list = result.get('content_list', [])
                logging.info(f"[EXTERNAL MINERU] Received {len(content_list)} blocks")
                return content_list
        except Exception as e:
            logging.error(f"[EXTERNAL MINERU] Error: {e}")
            raise
'''
    
    new_lines = lines[:parse_pdf_start] + new_method.split('\n') + lines[parse_pdf_end:]
    new_content = '\n'.join(new_lines)
    
    with open(PARSER_FILE, 'w') as f:
        f.write(new_content)
    
    print("[PATCH] ✅ Successfully patched MineruParser.parse_pdf")
else:
    print("[PATCH] ❌ Could not find method boundaries")
    exit(1)

PYTHON_SCRIPT

python /tmp/patch_mineru.py
