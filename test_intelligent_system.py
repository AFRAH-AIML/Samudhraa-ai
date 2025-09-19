#!/usr/bin/env python3
"""
Comprehensive Test Script for Samudhraa AI System
Tests all intelligent improvements and system components
"""

import requests
import json
import time
from datetime import datetime
import sys

# API Configuration
API_BASE_URL = "http://localhost:8000"

def test_api_health():
    """Test API health and component status"""
    print("🔍 Testing API Health...")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=10)
        if response.status_code == 200:
            health_data = response.json()
            print(f"✅ API Status: {health_data['status']}")
            
            components = health_data.get('components', {})
            for component, status in components.items():
                if "error" in status or status == "unhealthy":
                    print(f"❌ {component}: {status}")
                    return False
                else:
                    print(f"✅ {component}: {status}")
            return True
        else:
            print(f"❌ API Health Check Failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ API Connection Failed: {e}")
        return False

def test_data_statistics():
    """Test data statistics endpoint"""
    print("\n📊 Testing Data Statistics...")
    try:
        response = requests.get(f"{API_BASE_URL}/data/stats", timeout=10)
        if response.status_code == 200:
            stats = response.json()
            if "error" not in stats:
                print(f"✅ Total Records: {stats.get('total_records', 0):,}")
                print(f"✅ Unique Platforms: {stats.get('unique_platforms', 0)}")
                print(f"✅ Average Temperature: {stats.get('average_temperature', 0):.1f}°C")
                print(f"✅ Average Salinity: {stats.get('average_salinity', 0):.1f}")
                return True
            else:
                print(f"❌ Statistics Error: {stats['error']}")
                return False
        else:
            print(f"❌ Statistics Request Failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Statistics Connection Failed: {e}")
        return False

def test_query_suggestions():
    """Test query suggestions endpoint"""
    print("\n💡 Testing Query Suggestions...")
    try:
        response = requests.get(f"{API_BASE_URL}/query/suggestions", timeout=5)
        if response.status_code == 200:
            suggestions_data = response.json()
            suggestions = suggestions_data.get('suggestions', [])
            print(f"✅ Found {len(suggestions)} query suggestions")
            for i, suggestion in enumerate(suggestions[:3]):
                print(f"   {i+1}. {suggestion}")
            return True
        else:
            print(f"❌ Suggestions Request Failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Suggestions Connection Failed: {e}")
        return False

def test_intelligent_query(query_text, use_sql=True, test_name=""):
    """Test intelligent query processing"""
    print(f"\n🧠 Testing Query: '{query_text}'")
    start_time = time.time()
    
    try:
        payload = {
            "query": query_text,
            "use_sql": use_sql,
            "limit": 1000
        }
        
        response = requests.post(f"{API_BASE_URL}/query", json=payload, timeout=30)
        processing_time = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get("success"):
                print(f"✅ Query processed successfully in {processing_time:.2f}s")
                
                # Check for intelligent features
                results = result.get("results", {})
                
                # Check SQL generation
                if "sql_query" in results:
                    sql_query = results["sql_query"]
                    print(f"✅ SQL Generated: {sql_query[:100]}...")
                    
                    # Check for intelligent threshold usage
                    if "temperature > 25" in sql_query:
                        print("✅ Intelligent threshold detected (temperature > 25)")
                    elif "temperature >" in sql_query and "MAX(temperature)" not in sql_query:
                        print("✅ Intelligent threshold detected (not using impossible MAX condition)")
                
                # Check result processing
                if "processed_results" in results:
                    processed = results["processed_results"]
                    
                    if processed.get("success"):
                        summary = processed.get("text_summary", "")
                        print(f"✅ Intelligent Summary Generated: {len(summary)} characters")
                        
                        # Check for intelligent insights
                        intelligent_indicators = [
                            "upper 10% range", "lower 25% range", "warm ocean conditions",
                            "cool ocean conditions", "Arabian Sea region", "Bay of Bengal region",
                            "strong correlation", "moderate correlation", "dynamic ocean conditions",
                            "stable ocean conditions", "sufficient data points", "limited data points"
                        ]
                        
                        found_indicators = [indicator for indicator in intelligent_indicators if indicator in summary]
                        if found_indicators:
                            print(f"✅ Intelligent Insights: {', '.join(found_indicators[:3])}")
                        
                        # Check visualization
                        viz_data = processed.get("visualization_data")
                        if viz_data:
                            print(f"✅ Visualization Generated: {viz_data.get('chart_type', 'unknown')} chart")
                        
                        # Check context retrieval
                        context = processed.get("query_context", "")
                        if context:
                            print(f"✅ Context Retrieved: {len(context)} characters")
                    
                    else:
                        print(f"❌ Result Processing Failed: {processed.get('error', 'Unknown error')}")
                
                return True
            else:
                print(f"❌ Query Failed: {result.get('error', 'Unknown error')}")
                return False
        else:
            print(f"❌ Query Request Failed: {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Query Connection Failed: {e}")
        return False

