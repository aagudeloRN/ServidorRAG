-- Migration 002: Add LLM Usage Telemetry
-- Created: 2025-11-19
-- Purpose: Track LLM usage, costs, and performance across all services

-- Create llm_usage_logs table
CREATE TABLE IF NOT EXISTS llm_usage_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Context
    service_name VARCHAR(50) NOT NULL,  -- 'ingestion', 'worker', 'query_api'
    operation VARCHAR(100) NOT NULL,    -- 'extract_metadata', 'entity_extraction', 'rag_query', 'decomposition', 'synthesis'
    doc_id UUID,                         -- NULL for queries
    conversation_id UUID,                -- NULL for worker/ingestion
    
    -- Model
    llm_provider VARCHAR(20) NOT NULL,  -- 'openai', 'local_ollama'
    llm_model VARCHAR(100) NOT NULL,    -- 'gpt-4o-mini', 'qwen2.5:7b'
    
    -- Metrics
    tokens_input INTEGER DEFAULT 0,
    tokens_output INTEGER DEFAULT 0,
    tokens_total INTEGER GENERATED ALWAYS AS (COALESCE(tokens_input, 0) + COALESCE(tokens_output, 0)) STORED,
    embeddings_count INTEGER DEFAULT 0,
    
    -- Costs (USD estimados)
    cost_input_usd DECIMAL(10, 6) DEFAULT 0,
    cost_output_usd DECIMAL(10, 6) DEFAULT 0,
    cost_embeddings_usd DECIMAL(10, 6) DEFAULT 0,
    cost_total_usd DECIMAL(10, 6) GENERATED ALWAYS AS (
        COALESCE(cost_input_usd, 0) + COALESCE(cost_output_usd, 0) + COALESCE(cost_embeddings_usd, 0)
    ) STORED,
    
    -- Performance
    latency_ms INTEGER,
    success BOOLEAN NOT NULL DEFAULT true,
    error_message TEXT,
    
    -- Auditoría
    user_identifier TEXT,
    
    -- Foreign keys
    CONSTRAINT fk_llm_logs_doc FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE SET NULL
);

-- Indexes para queries rápidas
CREATE INDEX IF NOT EXISTS idx_llm_logs_timestamp ON llm_usage_logs(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_llm_logs_service ON llm_usage_logs(service_name, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_llm_logs_doc ON llm_usage_logs(doc_id) WHERE doc_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_llm_logs_cost ON llm_usage_logs(cost_total_usd DESC) WHERE cost_total_usd > 0;
CREATE INDEX IF NOT EXISTS idx_llm_logs_provider ON llm_usage_logs(llm_provider, llm_model, timestamp DESC);

-- Comments
COMMENT ON TABLE llm_usage_logs IS 'Registro de uso de LLMs para telemetría, costos y performance tracking';
COMMENT ON COLUMN llm_usage_logs.service_name IS 'Servicio que invocó el LLM (ingestion, worker, query_api)';
COMMENT ON COLUMN llm_usage_logs.operation IS 'Operación específica (extract_metadata, decomposition, synthesis, etc)';
COMMENT ON COLUMN llm_usage_logs.llm_provider IS 'Proveedor del modelo (openai, local_ollama)';
COMMENT ON COLUMN llm_usage_logs.cost_total_usd IS 'Costo total estimado en USD (suma de input + output + embeddings)';
