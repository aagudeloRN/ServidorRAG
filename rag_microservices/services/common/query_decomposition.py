"""
Query Decomposition Module - Descompone preguntas complejas en sub-queries.

Uso en query_api para mejorar precisión de respuestas multi-faceta.
"""
from typing import List, Dict, Any
import requests
import os
import json
from .llm_telemetry import track_llm_usage
from services.worker.config import (
    LOCAL_LLM_BASE_URL, LOCAL_LLM_MODEL, LOCAL_LLM_TIMEOUT, LOCAL_LLM_TEMPERATURE,
    LLM_TEMPERATURE_DECOMP, LLM_MAX_TOKENS_FULL
)

# Note: LOCAL_LLM_* already defined in config.py


async def decompose_query(question: str) -> List[str]:
    """
    Descompone una pregunta compleja en sub-queries independientes.
    
    Ejemplo:
        Input: "¿Cuál es la brecha de género en talento digital en Colombia 
                y cómo se compara con el promedio latinoamericano?"
        Output: [
            "Brecha de género en talento digital en Colombia",
            "Estadísticas de empleo digital por género en Colombia", 
            "Promedio latinoamericano de brecha de género en sector digital",
            "Comparativa Colombia vs América Latina talento digital"
        ]
    """
    prompt = f"""Descompón esta pregunta en sub-preguntas independientes y atómicas.
Cada sub-pregunta debe poder responderse por separado.
Si la pregunta menciona comparaciones, crea sub-preguntas para cada elemento.
Si menciona múltiples aspectos (ej: "causas Y consecuencias"), sepáralos.

Pregunta original: {question}

Genera 2-4 sub-preguntas en formato JSON:
{{"sub_queries": ["pregunta 1", "pregunta 2", ...]}}

Reglas:
- Mantener enfoque geográfico (Colombia, Medellín, Latinoamérica) si existe
- Separar preguntas de datos vs preguntas de análisis
- Cada sub-pregunta debe ser auto-contenida
"""

    payload = {
        "model": LOCAL_LLM_MODEL,
        "messages": [
            {"role": "system", "content": "Eres un asistente experto en análisis de preguntas. Respondes únicamente con JSON válido."},
            {"role": "user", "content": prompt}
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": LLM_TEMPERATURE_DECOMP}  # From config instead of 0.3
    }
    
    with track_llm_usage(
        service_name="query_api",
        operation="query_decomposition",
        llm_provider="ollama",
        llm_model=LOCAL_LLM_MODEL
    ) as tracker:
        try:
            response = requests.post(
                f"{LOCAL_LLM_BASE_URL}/api/chat",
                json=payload,
                timeout=LOCAL_LLM_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()

            # Estimación de tokens (Ollama no retorna usage)
            # Aproximación: 1 token ≈ 4 chars
            tracker["tokens_input"] = len(prompt) // 4
            tracker["tokens_output"] = len(data.get("message", {}).get("content", "")) // 4
            
            # Extraer sub-queries del JSON con Regex robusto
            content = data.get("message", {}).get("content", "{}")
            import re
            
            # Limpiar contenido
            cleaned_content = content.strip()
            
            # 1. Intentar encontrar bloque JSON
            json_block_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', cleaned_content, re.DOTALL)
            if json_block_match:
                cleaned_content = json_block_match.group(1)
            else:
                # 2. Intentar encontrar el primer objeto JSON externo
                json_match = re.search(r'(\{.*\})', cleaned_content, re.DOTALL)
                if json_match:
                    cleaned_content = json_match.group(1)
            
            import json
            result = json.loads(cleaned_content)
            sub_queries = result.get("sub_queries", [question])
            
            # Filtrar vacías y limitar a 4 máximo
            sub_queries = [q.strip() for q in sub_queries if q.strip()][:4]
            
            return sub_queries if sub_queries else [question]
            
        except Exception as e:
            # Fallback: si falla, retornar pregunta original
            tracker["success"] = False
            tracker["error_message"] = str(e)
            print(f"Query decomposition failed: {e}. Using original question.")
            return [question]


async def synthesize_results(
    original_question: str,
    sub_queries: List[str],
    sub_results: List[str]
) -> Dict[str, Any]:
    """
    Sintetiza resultados de múltiples sub-queries en una respuesta coherente.
    Usa GPT-4o-mini para la síntesis final.
    """
    import openai
    
    client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    # Construir contexto con sub-queries y sus respuestas
    context_parts = []
    for i, (sub_q, sub_r) in enumerate(zip(sub_queries, sub_results), 1):
        context_parts.append(f"**Sub-pregunta {i}:** {sub_q}\n**Respuesta {i}:** {sub_r}\n")
    
    context = "\n".join(context_parts)
    
    synthesis_prompt = f"""Sintetiza las siguientes respuestas parciales en una respuesta coherente, completa y bien estructurada.

Pregunta original del usuario:
{original_question}

Información recopilada:
{context}

INSTRUCCIONES DE FORMATO:
- Usa Markdown para formatear la respuesta
- Usa listas numeradas o con viñetas para enumerar elementos
- Usa **negritas** para resaltar conceptos clave
- Usa títulos (##, ###) si la respuesta tiene secciones distintas  
- Preserva datos numéricos exactos y estadísticas
- Si mencionas geografías (Colombia, Medellín, Latinoamérica), hazlo explícitamente
- NO uses formato JSON, solo texto markdown natural y legible

CONTENIDO:
1. Integra toda la información relevante de las sub-respuestas
2. Responde de forma directa y concisa
3. Agrupa información relacionada en secciones lógicas
4. Si hay listados (habilidades, tecnologías, etc.), usa listas markdown

Respuesta final en markdown:"""

    with track_llm_usage(
        service_name="query_api",
        operation="query_synthesis",
        llm_provider="openai",
        llm_model="gpt-4o-mini"
    ) as tracker:
        try:
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Eres un asistente de investigación que sintetiza información de múltiples fuentes de manera precisa y concisa."},
                    {"role": "user", "content": synthesis_prompt}
                ],
                temperature=LLM_TEMPERATURE_DECOMP,  # From config instead of 0.3
                max_tokens=LLM_MAX_TOKENS_FULL  # From config instead of 1500
            )
            
            # Trackear tokens reales de OpenAI
            tracker["tokens_input"] = response.usage.prompt_tokens
            tracker["tokens_output"] = response.usage.completion_tokens
            
            return {
                "answer": response.choices[0].message.content,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens
                },
                "sub_queries_used": sub_queries
            }
            
        except Exception as e:
            tracker["success"] = False
            tracker["error_message"] = str(e)
            print(f"Synthesis failed: {e}. Returning concatenated results.")
            # Fallback: concatenar respuestas
            concatenated = "\n\n".join([f"**{sq}**\n{sr}" for sq, sr in zip(sub_queries, sub_results)])
            return {
                "answer": concatenated,
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
                "sub_queries_used": sub_queries
            }
