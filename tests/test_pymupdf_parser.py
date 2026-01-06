"""
Tests para PyMuPDF Parser

Valida:
- Instalación correcta de pymupdf4llm
- Parsing básico de PDFs
- Metadata APA correcta
- Detección de tipos de contenido
"""
import pytest
import sys
import os

# Agregar path para imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'rag_microservices', 'services', 'worker'))

from processors.pymupdf_parser import PyMuPDFParser

def test_pymupdf_installation():
    """Test que pymupdf4llm está instalado"""
    try:
        import pymupdf4llm
        assert True
    except ImportError:
        pytest.fail("pymupdf4llm not installed")

def test_parser_initialization():
    """Test que el parser se inicializa correctamente"""
    parser = PyMuPDFParser()
    assert parser.parser_name == "pymupdf4llm"
    assert parser.version is not None

def test_format_author_apa_corporate():
    """Test formato APA para autor corporativo"""
    parser = PyMuPDFParser()
    
    doc_metadata = {
        'corporate_author': 'Organización Test'
    }
    
    result = parser._format_author_apa(doc_metadata)
    assert result == 'Organización Test'

def test_format_author_apa_individual():
    """Test formato APA para autor individual"""
    parser = PyMuPDFParser()
    
    doc_metadata = {
        'individual_authors': [{'name': 'Juan Pérez'}]
    }
    
    result = parser._format_author_apa(doc_metadata)
    assert result == 'Pérez, J.'

def test_format_author_apa_multiple():
    """Test formato APA para múltiples autores"""
    parser = PyMuPDFParser()
    
    doc_metadata = {
        'individual_authors': [
            {'name': 'Juan Pérez'},
            {'name': 'María García'}
        ]
    }
    
    result = parser._format_author_apa(doc_metadata)
    assert result == 'Pérez, J., & García, M.'

def test_detect_content_type_text():
    """Test detección de contenido tipo texto"""
    parser = PyMuPDFParser()
    
    chunk = {
        'text': 'Este es un párrafo de texto normal.'
    }
    
    result = parser._detect_content_type(chunk)
    assert result == 'text'

def test_detect_content_type_table():
    """Test detección de contenido tipo tabla"""
    parser = PyMuPDFParser()
    
    chunk = {
        'text': '| Col1 | Col2 |\n|------|------|',
        'tables': [{'bbox': [100, 200, 500, 400]}]
    }
    
    result = parser._detect_content_type(chunk)
    assert result == 'table'

def test_detect_content_type_code():
    """Test detección de contenido tipo código"""
    parser = PyMuPDFParser()
    
    chunk = {
        'text': '```python\nprint("Hello")\n```'
    }
    
    result = parser._detect_content_type(chunk)
    assert result == 'code'

def test_detect_content_type_list():
    """Test detección de contenido tipo lista"""
    parser = PyMuPDFParser()
    
    chunk = {
        'text': '- Item 1\n- Item 2\n- Item 3\n- Item 4'
    }
    
    result = parser._detect_content_type(chunk)
    assert result == 'list'

# Test con PDF real (requiere fixture)
# def test_parse_simple_pdf():
#     """Test parsing de PDF simple"""
#     parser = PyMuPDFParser()
#     
#     doc_metadata = {
#         'doc_id': 'test-123',
#         'title': 'Test Document',
#         'corporate_author': 'Test Corp',
#         'publication_year': 2025,
#         'digital_object_path': 'test.pdf',
#         'keywords_ocde': ['test', 'example']
#     }
#     
#     # Requiere PDF de prueba en tests/fixtures/sample.pdf
#     chunks = parser.parse_document('tests/fixtures/sample.pdf', doc_metadata)
#     
#     assert len(chunks) > 0
#     assert chunks[0]['metadata']['author_apa'] == 'Test Corp'
#     assert chunks[0]['metadata']['year'] == 2025
#     assert 'chunk_id' in chunks[0]['metadata']

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
