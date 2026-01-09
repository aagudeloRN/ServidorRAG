"""
LLM Router - Mix inteligente de Gemini (free) + GPT (paid)

Estrategia:
- Gemini 2.0 Flash (FREE): Síntesis final (1 llamada/query, compleja)
- GPT-4o-mini: Decomposition (múltiples llamadas pequeñas, rápidas)
- Qwen local: Fallback si Gemini falla

Costos estimados (320 queries/mes):
- Gemini: $0.00 (free tier, 15 RPM)
- GPT decomposition: ~$0.09/mes
- Total: ~$0.09/mes
"""
import os
import asyncio
import json
from typing import List, Optional, Dict, Any
from openai import AsyncOpenAI
import google.generativeai as genai
from services.worker.utils.logger import logger
from services.worker.config import (
    GEMINI_API_KEY, OPENAI_API_KEY,
    LLM_TEMPERATURE_DECOMP, LLM_TEMPERATURE_SYNTHESIS,
    LLM_MAX_TOKENS_DECOMP, LLM_MAX_TOKENS_SYNTHESIS
)

class LLMRouter:
    """
    Router que distribuye llamadas LLM según la tarea
    """
    
    def __init__(self):
        # OpenAI para decomposition
        self.openai = AsyncOpenAI(api_key=OPENAI_API_KEY)
        
        # Gemini para synthesis
        try:
            if GEMINI_API_KEY:
                genai.configure(api_key=GEMINI_API_KEY)
                self.gemini = genai.GenerativeModel("gemini-2.0-flash-exp")
                self.gemini_enabled = True
                logger.info("Gemini API configured successfully")
            else:
                self.gemini_enabled = False
                logger.warning("GEMINI_API_KEY not found, using OpenAI for all tasks")
        except Exception as e:
            logger.error(f"Error configuring Gemini: {e}")
            self.gemini_enabled = False
        
        # Rate limiting para Gemini (15 RPM free tier)
        self.gemini_rpm_limit = 15
        self.gemini_calls_this_minute = 0
        self.minute_start = asyncio.get_event_loop().time() # Use asyncio's time for async context
        
        logger.info(
            f"LLM Router initialized",
            extra={
                'gemini_enabled': self.gemini_enabled,
                'gemini_rpm_limit': self.gemini_rpm_limit
            }
        )
    
    async def decompose_query(self, query: str, mode: str = "hybrid") -> List[str]:
        """
        Descompone query en sub-queries usando GPT-4o-mini
        Rápido y económico para múltiples llamadas pequeñas
        
        Args:
            query: Query del usuario
            mode: "naive" | "local" | "global" | "hybrid"
        
        Returns:
            Lista de sub-queries
        """
        logger.debug(f"Decomposing query with GPT-4o-mini: {query}")
        
        system_prompt = """Descompón la siguiente pregunta en sub-preguntas atómicas para búsqueda RAG.

Reglas:
- Genera 3-5 sub-preguntas máximo
- Cada sub-pregunta debe ser independiente
- Mantén el idioma original
- Responde SOLO con JSON: {"sub_queries": ["pregunta1", "pregunta2", ...]}"""
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                "role": "system",
                "content": "Descompón la siguiente pregunta en 3-5 sub-preguntas atómicas. Responde solo con JSON: {\"sub_queries\": [...]}"
            }, {
                "role": "user",
                "content": query
            }],
            temperature=LLM_TEMPERATURE_DECOMP,  # From config
            max_tokens=LLM_MAX_TOKENS_DECOMP,  # From config
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            sub_queries = result.get("sub_queries", [query])
            
            logger.info(
                f"Query decomposed into {len(sub_queries)} sub-queries",
                extra={'original': query, 'count': len(sub_queries)}
            )
            
            return sub_queries
            
        except Exception as e:
            logger.error(f"Error in decomposition: {e}")
            # Fallback: retornar query original
            return [query]
    
    async def synthesize_answer(
        self, 
        query: str, 
        contexts: List[str],
        use_gemini: bool = True
    ) -> str:
        """
        Sintetiza respuesta final a partir de contextos
        Usa Gemini (free) o GPT (fallback)
        
        Args:
            query: Query original del usuario
            contexts: Contextos recuperados (chunks)
            use_gemini: Si usar Gemini (default) o GPT directamente
        
        Returns:
            Respuesta sintetizada
        """
        if use_gemini and self.gemini_enabled:
            try:
                return await self._synthesize_with_gemini(query, contexts)
            except Exception as e:
                logger.warning(f"Gemini synthesis failed: {e}, falling back to GPT")
                return await self._synthesize_with_gpt(query, contexts)
        else:
            return await self._synthesize_with_gpt(query, contexts)
    
    async def _synthesize_with_gemini(self, query: str, contexts: List[str]) -> str:
        """Síntesis con Gemini 2.0 Flash (FREE)"""
        
        # Rate limit check
        await self._check_gemini_rate_limit()
        
        # Construir prompt
        context_text = "\n\n".join([
            f"[Contexto {i+1}]\n{ctx}"
            for i, ctx in enumerate(contexts)
        ])
        
        prompt = f"""Pregunta del usuario:
{query}

Contexto recuperado del sistema RAG:
{context_text}

Instrucciones:
1. Genera una respuesta completa y precisa basada SOLO en el contexto proporcionado
2. Si el contexto no contiene información suficiente, indícalo claramente
3. Incluye citas inline mencionando el número de contexto entre corchetes [1], [2], etc.
4. Mantén el idioma de la pregunta original
5. Sé conciso pero completo

Respuesta:"""
        
        logger.debug("Calling Gemini for synthesis")
        
        try:
            response = await asyncio.to_thread(
                self.gemini.generate_content,
                prompt
            )
            
            answer = response.text
            
            logger.info(
                "Gemini synthesis completed",
                extra={'query': query, 'answer_length': len(answer)}
            )
            
            return answer
            
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise
    
    async def _synthesize_with_gpt(self, query: str, contexts: List[str]) -> str:
        """Síntesis con GPT-4o-mini (fallback)"""
        
        context_text = "\n\n".join([
            f"[Contexto {i+1}]\n{ctx}"
            for i, ctx in enumerate(contexts)
        ])
        
        logger.debug("Calling GPT-4o-mini for synthesis")
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "Eres un asistente preciso que genera respuestas basadas en contexto RAG. Incluye citas inline [1], [2], etc."
                    },
                    {
                        "role": "user",
                        "content": f"Pregunta: {query}\n\nContexto:\n{context_text}\n\nRespuesta:"
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            answer = response.choices[0].message.content
            
            logger.info(
                "GPT synthesis completed",
                extra={'query': query, 'answer_length': len(answer)}
            )
            
            return answer
            
        except Exception as e:
            logger.error(f"GPT API error: {e}")
            raise
    
    async def _check_gemini_rate_limit(self):
        """
        Rate limit control para Gemini free tier (15 RPM)
        """
        current_time = time.time()
        
        # Reset contador cada minuto
        if current_time - self.minute_start > 60:
            self.gemini_calls_this_minute = 0
            self.minute_start = current_time
            logger.debug("Gemini rate limit counter reset")
        
        # Si excede límite, esperar
        if self.gemini_calls_this_minute >= self.gemini_rpm_limit:
            wait_time = 60 - (current_time - self.minute_start)
            logger.warning(
                f"Gemini rate limit reached ({self.gemini_rpm_limit} RPM), waiting {wait_time:.1f}s"
            )
            await asyncio.sleep(wait_time)
            self.gemini_calls_this_minute = 0
            self.minute_start = time.time()
        
        self.gemini_calls_this_minute += 1
        logger.debug(
            f"Gemini call {self.gemini_calls_this_minute}/{self.gemini_rpm_limit} this minute"
        )
    
    def get_stats(self) -> dict:
        """Retorna estadísticas de uso"""
        return {
            'gemini_enabled': self.gemini_enabled,
            'gemini_calls_this_minute': self.gemini_calls_this_minute,
            'gemini_rpm_limit': self.gemini_rpm_limit
        }


# Singleton instance
_llm_router_instance = None

def get_llm_router() -> LLMRouter:
    """Get or create LLM router singleton"""
    global _llm_router_instance
    if _llm_router_instance is None:
        _llm_router_instance = LLMRouter()
    return _llm_router_instance
