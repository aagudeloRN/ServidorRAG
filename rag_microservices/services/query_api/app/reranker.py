"""
Reranker - Mejora ranking final con cross-encoder

Cross-encoder vs Bi-encoder:
- Bi-encoder: Embeddings separados para query y docs (más rápido, menos preciso)
- Cross-encoder: Procesa query+doc juntos (más lento, MÁS preciso)

Uso típico:
1. Hybrid search obtiene top 20 candidatos (rápido)
2. Reranker re-ordena a top 5 (preciso)
"""
from sentence_transformers import CrossEncoder
from typing import List, Dict, Any
import logging
import numpy as np

logger = logging.getLogger(__name__)

class Reranker:
    """
    Reranker basado en cross-encoder
    Modelo ligero que corre en CPU
    """
    
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        """
        Args:
            model_name: Modelo de HuggingFace
            
        Modelos disponibles:
        - ms-marco-MiniLM-L-6-v2: Ligero, rápido (~60ms en CPU) - RECOMENDADO
        - ms-marco-MiniLM-L-12-v2: Más preciso pero más lento (~120ms)
        - ms-marco-TinyBERT-L-2-v2: Muy rápido (~30ms) pero menos preciso
        
        Performance esperado:
        - Latencia: 50-100ms para 20 docs en CPU
        - Mejora en P@5: +10-15% vs solo hybrid search
        """
        logger.info(f"Loading cross-encoder: {model_name}")
        try:
            self.model = CrossEncoder(model_name)
            self.model_name = model_name
            logger.info(f"Cross-encoder loaded successfully: {model_name}")
        except Exception as e:
            logger.error(f"Error loading cross-encoder: {e}")
            raise
    
    def rerank(
        self, 
        query: str, 
        chunks: List[Dict[str, Any]], 
        top_k: int = 5,
        return_scores: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Rerank chunks por relevancia exacta
        
        Args:
            query: Query del usuario
            chunks: Chunks pre-filtrados (de hybrid search)
            top_k: Número final de chunks
            return_scores: Si incluir scores en metadata
        
        Returns:
            Chunks rerankeados ordenados por score descendente
        """
        if not chunks:
            logger.warning("No chunks to rerank")
            return []
        
        if len(chunks) <= top_k:
            # Si hay menos chunks que top_k, solo ordenar sin truncar
            logger.info(f"Fewer chunks ({len(chunks)}) than top_k ({top_k}), reranking all")
        
        # 1. Crear pares (query, chunk_text)
        pairs = []
        for chunk in chunks:
            # Extraer texto del chunk
            text = chunk.get('content', '')
            if not text and 'page_content' in chunk:
                text = chunk['page_content']
            if not text:
                text = str(chunk)
            
            pairs.append([query, text])
        
        # 2. Score con cross-encoder
        logger.debug(f"Reranking {len(chunks)} chunks with cross-encoder")
        try:
            scores = self.model.predict(pairs)
        except Exception as e:
            logger.error(f"Error during reranking: {e}")
            # Return original order on error
            return chunks[:top_k]
        
        # 3. Sort by score (descendente)
        ranked_indices = np.argsort(scores)[::-1]
        
        # 4. Construir resultado
        reranked_chunks = []
        for rank, idx in enumerate(ranked_indices[:top_k]):
            chunk = chunks[idx].copy()  # Copy to avoid modifying original
            
            if return_scores:
                chunk['rerank_score'] = float(scores[idx])
                chunk['rerank_position'] = rank + 1
            
            reranked_chunks.append(chunk)
        
        logger.info(
            f"Reranked to top {len(reranked_chunks)} chunks",
            extra={
                'original_count': len(chunks),
                'top_k': top_k,
                'top_score': float(scores[ranked_indices[0]] if len(ranked_indices) > 0 else 0)
            }
        )
        
        return reranked_chunks
    
    def score_single(self, query: str, text: str) -> float:
        """
        Score una sola combinación query-text
        Útil para validación o debugging
        """
        score = self.model.predict([[query, text]])[0]
        return float(score)
    
    def get_model_info(self) -> Dict[str, str]:
        """Retorna información del modelo"""
        return {
            'model_name': self.model_name,
            'type': 'cross-encoder',
            'framework': 'sentence-transformers'
        }


class MultiStageReranker:
    """
    Reranker de múltiples etapas para muy grandes volúmenes
    
    Pipeline:
    1. Hybrid search: top 100
    2. Fast rerank (TinyBERT): top 20
    3. Precise rerank (MiniLM): top 5
    """
    
    def __init__(
        self,
        fast_model: str = "cross-encoder/ms-marco-TinyBERT-L-2-v2",
        precise_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    ):
        logger.info("Initializing multi-stage reranker...")
        self.fast_reranker = Reranker(model_name=fast_model)
        self.precise_reranker = Reranker(model_name=precise_model)
        logger.info("Multi-stage reranker initialized")
    
    def rerank(
        self, 
        query: str, 
        chunks: List[Dict[str, Any]], 
        stage1_k: int = 20,
        final_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Two-stage reranking
        
        Args:
            query: Query
            chunks: Chunks iniciales (idealmente 50-100)
            stage1_k: Resultado de stage 1 (fast rerank)
            final_k: Resultado final (precise rerank)
        """
        if len(chunks) <= final_k:
            # Si hay pocos chunks, usar solo precise reranker
            return self.precise_reranker.rerank(query, chunks, top_k=final_k)
        
        # Stage 1: Fast rerank
        logger.debug(f"Stage 1: Fast reranking {len(chunks)} → {stage1_k}")
        stage1_results = self.fast_reranker.rerank(
            query, 
            chunks, 
            top_k=stage1_k,
            return_scores=False  # No necesitamos scores intermedios
        )
        
        # Stage 2: Precise rerank
        logger.debug(f"Stage 2: Precise reranking {len(stage1_results)} → {final_k}")
        final_results = self.precise_reranker.rerank(
            query,
            stage1_results,
            top_k=final_k,
            return_scores=True
        )
        
        return final_results
