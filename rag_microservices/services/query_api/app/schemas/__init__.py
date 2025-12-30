from typing import List, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3)
    conversation_id: Optional[str] = None
    mode: str = Field("hybrid", pattern="^(local|global|hybrid|mix|naive|bypass)$")
    chunk_top_k: int = Field(15, ge=1, le=50)
    enable_rerank: bool = True
    enable_decomposition: bool = True  # Auto-detect complex queries


class QueryResponse(BaseModel):
    conversation_id: str
    answer: str
    references: List[dict]  # List of Reference objects: {doc_id, title, citation, relevance_score}
    history: List[dict]
    sub_queries_used: Optional[List[str]] = None  # Populated if decomposition was used
    usage: Optional[dict] = None  # Token usage from synthesis (if decomposition)


from services.common.schemas import DocumentMetadataUpdate


class IngestRequest(BaseModel):
    temp_file_id: str
    metadata: DocumentMetadataUpdate

