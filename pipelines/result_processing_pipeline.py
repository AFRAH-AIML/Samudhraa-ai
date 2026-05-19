import pandas as pd
import json
from typing import Dict, List, Any, Optional
import logging
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from support.chroma_store import get_chroma_client
from support.rag_settings import load_rag_settings

_rag_settings = load_rag_settings()
chroma_client = get_chroma_client(_rag_settings)
model = SentenceTransformer(_rag_settings.embedding_model_id)

class ResultProcessingPipeline:
    """Pipeline to process SQL query results into text summaries and visualization data."""
    
    def __init__(self):
        self.model = model
        self.chroma_client = chroma_client
        self.results_collection = chroma_client.get_or_create_collection("query_results")
        self.insights_collection = chroma_client.get_or_create_collection(
            _rag_settings.chroma_collection
        )
    
    def process_query_result(self, sql_result: Dict[str, Any], user_query: str) -> Dict[str, Any]:
        """
        Process SQL query result into structured response with text summary and visualization data.
        
        Args:
            sql_result (Dict): Result from SQL execution pipeline
            user_query (str): Original user query
            
        Returns:
            Dict containing text summary, visualization data, and metadata
        """
        try:
            if not sql_result['success']:
                return {
                    "success": False,
                    "text_summary": f"Query execution failed: {sql_result['error']}",
                    "visualization_data": None,
                    "raw_data": [],
                    "query_context": "",
                    "error": sql_result['error']
                }
            
            # Convert data to DataFrame for easier processing
            df = pd.DataFrame(sql_result['data'])
            
            if df.empty:
                return {
                    "success": True,
                    "text_summary": "No data found matching your query criteria.",
                    "visualization_data": None,
                    "raw_data": [],
                    "query_context": "",
                    "metadata": {
                        "row_count": 0,
                        "columns": sql_result['columns']
                    }
                }
            
            # Generate text summary
            text_summary = self._generate_text_summary(df, user_query, sql_result)
            
            # Generate visualization data
            visualization_data = self._generate_visualization_data(df, user_query)
            
            # Classify query type for context handling
            query_type = self._classify_query_type(user_query)
            
            # Get relevant context from past queries (only for complex queries, not trends)
            complex_keywords = ['trend', 'pattern', 'analysis', 'compare', 'correlation', 'average', 'maximum', 'minimum', 'statistics']
            is_complex_query = any(keyword in user_query.lower() for keyword in complex_keywords)
            
            simple_keywords = ['show me', 'get', 'retrieve', 'list', 'display']
            is_simple_query = any(keyword in user_query.lower() for keyword in simple_keywords) and not is_complex_query
            
            # Disable context for trend queries to avoid confusion with old data
            is_trend_query = query_type['is_trend']
            query_context = "" if (query_type['is_data_retrieval'] and not query_type['is_complex']) or is_trend_query else self._get_query_context(user_query, df)
            
            # Store result in ChromaDB
            self._store_result_in_chromadb(sql_result, user_query, text_summary, df)
            
            response = {
                "success": True,
                "text_summary": text_summary,
                "visualization_data": visualization_data,
                "raw_data": sql_result['data'],
                "query_context": query_context,
                "metadata": {
                    "row_count": sql_result['row_count'],
                    "total_count": sql_result['total_count'],
                    "columns": sql_result['columns'],
                    "query": sql_result['query']
                }
            }
            
            logger.info(f"Processed query result successfully. Generated summary and visualization data.")
            return response
            
        except Exception as e:
            logger.error(f"Error processing query result: {e}")
            return {
                "success": False,
                "text_summary": f"Error processing results: {str(e)}",
                "visualization_data": None,
                "raw_data": sql_result.get('data', []),
                "query_context": "",
                "error": str(e)
            }
    
    def _classify_query_type(self, user_query: str) -> Dict[str, bool]:
        """Intelligently classify the query type for better processing."""
        query_lower = user_query.lower()
        
        # Define query type patterns
        visualization_keywords = ['visualize', 'chart', 'graph', 'plot', 'show chart', 'create graph']
        analysis_keywords = ['analyze', 'analysis', 'compare', 'correlation', 'relationship', 'pattern']
        trend_keywords = ['trend', 'trends', 'over time', 'change over', 'evolution']
        statistical_keywords = ['average', 'mean', 'maximum', 'minimum', 'statistics', 'stats']
        data_retrieval_keywords = ['show me', 'get', 'retrieve', 'list', 'display', 'find']
        
        return {
            'is_visualization': any(keyword in query_lower for keyword in visualization_keywords),
            'is_analysis': any(keyword in query_lower for keyword in analysis_keywords),
            'is_trend': any(keyword in query_lower for keyword in trend_keywords),
            'is_statistical': any(keyword in query_lower for keyword in statistical_keywords),
            'is_data_retrieval': any(keyword in query_lower for keyword in data_retrieval_keywords),
            'is_complex': any(keyword in query_lower for keyword in analysis_keywords + trend_keywords + statistical_keywords)
        }
    
    def _generate_text_summary(self, df: pd.DataFrame, user_query: str, sql_result: Dict) -> str:
        """Generate natural language summary of the data with intelligent insights."""
        try:
            # Classify query type for intelligent processing
            query_type = self._classify_query_type(user_query)
            simple_keywords = ["show me", "get", "retrieve", "list", "display"]
            is_simple_query = any(
                keyword in user_query.lower() for keyword in simple_keywords
            ) and not query_type["is_complex"]
            
            # Basic statistics
            row_count = len(df)
            columns = df.columns.tolist()
            
            # Generate summary based on query type
            summary_parts = []
            
            # Basic info based on query type
            if query_type['is_data_retrieval'] and not query_type['is_complex']:
                summary_parts.append(f"Retrieved {row_count} ocean data records.")
            elif query_type['is_trend']:
                summary_parts.append(f"Temperature trend analysis found {row_count} data points.")
            elif query_type['is_analysis']:
                summary_parts.append(f"Analysis found {row_count} records for comparison.")
            elif query_type['is_statistical']:
                summary_parts.append(f"Statistical analysis of {row_count} records.")
            else:
                summary_parts.append(f"Found {row_count} records matching your query.")
            
            # Data type specific summaries with intelligent thresholds
            if 'temperature' in columns:
                temp_stats = df['temperature'].describe()
                if query_type['is_data_retrieval'] and not query_type['is_complex']:
                    summary_parts.append(f"Temperature range: {temp_stats['min']:.1f}°C to {temp_stats['max']:.1f}°C (avg: {temp_stats['mean']:.1f}°C).")
                else:
                    summary_parts.append(f"Temperature ranges from {temp_stats['min']:.1f}°C to {temp_stats['max']:.1f}°C, with an average of {temp_stats['mean']:.1f}°C.")
                    
                    # Intelligent temperature analysis (only for complex queries)
                    temp_percentiles = df['temperature'].quantile([0.25, 0.5, 0.75, 0.9, 0.95])
                    if temp_stats['mean'] > temp_percentiles[0.9]:
                        summary_parts.append("These temperatures are in the upper 10% range, indicating warm ocean conditions.")
                    elif temp_stats['mean'] < temp_percentiles[0.25]:
                        summary_parts.append("These temperatures are in the lower 25% range, indicating cool ocean conditions.")
            
            if 'salinity' in columns:
                sal_stats = df['salinity'].describe()
                if is_simple_query:
                    summary_parts.append(f"Salinity range: {sal_stats['min']:.1f} to {sal_stats['max']:.1f} (avg: {sal_stats['mean']:.1f}).")
                else:
                    summary_parts.append(f"Salinity ranges from {sal_stats['min']:.1f} to {sal_stats['max']:.1f}, with an average of {sal_stats['mean']:.1f}.")
                    
                    # Intelligent salinity analysis (only for complex queries)
                    if sal_stats['mean'] > 35.5:
                        summary_parts.append("High salinity values suggest open ocean conditions.")
                    elif sal_stats['mean'] < 34.0:
                        summary_parts.append("Lower salinity values may indicate freshwater influence or upwelling.")
            
            if 'latitude' in columns and 'longitude' in columns:
                lat_range = f"{df['latitude'].min():.2f} to {df['latitude'].max():.2f}"
                lon_range = f"{df['longitude'].min():.2f} to {df['longitude'].max():.2f}"
                if is_simple_query:
                    summary_parts.append(f"Location: lat {lat_range}, lon {lon_range}.")
                else:
                    summary_parts.append(f"Data covers latitude range {lat_range} and longitude range {lon_range}.")
                    
                    # Intelligent regional analysis (only for complex queries)
                    lat_center = df['latitude'].mean()
                    lon_center = df['longitude'].mean()
                    if 13 <= lat_center <= 17 and 63 <= lon_center <= 67:
                        summary_parts.append("Data is primarily from the Arabian Sea region.")
                    elif 13 <= lat_center <= 17 and 88 <= lon_center <= 92:
                        summary_parts.append("Data is primarily from the Bay of Bengal region.")
                    elif -22 <= lat_center <= -18 and 78 <= lon_center <= 82:
                        summary_parts.append("Data is primarily from the Indian Ocean region.")
            
            if 'date' in columns:
                date_range = f"{df['date'].min()} to {df['date'].max()}"
                summary_parts.append(f"Time period: {date_range}.")
                
                # Intelligent temporal analysis
                if len(df) > 1:
                    date_diff = (df['date'].max() - df['date'].min()).days
                    if date_diff > 365:
                        summary_parts.append("This represents multi-year oceanographic data.")
                    elif date_diff > 30:
                        summary_parts.append("This represents seasonal oceanographic patterns.")
                    else:
                        summary_parts.append("This represents short-term oceanographic observations.")
            
            if 'platform_id' in columns:
                unique_platforms = df['platform_id'].nunique()
                summary_parts.append(f"Data from {unique_platforms} different ocean platforms.")
                
                # Platform diversity analysis
                if unique_platforms == 1:
                    platform_id = df['platform_id'].iloc[0]
                    summary_parts.append(f"All data from single platform {platform_id}.")
                elif unique_platforms > 5:
                    summary_parts.append("Data represents diverse platform coverage across the region.")
            
            # Add intelligent insights based on query type and data patterns
            if query_type['is_trend'] and 'year' in columns and 'value' in columns:
                # Special handling for trend analysis
                if len(df) > 1:
                    years = sorted(df['year'].tolist())
                    values = [df[df['year'] == year]['value'].iloc[0] for year in years]
                    if len(values) > 1:
                        trend_direction = "increasing" if values[-1] > values[0] else "decreasing"
                        change_amount = abs(values[-1] - values[0])
                        summary_parts.append(f"Temperature trend shows {trend_direction} from {years[0]} to {years[-1]} (change: {change_amount:.2f}°C).")
                else:
                    summary_parts.append(f"Single year data point ({df['year'].iloc[0]}): {df['value'].iloc[0]:.2f}°C average temperature.")
            
            if 'temperature' in user_query.lower():
                if 'depth' in columns:
                    # Check for temperature-depth relationship
                    temp_depth_corr = df[['temperature', 'depth']].corr().iloc[0, 1]
                    if abs(temp_depth_corr) > 0.5:
                        summary_parts.append(f"There's a {'strong negative' if temp_depth_corr < 0 else 'strong positive'} correlation between temperature and depth.")
                    elif abs(temp_depth_corr) > 0.3:
                        summary_parts.append(f"There's a {'moderate negative' if temp_depth_corr < 0 else 'moderate positive'} correlation between temperature and depth.")
                
                # Temperature variability analysis
                if 'temperature' in columns and len(df) > 1:
                    temp_std = df['temperature'].std()
                    if temp_std > 2.0:
                        summary_parts.append("High temperature variability indicates dynamic ocean conditions.")
                    elif temp_std < 0.5:
                        summary_parts.append("Low temperature variability suggests stable ocean conditions.")
            
            if 'salinity' in user_query.lower():
                if 'salinity' in columns and len(df) > 1:
                    sal_std = df['salinity'].std()
                    if sal_std > 0.5:
                        summary_parts.append("High salinity variability may indicate mixing zones or freshwater influence.")
                    elif sal_std < 0.1:
                        summary_parts.append("Low salinity variability suggests homogeneous water mass.")
            
            # Add data quality insights
            if len(df) > 10:
                summary_parts.append("Sufficient data points for reliable statistical analysis.")
            elif len(df) > 5:
                summary_parts.append("Limited data points - results should be interpreted with caution.")
            else:
                summary_parts.append("Very limited data points - consider expanding query parameters.")
            
            return " ".join(summary_parts)
            
        except Exception as e:
            logger.error(f"Error generating text summary: {e}")
            return f"Retrieved {len(df)} records with {len(df.columns)} data fields."
    
    def _generate_visualization_data(self, df: pd.DataFrame, user_query: str) -> Optional[Dict[str, Any]]:
        """Generate visualization-ready data structure."""
        try:
            if df.empty:
                return None
            
            # Determine chart type based on query and data
            chart_type = self._determine_chart_type(df, user_query)
            
            visualization_data = {
                "chart_type": chart_type,
                "data": [],
                "axes": {},
                "title": self._generate_chart_title(user_query, df),
                "description": ""
            }
            
            if chart_type == "scatter":
                if 'latitude' in df.columns and 'longitude' in df.columns:
                    visualization_data["data"] = df[['latitude', 'longitude']].to_dict('records')
                    visualization_data["axes"] = {
                        "x": "latitude",
                        "y": "longitude",
                        "x_label": "Latitude",
                        "y_label": "Longitude"
                    }
                    visualization_data["description"] = "Geographic distribution of ocean data points"
            
            elif chart_type == "line":
                if 'year' in df.columns and 'value' in df.columns:
                    # Trend analysis with year/value columns
                    visualization_data["data"] = df[['year', 'value']].to_dict('records')
                    visualization_data["axes"] = {
                        "x": "year",
                        "y": "value",
                        "x_label": "Year",
                        "y_label": "Temperature (°C)"
                    }
                    visualization_data["description"] = "Temperature trend over time"
                elif 'date' in df.columns and 'temperature' in df.columns:
                    # Group by date and get average temperature
                    daily_data = df.groupby('date')['temperature'].mean().reset_index()
                    visualization_data["data"] = daily_data.to_dict('records')
                    visualization_data["axes"] = {
                        "x": "date",
                        "y": "temperature",
                        "x_label": "Date",
                        "y_label": "Temperature (°C)"
                    }
                    visualization_data["description"] = "Temperature trends over time"
            
            elif chart_type == "bar":
                if 'platform_id' in df.columns and 'temperature' in df.columns:
                    # Average temperature by platform
                    platform_data = df.groupby('platform_id')['temperature'].mean().reset_index()
                    visualization_data["data"] = platform_data.to_dict('records')
                    visualization_data["axes"] = {
                        "x": "platform_id",
                        "y": "temperature",
                        "x_label": "Platform ID",
                        "y_label": "Average Temperature (°C)"
                    }
                    visualization_data["description"] = "Average temperature by ocean platform"
            
            # Fallback: ensure data is populated
            if not visualization_data["data"]:
                visualization_data["data"] = df.to_dict('records')
                visualization_data["description"] = "Data table view"
            
            return visualization_data
            
        except Exception as e:
            logger.error(f"Error generating visualization data: {e}")
            return None
    
    def _determine_chart_type(self, df: pd.DataFrame, user_query: str) -> str:
        """Determine appropriate chart type based on data and query."""
        query_type = self._classify_query_type(user_query)
        
        # Trend analysis queries should use line charts
        if query_type['is_trend'] and 'year' in df.columns and 'value' in df.columns:
            return "line"
        elif query_type['is_trend'] and 'date' in df.columns:
            return "line"
        elif query_type['is_visualization'] and 'latitude' in df.columns and 'longitude' in df.columns:
            return "scatter"
        elif query_type['is_analysis'] and 'date' in df.columns and any(col in df.columns for col in ['temperature', 'salinity']):
            return "line"
        elif query_type['is_statistical'] and 'platform_id' in df.columns:
            return "bar"
        elif 'latitude' in df.columns and 'longitude' in df.columns:
            return "scatter"
        elif 'date' in df.columns and any(col in df.columns for col in ['temperature', 'salinity']):
            return "line"
        elif 'platform_id' in df.columns:
            return "bar"
        else:
            return "table"
    
    def _generate_chart_title(self, user_query: str, df: pd.DataFrame) -> str:
        """Generate appropriate chart title."""
        query_type = self._classify_query_type(user_query)
        
        if query_type['is_trend']:
            if 'temperature' in user_query.lower():
                return "Temperature Trend Analysis"
            elif 'salinity' in user_query.lower():
                return "Salinity Trend Analysis"
            else:
                return "Ocean Data Trend Analysis"
        elif query_type['is_analysis']:
            if 'temperature' in user_query.lower():
                return "Temperature Analysis"
            elif 'salinity' in user_query.lower():
                return "Salinity Analysis"
            else:
                return "Ocean Data Analysis"
        elif query_type['is_visualization']:
            if 'latitude' in df.columns and 'longitude' in df.columns:
                return "Geographic Data Visualization"
            else:
                return "Data Visualization"
        elif query_type['is_statistical']:
            return "Statistical Analysis"
        elif 'temperature' in user_query.lower():
            return "Ocean Temperature Analysis"
        elif 'salinity' in user_query.lower():
            return "Ocean Salinity Analysis"
        elif 'location' in user_query.lower() or 'latitude' in user_query.lower():
            return "Ocean Data Geographic Distribution"
        else:
            return "Ocean Data Analysis"
    
    def _get_query_context(self, user_query: str, df: pd.DataFrame) -> str:
        """Retrieve relevant context from past queries using ChromaDB."""
        try:
            # Create query embedding
            query_embedding = self.model.encode(user_query).tolist()
            
            # Search for similar past queries
            results = self.insights_collection.query(
                query_embeddings=[query_embedding],
                n_results=3
            )
            
            if results['documents'] and results['documents'][0]:
                context_parts = []
                for doc in results['documents'][0][:1]:  # Only top 1 to avoid duplication
                    # Extract only the query part, not the summary
                    if "Query:" in doc and "Summary:" in doc:
                        query_part = doc.split("Summary:")[0].replace("Query:", "").strip()
                        context_parts.append(f"Similar query: {query_part}")
                    else:
                        context_parts.append(doc)
                return " ".join(context_parts)
            
            return ""
            
        except Exception as e:
            logger.error(f"Error getting query context: {e}")
            return ""
    
    def _store_result_in_chromadb(self, sql_result: Dict, user_query: str, summary: str, df: pd.DataFrame):
        """Store query result and insights in ChromaDB."""
        try:
            # Store query result
            result_text = f"Query: {user_query}\nSummary: {summary}\nData: {len(df)} records"
            result_embedding = self.model.encode(result_text).tolist()
            
            self.results_collection.add(
                ids=[f"result_{len(df)}_{hash(user_query)}"],
                embeddings=[result_embedding],
                documents=[result_text],
                metadatas=[{
                    "query": user_query,
                    "row_count": len(df),
                    "columns": str(df.columns.tolist()),
                    "timestamp": pd.Timestamp.now().isoformat()
                }]
            )
            
            # Store insights
            insight_text = summary
            insight_embedding = self.model.encode(insight_text).tolist()
            
            self.insights_collection.add(
                ids=[f"insight_{hash(summary)}"],
                embeddings=[insight_embedding],
                documents=[insight_text],
                metadatas=[{
                    "query_type": "ocean_data_analysis",
                    "timestamp": pd.Timestamp.now().isoformat()
                }]
            )
            
            logger.info("Stored query result and insights in ChromaDB")
            
        except Exception as e:
            logger.error(f"Error storing in ChromaDB: {e}")

def main():
    """Test the result processing pipeline."""
    from sql_execution_pipeline import SQLExecutionPipeline
    
    # Initialize pipelines
    sql_pipeline = SQLExecutionPipeline()
    result_pipeline = ResultProcessingPipeline()
    
    # Test with a sample query
    print("🧪 Testing result processing pipeline...")
    
    test_query = "SELECT * FROM ocean_data WHERE temperature > 25 LIMIT 10"
    user_query = "Show me ocean data with high temperature"
    
    # Execute SQL
    sql_result = sql_pipeline.execute_query(test_query)
    
    # Process result
    processed_result = result_pipeline.process_query_result(sql_result, user_query)
    
    print(f"\n✅ Processing complete!")
    print(f"Success: {processed_result['success']}")
    print(f"Text Summary: {processed_result['text_summary']}")
    
    if processed_result['visualization_data']:
        viz = processed_result['visualization_data']
        print(f"Visualization Type: {viz['chart_type']}")
        print(f"Chart Title: {viz['title']}")
        print(f"Data Points: {len(viz['data'])}")
    
    print(f"Raw Data Rows: {len(processed_result['raw_data'])}")

if __name__ == "__main__":
    main()
