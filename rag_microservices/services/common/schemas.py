from typing import List, Optional
from pydantic import BaseModel, field_validator

class DocumentMetadata(BaseModel):
    title: str | None = "Untitled Document"
    corporate_author: Optional[str] = None
    individual_authors: List[str] = []
    publication_year: Optional[int] = None
    summary_abstract: str
    keywords_ocde: Optional[List[str]] = None
    curator_notes: Optional[str] = None
    original_url: Optional[str] = None

    @field_validator("publication_year")
    @classmethod
    def validate_year(cls, value):
        if value is None:
            return value
        if value < 1800 or value > 2100:
            raise ValueError("Año de publicación fuera de rango")
        return value

class DocumentMetadataUpdate(BaseModel):
    title: Optional[str] = None
    corporate_author: Optional[str] = None
    publication_year: Optional[int] = None
    summary_abstract: Optional[str] = None
    keywords_ocde: Optional[List[str]] = None
    curator_notes: Optional[str] = None
    original_url: Optional[str] = None
