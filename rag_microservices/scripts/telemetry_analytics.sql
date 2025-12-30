-- =====================================================
-- LLM Telemetry Analytics Queries
-- =====================================================
-- Database: ragdb
-- Purpose: Cost analysis, usage tracking, and prediction
-- =====================================================

-- =====================================================
-- 1. OVERVIEW QUERIES
-- =====================================================

-- Total costs by service
SELECT 
  service_name,
  COUNT(*) as total_calls,
  SUM(tokens_input) as total_input_tokens,
  SUM(tokens_output) as total_output_tokens,
  SUM(embeddings_count) as total_embeddings,
  ROUND(SUM(cost_total_usd)::numeric, 4) as total_cost_usd,
  ROUND(AVG(cost_total_usd)::numeric, 6) as avg_cost_per_call
FROM llm_usage_logs
GROUP BY service_name
ORDER BY total_cost_usd DESC;

-- Costs by LLM provider
SELECT 
  llm_provider,
  llm_model,
  COUNT(*) as calls,
  ROUND(SUM(cost_total_usd)::numeric, 4) as total_cost,
  ROUND(AVG(cost_total_usd)::numeric, 6) as avg_cost
FROM llm_usage_logs
GROUP BY llm_provider, llm_model
ORDER BY total_cost DESC;

-- Daily costs trend (last 30 days)
SELECT 
  DATE(timestamp) as date,
  service_name,
  COUNT(*) as calls,
  ROUND(SUM(cost_total_usd)::numeric, 4) as daily_cost
FROM llm_usage_logs
WHERE timestamp >= NOW() - INTERVAL '30 days'
GROUP BY DATE(timestamp), service_name
ORDER BY date DESC, daily_cost DESC;

-- =====================================================
-- 2. WORKER ANALYSIS
-- =====================================================

-- Cost per document in worker
SELECT 
  l.doc_id,
  d.title,
  l.tokens_input,
  l.tokens_output,
  l.embeddings_count,
  ROUND(l.cost_total_usd::numeric, 4) as cost_usd,
  l.timestamp
FROM llm_usage_logs l
LEFT JOIN documents d ON l.doc_id = d.doc_id
WHERE l.service_name = 'worker'
ORDER BY l.timestamp DESC
LIMIT 20;

-- Worker cost statistics
SELECT 
  COUNT(DISTINCT doc_id) as docs_processed,
  ROUND(AVG(cost_total_usd)::numeric, 4) as avg_cost_per_doc,
  ROUND(MIN(cost_total_usd)::numeric, 4) as min_cost,
  ROUND(MAX(cost_total_usd)::numeric, 4) as max_cost,
  ROUND(SUM(cost_total_usd)::numeric, 2) as total_cost
FROM llm_usage_logs
WHERE service_name = 'worker';

-- =====================================================
-- 3. QUERY API ANALYSIS
-- =====================================================

-- Query decomposition vs direct queries
SELECT 
  operation,
  COUNT(*) as count,
  ROUND(AVG(cost_total_usd)::numeric, 6) as avg_cost,
  ROUND(SUM(cost_total_usd)::numeric, 4) as total_cost
FROM llm_usage_logs
WHERE service_name = 'query_api'
GROUP BY operation
ORDER BY count DESC;

-- Hybrid strategy savings (decomposition + synthesis)
WITH query_costs AS (
  SELECT 
    operation,
    AVG(cost_total_usd) as avg_cost
  FROM llm_usage_logs
  WHERE service_name = 'query_api'
  GROUP BY operation
)
SELECT 
  'Query Decomposition (Qwen)' as component,
  (SELECT avg_cost FROM query_costs WHERE operation = 'query_decomposition') as avg_cost
UNION ALL
SELECT 
  'Query Synthesis (GPT-4o-mini)' as component,
  (SELECT avg_cost FROM query_costs WHERE operation = 'query_synthesis') as avg_cost
UNION ALL
SELECT 
  'Total Hybrid Cost' as component,
  (SELECT SUM(avg_cost) FROM query_costs) as avg_cost;

-- =====================================================
-- 4. COST PREDICTOR
-- =====================================================

