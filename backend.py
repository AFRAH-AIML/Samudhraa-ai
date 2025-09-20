from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import asyncio
import json
from datetime import datetime
import uuid
from advanced_local_rag import AdvancedLocalRAG

# Initialize FastAPI app
app = FastAPI(
    title="Samudhraa AI",
    description="Advanced Oceanographic RAG System",
    version="1.0.0"
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Global RAG system instance
rag_system = None

# Chat history storage (in production, use a database)
chat_history = []

# Pydantic models
class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    success: bool
    response: Any
    query_type: str
    response_format: str
    session_id: str
    timestamp: str
    sql_query: Optional[str] = None
    retrieved_docs_count: int = 0
    data_analysis: Optional[Dict] = None
    error: Optional[str] = None

class KPIData(BaseModel):
    total_queries: int
    successful_queries: int
    average_response_time: float
    total_documents: int
    active_sessions: int
    last_updated: str

# Initialize RAG system
@app.on_event("startup")
async def startup_event():
    global rag_system
    print("🚀 Initializing Samudhraa AI Backend...")
    try:
        rag_system = AdvancedLocalRAG()
        print("✅ RAG System initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize RAG system: {e}")
        raise e

# Root endpoint - serve the main page
@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

# Chat endpoint
@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(chat_message: ChatMessage):
    global rag_system, chat_history
    
    if not rag_system:
        raise HTTPException(status_code=500, detail="RAG system not initialized")
    
    try:
        # Generate session ID if not provided
        session_id = chat_message.session_id or str(uuid.uuid4())
        
        # Process the query
        start_time = datetime.now()
        result = await rag_system.query(chat_message.message)
        end_time = datetime.now()
        
        # Calculate response time
        response_time = (end_time - start_time).total_seconds()
        
        # Store in chat history
        chat_entry = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "query": chat_message.message,
            "response": result,
            "response_time": response_time
        }
        chat_history.append(chat_entry)
        
        # Keep only last 100 messages per session
        chat_history = [msg for msg in chat_history if msg["session_id"] == session_id][-100:]
        
        return ChatResponse(
            success=result["success"],
            response=result["response"],
            query_type=result.get("query_type", "unknown"),
            response_format=result.get("response_format", "text"),
            session_id=session_id,
            timestamp=datetime.now().isoformat(),
            sql_query=result.get("sql_query"),
            retrieved_docs_count=result.get("retrieved_docs_count", 0),
            data_analysis=result.get("data_analysis"),
            error=result.get("error")
        )
        
    except Exception as e:
        return ChatResponse(
            success=False,
            response=None,
            query_type="error",
            response_format="text",
            session_id=chat_message.session_id or str(uuid.uuid4()),
            timestamp=datetime.now().isoformat(),
            error=str(e)
        )

# Get chat history for a session
@app.get("/api/chat/history/{session_id}")
async def get_chat_history(session_id: str):
    session_messages = [msg for msg in chat_history if msg["session_id"] == session_id]
    return {"messages": session_messages}

# Get all sessions
@app.get("/api/sessions")
async def get_sessions():
    sessions = {}
    for msg in chat_history:
        session_id = msg["session_id"]
        if session_id not in sessions:
            sessions[session_id] = {
                "session_id": session_id,
                "last_message": msg["timestamp"],
                "message_count": 0,
                "last_query": msg["query"]
            }
        sessions[session_id]["message_count"] += 1
    
    return {"sessions": list(sessions.values())}

# KPI endpoint
@app.get("/api/kpis", response_model=KPIData)
async def get_kpis():
    total_queries = len(chat_history)
    successful_queries = len([msg for msg in chat_history if msg["response"]["success"]])
    
    response_times = [msg["response_time"] for msg in chat_history if "response_time" in msg]
    avg_response_time = sum(response_times) / len(response_times) if response_times else 0
    
    # Get unique sessions
    unique_sessions = len(set(msg["session_id"] for msg in chat_history))
    
    return KPIData(
        total_queries=total_queries,
        successful_queries=successful_queries,
        average_response_time=round(avg_response_time, 2),
        total_documents=1000,  # From your PostgreSQL data
        active_sessions=unique_sessions,
        last_updated=datetime.now().isoformat()
    )

# Download data endpoint
@app.get("/api/download/{format}")
async def download_data(format: str):
    if format not in ["csv", "json"]:
        raise HTTPException(status_code=400, detail="Invalid format. Use 'csv' or 'json'")
    
    # This would typically fetch data from your database
    # For now, return a placeholder response
    return {
        "message": f"Download functionality for {format} format will be implemented",
        "format": format,
        "timestamp": datetime.now().isoformat()
    }

# Research mode endpoint (placeholder)
@app.post("/api/research-mode")
async def toggle_research_mode():
    return {
        "message": "Research mode is not yet active",
        "status": "inactive",
        "timestamp": datetime.now().isoformat()
    }

# Health check endpoint
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "rag_system_loaded": rag_system is not None,
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
