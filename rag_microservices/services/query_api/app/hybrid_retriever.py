"""
Hybrid Search - Combina BM25 (keyword) y Vector (semantic) search

Combina lo mejor de dos mundos:
- BM25: Excelente para nombres propios, cifras, siglas, keywords específicos
- Vector: Excelente para búsqueda semántica y conceptual
- RRF (Reciprocal Rank Fusion): Método óptimo para combinar scores
"""
from rank_bm25 import BM25Okapi
import numpy as np
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class HybridRetriever:
    """
    Retriever híbrido que combina BM25 y búsqueda vectorial
    
    Ventajas:
    - BM25 captura matches exactos de keywords
    - Vector search captura similaridad semántica
    - RRF combina scores de manera robusta
    """
    
    def __init__(
        self, 
        vector_search_func,
        corpus_texts: List[str],
        corpus_ids: List[str],
        alpha: float = 0.7
    ):
        """
        Args:
            vector_search_func: Función async para búsqueda vectorial
                Debe retornar: List[(doc, score)]
            corpus_texts: Lista de textos completos del corpus
            corpus_ids: IDs correspondientes a cada texto
            alpha: Peso para vector search (0.7 = 70% vector, 30% BM25)
        """
        self.vector_search_func = vector_search_func
        self.corpus_ids = corpus_ids
        self.alpha = alpha
        
        # Construir índice BM25
        logger.info(f"Building BM25 index for {len(corpus_texts)} documents...")
        tokenized_corpus = [text.lower().split() for text in corpus_texts]
        self.bm25 = BM25Okapi(tokenized_corpus)
        logger.info("BM25 index built successfully")
    
    async def search(
        self, 
        query: str, 
        top_k: int = 10,
        alpha: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Búsqueda híbrida con Reciprocal Rank Fusion
        
        Args:
            query: Query del usuario
            top_k: Número de resultados finales
            alpha: Override de peso (si no se especifica, usa self.alpha)
        
        Returns:
            Lista de chunks rankeados con scores híbridos
        """
        if alpha is None:
            alpha = self.alpha
        
        overfetch_k = top_k * 2  # Overfetch para mejor recall
        
        # 1. Vector search (semántico)
        logger.debug(f"Executing vector search for: '{query}'")
        vector_results = await self.vector_search_func(query, k=overfetch_k)
        
        # 2. BM25 search (keyword)
        logger.debug(f"Executing BM25 search for: '{query}'")
        query_tokens = query.lower().split()
        bm25_scores = self.bm25.get_scores(query_tokens)
        
        # Top indices de BM25
        bm25_top_indices = np.argsort(bm25_scores)[::-1][:overfetch_k]
        
        # 3. Reciprocal Rank Fusion (RRF)
        # Formula: score = sum(1 / (rank + k)) donde k=60 es estándar
        rrf_k = 60
        combined_scores = {}
        
        # Agregar scores de vector search
        for rank, (doc, _score) in enumerate(vector_results):
            doc_id = doc.metadata.get('chunk_id', doc.metadata.get('id'))
            rrf_score = 1.0 / (rank + rrf_k)
            combined_scores[doc_id] = alpha * rrf_score
        
        # Agregar scores de BM25
        for rank, idx in enumerate(bm25_top_indices):
            if idx >= len(self.corpus_ids):
                continue
            doc_id = self.corpus_ids[idx]
            rrf_score = 1.0 / (rank + rrf_k)
            
            if doc_id in combined_scores:
                combined_scores[doc_id] += (1 - alpha) * rrf_score
            else:
                combined_scores[doc_id] = (1 - alpha) * rrf_score
        
        # 4. Sort by combined score
        sorted_results = sorted(
            combined_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]
        
        # 5. Recuperar chunks completos
        final_chunks = []
        for doc_id, hybrid_score in sorted_results:
            # Buscar chunk en vector_results
            chunk = self._find_chunk_by_id(vector_results, doc_id)
            if chunk:
                chunk_data = {
                    'content': chunk.page_content if hasattr(chunk, 'page_content') else str(chunk),
                    'metadata': chunk.metadata if hasattr(chunk, 'metadata') else {},
                    'hybrid_score': hybrid_score
                }
                final_chunks.append(chunk_data)
        
        logger.info(
            f"Hybrid search completed",
            extra={
                'query': query,
                'results': len(final_chunks),
                'alpha': alpha
            }
        )
        return final_chunks
    
    def _find_chunk_by_id(self, vector_results: List, doc_id: str) -> Optional[Any]:
        """Encuentra chunk en resultados vectoriales por ID"""
        for doc, _ in vector_results:
            if doc.metadata.get('chunk_id') == doc_id or doc.metadata.get('id') == doc_id:
                return doc
        return None
    
    def update_corpus(self, new_texts: List[str], new_ids: List[str]):
        """
        Actualiza el índice BM25 con nuevos documentos
        Útil cuando se ingestan documentos nuevos
        """
        logger.info(f"Updating BM25 index with {len(new_texts)} new documents...")
        all_texts = [*self.corpus_ids, *new_ids]
        tokenized_corpus = [text.lower().split() for text in all_texts]
        self.bm25 = BM25Okapi(tokenized_corpus)
        self.corpus_ids.extend(new_ids)
        logger.info("BM25 index updated")


class SimplifiedHybridRetriever:
    """
    Versión simplificada para cuando no se tiene acceso directo al corpus
    Usa solo vector search con post-procesamiento BM25 en resultados
    """
    
    def __init__(self, vector_search_func, alpha: float = 0.7):
        self.vector_search_func = vector_search_func
        self.alpha = alpha
    
    async def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Búsqueda híbrida simplificada
        1. Fetch resultados vectoriales (top_k * 3)
        2. Re-rankear con BM25 sobre esos resultados
        3. Combinar scores
        """
        overfetch_k = top_k * 3
        
        # Vector search
        vector_results = await self.vector_search_func(query, k=overfetch_k)
        
        if not vector_results:
            return []
        
        # Extraer textos de resultados
        texts = [
            doc.page_content if hasattr(doc, 'page_content') else str(doc)
            for doc, _ in vector_results
        ]
        
        # BM25 sobre resultados
        tokenized_texts = [text.lower().split() for text in texts]
        bm25 = BM25Okapi(tokenized_texts)
        query_tokens = query.lower().split()
        bm25_scores = bm25.get_scores(query_tokens)
        
        # Normalize scores
        vec_scores_norm = self._normalize_scores([score for _, score in vector_results])
        bm25_scores_norm = self._normalize_scores(bm25_scores)
        
        # Combine
        combined = []
        for i, (doc, vec_score) in enumerate(vector_results):
            hybrid_score = (
                self.alpha * vec_scores_norm[i] + 
                (1 - self.alpha) * bm25_scores_norm[i]
            )
            combined.append((doc, hybrid_score))
        
        # Sort and return top_k
        combined.sort(key=lambda x: x[1], reverse=True)
        
        return [
            {
                'content': doc.page_content if hasattr(doc, 'page_content') else str(doc),
                'metadata': doc.metadata if hasattr(doc, 'metadata') else {},
                'hybrid_score': score
            }
            for doc, score in combined[:top_k]
        ]
    
    def _normalize_scores(self, scores: List[float]) -> List[float]:
        """Normaliza scores a rango [0, 1]"""
        scores_array = np.array(scores)
        min_score = scores_array.min()
        max_score = scores_array.max()
        
        if max_score == min_score:
            return [1.0] * len(scores)
        
        return ((scores_array - min_score) / (max_score - min_score)).tolist()
