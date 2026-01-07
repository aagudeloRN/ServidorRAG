"""
PyMuPDF4LLM Parser - Parser rápido y ligero para documentos simples/medianos

Características:
- Rápido: ~0.12s por documento (vs 45 min MinerU para docs grandes)
- Ligero: No requiere GPU
- Metadata completa: Por página con soporte para citación APA
- Tablas: Extracción en Markdown con bounding boxes
"""
import pymupdf4llm
from typing import List, Dict, Any
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

class PyMuPDFParser:
    """Parser basado en PyMuPDF4LLM con metadata enriquecida"""
    
    def __init__(self):
        self.parser_name = "pymupdf4llm"
        try:
            self.version = pymupdf4llm.__version__
        except AttributeError:
            self.version = "unknown"
        logger.info(f"Initialized {self.parser_name} v{self.version}")
    
    def parse_document(self, pdf_path: str, doc_metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse PDF con PyMuPDF4LLM y enriquece metadata
        
        Args:
            pdf_path: Ruta al PDF
            doc_metadata: Metadata curada del documento (de HITL)
        
        Returns:
            Lista de chunks con metadata enriquecida
        """
        logger.info(f"Parsing {pdf_path} with PyMuPDF4LLM")
        
        try:
            # 1. Parse con PyMuPDF4LLM (page_chunks=True para metadata por página)
            raw_chunks = pymupdf4llm.to_markdown(
                pdf_path,
                page_chunks=True,
                write_images=False  # Solo texto + tablas (no figuras)
            )
            
            logger.info(f"PyMuPDF4LLM extracted {len(raw_chunks)} page chunks")
            
            # 2. Enriquecer cada chunk con metadata completa
            enriched_chunks = []
            for i, chunk in enumerate(raw_chunks):
                enriched = self._enrich_chunk_metadata(
                    chunk=chunk,
                    doc_metadata=doc_metadata,
                    chunk_index=i
                )
                enriched_chunks.append(enriched)
            
            logger.info(f"Parsed {len(enriched_chunks)} chunks from {pdf_path}")
            return enriched_chunks
            
        except Exception as e:
            logger.error(f"Error parsing {pdf_path}: {e}", exc_info=True)
            raise
    
    def _enrich_chunk_metadata(
        self, 
        chunk: Dict[str, Any], 
        doc_metadata: Dict[str, Any],
        chunk_index: int
    ) -> Dict[str, Any]:
        """Enriquece chunk con metadata para citación APA"""
        
        # Formatear autor APA
        author_apa = self._format_author_apa(doc_metadata)
        
        # Detectar tipo de contenido
        content_type = self._detect_content_type(chunk)
        
        # Page number desde metadata de PyMuPDF
        page_number = chunk.get('metadata', {}).get('page', 0)
        
        # Construir metadata enriquecida
        enriched_metadata = {
            # Identificación
            "doc_id": str(doc_metadata.get('doc_id')),
            "chunk_id": f"{doc_metadata.get('doc_id')}:p{page_number}:c{chunk_index}",
            
            # Citación APA
            "title": doc_metadata.get('title'),
            "author_apa": author_apa,
            "year": doc_metadata.get('publication_year'),
            "source_type": doc_metadata.get('source_type'),
            
            # Trazabilidad
            "source_file": doc_metadata.get('digital_object_path'),
            "source_page": page_number,
            "chunk_index": chunk_index,
            
            # Análisis de contenido
            "content_type": content_type,
            "keywords_ocde": doc_metadata.get('keywords_ocde', []),
            "language": doc_metadata.get('language', 'es'),
            
            # Parser info
            "parser": self.parser_name,
            "parser_version": self.version,
            "parsed_at": datetime.now().isoformat()
        }
        
        # Agregar bbox si hay tablas
        if chunk.get('tables'):
            enriched_metadata['tables'] = chunk['tables']
            enriched_metadata['table_count'] = len(chunk['tables'])
        
        return {
            "content": chunk.get('text', ''),
            "metadata": enriched_metadata
        }
    
    def _format_author_apa(self, doc_metadata: Dict[str, Any]) -> str:
        """
        Formatea autores en estilo APA
        
        Ejemplos:
        - Corporate: "Organización"
        - Individual: "Pérez, J."
        - Multiple: "Pérez, J., & García, M."
        """
        # Autor corporativo tiene prioridad
        if doc_metadata.get('corporate_author'):
            return doc_metadata['corporate_author'].upper()
        
        # Autores individuales
        authors = doc_metadata.get('individual_authors', [])
        if not authors:
            return "Autor Desconocido"
        
        # Convertir de JSONB a lista de strings si es necesario
        if isinstance(authors, list) and len(authors) > 0:
            if isinstance(authors[0], dict):
                # Formato JSONB: [{"name": "Juan Pérez"}, ...]
                authors = [a.get('name', a.get('author', str(a))) for a in authors]
        
        formatted = []
        for author in authors:
            parts = str(author).strip().split()
            if len(parts) >= 2:
                # "Juan Pérez" → "Pérez, J."
                last = parts[-1]
                initials = ".".join([p[0].upper() for p in parts[:-1]]) + "."
                formatted.append(f"{last}, {initials}")
            else:
                # Solo un nombre
                formatted.append(str(author))
        
        # Formato APA para múltiples autores
        if len(formatted) == 1:
            return formatted[0]
        elif len(formatted) == 2:
            return f"{formatted[0]}, & {formatted[1]}"
        else:
            # 3+ autores: "Autor1, Autor2, & Autor3"
            return ", ".join(formatted[:-1]) + f", & {formatted[-1]}"
    
    def _detect_content_type(self, chunk: Dict[str, Any]) -> str:
        """Detecta tipo de contenido del chunk"""
        text = chunk.get('text', '')
        
        # Tiene tablas
        if chunk.get('tables'):
            return 'table'
        
        # Es código (triple backticks)
        if '```' in text:
            return 'code'
        
        # Es lista (múltiples líneas con bullet points)
        lines = text.split('\n')
        bullet_lines = [l for l in lines if l.strip().startswith(('-', '*', '•', '1.', '2.'))]
        if len(bullet_lines) > 2:
            return 'list'
        
        # Default: texto
        return 'text'
