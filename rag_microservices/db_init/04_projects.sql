-- 04_projects.sql: Data Domains / Projects Schema

CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS document_projects (
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    doc_id UUID REFERENCES documents(doc_id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (project_id, doc_id)
);

CREATE INDEX IF NOT EXISTS idx_document_projects_project_id ON document_projects(project_id);
CREATE INDEX IF NOT EXISTS idx_document_projects_doc_id ON document_projects(doc_id);
