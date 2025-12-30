-- Activar la extensión pgvector para el soporte de embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- Crear un tipo ENUM para el estado de curaduría para asegurar la integridad de los datos
CREATE TYPE curation_status_enum AS ENUM ('pendiente', 'en_revision', 'validado', 'rechazado');
CREATE TYPE source_type_enum AS ENUM ('informe', 'reporte', 'política', 'artículo_revista', 'otro');
CREATE TYPE ingest_source_enum AS ENUM ('watch_folder', 'manual_ui');

-- Crear la tabla principal para almacenar los metadatos de los documentos
CREATE TABLE documents (
    doc_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Metadatos para Cita APA
    title TEXT NOT NULL,
    corporate_author TEXT,
    individual_authors JSONB, -- Almacena una lista de autores, ej: [{"name": "John Doe"}, {"name": "Jane Smith"}]
    publication_year INTEGER,
    publication_date DATE,
    source_type source_type_enum,
    
    -- Metadatos específicos para artículos de revista
    journal_name TEXT,
    journal_volume TEXT,
    journal_issue TEXT,
    journal_pages TEXT,
    
    -- Metadatos generales y del sistema
    page_count INTEGER,
    original_url TEXT,
    language VARCHAR(10), -- ej. 'es', 'en'
    summary_abstract TEXT,
    keywords_ocde JSONB, -- Almacena una lista de keywords
    thematic_clusters JSONB, -- Almacena una lista de clusters temáticos
    
    -- Auditoría y Control de Flujo
    ingest_source ingest_source_enum NOT NULL,
    ingest_timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    curation_status curation_status_enum NOT NULL DEFAULT 'pendiente',
    curator_notes TEXT,
    curated_by TEXT,
    curated_at TIMESTAMPTZ,
    last_error TEXT,
    last_error_at TIMESTAMPTZ,
    
    -- Ruta al archivo digital
    digital_object_path TEXT NOT NULL UNIQUE,
    rag_ingested_at TIMESTAMPTZ, -- Marca de tiempo cuando el documento fue procesado por RAG-Anything
    retry_count INTEGER DEFAULT 0, -- Contador de reintentos de procesamiento

    -- Timestamps de actualización
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Crear un trigger para actualizar automáticamente el campo updated_at en cada modificación
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
   NEW.updated_at = NOW();
   RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_documents_updated_at
BEFORE UPDATE ON documents
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- Comentario para la tabla para explicar su propósito
COMMENT ON TABLE documents IS 'Tabla central que almacena los metadatos de cada documento ingerido en el sistema, siguiendo el esquema de PROJECT_KB.md.';

-- Historial de decisiones de curaduría (HITL)
CREATE TABLE curator_decisions (
    decision_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_id UUID NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    previous_status curation_status_enum NOT NULL,
    new_status curation_status_enum NOT NULL,
    curator_identifier TEXT NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_curator_decisions_doc_id ON curator_decisions(doc_id);
COMMENT ON TABLE curator_decisions IS 'Registro histórico de decisiones de curadores (HITL).';