def test_error_recovery():
    """Test error recovery and suggestions"""
    print("\n🛠️ Testing Error Recovery...")
    
    # Test with invalid query
    invalid_query = "Show me data from platform INVALID_PLATFORM_ID"
    result = test_intelligent_query(invalid_query, test_name="Error Recovery")
    
    if result:
        print("✅ Error recovery system working")
    else:
        print("❌ Error recovery system needs improvement")
    
    return result

def run_comprehensive_tests():
    """Run all comprehensive tests"""
    print("🌊 Samudhraa AI System - Comprehensive Test Suite")
    print("=" * 60)
    
    test_results = []
    
    # Test 1: API Health
    test_results.append(("API Health", test_api_health()))
    
    # Test 2: Data Statistics
    test_results.append(("Data Statistics", test_data_statistics()))
    
    # Test 3: Query Suggestions
    test_results.append(("Query Suggestions", test_query_suggestions()))
    
    # Test 4: Intelligent Queries
    intelligent_queries = [
        "Show me ocean data with high temperature",
        "What is the average salinity in the Arabian Sea?",
        "Find temperature trends over the last 2 years",
        "Show me data from platform 53555",
        "Compare temperature between different ocean regions"
    ]
    
    for query in intelligent_queries:
        test_results.append((f"Query: {query[:30]}...", test_intelligent_query(query)))
    
    # Test 5: Error Recovery
    test_results.append(("Error Recovery", test_error_recovery()))
    
    # Test 6: Semantic Search (non-SQL)
    test_results.append(("Semantic Search", test_intelligent_query("Tell me about ocean temperature patterns", use_sql=False)))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n🎯 Overall Score: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("🎉 All tests passed! System is working perfectly!")
    elif passed >= total * 0.8:
        print("✅ Most tests passed! System is working well with minor issues.")
    else:
        print("⚠️ Several tests failed. System needs attention.")
    
    return passed == total

def main():
    """Main test function"""
    print("Starting comprehensive system tests...")
    print("Make sure the FastAPI server is running on localhost:8000")
    print("Run: python main.py")
    print()
    
    # Check if API is running
    if not test_api_health():
        print("\n❌ Cannot run tests - API is not running!")
        print("Please start the FastAPI server first:")
        print("  cd Samudhraa-AI-backend")
        print("  python main.py")
        sys.exit(1)
    
    # Run comprehensive tests
    success = run_comprehensive_tests()
    
    if success:
        print("\n🚀 System is ready for production use!")
        print("You can now:")
        print("  1. Use the Streamlit UI: streamlit run streamlit_ui.py")
        print("  2. Use the FastAPI endpoints directly")
        print("  3. Integrate with your applications")
    else:
        print("\n🔧 System needs fixes before production use.")
        sys.exit(1)

if __name__ == "__main__":
    main()
