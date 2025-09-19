#!/usr/bin/env python3
"""Test to show full text summaries"""

import requests
import json

def test_full_summary():
    FASTAPI_URL = "http://localhost:8000"
    
    # Test query that should give a good summary
    test_query = "Show me ocean data with high temperature"
    
    print(f"🧪 Testing: '{test_query}'")
    print("=" * 60)
    
    try:
        response = requests.post(
            f"{FASTAPI_URL}/query",
            json={"query": test_query, "use_sql": True},
            timeout=60  # Longer timeout for complex queries
        )
        
        if response.status_code == 200:
            result = response.json()
            
            if result["success"]:
                processed = result["results"]["processed_results"]
                
                print("📝 FULL TEXT SUMMARY:")
                print("-" * 40)
                print(processed.get("text_summary", "No summary available"))
                print("-" * 40)
                
                print(f"\n📊 SUMMARY LENGTH: {len(processed.get('text_summary', ''))} characters")
                
                print("\n🔍 RELEVANT CONTEXT:")
                print("-" * 40)
                print(processed.get("query_context", "No context available"))
                print("-" * 40)
                
                print(f"\n📈 DATA METADATA:")
                print(f"Rows: {processed.get('metadata', {}).get('row_count', 0)}")
                print(f"Columns: {processed.get('metadata', {}).get('columns', [])}")
                
            else:
                print(f"❌ Query failed: {result.get('error', 'Unknown error')}")
        else:
            print(f"❌ API Error: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ FastAPI server is not running!")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_full_summary()
