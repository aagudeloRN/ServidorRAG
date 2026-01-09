
from typing import Callable, Optional
from services.worker.config import LLM_PROVIDER, LOCAL_LLM_MODEL, LLM_MODEL
from services.worker.utils.logger import logger
from services.worker.llm.openai import openai_llm_model_func
from services.worker.llm.groq import groq_llm_model_func
from services.worker.llm.gemini import gemini_llm_model_func

# Local LLM is deprecated/not fully implemented here as we move to cloud providers,
# but keeping reference if needed. Assuming it was same as OpenAI compatible local server.
# If you have specific local implementation, import it here.
# For now, we reuse openai func for local if base_url is set.

async def local_llm_model_func(prompt: str, system_prompt: Optional[str] = None, image_data: Optional[str] = None, **kwargs) -> str:
    # Basic implementation pointing to local openai-compatible server
    # Assuming config is handled via env vars in main config
    return await openai_llm_model_func(prompt, system_prompt, image_data, **kwargs)

def get_llm_model_func() -> Callable:
    """
    Returns the appropriate LLM function based on configuration.
    """
    if LLM_PROVIDER == "local":
        logger.info("LLM provider configurado como LOCAL", extra={"model": LOCAL_LLM_MODEL})
        return local_llm_model_func
        
    elif "groq" in LLM_PROVIDER.lower():
        logger.info("LLM provider configurado como GROQ (Llama 3.3 70B - Fast & Economical)", extra={"model": "llama-3.3-70b-versatile"})
        return groq_llm_model_func
        
    elif "gemini" in LLM_PROVIDER.lower():
        logger.info("LLM provider configurado como GEMINI (Free/Paid Tier)", extra={"model": "gemini-1.5-flash"})
        return gemini_llm_model_func
        
    else:
        logger.info("LLM provider configurado como OPENAI", extra={"model": LLM_MODEL})
        return openai_llm_model_func
