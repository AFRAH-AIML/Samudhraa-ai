#!/usr/bin/env python3
"""
Rebuild Chroma collection `data_insights` from PostgreSQL `ocean_data`.
Uses CHROMA_* and DB_* from .env (see .env.example).
"""
import os

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from support.chroma_store import get_chroma_client
from support.rag_settings import load_rag_settings

load_dotenv()


def create_text_representation(row) -> str:
    text_parts = []
    if pd.notna(row.get("platform_id")):
        text_parts.append(f"Platform: {row['platform_id']}")
    if pd.notna(row.get("date")):
        text_parts.append(f"Date: {row['date']}")
    if pd.notna(row.get("temperature")):
        text_parts.append(f"Temperature: {row['temperature']:.2f}°C")
    if pd.notna(row.get("salinity")):
        text_parts.append(f"Salinity: {row['salinity']:.2f}")
    if pd.notna(row.get("latitude")) and pd.notna(row.get("longitude")):
        text_parts.append(f"Location: {row['latitude']:.2f}°N, {row['longitude']:.2f}°E")
    if pd.notna(row.get("depth")):
        text_parts.append(f"Depth: {row['depth']:.1f}m")
    if "chlorophyll" in row and pd.notna(row.get("chlorophyll")):
        text_parts.append(f"Chlorophyll: {row['chlorophyll']:.3f}")
    return ", ".join(text_parts)


def process_postgres_to_chromadb() -> bool:
    settings = load_rag_settings()
    print("Connecting to PostgreSQL…")
    conn = psycopg2.connect(
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
    )
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM ocean_data ORDER BY id")
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    df = pd.DataFrame(rows, columns=columns)
    cursor.close()
    conn.close()
    print(f"Loaded {len(df)} rows from ocean_data")

    model = SentenceTransformer(settings.embedding_model_id)
    client = get_chroma_client(settings)

    try:
        client.delete_collection(settings.chroma_collection)
        print(f"Removed old collection {settings.chroma_collection}")
    except Exception as e:
        print(f"(No existing collection to delete: {e})")

    collection = client.create_collection(settings.chroma_collection)
    processed = 0
    failed = 0

    for _, row in df.iterrows():
        try:
            doc_text = create_text_representation(row)
            emb = model.encode(doc_text).tolist()
            meta = {
                "id": int(row["id"]),
                "platform_id": str(row["platform_id"]) if pd.notna(row["platform_id"]) else "",
                "date": str(row["date"]) if pd.notna(row["date"]) else "",
                "temperature": float(row["temperature"]) if pd.notna(row.get("temperature")) else 0.0,
                "salinity": float(row["salinity"]) if pd.notna(row.get("salinity")) else 0.0,
                "latitude": float(row["latitude"]) if pd.notna(row.get("latitude")) else 0.0,
                "longitude": float(row["longitude"]) if pd.notna(row.get("longitude")) else 0.0,
                "depth": float(row["depth"]) if pd.notna(row.get("depth")) else 0.0,
            }
            if "chlorophyll" in row and pd.notna(row.get("chlorophyll")):
                meta["chlorophyll"] = float(row["chlorophyll"])

            collection.add(
                ids=[f"record_{int(row['id'])}"],
                embeddings=[emb],
                documents=[doc_text],
                metadatas=[meta],
            )
            processed += 1
            if processed % 200 == 0:
                print(f"  embedded {processed}/{len(df)}")
        except Exception as ex:
            print(f"Skip id {row.get('id')}: {ex}")
            failed += 1

    print(f"Done. Embedded {processed}, failed {failed}. Chroma count={collection.count()}")
    return failed == 0


if __name__ == "__main__":
    print("PostgreSQL → Chroma embedding job")
    if input("Rebuild Chroma from Postgres? [y/N]: ").strip().lower() != "y":
        print("Cancelled.")
    else:
        process_postgres_to_chromadb()
