import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# Configure Streamlit page
st.set_page_config(
    page_title="Samudhraa AI Oceanographic Query System",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
API_BASE_URL = "http://localhost:8000"

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .query-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .result-box {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #e0e0e0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        text-align: center;
        border: 1px solid #dee2e6;
    }
    .error-box {
        background-color: #f8d7da;
        color: #721c24;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #f5c6cb;
    }
    .success-box {
        background-color: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #c3e6cb;
    }
</style>
""", unsafe_allow_html=True)

def check_api_health():
    """Check if the API is running and healthy"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except requests.exceptions.RequestException:
        return None

def get_query_suggestions():
    """Get query suggestions from the API"""
    try:
        response = requests.get(f"{API_BASE_URL}/query/suggestions", timeout=5)
        if response.status_code == 200:
            return response.json().get("suggestions", [])
        return []
    except requests.exceptions.RequestException:
        return []

def get_data_statistics():
    """Get data statistics from the API"""
    try:
        response = requests.get(f"{API_BASE_URL}/data/stats", timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except requests.exceptions.RequestException:
        return None

def process_query(query_text, use_sql=True):
    """Process query through the API"""
    try:
        payload = {
            "query": query_text,
            "use_sql": use_sql,
            "limit": 1000
        }
        response = requests.post(f"{API_BASE_URL}/query", json=payload, timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            return {"success": False, "error": f"API Error: {response.status_code}"}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Connection Error: {str(e)}"}

def display_visualization_data(viz_data):
    """Display visualization data using Plotly"""
    if not viz_data:
        return
    
    chart_type = viz_data.get("chart_type", "table")
    data = viz_data.get("data", [])
    axes = viz_data.get("axes", {})
    title = viz_data.get("title", "Ocean Data Visualization")
    
    if not data:
        st.warning("No data available for visualization")
        return
    
    df = pd.DataFrame(data)
    
    if chart_type == "scatter":
        if len(df.columns) >= 2:
            fig = px.scatter(
                df, 
                x=df.columns[0], 
                y=df.columns[1],
                title=title,
                labels={df.columns[0]: axes.get("x_label", df.columns[0]),
                       df.columns[1]: axes.get("y_label", df.columns[1])}
            )
            st.plotly_chart(fig, use_container_width=True)
    
    elif chart_type == "line":
        if len(df.columns) >= 2:
            fig = px.line(
                df, 
                x=df.columns[0], 
                y=df.columns[1],
                title=title,
                labels={df.columns[0]: axes.get("x_label", df.columns[0]),
                       df.columns[1]: axes.get("y_label", df.columns[1])}
            )
            st.plotly_chart(fig, use_container_width=True)
    
    elif chart_type == "bar":
        if len(df.columns) >= 2:
            fig = px.bar(
                df, 
                x=df.columns[0], 
                y=df.columns[1],
                title=title,
                labels={df.columns[0]: axes.get("x_label", df.columns[0]),
                       df.columns[1]: axes.get("y_label", df.columns[1])}
            )
            st.plotly_chart(fig, use_container_width=True)
    
    else:
        # Default to table view
        st.subheader(title)
        st.dataframe(df, use_container_width=True)

# Main UI
def main():
    # Header
    st.markdown('<h1 class="main-header">🌊 Samudhraa AI Oceanographic Query System</h1>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("🔧 System Status")
        
        # Check API health
        health_status = check_api_health()
        if health_status:
            st.success("✅ API Connected")
            
            # Display component status
            components = health_status.get("components", {})
            for component, status in components.items():
                if "error" in status or status == "unhealthy":
                    st.error(f"❌ {component}: {status}")
                else:
                    st.success(f"✅ {component}: {status}")
        else:
            st.error("❌ API Not Connected")
            st.info("Make sure the FastAPI server is running on localhost:8000")
            st.stop()
        
        st.divider()
        
        # Data Statistics
        st.header("📊 Data Overview")
        stats = get_data_statistics()
        if stats and "error" not in stats:
            st.metric("Total Records", f"{stats.get('total_records', 0):,}")
            st.metric("Unique Platforms", stats.get('unique_platforms', 0))
            st.metric("Avg Temperature", f"{stats.get('average_temperature', 0):.1f}°C")
            st.metric("Avg Salinity", f"{stats.get('average_salinity', 0):.1f}")
            
            date_range = stats.get('date_range', {})
            if date_range:
                st.info(f"📅 Data Range: {date_range.get('earliest', 'N/A')} to {date_range.get('latest', 'N/A')}")
        else:
            st.warning("Unable to load data statistics")
        
        st.divider()
        
        # Query Suggestions
        st.header("💡 Query Suggestions")
        suggestions = get_query_suggestions()
        if suggestions:
            for i, suggestion in enumerate(suggestions[:5]):
                if st.button(f"{i+1}. {suggestion}", key=f"suggestion_{i}"):
                    st.session_state.query_text = suggestion
                    st.rerun()
        else:
            st.info("No suggestions available")
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("🎯 Query Interface")
        
        # Query input
        query_text = st.text_area(
            "Enter your oceanographic query:",
            value=st.session_state.get("query_text", ""),
            height=100,
            placeholder="e.g., Show me ocean data with high temperature"
        )
        
        # Query options
        col_query1, col_query2 = st.columns(2)
        with col_query1:
            use_sql = st.checkbox("Use SQL Generation", value=True, help="Generate SQL queries for precise data retrieval")
        with col_query2:
            if st.button("🚀 Process Query", type="primary"):
                if query_text.strip():
                    st.session_state.query_text = query_text
                    st.session_state.processing = True
                else:
                    st.warning("Please enter a query")
    
    with col2:
        st.header("⚙️ Query Options")
        st.info("""
        **Query Types Supported:**
        - Data Retrieval
        - Statistical Analysis
        - Trend Analysis
        - Platform-specific queries
        - Spatial queries
        - Visualization requests
        """)
        
        st.markdown("**Example Queries:**")
        st.code("""
        • Show me ocean data with high temperature
        • What is the average salinity?
        • Find temperature trends
        • Show data from platform 53555
        """)
    
    # Process query if requested
    if st.session_state.get("processing", False) and st.session_state.get("query_text"):
        st.divider()
        
        with st.spinner("🧠 Processing your query..."):
            start_time = time.time()
            result = process_query(st.session_state.query_text, use_sql)
            processing_time = time.time() - start_time
        
        # Store results in session state before resetting processing flag
        st.session_state.last_result = result
        st.session_state.last_processing_time = processing_time
        st.session_state.processing = False
        
        
        if result.get("success"):
            st.markdown('<div class="success-box">✅ Query processed successfully!</div>', unsafe_allow_html=True)
            
            # Display processing time
            st.info(f"⏱️ Processing time: {processing_time:.2f} seconds")
            
            # Extract results - handle nested structure
            results = result.get("results", {})
            if "results" in results:
                results = results["results"]  # Get the nested results
            
            # Display text summary
            if "processed_results" in results:
                processed = results["processed_results"]
                
                st.subheader("📝 Analysis Summary")
                st.markdown(f"**{processed.get('text_summary', 'No summary available')}**")
                
                # Display visualization
                viz_data = processed.get("visualization_data")
                if viz_data:
                    st.subheader("📊 Data Visualization")
                    display_visualization_data(viz_data)
                
                # Display context
                context = processed.get("query_context")
                if context:
                    st.subheader("🔍 Relevant Context")
                    st.info(context)
                
                # Display metadata
                metadata = processed.get("metadata", {})
                if metadata:
                    st.subheader("📈 Query Metadata")
                    col_meta1, col_meta2, col_meta3 = st.columns(3)
                    with col_meta1:
                        st.metric("Rows Returned", metadata.get("row_count", 0))
                    with col_meta2:
                        st.metric("Total Available", metadata.get("total_count", 0))
                    with col_meta3:
                        columns = metadata.get("columns", [])
                        st.metric("Columns", len(columns))
                    
                    if columns:
                        st.info(f"**Columns:** {', '.join(columns)}")
            
            # Display raw SQL if available
            if "sql_query" in results:
                with st.expander("🔍 Generated SQL Query"):
                    st.code(results["sql_query"], language="sql")
            
            # Display raw data
            if "processed_results" in results and results["processed_results"].get("raw_data"):
                with st.expander("📋 Raw Data"):
                    raw_data = results["processed_results"]["raw_data"]
                    if raw_data:
                        df = pd.DataFrame(raw_data)
                        st.dataframe(df, use_container_width=True)
                    else:
                        st.info("No raw data available")
        
        else:
            st.markdown('<div class="error-box">❌ Query processing failed</div>', unsafe_allow_html=True)
            error_msg = result.get("error", "Unknown error")
            st.error(f"**Error:** {error_msg}")
            
            # Display suggestions for error recovery
            if "suggestions" in result:
                st.subheader("💡 Suggestions")
                suggestions = result["suggestions"]
                for suggestion in suggestions:
                    st.info(f"• {suggestion}")
    
    # Display stored results if available
    elif st.session_state.get("last_result"):
        st.divider()
        result = st.session_state.last_result
        processing_time = st.session_state.get("last_processing_time", 0)
        
        
        if result.get("success"):
            st.markdown('<div class="success-box">✅ Query processed successfully!</div>', unsafe_allow_html=True)
            
            # Display processing time
            st.info(f"⏱️ Processing time: {processing_time:.2f} seconds")
            
            # Extract results - handle nested structure
            results = result.get("results", {})
            if "results" in results:
                results = results["results"]  # Get the nested results
            
            # Display text summary
            if "processed_results" in results:
                processed = results["processed_results"]
                
                st.subheader("📝 Analysis Summary")
                st.markdown(f"**{processed.get('text_summary', 'No summary available')}**")
                
                # Display visualization
                viz_data = processed.get("visualization_data")
                if viz_data:
                    st.subheader("📊 Data Visualization")
                    display_visualization_data(viz_data)
                
                # Display context
                context = processed.get("query_context")
                if context:
                    st.subheader("🔍 Relevant Context")
                    st.info(context)
                
                # Display metadata
                metadata = processed.get("metadata", {})
                if metadata:
                    st.subheader("📈 Query Metadata")
                    col_meta1, col_meta2, col_meta3 = st.columns(3)
                    with col_meta1:
                        st.metric("Rows Returned", metadata.get("row_count", 0))
                    with col_meta2:
                        st.metric("Total Available", metadata.get("total_count", 0))
                    with col_meta3:
                        columns = metadata.get("columns", [])
                        st.metric("Columns", len(columns))
                    
                    if columns:
                        st.info(f"**Columns:** {', '.join(columns)}")
            
            # Display raw SQL if available
            if "sql_query" in results:
                with st.expander("🔍 Generated SQL Query"):
                    st.code(results["sql_query"], language="sql")
            
            # Display raw data
            if "processed_results" in results and results["processed_results"].get("raw_data"):
                with st.expander("📋 Raw Data"):
                    raw_data = results["processed_results"]["raw_data"]
                    if raw_data:
                        df = pd.DataFrame(raw_data)
                        st.dataframe(df, use_container_width=True)
                    else:
                        st.info("No raw data available")
        
        else:
            st.markdown('<div class="error-box">❌ Query processing failed</div>', unsafe_allow_html=True)
            error_msg = result.get("error", "Unknown error")
            st.error(f"**Error:** {error_msg}")
    
    # Footer
    st.divider()
    st.markdown("""
    <div style="text-align: center; color: #666; margin-top: 2rem;">
        <p>🌊 Samudhraa AI Oceanographic Query System | Powered by RAG Technology</p>
        <p>Built with FastAPI, Streamlit, PostgreSQL, and ChromaDB</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
