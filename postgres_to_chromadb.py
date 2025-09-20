#!/usr/bin/env python3
"""
Process embeddings from existing PostgreSQL data into new ChromaDB collection
This script reads your existing 1000 PostgreSQL records and creates embeddings for ChromaDB
"""

import os
import pandas as pd
import psycopg2
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

# Initialize ChromaDB
chroma_api_key = os.getenv("CHROMA_API_KEY")
import chromadb
  
client = chromadb.CloudClient(
  api_key='ck-k6jTRk6H8vhT4r2XV5KqtdTmupS5XDD7jbTjgctwcc5',
  tenant='9277e225-7f59-4964-8453-a2838a7c48cc',
  database='samudhraa'
)

# Load embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# PostgreSQL connection details
postgres_conn = {
    "dbname": "argo_db",
    "user": "postgres",
    "password": "Afrah#27",
    "host": "localhost",
    "port": "5432"
}

def create_text_representation(row):
    """Create a text representation of the ocean data row for embedding"""
    text_parts = []
    
    # Add basic data
    if pd.notna(row.get('platform_id')):
        text_parts.append(f"Platform: {row['platform_id']}")
    
    if pd.notna(row.get('date')):
        text_parts.append(f"Date: {row['date']}")
    
    if pd.notna(row.get('temperature')):
        text_parts.append(f"Temperature: {row['temperature']:.2f}°C")
    
    if pd.notna(row.get('salinity')):
        text_parts.append(f"Salinity: {row['salinity']:.2f}")
    
    if pd.notna(row.get('latitude')) and pd.notna(row.get('longitude')):
        text_parts.append(f"Location: {row['latitude']:.2f}°N, {row['longitude']:.2f}°E")
    
    if pd.notna(row.get('depth')):
        text_parts.append(f"Depth: {row['depth']:.1f}m")
    
    # Only add chlorophyll if the column exists
    if 'chlorophyll' in row and pd.notna(row.get('chlorophyll')):
        text_parts.append(f"Chlorophyll: {row['chlorophyll']:.3f}")
    
    return ", ".join(text_parts)

def process_postgres_to_chromadb():
    """Read PostgreSQL data and create embeddings for ChromaDB"""
    print("🌊 Processing PostgreSQL data to ChromaDB embeddings")
    print("=" * 60)
    
    try:
        # Connect to PostgreSQL
        print("📊 Connecting to PostgreSQL...")
        conn = psycopg2.connect(**postgres_conn)
        cursor = conn.cursor()
        
        # Get all data from ocean_data table
        print("📥 Fetching data from PostgreSQL...")
        cursor.execute("SELECT * FROM ocean_data ORDER BY id")
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        
        # Convert to DataFrame
        df = pd.DataFrame(rows, columns=columns)
        print(f"✅ Retrieved {len(df)} records from PostgreSQL")
        
        # Close PostgreSQL connection
        cursor.close()
        conn.close()
        
        # Delete existing collection if it exists
        try:
            client.delete_collection("data_insights")
            print("🗑️  Deleted existing collection")
        except Exception as e:
            print(f"ℹ️  No existing collection to delete: {e}")
        
        # Create new collection
        collection = client.create_collection("data_insights")
        print("✅ Created new ChromaDB collection: data_insights")
        
        # Process each row and create embeddings
        print(f"\n🔄 Processing {len(df)} records into embeddings...")
        print("=" * 60)
        
        processed_count = 0
        failed_count = 0
        
        for idx, row in df.iterrows():
            try:
                # Create text representation
                text_representation = create_text_representation(row)
                
                # Generate embedding
                embedding = model.encode(text_representation).tolist()
                
                # Create metadata
                metadata = {
                    "id": int(row['id']),
                    "platform_id": str(row['platform_id']) if pd.notna(row['platform_id']) else None,
                    "date": str(row['date']) if pd.notna(row['date']) else None,
                    "temperature": float(row['temperature']) if pd.notna(row['temperature']) else None,
                    "salinity": float(row['salinity']) if pd.notna(row['salinity']) else None,
                    "latitude": float(row['latitude']) if pd.notna(row['latitude']) else None,
                    "longitude": float(row['longitude']) if pd.notna(row['longitude']) else None,
                    "depth": float(row['depth']) if pd.notna(row['depth']) else None
                }
                
                # Only add chlorophyll if the column exists
                if 'chlorophyll' in row:
                    metadata["chlorophyll"] = float(row['chlorophyll']) if pd.notna(row['chlorophyll']) else None
                
                # Add to ChromaDB collection
                collection.add(
                    ids=[f"record_{int(row['id'])}"],
                    embeddings=[embedding],
                    documents=[text_representation],
                    metadatas=[metadata]
                )
                
                processed_count += 1
                
                # Progress update every 100 records
                if processed_count % 100 == 0:
                    print(f"📊 Progress: {processed_count}/{len(df)} records processed")
                    
            except Exception as e:
                print(f"❌ Failed to process record {row['id']}: {e}")
                failed_count += 1
                continue
        
        print("\n" + "=" * 60)
        print("🎉 EMBEDDING PROCESSING COMPLETE!")
        print(f"✅ Successfully processed: {processed_count} records")
        print(f"❌ Failed to process: {failed_count} records")
        print(f"📊 Total records attempted: {len(df)}")
        
        # Check final collection count
        final_count = collection.count()
        print(f"📈 Final ChromaDB collection size: {final_count} documents")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in processing: {e}")
        return False

if __name__ == "__main__":
    print("🚀 PostgreSQL to ChromaDB Embedding Pipeline")
    print("This will read your existing PostgreSQL data and create embeddings for ChromaDB")
    print()
    
    # Confirm before starting
    response = input("Do you want to start the embedding processing? (y/n): ")
    if response.lower() != 'y':
        print("❌ Processing cancelled")
        exit(0)
    
    # Run the processing
    success = process_postgres_to_chromadb()
    
    if success:
        print("\n🎉 All done! Your ChromaDB collection is now populated with embeddings from PostgreSQL data.")
        print("You can now run your main application to query the data.")
    else:
        print("\n❌ Processing encountered errors. Please check the logs above.")
