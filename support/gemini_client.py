import google.generativeai as genai
import os
from dotenv import load_dotenv
import logging
from typing import Dict, Any, Optional

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GeminiClient:
    def __init__(self):
        """Initialize Gemini API client."""
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        logger.info("✅ Gemini client initialized successfully")

    def generate_sql_query(self, user_query: str, table_schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate SQL query using Gemini for better accuracy."""
        try:
            schema_info = f"""
            Table: ocean_data
            Columns:
            - id (integer, primary key)
            - platform_id (varchar)
            - date (date)
            - temperature (float)
            - salinity (float)
            - chlorophyll (float)
            - latitude (float)
            - longitude (float)
            - depth (float)
            """
            
            prompt = f"""
            You are an expert SQL query generator for oceanographic data analysis.
            
            {schema_info}
            
            User Query: "{user_query}"
            
            Generate a SQL query that:
            1. Uses reasonable thresholds (e.g., temperature > 25 for "high temperature", not MAX(temperature))
            2. Returns data in a format suitable for trend analysis when appropriate
            3. Includes proper ORDER BY clauses
            4. Uses CTEs for complex queries
            
            Return ONLY a JSON object with this structure:
            {{
                "query_type": "Data Retrieval|Trend/Analysis|Statistical|Geographic",
                "parameters": {{
                    "region": "Arabian Sea|Bay of Bengal|Indian Ocean|null",
                    "variable": "temperature|salinity|depth|null",
                    "threshold": "numeric value or null",
                    "time_period": "year range or null",
                    "platform": "platform_id or null"
                }},
                "sql_query": "your SQL query here"
            }}
            """
            
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            
            # Parse JSON response
            import json
            result = json.loads(result_text)
            
            logger.info(f"✅ Generated SQL query using Gemini: {result['query_type']}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Gemini SQL generation failed: {e}")
            # Fallback to basic query
            return {
                "query_type": "Data Retrieval",
                "parameters": {},
                "sql_query": f"SELECT * FROM ocean_data WHERE temperature > 25 LIMIT 100"
            }

    def generate_text_summary(self, data_summary: str, user_query: str, query_type: str) -> str:
        """Generate intelligent text summary using Gemini."""
        try:
            prompt = f"""
            You are an expert oceanographic data analyst. Generate a concise, intelligent summary.
            
            Query Type: {query_type}
            User Query: "{user_query}"
            Data Summary: {data_summary}
            
            Generate a summary that:
            1. Is concise but informative
            2. Provides relevant insights based on the query type
            3. Uses proper oceanographic terminology
            4. Highlights key findings and patterns
            5. Suggests implications when appropriate
            
            Keep it under 200 words and make it engaging.
            """
            
            response = self.model.generate_content(prompt)
            summary = response.text.strip()
            
            logger.info(f"✅ Generated intelligent summary using Gemini: {len(summary)} characters")
            return summary
            
        except Exception as e:
            logger.error(f"❌ Gemini summary generation failed: {e}")
            return data_summary  # Fallback to original summary

    def analyze_trend_data(self, trend_data: Dict[str, Any], user_query: str) -> str:
        """Analyze trend data and provide insights using Gemini."""
        try:
            prompt = f"""
            You are an expert oceanographic trend analyst. Analyze this trend data and provide insights.
            
            User Query: "{user_query}"
            Trend Data: {trend_data}
            
            Provide analysis that includes:
            1. Trend direction and magnitude
            2. Statistical significance
            3. Oceanographic implications
            4. Data quality assessment
            5. Recommendations for further analysis
            
            Be scientific but accessible. Keep it under 150 words.
            """
            
            response = self.model.generate_content(prompt)
            analysis = response.text.strip()
            
            logger.info(f"✅ Generated trend analysis using Gemini: {len(analysis)} characters")
            return analysis
            
        except Exception as e:
            logger.error(f"❌ Gemini trend analysis failed: {e}")
            return f"Trend analysis: {trend_data}"

    def suggest_visualization(self, data_columns: list, user_query: str, query_type: str) -> Dict[str, str]:
        """Suggest appropriate visualization type using Gemini."""
        try:
            prompt = f"""
            You are a data visualization expert. Suggest the best chart type for this oceanographic data.
            
            Query Type: {query_type}
            User Query: "{user_query}"
            Available Columns: {data_columns}
            
            Suggest:
            1. Chart type (line, scatter, bar, heatmap, etc.)
            2. X-axis column
            3. Y-axis column
            4. Chart title
            5. Brief description
            
            Return JSON format:
            {{
                "chart_type": "line|scatter|bar|heatmap",
                "x_axis": "column_name",
                "y_axis": "column_name", 
                "title": "Chart Title",
                "description": "Brief description"
            }}
            """
            
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            
            import json
            result = json.loads(result_text)
            
            logger.info(f"✅ Generated visualization suggestion using Gemini: {result['chart_type']}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Gemini visualization suggestion failed: {e}")
            return {
                "chart_type": "table",
                "x_axis": None,
                "y_axis": None,
                "title": "Data Table",
                "description": "Tabular data view"
            }

if __name__ == "__main__":
    # Test Gemini client
    try:
        client = GeminiClient()
        
        # Test SQL generation
        sql_result = client.generate_sql_query(
            "find temperature trends over time",
            {"table": "ocean_data"}
        )
        print("SQL Generation Test:")
        print(f"Query Type: {sql_result['query_type']}")
        print(f"SQL: {sql_result['sql_query']}")
        
        # Test text summary
        summary = client.generate_text_summary(
            "Found 15 records with temperature range 20-30°C",
            "show me high temperature data",
            "Data Retrieval"
        )
        print(f"\nSummary Generation Test:")
        print(f"Summary: {summary}")
        
    except Exception as e:
        print(f"❌ Gemini client test failed: {e}")
        print("Make sure to set GEMINI_API_KEY in your .env file")
