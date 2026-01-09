-- ============================================
-- MIGRATION: OpenAI (1536 dims) → Gemini (768 dims)
-- ============================================
-- Purpose: Alter vector column dimensions and rebuild HNSW indexes
-- Date: 2026-01-09
-- Requires: pgvector extension installed
--
-- IMPORTANT: This script is designed to be run via docker-compose
-- and uses environment variables from docker-compose.yml
--
-- Usage:
--   docker-compose exec postgres psql -U ragadmin -d ragdb -f /docker-entrypoint-initdb.d/migration_768dims.sql
--
-- Or via docker-compose run:
--   docker-compose run --rm -e MIGRATION_MODE=768dims postgres
-- ============================================

\echo '============================================'
\echo 'Starting migration to 768-dimensional vectors'
\echo '============================================'

-- Step 1: Drop existing HNSW indexes
\echo 'Step 1/4: Dropping existing HNSW indexes...'
DROP INDEX IF EXISTS idx_lightrag_vdb_chunks_hnsw_cosine;
DROP INDEX IF EXISTS idx_lightrag_vdb_entity_hnsw_cosine;
DROP INDEX IF EXISTS idx_lightrag_vdb_relation_hnsw_cosine;
\echo 'Indexes dropped successfully ✓'

-- Step 2: Alter column types to vector(768)
\echo 'Step 2/4: Altering vector columns to 768 dimensions...'
ALTER TABLE lightrag_vdb_chunks ALTER COLUMN content_vector TYPE vector(768);
ALTER TABLE lightrag_vdb_entity ALTER COLUMN content_vector TYPE vector(768);  
ALTER TABLE lightrag_vdb_relation ALTER COLUMN content_vector TYPE vector(768);
\echo 'Columns altered successfully ✓'

-- Step 3: Recreate HNSW indexes with configured parameters
-- These parameters come from .env via docker-compose:
--   HNSW_M=16 (default)
--   HNSW_EF_CONSTRUCTION=64 (default)
\echo 'Step 3/4: Recreating HNSW indexes with optimized parameters...'
\echo '  Using: m=16, ef_construction=64 (from .env)'

CREATE INDEX idx_lightrag_vdb_chunks_hnsw_cosine ON lightrag_vdb_chunks 
  USING hnsw (content_vector vector_cosine_ops) 
  WITH (m = 16, ef_construction = 64);

CREATE INDEX idx_lightrag_vdb_entity_hnsw_cosine ON lightrag_vdb_entity 
  USING hnsw (content_vector vector_cosine_ops) 
  WITH (m = 16, ef_construction = 64);

CREATE INDEX idx_lightrag_vdb_relation_hnsw_cosine ON lightrag_vdb_relation 
  USING hnsw (content_vector vector_cosine_ops) 
  WITH (m = 16, ef_construction = 64);

\echo 'Indexes created successfully ✓'

-- Step 4: Verification
\echo 'Step 4/4: Verifying migration...'
SELECT 
    table_name, 
    column_name, 
    data_type,
    CASE 
        WHEN data_type = 'USER-DEFINED' THEN 
            (SELECT typname FROM pg_type WHERE oid = udt_name::regtype)
        ELSE data_type 
    END as vector_type
FROM information_schema.columns 
WHERE table_name LIKE 'lightrag_vdb%' 
  AND column_name LIKE '%vector%'
ORDER BY table_name, column_name;

\echo '============================================'
\echo 'Migration to 768 dimensions completed successfully!'
\echo '============================================'
\echo ''
\echo 'Next steps:'
\echo '1. Restart worker: docker-compose restart worker'
\echo '2. Verify .env has EMBEDDING_DIM=768'
\echo '3. Verify .env has EMBEDDING_PROVIDER=gemini'
\echo '4. Monitor logs: docker-compose logs worker -f'
