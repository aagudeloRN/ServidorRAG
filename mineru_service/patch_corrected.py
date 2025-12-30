#!/usr/bin/env python3
"""
CORRECTED patch for _run_mineru_command
Fixes the output file naming to match RAG-Anything expectations
"""

PARSER_FILE = "/app/RAG-Anything-source/raganything/parser.py"

with open(PARSER_FILE, 'r') as f:
    lines = f.readlines()

# Add httpx import
httpx_added = False
for i, line in enumerate(lines):
    if 'import logging' in line and 'httpx' not in ''.join(lines):
        lines.insert(i+1, 'import httpx  # For external MinerU HTTP service\n')
        httpx_added = True
        print("[PATCH] Added httpx import")
        break

# The method is at lines 587-790 (0-indexed: 586-789)
METHOD_START = 586  # 0-indexed (line 587 in file)
METHOD_END = 789    # 0-indexed (line 790 in file)

print(f"[PATCH] Replacing lines {METHOD_START+1} to {METHOD_END+1}")

# New method with CORRECT file naming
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
        """Call external MinerU HTTP service at http://172.18.0.1:8200"""
        import logging
        from pathlib import Path
        import json
        
        service_url = "http://172.18.0.1:8200/parse"
        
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
                
                content_list = result.get('content_list', [])
                logging.info(f"[EXTERNAL MINERU] Received {len(content_list)} blocks")
                
                # Save to output_dir in MinerU format that RAG-Anything expects
                # Structure: output_dir/{pdf_name}/{method}/{pdf_name}_content_list.json
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                pdf_name = Path(input_path).stem
                
                # Create subdirectory structure
                doc_dir = output_path / pdf_name / method
                doc_dir.mkdir(parents=True, exist_ok=True)
                
                # Save with correct filename: {pdf_name}_content_list.json
                json_file = doc_dir / f"{pdf_name}_content_list.json"
                
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(content_list, f, ensure_ascii=False, indent=2)
                
                logging.info(f"[EXTERNAL MINERU] Saved to {json_file}")
                logging.info(f"[EXTERNAL MINERU] Command executed successfully")
                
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
            raise RuntimeError(f"External MinerU failed: {e}")

'''

# Replace
new_lines = lines[:METHOD_START] + [new_method] + lines[METHOD_END:]

with open(PARSER_FILE, 'w') as f:
    f.writelines(new_lines)

print("[PATCH] ✅ Successfully patched _run_mineru_command with CORRECT file naming")
print("[PATCH] Output format: output_dir/{pdf_name}/{method}/{pdf_name}_content_list.json")
