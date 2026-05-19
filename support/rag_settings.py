"""Central RAG / DB / Chroma configuration from environment variables."""
import os
from dataclasses import dataclass
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()


@dataclass
class RagSettings:
    db_name: str
    db_user: str
    db_password: str
    db_host: str
    db_port: str
    chroma_api_key: Optional[str]
    chroma_tenant: Optional[str]
    chroma_database: str
    chroma_collection: str
    chroma_persist_dir: str
    sql_row_limit: int
    model_candidates: List[str]
    hf_token: Optional[str]
    embedding_model_id: str
    gpu_max_memory: Optional[str]


def _split_models(raw: str) -> List[str]:
    return [m.strip() for m in raw.split(",") if m.strip()]


def load_rag_settings() -> RagSettings:
    default_models = (
        "mistralai/Mistral-7B-Instruct-v0.3,"
        "meta-llama/Llama-3.2-3B-Instruct,"
        "mistralai/Mistral-7B-Instruct-v0.2"
    )
    return RagSettings(
        db_name=os.getenv("DB_NAME", "argo_db"),
        db_user=os.getenv("DB_USER", "postgres"),
        db_password=os.getenv("DB_PASSWORD", ""),
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=os.getenv("DB_PORT", "5432"),
        chroma_api_key=os.getenv("CHROMA_API_KEY"),
        chroma_tenant=os.getenv("CHROMA_TENANT"),
        chroma_database=os.getenv("CHROMA_DATABASE", "samudhraa"),
        chroma_collection=os.getenv("CHROMA_COLLECTION", "data_insights"),
        chroma_persist_dir=os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"),
        sql_row_limit=int(os.getenv("RAG_SQL_ROW_LIMIT", "500")),
        model_candidates=_split_models(os.getenv("RAG_MODEL_CANDIDATES", default_models)),
        hf_token=os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN"),
        embedding_model_id=os.getenv("RAG_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
        gpu_max_memory=os.getenv("RAG_GPU_MAX_MEMORY"),
    )
