import streamlit as st
import psycopg2
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os

# Database connection
def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "postgres"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.getenv("POSTGRES_USER", "ragadmin"),
        password=os.getenv("POSTGRES_PASSWORD"),
        database=os.getenv("POSTGRES_DB", "ragdb")
    )

# Fetch metrics
@st.cache_data(ttl=60)
def fetch_metrics(days=7):
    conn = get_db_connection()
    query = f"""
        SELECT 
            timestamp,
            service_name,
            model_name,
            operation_type,
            tokens_in,
            tokens_out,
            cost_estimated
        FROM usage_metrics
        WHERE timestamp >= NOW() - INTERVAL '{days} days'
        ORDER BY timestamp DESC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df

# Streamlit App
st.set_page_config(page_title="RAG Telemetry Dashboard", layout="wide")
st.title("📊 RAG Microservices - Telemetry Dashboard")

# Sidebar filters
st.sidebar.header("Filters")
days = st.sidebar.slider("Days to show", 1, 30, 7)

# Fetch data
df = fetch_metrics(days)

if df.empty:
    st.warning("No metrics data available yet. Process some documents to see metrics.")
else:
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_cost = df['cost_estimated'].sum()
        st.metric("Total Cost (USD)", f"${total_cost:.4f}")
    
    with col2:
        total_tokens_in = df['tokens_in'].sum()
        st.metric("Total Tokens In", f"{total_tokens_in:,}")
    
    with col3:
        total_tokens_out = df['tokens_out'].sum()
        st.metric("Total Tokens Out", f"{total_tokens_out:,}")
    
    with col4:
        total_operations = len(df)
        st.metric("Total Operations", total_operations)
    
    # Charts
    st.header("📈 Usage Over Time")
    
    # Tokens over time
    df['date'] = pd.to_datetime(df['timestamp']).dt.date
    daily_tokens = df.groupby('date').agg({
        'tokens_in': 'sum',
        'tokens_out': 'sum'
    }).reset_index()
    
    fig_tokens = go.Figure()
    fig_tokens.add_trace(go.Scatter(x=daily_tokens['date'], y=daily_tokens['tokens_in'], 
                                     mode='lines+markers', name='Tokens In'))
    fig_tokens.add_trace(go.Scatter(x=daily_tokens['date'], y=daily_tokens['tokens_out'], 
                                     mode='lines+markers', name='Tokens Out'))
    fig_tokens.update_layout(title="Daily Token Usage", xaxis_title="Date", yaxis_title="Tokens")
    st.plotly_chart(fig_tokens, use_container_width=True)
    
    # Cost by service
    st.header("💰 Cost by Service")
    cost_by_service = df.groupby('service_name')['cost_estimated'].sum().reset_index()
    fig_service = px.bar(cost_by_service, x='service_name', y='cost_estimated', 
                         title="Total Cost by Service")
    st.plotly_chart(fig_service, use_container_width=True)
    
    # Model usage
    st.header("🤖 Model Usage")
    model_usage = df.groupby('model_name').agg({
        'tokens_in': 'sum',
        'tokens_out': 'sum',
        'cost_estimated': 'sum'
    }).reset_index()
    st.dataframe(model_usage, use_container_width=True)
    
    # Recent operations
    st.header("🕒 Recent Operations")
    recent = df.head(20)[['timestamp', 'service_name', 'model_name', 'operation_type', 
                          'tokens_in', 'tokens_out', 'cost_estimated']]
    st.dataframe(recent, use_container_width=True)

# Refresh button
if st.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()
