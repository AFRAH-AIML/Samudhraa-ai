"""
Samudhraa AI — run the unified web backend (FastAPI + local RAG + static UI).

Use:  python main.py
Docs: http://localhost:8000/docs
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("backend:app", host="0.0.0.0", port=8000, reload=False)
