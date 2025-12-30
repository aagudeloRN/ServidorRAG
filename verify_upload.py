import requests
import json

BASE_URL = "http://localhost:8100"

def test_upload_flow():
    # 1. Use real PDF
    # with open("test_doc.pdf", "wb") as f:
    #     f.write(b"%PDF-1.4\n%EOF")

    # 2. Analyze
    print("Testing /documents/analyze...")
    files = {'file': open('test_real.pdf', 'rb')}
    response = requests.post(f"{BASE_URL}/documents/analyze", files=files)
    
    if response.status_code != 200:
        print(f"Analyze failed: {response.text}")
        return

    data = response.json()
    print(f"Analyze success: {data}")
    temp_id = data['temp_file_id']
    metadata = data['metadata']

    # 3. Ingest (Curate)
    print("\nTesting /documents/ingest...")
    metadata['title'] = "Curated Test Document"
    metadata['keywords_ocde'] = ["test", "api"]
    
    payload = {
        "temp_file_id": temp_id,
        "metadata": metadata
    }
    
    response = requests.post(f"{BASE_URL}/documents/ingest", json=payload)
    
    if response.status_code != 200:
        print(f"Ingest failed: {response.text}")
        return

    print(f"Ingest success: {response.json()}")

if __name__ == "__main__":
    test_upload_flow()
