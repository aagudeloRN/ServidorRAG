from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class DocumentSummary(BaseModel):
    doc_id: str
    title: str
    curation_status: str
    ingest_timestamp: datetime
    curated_by: Optional[str] = None
    curated_at: Optional[datetime] = None
    rag_ingested_at: Optional[datetime] = None


class DecisionPayload(BaseModel):
    status: str = Field(..., pattern="^(pendiente|en_revision|validado|rechazado)$")
    curator: Optional[str] = None
    notes: Optional[str] = None


class ReopenPayload(BaseModel):
    notes: Optional[str] = None


class CuratorDecision(BaseModel):
    decision_id: str
    previous_status: str
    new_status: str
    curator_identifier: str
    notes: Optional[str]
    created_at: datetime


class DocumentDetail(BaseModel):
    doc_id: str
    title: str
    corporate_author: Optional[str]
    individual_authors: Optional[dict]
    publication_year: Optional[int]
    summary_abstract: Optional[str]
    keywords_ocde: Optional[dict]
    curation_status: str
    curator_notes: Optional[str]
    curated_by: Optional[str]
    curated_at: Optional[datetime]
    digital_object_path: str
    rag_ingested_at: Optional[datetime]
    ingest_timestamp: datetime
    decisions: List[CuratorDecision] = []
