import os
import pandas as pd
import nc_csv_pipeline as nc_csv
import psycopg2
from sentence_transformers import SentenceTransformer
import chromadb
from dotenv import load_dotenv

load_dotenv()

chroma_api_key = os.getenv("CHROMA_API_KEY")

# Load model once
model = SentenceTransformer("all-MiniLM-L6-v2")

# Init Chroma client
chroma_client = chromadb.CloudClient(
  api_key=chroma_api_key,
  tenant='9277e225-7f59-4964-8453-a2838a7c48cc',
  database='argo-data'
)

# chroma_client = chromadb.Client()

collection = chroma_client.get_or_create_collection("argo_data")

# PostgreSQL connection details
postgres_conn = {
    "dbname": "argo_db",
    "user": "argo_user",
    "password": "argo_pass",
    "host": "localhost",
    "port": "5432"
}

def process_csv(csv_file):
    """Embed CSV into VectorDB + Insert into PostgreSQL."""
    df = pd.read_csv(csv_file)

    csv_vector_db_process(df, csv_file)
    # csv_postgres_db_process(df, csv_file)

def csv_vector_db_process(df, csv_file):
    for idx, row in df.iterrows():
        row_text = ", ".join([f"{col}: {row[col]}" for col in df.columns])
        embedding = model.encode(row_text).tolist()

        collection.add(
            ids=[f"{os.path.basename(csv_file)}-{idx}"],
            embeddings=[embedding],
            documents=[row_text],
            metadatas=[{"file": os.path.basename(csv_file)}]
        )
    print(f"✅ {csv_file} embedded into Vector DB")

def csv_postgres_db_process(df, csv_file):
    conn = psycopg2.connect(**postgres_conn)
    cursor = conn.cursor()

    # Create table if not exists
    columns = ", ".join([f"{col} TEXT" for col in df.columns])
    cursor.execute(f"CREATE TABLE IF NOT EXISTS argo_data (id SERIAL PRIMARY KEY, {columns});")

    # Insert rows
    for _, row in df.iterrows():
        values = [str(row[col]) for col in df.columns]
        placeholders = ", ".join(["%s"] * len(values))
        cursor.execute(
            f"INSERT INTO argo_data ({', '.join(df.columns)}) VALUES ({placeholders})",
            values
        )

    conn.commit()
    cursor.close()
    conn.close()
    print(f"✅ {csv_file} inserted into PostgreSQL")


if __name__ == "__main__":
    csv_files = nc_csv.fetch_and_convert_to_csv(year="2000", month="01", limit=2)  # <- your fetch function
    for csv_file in csv_files:
        process_csv(csv_file)