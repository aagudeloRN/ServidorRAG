#!/bin/bash
# Direct sed-based patch for _run_mineru_command
# This is simpler and less error-prone than Python string manipulation

PARSER_FILE="/app/RAG-Anything-source/raganything/parser.py"

# Add httpx import
sed -i '21a import httpx  # For external MinerU service' "$PARSER_FILE"

# Create the new method in a temporary file
cat > /tmp/new_run_mineru.txt << 'EOF'
    @staticmethod
    def _run_mineru_command(input_path, output_dir, method="auto", lang=None, backend=None, start_page=None, end_page=None, formula=True, table=True, device=None, source=None, vlm_url=None):
        """Call external MinerU HTTP service"""
        import logging
        from pathlib import Path
        import json
        service_url = "http://172.17.0.1:8200/parse"
        try:
            logging.info(f"[EXTERNAL MINERU] Calling service for: {input_path}")
            with open(str(input_path), 'rb') as f:
                files = {'file': (Path(input_path).name, f, 'application/pdf')}
                data = {'method': method, 'device': device or 'cpu', 'table': str(table).lower(), 'formula': str(formula).lower()}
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
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                pdf_name = Path(input_path).stem
                doc_dir = output_path / pdf_name
                doc_dir.mkdir(parents=True, exist_ok=True)
                json_file = doc_dir / f"{pdf_name}.json"
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(content_list, f, ensure_ascii=False, indent=2)
                logging.info(f"[EXTERNAL MINERU] Saved to {json_file}")
        except Exception as e:
            logging.error(f"[EXTERNAL MINERU] Error: {e}")
            raise RuntimeError(f"External MinerU failed: {e}")
EOF

# Find line numbers
START_LINE=$(grep -n "def _run_mineru_command" "$PARSER_FILE" | head -1 | cut -d: -f1)
# Find the line before it (should be @staticmethod)
ACTUAL_START=$((START_LINE - 1))

# Find end line (next method or class at same indentation)
END_LINE=$(awk -v start="$START_LINE" 'NR > start && /^    (def |@|class )/ && !/def _run_mineru_command/ {print NR; exit}' "$PARSER_FILE")

echo "[PATCH] Replacing lines $ACTUAL_START to $END_LINE"

# Delete old method and insert new one
sed -i "${ACTUAL_START},${END_LINE}d" "$PARSER_FILE"
sed -i "${ACTUAL_START}r /tmp/new_run_mineru.txt" "$PARSER_FILE"

echo "[PATCH] ✅ Successfully patched _run_mineru_command"
