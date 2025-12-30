from typing import Dict, Any, List
import psycopg2.extras


def calculate_jaccard_similarity(keywords1: List[str], keywords2: List[str]) -> float:
    """
    Calculate Jaccard similarity between two keyword lists.
    
    Jaccard similarity = |intersection| / |union|
    
    Returns: float between 0.0 (no overlap) and 1.0 (identical)
    """
    if not keywords1 or not keywords2:
        return 0.0
    
    set1 = set(kw.lower().strip() for kw in keywords1)
    set2 = set(kw.lower().strip() for kw in keywords2)
    
    intersection = set1.intersection(set2)
    union = set1.union(set2)
    
    if not union:
        return 0.0
    
    return len(intersection) / len(union)


def get_similar_documents(conn, doc_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Find documents similar to the given document based on keyword overlap.
    
    Args:
        conn: Database connection
        doc_id: UUID of the source document
        limit: Maximum number of similar docs to return
    
    Returns:
        List of dicts with: doc_id, title, similarity_score, shared_keywords
    """
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            # Get source document keywords
            cur.execute(
                "SELECT keywords_ocde FROM documents WHERE doc_id = %s",
                (doc_id,)
            )
            source_row = cur.fetchone()
            
            if not source_row or not source_row['keywords_ocde']:
                return []
            
            source_keywords = source_row['keywords_ocde']
            if isinstance(source_keywords, str):
                import json
                source_keywords = json.loads(source_keywords)
            
            # Get all other documents with keywords
            cur.execute("""
                SELECT doc_id, title, corporate_author, publication_year, 
                       keywords_ocde, summary_abstract
                FROM documents 
                WHERE doc_id != %s 
                  AND keywords_ocde IS NOT NULL 
                  AND rag_ingested_at IS NOT NULL
                  AND deleted_at IS NULL
                ORDER BY rag_ingested_at DESC
                LIMIT 100
            """, (doc_id,))
            
            candidates = cur.fetchall()
            
            # Calculate similarity for each candidate
            results = []
            for candidate in candidates:
                candidate_keywords = candidate['keywords_ocde']
                if isinstance(candidate_keywords, str):
                    import json
                    candidate_keywords = json.loads(candidate_keywords)
                
                similarity = calculate_jaccard_similarity(source_keywords, candidate_keywords)
                
                if similarity > 0:  # Only include docs with at least some overlap
                    # Find shared keywords
                    source_set = set(kw.lower().strip() for kw in source_keywords)
                    candidate_set = set(kw.lower().strip() for kw in candidate_keywords)
                    shared = list(source_set.intersection(candidate_set))
                    
                    results.append({
                        "doc_id": candidate['doc_id'],
                        "title": candidate['title'],
                        "corporate_author": candidate['corporate_author'],
                        "publication_year": candidate['publication_year'],
                        "summary_abstract": candidate['summary_abstract'],
                        "similarity_score": round(similarity, 3),
                        "shared_keywords": shared[:5]  # Top 5 shared keywords
                    })
            
            # Sort by similarity (descending) and return top N
            results.sort(key=lambda x: x['similarity_score'], reverse=True)
            return results[:limit]
            
    finally:
        conn.close()
