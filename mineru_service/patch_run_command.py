#!/usr/bin/env python3
"""
Patch _run_mineru_command to call external HTTP service
This is the simplest approach - intercept at the command execution level
"""

PARSER_FILE = "/app/RAG-Anything-source/raganything/parser.py"

# Read the file
with open(PARSER_FILE, 'r') as f:
    lines = f.readlines()

# Add httpx import if not present
import_added = False
for i, line in enumerate(lines):
    if 'import logging' in line and not import_added:
        lines.insert(i+1, 'import httpx  # Added for external MinerU service\n')
        import_added = True
        print("[PATCH] Added httpx import")
        break

# Find _run_mineru_command method (should be around line 588 or 670)
method_start = None
for i, line in enumerate(lines):
    if '    @staticmethod' in line or '    def _run_mineru_command(' in line:
        # Check if next few lines contain _run_mineru_command
        for j in range(i, min(i+3, len(lines))):
            if 'def _run_mineru_command(' in lines[j]:
                method_start = i
                break
        if method_start:
            break

if not method_start:
    print("[ERROR] Could not find _run_mineru_command")
    exit(1)

# Find the end of the method (next method or class definition at same indentation)
method_end = None
for i in range(method_start + 1, len(lines)):
    line = lines[i]
    # Look for next method at same indentation level (4 spaces for class methods)
    if line.startswith('    @') or (line.startswith('    def ') and '_run_mineru_command' not in line):
        method_end = i
        break
    # Or next class
    if line.startswith('class '):
        method_end = i
        break

if not method_end:
    method_end = len(lines)

print(f"[PATCH] Found _run_mineru_command at lines {method_start+1}-{method_end+1}")

# Create new method that calls external service
new_method = '''    @staticmethod
    def _run_mineru_command(
        input_path,
        output_dir,
        method="auto",
        lang=None,
        backend=None,
        start_page=None,
        end_page=None,
        formula=True,
        table=True,
        device=None,
        source=None,
        vlm_url=None,
    ):
        """
        MODIFIED: Call external MinerU HTTP service instead of local command
        Service URL: http://172.17.0.1:8200
        """
        import logging
        from pathlib import Path
        
        service_url = "http://172.17.0.1:8200/parse"
        
        try:
            logging.info(f"[EXTERNAL MINERU] Calling service for: {input_path}")
            logging.info(f"[EXTERNAL MINERU] Params: method={method}, device={device}, table={table}, formula={formula}")
            
            with open(str(input_path), 'rb') as f:
                files = {'file': (Path(input_path).name, f, 'application/pdf')}
                data = {
                    'method': method,
                    'device': device or 'cpu',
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
                
                # The external service returns content_list directly
                # We need to save it to output_dir in MinerU format
                content_list = result.get('content_list', [])
                logging.info(f"[EXTERNAL MINERU] Received {len(content_list)} blocks")
                
                # Save to output_dir as JSON (mimicking MinerU output structure)
                import json
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                
                # MinerU saves as: output_dir/filename/filename.json
                pdf_name = Path(input_path).stem
                doc_dir = output_path / pdf_name
                doc_dir.mkdir(parents=True, exist_ok=True)
                
                json_file = doc_dir / f"{pdf_name}.json"
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(content_list, f, ensure_ascii=False, indent=2)
                
                logging.info(f"[EXTERNAL MINERU] Saved output to {json_file}")
                
        except httpx.HTTPStatusError as e:
            error_detail = str(e)
            try:
                error_detail = e.response.json().get('detail', str(e))
            except:
                pass
            logging.error(f"[EXTERNAL MINERU] HTTP error: {error_detail}")
            raise RuntimeError(f"External MinerU service failed: {error_detail}")
        
        except httpx.RequestError as e:
            logging.error(f"[EXTERNAL MINERU] Connection error: {e}")
            raise RuntimeError(f"Cannot connect to MinerU service at {service_url}: {e}")
        
        except Exception as e:
            logging.error(f"[EXTERNAL MINERU] Error: {e}", exc_info=True)
            raise

'''

# Replace the method
new_lines = lines[:method_start] + new_method.split('\n') + ['\n'] + lines[method_end:]

# Write back
with open(PARSER_FILE, 'w') as f:
    f.writelines(new_lines)

print("[PATCH] ✅ Successfully patched _run_mineru_command to use external HTTP service")
print("[PATCH] All MinerU calls will now go to http://172.17.0.1:8200")
