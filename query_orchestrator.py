#!/usr/bin/env python3
"""
Unified Query Orchestrator for Samudhraa-AI-backend
Coordinates the entire query processing pipeline
"""

import json
from datetime import datetime
from pprint import pprint
try:
    import pipelines.qa_pipeline as qa_pipeline
    import pipelines.query_handler_pipeline as query_handler
    import pipelines.sql_query_generator_pipeline as sql_gen
    from pipelines.sql_execution_pipeline import SQLExecutionPipeline
    from pipelines.result_processing_pipeline import ResultProcessingPipeline
    PIPELINES_LOADED = True
except Exception as e:
    print(f"⚠️  Warning: Could not load all pipelines: {e}")
    PIPELINES_LOADED = False

class QueryOrchestrator:
    def __init__(self):
        """Initialize the orchestrator"""
        print("🌊 Initializing Samudhraa Query Orchestrator...")
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        print(f"📋 Session ID: {self.session_id}")
        
        if PIPELINES_LOADED:
            # Initialize new pipelines
            print("🔧 Initializing SQL execution pipeline...")
            self.sql_execution_pipeline = SQLExecutionPipeline()
            print("🔧 Initializing result processing pipeline...")
            self.result_processing_pipeline = ResultProcessingPipeline()
            print("✅ All pipelines initialized successfully!")
        else:
            print("⚠️  Warning: Some pipelines failed to load. Functionality may be limited.")
            print("   Make sure you have installed all requirements and have HuggingFace access.")
    
    def process_query(self, user_query: str, use_sql=False):
        """
        Main orchestration method that processes a user query end-to-end
        
        Args:
            user_query: Natural language query from user
            use_sql: If True, use SQL generation pipeline, else use semantic search
        """
        print("="*80)
        print(f"🎯 PROCESSING QUERY: '{user_query}'")
        print("="*80)
        
        # Step 1: Query Analysis
        print("\n📊 STEP 1: Query Analysis & Classification")
        print("-" * 50)
        
        try:
            if not PIPELINES_LOADED:
                print("❌ Pipelines not loaded - cannot process query")
                return None
                
            if use_sql:
                query_analysis = sql_gen.generate_query_from_natural_language(user_query)
                print("🔍 Using SQL Generation Pipeline")
            else:
                query_analysis = qa_pipeline.classify_and_extract(user_query)
                print("🔍 Using Semantic Analysis Pipeline")
            
            if query_analysis:
                print("✅ Query analysis successful!")
                print("\n📋 PARSED QUERY STRUCTURE:")
                print(json.dumps(query_analysis, indent=2, ensure_ascii=False))
            else:
                print("❌ Query analysis failed!")
                return None
                
        except Exception as e:
            print(f"❌ Error in query analysis: {e}")
            return None
        
        # Step 2: Query Execution
        print(f"\n🚀 STEP 2: Query Execution")
        print("-" * 50)
        
        try:
            if use_sql:
                results = self._execute_sql_query(query_analysis)
            else:
                results = self._execute_semantic_query(query_analysis)
            
            if results:
                print("✅ Query execution successful!")
            else:
                print("❌ Query execution failed!")
                return None
                
        except Exception as e:
            print(f"❌ Error in query execution: {e}")
            return None
        
        # Step 3: Result Processing (for SQL queries)
        if use_sql and results and results.get('success'):
            print(f"\n🔄 STEP 3: Result Processing")
            print("-" * 50)
            processed_results = self._process_sql_results(results, user_query)
            if processed_results:
                print("✅ Result processing successful!")
                results['processed_results'] = processed_results
        
        # Step 4: Results Display
        print(f"\n📈 STEP 4: Results")
        print("-" * 50)
        self._display_results(results, user_query)
        
        return {
            "query": user_query,
            "analysis": query_analysis,
            "results": results,
            "session_id": self.session_id
        }
    
    def _execute_semantic_query(self, query_analysis):
        """Execute query using semantic search pipeline"""
        print("🔍 Executing semantic search...")
        
        try:
            # Handle both single query and multi-query formats
            if "queries" in query_analysis:
                # Multi-query format
                results = query_handler.dispatch_queries(query_analysis)
            else:
                # Single query format - wrap it
                wrapped_query = {"queries": [query_analysis]}
                results = query_handler.dispatch_queries(wrapped_query)
            
            return results
            
        except Exception as e:
            print(f"❌ Semantic search error: {e}")
            return None
    
    def _execute_sql_query(self, query_analysis):
        """Execute query using SQL generation and execution pipeline"""
        print("🗄️ Executing SQL query...")
        
        try:
            # Extract SQL query from analysis
            sql_query = query_analysis.get("sql_query", "")
            if not sql_query:
                print("❌ No SQL query found in analysis")
                return None
            
            print(f"📝 Generated SQL: {sql_query}")
            
            # Execute SQL query
            sql_result = self.sql_execution_pipeline.execute_query(sql_query)
            
            if not sql_result['success']:
                print(f"❌ SQL execution failed: {sql_result['error']}")
                return {
                    "success": False,
                    "error": sql_result['error'],
                    "sql_query": sql_query
                }
            
            print(f"✅ SQL executed successfully - {sql_result['row_count']} rows returned")
            
            return {
                "success": True,
                "sql_query": sql_query,
                "sql_result": sql_result,
                "query_type": query_analysis.get("query_type", ""),
                "parameters": query_analysis.get("parameters", {})
            }
            
        except Exception as e:
            print(f"❌ Error executing SQL query: {e}")
            return {
                "success": False,
                "error": str(e),
                "sql_query": query_analysis.get("sql_query", "")
            }
    
    def _process_sql_results(self, sql_results, user_query):
        """Process SQL results using the result processing pipeline"""
        try:
            print("🔄 Processing SQL results...")
            
            # Extract SQL result from the execution results
            sql_result = sql_results.get('sql_result')
            if not sql_result:
                print("❌ No SQL result found to process")
                return None
            
            # Process the result
            processed_result = self.result_processing_pipeline.process_query_result(
                sql_result, user_query
            )
            
            if processed_result['success']:
                print(f"✅ Generated text summary: {len(processed_result['text_summary'])} characters")
                if processed_result['visualization_data']:
                    print(f"✅ Generated visualization: {processed_result['visualization_data']['chart_type']} chart")
                print(f"✅ Retrieved context: {len(processed_result['query_context'])} characters")
            
            return processed_result
            
        except Exception as e:
            print(f"❌ Error processing SQL results: {e}")
            return None
    
    def _display_results(self, results, original_query):
        """Display results in a formatted way"""
        print(f"🎯 Query: '{original_query}'")
        print(f"📊 Results Type: {type(results).__name__}")
        
        if isinstance(results, list):
            print(f"📈 Found {len(results)} result sets")
            
            for i, result_set in enumerate(results, 1):
                print(f"\n🔸 Result Set {i}:")
                print(f"   Query Type: {result_set.get('query_type', 'Unknown')}")
                
                # Display ChromaDB results if available
                if 'result' in result_set and isinstance(result_set['result'], dict):
                    chroma_result = result_set['result']
                    
                    if 'ids' in chroma_result:
                        ids = chroma_result.get('ids', [[]])[0] if chroma_result.get('ids') else []
                        distances = chroma_result.get('distances', [[]])[0] if chroma_result.get('distances') else []
                        documents = chroma_result.get('documents', [[]])[0] if chroma_result.get('documents') else []
                        
                        print(f"   📋 ChromaDB Results: {len(ids)} matches found")
                        
                        if ids:
                            print(f"\n   🔍 TOP MATCHES:")
                            for j in range(min(3, len(ids))):  # Show top 3 matches
                                print(f"      Match {j+1}:")
                                print(f"        ID: {ids[j]}")
                                if j < len(distances):
                                    print(f"        Distance: {distances[j]:.4f}")
                                if j < len(documents):
                                    doc_preview = documents[j][:200] + "..." if len(documents[j]) > 200 else documents[j]
                                    print(f"        Data: {doc_preview}")
                        else:
                            print("   ⚠️  No matching documents found")
                    else:
                        print("   ⚠️  Unexpected result format")
                        pprint(chroma_result)
        
        elif isinstance(results, dict):
            print("📋 Single Result:")
            
            # Handle SQL results with processed data
            if "sql_query" in results and "processed_results" in results:
                processed = results['processed_results']
                print(f"   SQL: {results['sql_query']}")
                
                if processed['success']:
                    print(f"\n📝 TEXT SUMMARY:")
                    print(f"   {processed['text_summary']}")
                    
                    if processed['visualization_data']:
                        viz = processed['visualization_data']
                        print(f"\n📊 VISUALIZATION:")
                        print(f"   Chart Type: {viz['chart_type']}")
                        print(f"   Title: {viz['title']}")
                        print(f"   Data Points: {len(viz['data'])}")
                        print(f"   Description: {viz['description']}")
                    
                    if processed['query_context']:
                        print(f"\n🔍 RELEVANT CONTEXT:")
                        print(f"   {processed['query_context']}")
                    
                    print(f"\n📈 DATA METADATA:")
                    metadata = processed['metadata']
                    print(f"   Rows: {metadata['row_count']}")
                    print(f"   Columns: {', '.join(metadata['columns'])}")
                else:
                    print(f"   ❌ Processing failed: {processed.get('error', 'Unknown error')}")
            
            elif "sql_query" in results:
                print(f"   SQL: {results['sql_query']}")
                if results.get('success') == False:
                    print(f"   ❌ Error: {results.get('error', 'Unknown error')}")
            else:
                pprint(results)
        
        else:
            print("📋 Raw Results:")
            pprint(results)

def main():
    """Main function for testing the orchestrator"""
    orchestrator = QueryOrchestrator()
    
    # Test query
    test_query = "show temperature trend in Arabian Sea over last 2 years and find max salinity in Bay of Bengal during 2024"
    
    print(f"\n🧪 TESTING WITH QUERY: '{test_query}'")
    print("="*80)
    
    # Test with semantic search
    print("\n🔍 Testing Semantic Search Pipeline:")
    result = orchestrator.process_query(test_query, use_sql=False)
    
    print("\n" + "="*80)
    
    # Test with SQL generation
    print("\n🗄️ Testing SQL Generation Pipeline:")
    result_sql = orchestrator.process_query(test_query, use_sql=True)
    
    print(f"\n🎉 Testing complete!")

if __name__ == "__main__":
    main()


