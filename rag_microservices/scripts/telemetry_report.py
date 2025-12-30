#!/usr/bin/env python3
"""
LLM Telemetry Report Generator
Generates cost analysis reports from llm_usage_logs table
"""
import os
import sys
from datetime import datetime, timedelta
import psycopg2
from tabulate import tabulate
from dotenv import load_dotenv

# Load environment
load_dotenv()

DB_CONFIG = {
    'dbname': os.getenv('POSTGRES_DB', 'ragdb'),
    'user': os.getenv('POSTGRES_USER', 'ragadmin'),
    'password': os.getenv('POSTGRES_PASSWORD'),
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'port': os.getenv('POSTGRES_PORT', '5432')
}

def get_connection():
    """Get database connection."""
    return psycopg2.connect(**DB_CONFIG)

def print_section(title):
    """Print section header."""
    print(f"\n{'='*80}")
    print(f"{title:^80}")
    print(f"{'='*80}\n")

def overview_report(conn):
    """Generate overview report by service."""
    print_section("📊 OVERVIEW - Costs by Service")
    
    query = """
    SELECT 
      service_name as "Service",
      COUNT(*) as "Calls",
      SUM(tokens_input) as "Input Tokens",
      SUM(tokens_output) as "Output Tokens",
      SUM(embeddings_count) as "Embeddings",
      ROUND(SUM(cost_total_usd)::numeric, 4) as "Cost (USD)"
    FROM llm_usage_logs
    GROUP BY service_name
    ORDER BY SUM(cost_total_usd) DESC;
    """
    
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        headers = [desc[0] for desc in cur.description]
        print(tabulate(rows, headers=headers, tablefmt="grid", floatfmt=".4f"))

def provider_report(conn):
    """Generate report by LLM provider."""
    print_section("🤖 LLM Providers & Models")
    
    query = """
    SELECT 
      llm_provider as "Provider",
      llm_model as "Model",
      COUNT(*) as "Calls",
      ROUND(SUM(cost_total_usd)::numeric, 4) as "Total Cost",
      ROUND(AVG(cost_total_usd)::numeric, 6) as "Avg Cost"
    FROM llm_usage_logs
    GROUP BY llm_provider, llm_model
    ORDER BY SUM(cost_total_usd) DESC;
    """
    
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        headers = [desc[0] for desc in cur.description]
        print(tabulate(rows, headers=headers, tablefmt="grid", floatfmt=".6f"))

def worker_stats(conn):
    """Worker cost statistics."""
    print_section("⚙️ Worker Statistics")
    
    query = """
    SELECT 
      COUNT(DISTINCT doc_id) as "Docs Processed",
      ROUND(AVG(cost_total_usd)::numeric, 4) as "Avg Cost/Doc",
      ROUND(MIN(cost_total_usd)::numeric, 4) as "Min Cost",
      ROUND(MAX(cost_total_usd)::numeric, 4) as "Max Cost",
      ROUND(SUM(cost_total_usd)::numeric, 4) as "Total Cost"
    FROM llm_usage_logs
    WHERE service_name = 'worker';
    """
    
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        headers = [desc[0] for desc in cur.description]
        print(tabulate(rows, headers=headers, tablefmt="grid", floatfmt=".4f"))

def savings_report(conn):
    """Calculate savings from using local LLMs."""
    print_section("💰 Cost Savings (Local vs Hosted)")
    
    query = """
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
      service_name as "Service",
      operation as "Operation",
      llm_provider as "Provider",
      total_tokens as "Total Tokens",
      ROUND(actual_cost::numeric, 4) as "Actual Cost",
      CASE 
        WHEN llm_provider = 'ollama' THEN 
          ROUND((total_tokens / 1000000.0 * 0.50)::numeric, 4)
        ELSE actual_cost
      END as "Simulated OpenAI Cost",
      CASE 
        WHEN llm_provider = 'ollama' THEN 
          ROUND(((total_tokens / 1000000.0 * 0.50) - actual_cost)::numeric, 4)
        ELSE 0
      END as "Savings (USD)"
    FROM local_vs_hosted
    ORDER BY "Savings (USD)" DESC;
    """
    
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        headers = [desc[0] for desc in cur.description]
        print(tabulate(rows, headers=headers, tablefmt="grid", floatfmt=".4f"))

def recent_activity(conn, hours=24):
    """Show recent activity."""
    print_section(f"🕐 Activity (Last {hours} hours)")
    
    query = f"""
    SELECT 
      service_name as "Service",
      COUNT(*) as "Calls",
      ROUND(SUM(cost_total_usd)::numeric, 4) as "Cost"
    FROM llm_usage_logs
    WHERE timestamp >= NOW() - INTERVAL '{hours} hours'
    GROUP BY service_name
    ORDER BY "Cost" DESC;
    """
    
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        if rows:
            headers = [desc[0] for desc in cur.description]
            print(tabulate(rows, headers=headers, tablefmt="grid", floatfmt=".4f"))
        else:
            print("No activity in the last {hours} hours.")

def cost_predictor(conn, pages=None):
    """Predict document processing cost."""
    print_section("🔮 Cost Predictor")
    
    if pages:
        # Pages-based estimation
        query = """
        SELECT 
          ROUND((%(pages)s::NUMERIC / 130) * 0.22, 4) as estimated_cost_usd,
          'Medium' as confidence_level,
          'Based on 130-page doc @ $0.22' as methodology
        """
        with conn.cursor() as cur:
            cur.execute(query, {'pages': pages})
            rows = cur.fetchall()
            headers = ["Estimated Cost (USD)", "Confidence", "Methodology"]
            print(f"Estimating cost for {pages}-page document:")
            print(tabulate(rows, headers=headers, tablefmt="grid"))
    else:
        # Average-based estimation
        query = """
        SELECT 
          ROUND(AVG(cost_total_usd)::NUMERIC, 4) as avg_cost,
          COUNT(*) as sample_size
        FROM llm_usage_logs
        WHERE service_name = 'worker';
        """
        with conn.cursor() as cur:
            cur.execute(query)
            row = cur.fetchone()
            if row and row[0]:
                print(f"Average document cost: ${row[0]:.4f} (based on {row[1]} samples)")
            else:
                print("No worker data available for prediction.")

def main():
    """Generate complete telemetry report."""
    print("\n" + "="*80)
    print(f"{'LLM TELEMETRY REPORT':^80}")
    print(f"{'Generated: ' + datetime.now().strftime('%Y-%m-%d %H:%M:%S'):^80}")
    print("="*80)
    
    try:
        conn = get_connection()
        
        # Generate all reports
        overview_report(conn)
        provider_report(conn)
        worker_stats(conn)
        savings_report(conn)
        recent_activity(conn, hours=24)
        cost_predictor(conn)
        
        conn.close()
        
        print("\n" + "="*80)
        print(f"{'Report Complete':^80}")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"❌ Error generating report: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
