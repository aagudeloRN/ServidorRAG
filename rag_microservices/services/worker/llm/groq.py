import os
import json
import asyncio
from groq import Groq
from typing import Optional
from services.worker.config import GROQ_API_KEY, LLM_TEMPERATURE_ENTITY
from services.worker.utils.logger import logger

# Initialize Groq client globally
if GROQ_API_KEY:
    client = Groq(api_key=GROQ_API_KEY)
else:
    client = None

async def groq_llm_model_func(
    prompt: str, 
    system_prompt: Optional[str] = None, 
    image_data: Optional[str] = None,
    **kwargs
) -> str:
    """
    Groq LLM function using Llama 3.3 70B Versatile.
    Falls back to Gemini (Free/Paid Tier) on failure.
    """
    try:
        messages = []
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        messages.append({
            "role": "user",
            "content": prompt
        })
        
        # Use centralized temperature for entity extraction
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model="llama-3.3-70b-versatile",
            messages=messages,
            response_format={"type": "json_object"},
            temperature=LLM_TEMPERATURE_ENTITY,  # From config instead of hardcoded 0.1
        )
        
        content = response.choices[0].message.content
        
        # Validate JSON
        try:
            json.loads(content)
            return content
        except json.JSONDecodeError:
            logger.warning(f"Groq returned invalid JSON: {content[:100]}...")
            raise ValueError("Invalid JSON from Groq")
            
    except Exception as e:
        logger.error(f"Groq LLM Failed: {e}. Fallback to Gemini (Free/Paid Tier).")
        # Fallback to Gemini instead of OpenAI
        from .gemini import gemini_llm_model_func
        return await gemini_llm_model_func(prompt, system_prompt, image_data, **kwargs)
