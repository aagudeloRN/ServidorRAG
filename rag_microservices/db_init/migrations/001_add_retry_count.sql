-- Migration script to add retry_count column to existing documents table
-- Run this if you already have a database from before 2025-11-19

-- Add retry_count column
ALTER TABLE documents 
ADD COLUMN IF NOT EXISTS retry_count INTEGER DEFAULT 0;

-- Update existing records to have retry_count = 0
UPDATE documents 
SET retry_count = 0 
WHERE retry_count IS NULL;

COMMENT ON COLUMN documents.retry_count IS 'Contador de reintentos de procesamiento RAG. Se reinicia a 0 en procesamiento exitoso.';
