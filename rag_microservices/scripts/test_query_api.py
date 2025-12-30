#!/usr/bin/env python3
"""
Test script for Query API - verifica funcionalidad conversacional y citas APA.
"""
import requests
import json
import sys
import os
from typing import Dict, Any

# Configuración
API_BASE_URL = os.getenv("QUERY_API_URL", "http://localhost:8100")
API_TOKEN = os.getenv("QUERY_API_TOKEN", "")

def test_health_check() -> bool:
    """Verifica que el servicio esté activo."""
    print("\n=== Test 1: Health Check ===")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        response.raise_for_status()
        print(f"✓ Health check OK: {response.json()}")
        return True
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        return False


def test_single_query() -> Dict[str, Any]:
    """Prueba una consulta simple."""
    print("\n=== Test 2: Single Query ===")
    
    headers = {"Content-Type": "application/json"}
    if API_TOKEN:
        headers["X-API-Key"] = API_TOKEN
    
    payload = {
        "question": "¿Cuáles son las principales conclusiones sobre el talento digital?",
        "mode": "hybrid",
        "chunk_top_k": 15,
        "enable_rerank": True
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query",
            json=payload,
            headers=headers,
            timeout=60
        )
        response.raise_for_status()
        data = response.json()
        
        print(f"✓ Respuesta recibida")
        print(f"  - conversation_id: {data.get('conversation_id')}")
        print(f"  - answer (primeros 200 chars): {data.get('answer', '')[:200]}...")
        print(f"  - references count: {len(data.get('references', []))}")
        
        if data.get('references'):
            print("\n  Referencias APA:")
            for i, ref in enumerate(data['references'][:3], 1):
                print(f"    {i}. {ref}")
        
        return data
    except Exception as e:
        print(f"✗ Query failed: {e}")
        return {}


def test_conversation_continuity(conversation_id: str) -> bool:
    """Prueba la continuidad conversacional."""
    print("\n=== Test 3: Conversation Continuity ===")
    
    headers = {"Content-Type": "application/json"}
    if API_TOKEN:
        headers["X-API-Key"] = API_TOKEN
    
    payload = {
        "question": "¿Y qué recomendaciones específicas se mencionan?",
        "conversation_id": conversation_id,
        "mode": "hybrid"
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query",
            json=payload,
            headers=headers,
            timeout=60
        )
        response.raise_for_status()
        data = response.json()
        
        print(f"✓ Continuidad verificada")
        print(f"  - conversation_id: {data.get('conversation_id')}")
        print(f"  - history turns: {len(data.get('history', []))}")
        print(f"  - answer (primeros 200 chars): {data.get('answer', '')[:200]}...")
        
        return data.get('conversation_id') == conversation_id
    except Exception as e:
        print(f"✗ Conversation test failed: {e}")
        return False


def test_invalid_input() -> bool:
    """Prueba manejo de inputs inválidos."""
    print("\n=== Test 4: Invalid Input Handling ===")
    
    headers = {"Content-Type": "application/json"}
    if API_TOKEN:
        headers["X-API-Key"] = API_TOKEN
    
    # Question demasiado corta
    payload = {"question": "Hi"}
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query",
            json=payload,
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 422:
            print("✓ Validación de input funciona correctamente (422)")
            return True
        else:
            print(f"✗ Se esperaba 422, recibido: {response.status_code}")
            return False
    except Exception as e:
        print(f"? Error durante test: {e}")
        return False


def main():
    """Ejecuta todos los tests."""
    print("=" * 60)
    print("Query API - Test Suite")
    print("=" * 60)
    print(f"API Base URL: {API_BASE_URL}")
    print(f"API Token configured: {'Yes' if API_TOKEN else 'No'}")
    
    results = {
        "health_check": False,
        "single_query": False,
        "conversation": False,
        "invalid_input": False
    }
    
    # Test 1: Health
    results["health_check"] = test_health_check()
    if not results["health_check"]:
        print("\n✗ Servicio no disponible. Abortando tests.")
        sys.exit(1)
    
    # Test 2: Single Query
    first_response = test_single_query()
    results["single_query"] = bool(first_response.get("conversation_id"))
    
    # Test 3: Conversation
    if results["single_query"]:
        conversation_id = first_response["conversation_id"]
        results["conversation"] = test_conversation_continuity(conversation_id)
    
    # Test 4: Invalid Input
    results["invalid_input"] = test_invalid_input()
    
    # Resumen
    print("\n" + "=" * 60)
    print("RESUMEN DE TESTS")
    print("=" * 60)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    total_passed = sum(results.values())
    total_tests = len(results)
    print(f"\nTotal: {total_passed}/{total_tests} tests passed")
    
    sys.exit(0 if total_passed == total_tests else 1)


if __name__ == "__main__":
    main()
