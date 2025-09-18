#!/usr/bin/env python3
"""
Simple test without model loading - just test the structure
"""

import json

def test_query_structure():
    """Test query structure without loading heavy models"""
    
    print("🧪 TESTING QUERY STRUCTURE (No Model Loading)")
    print("="*60)
    
    # Simulate what the QA pipeline should return for "what is the highest salinity overall"
    mock_analysis = {
        "query_type": "Aggregate",
        "parameters": {
            "variable": "salinity",
            "date_start": "2020-01-01",
            "date_end": "2025-09-18",
            "stat_type": "max",
            "location": {
                "name": None,
                "latitude": None,
                "longitude": None
            }
        }
    }
    
    print("📋 EXPECTED JSON ANALYSIS OUTPUT:")
    print("-" * 40)
    print(json.dumps(mock_analysis, indent=2, ensure_ascii=False))
    print("-" * 40)
    
    # Test ChromaDB connection without the full pipeline
    try:
        print("\n🔍 Testing ChromaDB Connection...")
        import chromadb
        import os
        from dotenv import load_dotenv
        
        load_dotenv()
        chroma_api_key = os.getenv("CHROMA_API_KEY")
        
        if chroma_api_key:
            print("✅ ChromaDB API key found")
            client = chromadb.CloudClient(
                api_key=chroma_api_key,
                tenant='9277e225-7f59-4964-8453-a2838a7c48cc',
                database='argo-data'
            )
            print("✅ ChromaDB Cloud client created")
        else:
            print("⚠️  No ChromaDB API key - using persistent client")
            client = chromadb.PersistentClient(path="./chroma_db")
            print("✅ ChromaDB Persistent client created")
        
        collection = client.get_or_create_collection(name="argo_data")
        print("✅ Collection accessed")
        
        # Try a simple query
        try:
            count = collection.count()
            print(f"📊 Collection contains {count} documents")
            
            if count > 0:
                # Test semantic search
                results = collection.query(
                    query_texts=["highest salinity maximum salt content"],
                    n_results=3
                )
                
                print("\n🔍 SAMPLE CHROMADB RESULTS:")
                print("-" * 40)
                
                ids = results.get('ids', [[]])[0]
                distances = results.get('distances', [[]])[0]
                documents = results.get('documents', [[]])[0]
                
                print(f"Found {len(ids)} matches")
                
                for i in range(min(2, len(ids))):
                    print(f"\nMatch {i+1}:")
                    print(f"  ID: {ids[i]}")
                    print(f"  Distance: {distances[i]:.4f}")
                    doc_preview = documents[i][:150] + "..." if len(documents[i]) > 150 else documents[i]
                    print(f"  Data: {doc_preview}")
                
                print("-" * 40)
            else:
                print("⚠️  Collection is empty - no data to query")
                
        except Exception as e:
            print(f"⚠️  Could not query collection: {e}")
            
    except Exception as e:
        print(f"❌ ChromaDB connection failed: {e}")
    
    print(f"\n✅ Structure test completed!")

if __name__ == "__main__":
    test_query_structure()