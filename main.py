from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging
from datetime import datetime
import traceback

# Import our intelligent components
from query_orchestrator import QueryOrchestrator
from pipelines.sql_execution_pipeline import SQLExecutionPipeline
from pipelines.result_processing_pipeline import ResultProcessingPipeline

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Samudhraa AI Oceanographic Query System",
    description="Intelligent RAG system for oceanographic data analysis",
    version="1.0.0"
)

# Global orchestrator instance
orchestrator = None

class QueryRequest(BaseModel):
    query: str
    use_sql: bool = True
    limit: Optional[int] = 1000

class QueryResponse(BaseModel):
    success: bool
    query: str
    results: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    session_id: Optional[str] = None
    processing_time: Optional[float] = None

class HealthResponse(BaseModel):
    status: str
    components: Dict[str, str]
    timestamp: str

@app.on_event("startup")
async def startup_event():
    """Initialize the orchestrator on startup"""
    global orchestrator
    try:
        logger.info("🌊 Initializing Samudhraa AI System...")
        orchestrator = QueryOrchestrator()
        logger.info("✅ System initialized successfully!")
    except Exception as e:
        logger.error(f"❌ Failed to initialize system: {e}")
        raise

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with system information"""
    return {
        "message": "Samudhraa AI Oceanographic Query System",
        "status": "operational",
        "version": "1.0.0",
        "endpoints": "/docs for API documentation, /health for system status"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Comprehensive health check for all system components"""
    components = {}
    
    try:
        # Check PostgreSQL connection
        sql_pipeline = SQLExecutionPipeline()
        if sql_pipeline.test_connection():
            components["postgresql"] = "healthy"
        else:
            components["postgresql"] = "unhealthy"
    except Exception as e:
        components["postgresql"] = f"error: {str(e)}"
    
    try:
        # Check ChromaDB connection
        result_pipeline = ResultProcessingPipeline()
        components["chromadb"] = "healthy"
    except Exception as e:
        components["chromadb"] = f"error: {str(e)}"
    
    try:
        # Check orchestrator
        if orchestrator:
            components["orchestrator"] = "healthy"
        else:
            components["orchestrator"] = "not initialized"
    except Exception as e:
        components["orchestrator"] = f"error: {str(e)}"
    
    # Overall status
    unhealthy_components = [k for k, v in components.items() if "error" in v or v == "unhealthy"]
    status = "healthy" if not unhealthy_components else "degraded"
    
    return HealthResponse(
        status=status,
        components=components,
        timestamp=datetime.now().isoformat()
    )

@app.post("/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """Process natural language queries using the RAG system"""
    start_time = datetime.now()
    
    if not orchestrator:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        logger.info(f"🎯 Processing query: '{request.query}'")
        
        # Process the query
        result = orchestrator.process_query(
            user_query=request.query,
            use_sql=request.use_sql
        )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        if result:
            return QueryResponse(
                success=True,
                query=request.query,
                results=result,
                session_id=result.get("session_id"),
                processing_time=processing_time
            )
        else:
            return QueryResponse(
                success=False,
                query=request.query,
                error="Query processing failed",
                processing_time=processing_time
            )
            
    except Exception as e:
        processing_time = (datetime.now() - start_time).total_seconds()
        logger.error(f"❌ Query processing error: {e}")
        logger.error(traceback.format_exc())
        
        return QueryResponse(
            success=False,
            query=request.query,
            error=f"Internal error: {str(e)}",
            processing_time=processing_time
        )

@app.get("/query/suggestions")
async def get_query_suggestions():
    """Get intelligent query suggestions based on available data"""
    suggestions = [
        "Show me ocean data with high temperature",
        "What is the average salinity in the Arabian Sea?",
        "Find temperature trends over the last 2 years",
        "Show me data from platform 53555",
        "What are the salinity patterns in the Bay of Bengal?",
        "Compare temperature between different ocean regions",
        "Find the deepest ocean measurements",
        "Show me recent ocean data from the Indian Ocean"
    ]
    
    return {
        "suggestions": suggestions,
        "description": "Try these sample queries to explore the oceanographic data"
    }

@app.get("/data/stats")
async def get_data_statistics():
    """Get intelligent data statistics and insights"""
    try:
        sql_pipeline = SQLExecutionPipeline()
        table_info = sql_pipeline.get_table_info()
        
        # Get some basic statistics
        stats_query = """
        SELECT 
            COUNT(*) as total_records,
            MIN(date) as earliest_date,
            MAX(date) as latest_date,
            COUNT(DISTINCT platform_id) as unique_platforms,
            AVG(temperature) as avg_temperature,
            AVG(salinity) as avg_salinity
        FROM ocean_data
        """
        
        stats_result = sql_pipeline.execute_query(stats_query)
        
        if stats_result['success'] and stats_result['data']:
            stats = stats_result['data'][0]
            return {
                "total_records": stats['total_records'],
                "date_range": {
                    "earliest": str(stats['earliest_date']),
                    "latest": str(stats['latest_date'])
                },
                "unique_platforms": stats['unique_platforms'],
                "average_temperature": round(stats['avg_temperature'], 2),
                "average_salinity": round(stats['avg_salinity'], 2),
                "table_schema": table_info
            }
        else:
            return {"error": "Could not retrieve statistics"}
            
    except Exception as e:
        logger.error(f"Error getting data statistics: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
