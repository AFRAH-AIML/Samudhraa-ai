#!/usr/bin/env python3
"""
Test Gemini API Integration for Samudhraa AI
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from support.gemini_client import GeminiClient
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_gemini_integration():
    """Test Gemini API integration with sample queries."""
    
    print("🤖 Testing Gemini API Integration")
    print("=" * 40)
    
    try:
        # Initialize Gemini client
        client = GeminiClient()
        print("✅ Gemini client initialized successfully")
        
        # Test 1: SQL Generation
        print(f"\n🧪 Test 1: SQL Generation")
        print("-" * 30)
        
        test_queries = [
            "find temperature trends over time",
            "show me ocean data with high temperature",
            "what is the average salinity in the Arabian Sea",
            "analyze temperature patterns by month"
        ]
        
        for query in test_queries:
            print(f"\nQuery: '{query}'")
            result = client.generate_sql_query(query, {"table": "ocean_data"})
            print(f"Type: {result['query_type']}")
            print(f"SQL: {result['sql_query'][:100]}...")
        
        # Test 2: Text Summary Generation
        print(f"\n🧪 Test 2: Text Summary Generation")
        print("-" * 30)
        
        sample_data = "Found 45 records with temperature range 18.5-28.3°C, salinity 34.1-34.8, covering 3 months of data"
        summary = client.generate_text_summary(
            sample_data, 
            "find temperature trends", 
            "Trend Analysis"
        )
        print(f"Enhanced Summary: {summary}")
        
        # Test 3: Visualization Suggestion
        print(f"\n🧪 Test 3: Visualization Suggestion")
        print("-" * 30)
        
        viz_suggestion = client.suggest_visualization(
            ["year", "value", "analysis_type"],
            "find temperature trends",
            "Trend Analysis"
        )
        print(f"Chart Type: {viz_suggestion['chart_type']}")
        print(f"Title: {viz_suggestion['title']}")
        print(f"Description: {viz_suggestion['description']}")
        
        print(f"\n🎉 All Gemini tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Gemini integration test failed: {e}")
        print(f"💡 Make sure to:")
        print(f"   1. Set GEMINI_API_KEY in your .env file")
        print(f"   2. Install google-generativeai: pip install google-generativeai")
        return False

if __name__ == "__main__":
    success = test_gemini_integration()
    
    if success:
        print(f"\n✅ Gemini API integration is working!")
        print(f"🚀 Your system can now use Gemini for:")
        print(f"   - Better SQL query generation")
        print(f"   - More intelligent text summaries")
        print(f"   - Enhanced trend analysis")
        print(f"   - Smart visualization suggestions")
    else:
        print(f"\n❌ Gemini integration needs setup.")
        print(f"📝 Get your free Gemini API key from: https://makersuite.google.com/app/apikey")
