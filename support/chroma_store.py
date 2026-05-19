"""ChromaDB client: Chroma Cloud (env credentials) or local persistent store."""
from typing import Optional

import chromadb

from support.rag_settings import RagSettings, load_rag_settings


def get_chroma_client(settings: Optional[RagSettings] = None):
    settings = settings or load_rag_settings()
    if settings.chroma_api_key:
        if not settings.chroma_tenant:
            raise ValueError(
                "CHROMA_TENANT is required when CHROMA_API_KEY is set. "
                "Copy Tenant ID from the Chroma Cloud dashboard (same place as the API key)."
            )
        return chromadb.CloudClient(
            api_key=settings.chroma_api_key,
            tenant=settings.chroma_tenant,
            database=settings.chroma_database,
        )
    return chromadb.PersistentClient(path=settings.chroma_persist_dir)


def get_insights_collection(settings: Optional[RagSettings] = None):
    settings = settings or load_rag_settings()
    client = get_chroma_client(settings)
    return client.get_or_create_collection(settings.chroma_collection)
