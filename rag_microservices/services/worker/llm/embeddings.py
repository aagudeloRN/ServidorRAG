
import os
import numpy as np
import openai
from typing import List
from services.worker.config import OPENAI_API_KEY, EMBEDDING_MODEL, EMBEDDING_PROVIDER, GEMINI_API_KEY, GEMINI_TASK_TYPE
from services.worker.utils.logger import logger
import google.generativeai as genai

# Configure Gemini globally if available
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

async def openai_embedding_func(texts: List[str]) -> np.ndarray:
    """
    Generate embeddings using OpenAI API or Gemini based on config.
    Compatible with LightRAG EmbeddingFunc.
    """
    if not texts:
        return np.array([])
        
    # Check Provider
    if "gemini" in (EMBEDDING_PROVIDER or "").lower():
        if not GEMINI_API_KEY:
            raise ValueError("EMBEDDING_PROVIDER is 'gemini' but GEMINI_API_KEY is missing.")
            
        try:
            # Gemini text-embedding-004
            # genai.embed_content supports batching
            result = genai.embed_content(
                model="models/text-embedding-004",
                content=texts,
                task_type=GEMINI_TASK_TYPE
            )
            # Result is a dict with 'embedding' key. 
            # If batch, 'embedding' is list of lists
            vectors = result['embedding']
            return np.array(vectors)
        except Exception as e:
            logger.error(f"Error generating embeddings with Gemini: {e}")
            raise e

    # Fallback / Default: OpenAI
    client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
    
    try:
        response = await client.embeddings.create(
            input=texts,
            model=EMBEDDING_MODEL or "text-embedding-3-small"
        )
        embeddings = [data.embedding for data in response.data]
        return np.array(embeddings)
    except Exception as e:
        logger.error(f"Error generating embeddings with OpenAI: {e}")
        raise e
