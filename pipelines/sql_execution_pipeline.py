import psycopg2
import pandas as pd
import json
from typing import Dict, List, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# PostgreSQL connection details
postgres_conn = {
    "dbname": "argo_db",
    "user": "postgres",  # Use postgres user (owner of the table)
    "password": "Afrah#27",  # Update this to your postgres password
    "host": "localhost",
    "port": "5432"
}

class SQLExecutionPipeline:
    """Pipeline to execute SQL queries against PostgreSQL and return structured results."""
    
    def __init__(self):
        self.connection_params = postgres_conn
    
    def execute_query(self, sql_query: str, limit: int = 1000) -> Dict[str, Any]:
        """
        Execute SQL query against PostgreSQL and return structured results.
        
        Args:
            sql_query (str): SQL query to execute
            limit (int): Maximum number of rows to return
            
        Returns:
            Dict containing query results, metadata, and execution info
        """
        try:
            # Connect to PostgreSQL
            conn = psycopg2.connect(**self.connection_params)
            cursor = conn.cursor()
            
            logger.info(f"Executing SQL query: {sql_query[:100]}...")
            
            # Execute query
            cursor.execute(sql_query)
            
            # Get column names
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            
            # Fetch results with limit
            results = cursor.fetchmany(limit)
            
            # Convert to DataFrame for easier processing
            df = pd.DataFrame(results, columns=columns) if results else pd.DataFrame()
            
            # Get total count (without limit) - remove semicolon if present
            clean_query = sql_query.rstrip().rstrip(';')
            cursor.execute(f"SELECT COUNT(*) FROM ({clean_query}) as subquery")
            total_count = cursor.fetchone()[0]
            
            # Close connection
            cursor.close()
            conn.close()
            
            # Structure the response
            response = {
                "success": True,
                "data": df.to_dict('records') if not df.empty else [],
                "columns": columns,
                "row_count": len(df),
                "total_count": total_count,
                "query": sql_query,
                "execution_time": None,  # Could add timing if needed
                "error": None
            }
            
            logger.info(f"Query executed successfully. Returned {len(df)} rows out of {total_count} total.")
            return response
            
        except psycopg2.Error as e:
            logger.error(f"PostgreSQL error: {e}")
            return {
                "success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "total_count": 0,
                "query": sql_query,
                "execution_time": None,
                "error": str(e)
            }
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return {
                "success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "total_count": 0,
                "query": sql_query,
                "execution_time": None,
                "error": str(e)
            }
    
    def test_connection(self) -> bool:
        """Test PostgreSQL connection."""
        try:
            conn = psycopg2.connect(**self.connection_params)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            conn.close()
            logger.info("PostgreSQL connection test successful")
            return True
        except Exception as e:
            logger.error(f"PostgreSQL connection test failed: {e}")
            return False
    
    def get_table_info(self, table_name: str = "ocean_data") -> Dict[str, Any]:
        """Get information about a specific table."""
        try:
            conn = psycopg2.connect(**self.connection_params)
            cursor = conn.cursor()
            
            # Get table structure
            cursor.execute("""
                SELECT column_name, data_type, is_nullable 
                FROM information_schema.columns 
                WHERE table_name = %s 
                ORDER BY ordinal_position
            """, (table_name,))
            
            columns = cursor.fetchall()
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            return {
                "table_name": table_name,
                "columns": [{"name": col[0], "type": col[1], "nullable": col[2]} for col in columns],
                "row_count": row_count
            }
            
        except Exception as e:
            logger.error(f"Error getting table info: {e}")
            return {"table_name": table_name, "columns": [], "row_count": 0, "error": str(e)}

def main():
    """Test the SQL execution pipeline."""
    pipeline = SQLExecutionPipeline()
    
    # Test connection
    print("🔌 Testing PostgreSQL connection...")
    if not pipeline.test_connection():
        print("❌ Connection failed!")
        return
    
    print("✅ Connection successful!")
    
    # Test table info
    print("\n📊 Getting table information...")
    table_info = pipeline.get_table_info()
    print(f"Table: {table_info['table_name']}")
    print(f"Rows: {table_info['row_count']}")
    print("Columns:")
    for col in table_info['columns']:
        print(f"  - {col['name']}: {col['type']}")
    
    # Test simple query
    print("\n🔍 Testing simple query...")
    test_query = "SELECT * FROM ocean_data LIMIT 5"
    result = pipeline.execute_query(test_query)
    
    if result['success']:
        print(f"✅ Query executed successfully!")
        print(f"Returned {result['row_count']} rows")
        print(f"Columns: {result['columns']}")
        if result['data']:
            print("Sample data:")
            for i, row in enumerate(result['data'][:2]):
                print(f"  Row {i+1}: {row}")
    else:
        print(f"❌ Query failed: {result['error']}")

if __name__ == "__main__":
    main()
