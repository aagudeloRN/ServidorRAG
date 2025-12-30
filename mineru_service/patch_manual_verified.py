#!/usr/bin/env python3
"""
Manual, verified patch for _run_mineru_command
This version is carefully crafted to avoid syntax errors
"""

PARSER_FILE = "/app/RAG-Anything-source/raganything/parser.py"

# Read the entire file
with open(PARSER_FILE, 'r') as f:
    lines = f.readlines()

# Add httpx import after logging import
httpx_added = False
for i, line in enumerate(lines):
    if 'import logging' in line and not httpx_added:
        lines.insert(i+1, 'import httpx  # For external MinerU HTTP service\n')
        httpx_added = True
        print("[PATCH] Added httpx import")
        break

# Find the _run_mineru_command method
# It should be a @staticmethod followed by def _run_mineru_command
method_start_line = None
for i in range(len(lines)):
    if '@staticmethod' in lines[i]:
        # Check if next non-empty line is _run_mineru_command
        for j in range(i+1, min(i+5, len(lines))):
            if 'def _run_mineru_command(' in lines[j]:
                method_start_line = i
                break
        if method_start_line:
            break

if not method_start_line:
    print("[ERROR] Could not find _run_mineru_command method")
    exit(1)

# Find the end of the method (next @staticmethod, def, or class at same indentation)
method_end_line = None
for i in range(method_start_line + 2, len(lines)):
    line = lines[i]
    # Check for next method/decorator at class level (4 spaces indentation)
    if line.startswith('    @') or (line.startswith('    def ') and '_run_mineru_command' not in line):
        method_end_line = i
        break
    # Or next class
    if line.startswith('class '):
        method_end_line = i
        break

if not method_end_line:
    method_end_line = len(lines)

print(f"[PATCH] Found _run_mineru_command at lines {method_start_line+1} to {method_end_line}")

# Create the new method - CAREFULLY FORMATTED
new_method_lines = [
    '    @staticmethod\n',
    '    def _run_mineru_command(\n',
    '        input_path,\n',
    '        output_dir,\n',
    '        method="auto",\n',
    '        lang=None,\n',
    '        backend=None,\n',
    '        start_page=None,\n',
    '        end_page=None,\n',
    '        formula=True,\n',
    '        table=True,\n',
    '        device=None,\n',
    '        source=None,\n',
    '        vlm_url=None,\n',
    '    ):\n',
    '        """Call external MinerU HTTP service at http://172.17.0.1:8200"""\n',
    '        import logging\n',
    '        from pathlib import Path\n',
    '        import json\n',
    '        \n',
    '        service_url = "http://172.17.0.1:8200/parse"\n',
    '        \n',
    '        try:\n',
    '            logging.info(f"[EXTERNAL MINERU] Calling service for: {input_path}")\n',
    '            logging.info(f"[EXTERNAL MINERU] Params: method={method}, device={device}, table={table}, formula={formula}")\n',
    '            \n',
    '            with open(str(input_path), \'rb\') as f:\n',
    '                files = {\'file\': (Path(input_path).name, f, \'application/pdf\')}\n',
    '                data = {\n',
    '                    \'method\': method,\n',
    '                    \'device\': device or \'cpu\',\n',
    '                    \'table\': str(table).lower(),\n',
    '                    \'formula\': str(formula).lower()\n',
    '                }\n',
    '                if lang:\n',
    '                    data[\'lang\'] = lang\n',
    '                \n',
    '                logging.info(f"[EXTERNAL MINERU] POST {service_url}")\n',
    '                \n',
    '                with httpx.Client(timeout=600.0) as client:\n',
    '                    response = client.post(service_url, files=files, data=data)\n',
    '                    response.raise_for_status()\n',
    '                    result = response.json()\n',
    '                \n',
    '                if not result.get(\'success\'):\n',
    '                    raise RuntimeError("MinerU service returned success=False")\n',
    '                \n',
    '                content_list = result.get(\'content_list\', [])\n',
    '                logging.info(f"[EXTERNAL MINERU] Received {len(content_list)} blocks")\n',
    '                \n',
    '                # Save to output_dir in MinerU format\n',
    '                output_path = Path(output_dir)\n',
    '                output_path.mkdir(parents=True, exist_ok=True)\n',
    '                pdf_name = Path(input_path).stem\n',
    '                doc_dir = output_path / pdf_name\n',
    '                doc_dir.mkdir(parents=True, exist_ok=True)\n',
    '                json_file = doc_dir / f"{pdf_name}.json"\n',
    '                \n',
    '                with open(json_file, \'w\', encoding=\'utf-8\') as f:\n',
    '                    json.dump(content_list, f, ensure_ascii=False, indent=2)\n',
    '                \n',
    '                logging.info(f"[EXTERNAL MINERU] Saved to {json_file}")\n',
    '                \n',
    '        except httpx.HTTPStatusError as e:\n',
    '            error_detail = str(e)\n',
    '            try:\n',
    '                error_detail = e.response.json().get(\'detail\', str(e))\n',
    '            except:\n',
    '                pass\n',
    '            logging.error(f"[EXTERNAL MINERU] HTTP error: {error_detail}")\n',
    '            raise RuntimeError(f"External MinerU service failed: {error_detail}")\n',
    '        \n',
    '        except httpx.RequestError as e:\n',
    '            logging.error(f"[EXTERNAL MINERU] Connection error: {e}")\n',
    '            raise RuntimeError(f"Cannot connect to MinerU service at {service_url}: {e}")\n',
    '        \n',
    '        except Exception as e:\n',
    '            logging.error(f"[EXTERNAL MINERU] Error: {e}", exc_info=True)\n',
    '            raise RuntimeError(f"External MinerU failed: {e}")\n',
    '\n',
]

# Replace the old method with the new one
new_lines = lines[:method_start_line] + new_method_lines + lines[method_end_line:]

# Write back
with open(PARSER_FILE, 'w') as f:
    f.writelines(new_lines)

print(f"[PATCH] ✅ Successfully replaced _run_mineru_command")
print(f"[PATCH] Replaced lines {method_start_line+1}-{method_end_line} with {len(new_method_lines)} new lines")
