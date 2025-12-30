-- Migration: Add soft delete support for documents
-- Date: 2025-11-21

-- Add deleted_at column for soft delete functionality
ALTER TABLE documents 
ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ DEFAULT NULL;

-- Add index for efficiency when filtering out deleted documents
CREATE INDEX IF NOT EXISTS idx_documents_deleted_at ON documents(deleted_at);

-- Add comment explaining the column
COMMENT ON COLUMN documents.deleted_at IS 'Timestamp when document was soft-deleted. NULL means document is active.';
