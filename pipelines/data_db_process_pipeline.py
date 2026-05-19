import os
from typing import Optional

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from pipelines import nc_csv_pipeline as nc_csv
from support.chroma_store import get_chroma_client
from support.rag_settings import load_rag_settings

load_dotenv()

_settings = load_rag_settings()
_model = SentenceTransformer(_settings.embedding_model_id)
_chroma_client = get_chroma_client(_settings)
collection = _chroma_client.get_or_create_collection(_settings.chroma_collection)

postgres_conn = {
    "dbname": _settings.db_name,
    "user": _settings.db_user,
    "password": _settings.db_password,
    "host": _settings.db_host,
    "port": _settings.db_port,
}


def clean_platform_id(raw) -> Optional[str]:
    """Normalize PLATFORM_NUMBER from CSV (handles literal b'…' strings)."""
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    s = str(raw).strip()
    if (s.startswith("b'") and s.endswith("'")) or (s.startswith('b"') and s.endswith('"')):
        s = s[2:-1].strip()
    return s or None


def normalize_juld_date(val):
    """Return a Python date for PostgreSQL `date` column."""
    if val is None or pd.isna(val):
        return None
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return None
    return ts.date()


def _argo_text_and_metadata(row, row_index: int, file_base: str):
    platform_id = clean_platform_id(row.get("PLATFORM_NUMBER"))
    date = normalize_juld_date(row.get("JULD"))
    temperature = float(row["TEMP"]) if pd.notna(row.get("TEMP")) else None
    salinity = float(row["PSAL"]) if pd.notna(row.get("PSAL")) else None
    latitude = float(row["LATITUDE"]) if pd.notna(row.get("LATITUDE")) else None
    longitude = float(row["LONGITUDE"]) if pd.notna(row.get("LONGITUDE")) else None
    depth = float(row["PRES"]) if pd.notna(row.get("PRES")) else None

    parts = []
    if platform_id:
        parts.append(f"Platform: {platform_id}")
    if date is not None:
        parts.append(f"Date: {date}")
    if temperature is not None:
        parts.append(f"Temperature: {temperature:.2f}°C")
    if salinity is not None:
        parts.append(f"Salinity: {salinity:.2f}")
    if latitude is not None and longitude is not None:
        parts.append(f"Location: {latitude:.2f}°N, {longitude:.2f}°E")
    if depth is not None:
        parts.append(f"Depth: {depth:.1f}m")
    text = ", ".join(parts)

    meta = {
        "source_row": int(row_index),
        "file": file_base,
        "platform_id": platform_id or "",
        "date": str(date) if date is not None else "",
        "temperature": temperature if temperature is not None else 0.0,
        "salinity": salinity if salinity is not None else 0.0,
        "latitude": latitude if latitude is not None else 0.0,
        "longitude": longitude if longitude is not None else 0.0,
        "depth": depth if depth is not None else 0.0,
    }
    return text, meta


def process_csv(csv_file):
    """Embed CSV into Chroma + insert into PostgreSQL."""
    df = pd.read_csv(csv_file)
    csv_vector_db_process(df, csv_file)
    csv_postgres_db_process(df, csv_file)


def csv_vector_db_process(df, csv_file):
    base = os.path.basename(csv_file)
    for idx, row in df.iterrows():
        row_text, meta = _argo_text_and_metadata(row, idx, base)
        if not row_text.strip():
            continue
        embedding = _model.encode(row_text).tolist()
        collection.add(
            ids=[f"{base}-{idx}"],
            embeddings=[embedding],
            documents=[row_text],
            metadatas=[meta],
        )
    print(f"✅ {csv_file} embedded into Chroma ({_settings.chroma_collection})")


def csv_postgres_db_process(df, csv_file):
    conn = psycopg2.connect(**postgres_conn)
    cursor = conn.cursor()

    try:
        print(f"📊 Inserting data into ocean_data from {csv_file}…")
        insert_count = 0
        for _, row in df.iterrows():
            platform_id = clean_platform_id(row.get("PLATFORM_NUMBER"))
            date = normalize_juld_date(row.get("JULD"))
            temperature = float(row.get("TEMP", 0)) if pd.notna(row.get("TEMP")) else None
            salinity = float(row.get("PSAL", 0)) if pd.notna(row.get("PSAL")) else None
            latitude = float(row.get("LATITUDE", 0)) if pd.notna(row.get("LATITUDE")) else None
            longitude = float(row.get("LONGITUDE", 0)) if pd.notna(row.get("LONGITUDE")) else None
            depth = float(row.get("PRES", 0)) if pd.notna(row.get("PRES")) else None
            chlorophyll = None

            if platform_id and date and latitude is not None and longitude is not None:
                insert_sql = """
                INSERT INTO ocean_data (
                    platform_id, date, temperature, salinity, chlorophyll,
                    latitude, longitude, depth
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s
                );
                """
                cursor.execute(
                    insert_sql,
                    (platform_id, date, temperature, salinity, chlorophyll, latitude, longitude, depth),
                )
                insert_count += 1

        conn.commit()
        print(f"✅ {csv_file} → PostgreSQL ocean_data ({insert_count} rows)")
    except Exception as e:
        print(f"❌ PostgreSQL insert error for {csv_file}: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    csv_files = nc_csv.load_multiple_months_data(
        years=["2000"],
        months=["01", "02", "03"],
        limit_per_month=5,
    )
    print(f"🔄 Processing {len(csv_files)} CSV files…")
    for path in csv_files:
        process_csv(path)