-- Estimate cost per document based on historical data
-- (Requires file_size_bytes in metadata or manual input)
CREATE OR REPLACE FUNCTION estimate_document_cost(
  doc_size_bytes BIGINT DEFAULT NULL,
  doc_pages INT DEFAULT NULL
) RETURNS TABLE (
  estimated_cost_usd NUMERIC,
  confidence_level TEXT,
  based_on TEXT
) AS $$
BEGIN
  -- If we have page count, use pages-based estimation
  IF doc_pages IS NOT NULL THEN
    RETURN QUERY
    SELECT 
      ROUND((doc_pages::NUMERIC / 130) * 0.22, 4) as estimated_cost_usd,
      'Medium' as confidence_level,
      'Based on 130-page doc @ $0.22' as based_on;
  
  -- If we have file size, use average cost
  ELSIF doc_size_bytes IS NOT NULL THEN
    RETURN QUERY
    SELECT 
      ROUND(AVG(cost_total_usd)::NUMERIC, 4) as estimated_cost_usd,
      'Low' as confidence_level,
      'Based on historical average' as based_on
    FROM llm_usage_logs
    WHERE service_name = 'worker';
  
  -- Fallback: return average
  ELSE
    RETURN QUERY
    SELECT 
      ROUND(AVG(cost_total_usd)::NUMERIC, 4) as estimated_cost_usd,
      'Very Low' as confidence_level,
      'Based on overall average' as based_on
    FROM llm_usage_logs
    WHERE service_name = 'worker';
  END IF;
END;
$$ LANGUAGE plpgsql;

-- Usage example:
-- SELECT * FROM estimate_document_cost(NULL, 50);  -- 50-page doc
-- SELECT * FROM estimate_document_cost(NULL, NULL); -- Unknown

-- =====================================================
-- 5. COST SAVINGS REPORT
-- =====================================================

-- Savings from using local LLMs
WITH local_vs_hosted AS (
  SELECT 
    service_name,
    operation,
    llm_provider,
    SUM(tokens_input + tokens_output) as total_tokens,
    SUM(cost_total_usd) as actual_cost
  FROM llm_usage_logs
  GROUP BY service_name, operation, llm_provider
)
SELECT 
  service_name,
  operation,
  llm_provider,
  total_tokens,
  ROUND(actual_cost::numeric, 4) as actual_cost,
  CASE 
    WHEN llm_provider = 'ollama' THEN 
      ROUND((total_tokens / 1000000.0 * 0.50)::numeric, 4) -- Simulate OpenAI cost
    ELSE actual_cost
  END as simulated_openai_cost,
  CASE 
    WHEN llm_provider = 'ollama' THEN 
      ROUND(((total_tokens / 1000000.0 * 0.50) - actual_cost)::numeric, 4)
    ELSE 0
  END as savings_usd
FROM local_vs_hosted
ORDER BY savings_usd DESC;

-- =====================================================
-- 6. MONITORING & ALERTS
-- =====================================================

-- Detect expensive operations (>$0.50)
SELECT 
  service_name,
  operation,
  doc_id,
  cost_total_usd,
  timestamp
FROM llm_usage_logs
WHERE cost_total_usd > 0.50
ORDER BY cost_total_usd DESC;

-- Recent failures
SELECT 
  service_name,
  operation,
  error_message,
  timestamp
FROM llm_usage_logs
WHERE success = FALSE
ORDER BY timestamp DESC
LIMIT 10;

-- Usage in last 24 hours
SELECT 
  service_name,
  COUNT(*) as calls,
  ROUND(SUM(cost_total_usd)::numeric, 4) as cost_24h
FROM llm_usage_logs
WHERE timestamp >= NOW() - INTERVAL '24 hours'
GROUP BY service_name;

-- =====================================================
-- 7. EXPORT FOR REPORTING
-- =====================================================

-- Monthly cost summary (for billing)
SELECT 
  TO_CHAR(timestamp, 'YYYY-MM') as month,
  service_name,
  llm_provider,
  COUNT(*) as total_calls,
  ROUND(SUM(cost_total_usd)::numeric, 2) as monthly_cost_usd
FROM llm_usage_logs
GROUP BY TO_CHAR(timestamp, 'YYYY-MM'), service_name, llm_provider
ORDER BY month DESC, monthly_cost_usd DESC;

-- Full detail export (CSV format ready)
SELECT 
  timestamp,
  service_name,
  operation,
  llm_provider,
  llm_model,
  tokens_input,
  tokens_output,
  embeddings_count,
  cost_total_usd,
  doc_id,
  success
FROM llm_usage_logs
ORDER BY timestamp DESC;
