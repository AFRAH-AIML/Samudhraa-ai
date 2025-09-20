import os
import pandas as pd
from pipelines import nc_csv_pipeline as nc_csv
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
  database='samudhraa'
)

# chroma_client = chromadb.Client()

collection = chroma_client.get_or_create_collection("data_insights")

# PostgreSQL connection details
postgres_conn = {
    "dbname": "argo_db",
    "user": "postgres",  # Use postgres superuser
    "password": "Afrah#27",  # Update this to your postgres password
    "host": "localhost",
    "port": "5432"
}

def process_csv(csv_file):
    """Embed CSV into VectorDB + Insert into PostgreSQL."""
    df = pd.read_csv(csv_file)

    csv_vector_db_process(df, csv_file)
    csv_postgres_db_process(df, csv_file)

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

    try:
        # Use existing ocean_data table - no need to create table
        print(f"📊 Inserting data into existing ocean_data table...")

        # Insert rows mapping NetCDF data to ocean_data table schema
        insert_count = 0
        for _, row in df.iterrows():
            # Map NetCDF fields to ocean_data table columns
            platform_id = str(row.get('PLATFORM_NUMBER', '')) if pd.notna(row.get('PLATFORM_NUMBER')) else None
            date = row.get('JULD') if pd.notna(row.get('JULD')) else None
            temperature = float(row.get('TEMP', 0)) if pd.notna(row.get('TEMP')) else None
            salinity = float(row.get('PSAL', 0)) if pd.notna(row.get('PSAL')) else None
            latitude = float(row.get('LATITUDE', 0)) if pd.notna(row.get('LATITUDE')) else None
            longitude = float(row.get('LONGITUDE', 0)) if pd.notna(row.get('LONGITUDE')) else None
            depth = float(row.get('PRES', 0)) if pd.notna(row.get('PRES')) else None  # PRES = pressure/depth
            chlorophyll = None  # Not available in NetCDF data, set to NULL

            # Only insert if we have essential data (platform_id, date, location)
            if platform_id and date and latitude is not None and longitude is not None:
                # Try inserting without specifying ID (let sequence handle it)
                insert_sql = """
                INSERT INTO ocean_data (
                    platform_id, date, temperature, salinity, chlorophyll, 
                    latitude, longitude, depth
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s
                );
                """
                
                cursor.execute(insert_sql, (
                    platform_id, date, temperature, salinity, chlorophyll,
                    latitude, longitude, depth
                ))
                insert_count += 1

        conn.commit()
        print(f"✅ {csv_file} inserted into PostgreSQL ocean_data table - {insert_count} records")
        
    except Exception as e:
        print(f"❌ Error inserting {csv_file} into PostgreSQL: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    # Load data from multiple months for richer dataset
    csv_files = nc_csv.load_multiple_months_data(
        years=["2000"], 
        months=["01", "02", "03"], 
        limit_per_month=5
    )
    print(f"🔄 Processing {len(csv_files)} CSV files...")
    for csv_file in csv_files:
        process_csv(csv_file)


