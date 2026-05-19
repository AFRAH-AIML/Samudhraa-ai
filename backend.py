from collections import defaultdict
from datetime import datetime
import uuid
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from advanced_local_rag import AdvancedLocalRAG

SESSION_MAX_MESSAGES = 100

app = FastAPI(
    title="Samudhraa AI",
    description="Oceanographic RAG (local Mistral/Llama + Chroma + PostgreSQL)",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

rag_system: Optional[AdvancedLocalRAG] = None
chat_sessions: Dict[str, List[Dict[str, Any]]] = defaultdict(list)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Keep API responses JSON-shaped even for unexpected errors.
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": f"Unhandled server error: {type(exc).__name__}: {str(exc)}",
            "path": request.url.path,
        },
    )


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


@app.on_event("startup")
async def startup_event():
    global rag_system
    print("Initializing Samudhraa AI backend…")
    rag_system = AdvancedLocalRAG()
    print("RAG system ready.")


@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(chat_message: ChatMessage):
    global rag_system

    if not rag_system:
        raise HTTPException(status_code=500, detail="RAG system not initialized")

    session_id = chat_message.session_id or str(uuid.uuid4())

    try:
        start = datetime.now()
        result = await rag_system.query(chat_message.message)
        response_time = (datetime.now() - start).total_seconds()

        chat_entry = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "query": chat_message.message,
            "response": result,
            "response_time": response_time,
        }
        buf = chat_sessions[session_id]
        buf.append(chat_entry)
        if len(buf) > SESSION_MAX_MESSAGES:
            chat_sessions[session_id] = buf[-SESSION_MAX_MESSAGES:]

        return ChatResponse(
            success=result.get("success", False),
            response=result.get("response"),
            query_type=result.get("query_type", "unknown"),
            response_format=result.get("response_format", "text"),
            session_id=session_id,
            timestamp=datetime.now().isoformat(),
            sql_query=result.get("sql_query"),
            retrieved_docs_count=result.get("retrieved_docs_count", 0),
            data_analysis=result.get("data_analysis"),
            error=result.get("error"),
        )
    except Exception as e:
        return ChatResponse(
            success=False,
            response=None,
            query_type="error",
            response_format="text",
            session_id=session_id,
            timestamp=datetime.now().isoformat(),
            error=str(e),
        )


@app.get("/api/chat/history/{session_id}")
async def get_chat_history(session_id: str):
    return {"messages": chat_sessions.get(session_id, [])}


@app.get("/api/sessions")
async def get_sessions():
    sessions = []
    for session_id, msgs in chat_sessions.items():
        if not msgs:
            continue
        last = msgs[-1]
        sessions.append(
            {
                "session_id": session_id,
                "last_message": last["timestamp"],
                "message_count": len(msgs),
                "last_query": last["query"],
            }
        )
    sessions.sort(key=lambda s: s["last_message"], reverse=True)
    return {"sessions": sessions}


@app.get("/api/kpis", response_model=KPIData)
async def get_kpis():
    all_msgs: List[Dict] = [m for msgs in chat_sessions.values() for m in msgs]
    total_queries = len(all_msgs)
    successful_queries = sum(1 for m in all_msgs if m.get("response", {}).get("success"))
    times = [m["response_time"] for m in all_msgs if "response_time" in m]
    avg_rt = sum(times) / len(times) if times else 0.0
    unique_sessions = len(chat_sessions)

    total_docs = 0
    if rag_system:
        total_docs = rag_system.approx_document_count()

    return KPIData(
        total_queries=total_queries,
        successful_queries=successful_queries,
        average_response_time=round(avg_rt, 2),
        total_documents=total_docs,
        active_sessions=unique_sessions,
        last_updated=datetime.now().isoformat(),
    )


@app.get("/api/download/{format}")
async def download_data(format: str):
    if format not in ("csv", "json"):
        raise HTTPException(status_code=400, detail="Use 'csv' or 'json'")
    return {
        "message": "Export last result from the chat UI in a future release.",
        "format": format,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/api/research-mode")
async def toggle_research_mode():
    return {"message": "Research mode placeholder", "status": "inactive", "timestamp": datetime.now().isoformat()}


@app.get("/api/health")
async def health_check():
    cuda = False
    try:
        import torch

        cuda = torch.cuda.is_available()
    except Exception:
        pass
    return {
        "status": "healthy",
        "rag_system_loaded": rag_system is not None,
        "cuda_available": cuda,
        "timestamp": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
