#!/usr/bin/env python3
"""
Advanced RAG System with Powerful Local Models
Uses Mistral, Gemma, or Phi-3 for intelligent oceanographic analysis
"""

import os
import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd
import psycopg2
from sqlalchemy import create_engine, text
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from sentence_transformers import SentenceTransformer
import chromadb
from dotenv import load_dotenv
import torch

load_dotenv()

class AdvancedLocalRAG:
    """Advanced RAG system with powerful local models"""
    
    def __init__(self):
        self.setup_advanced_model()
        self.setup_retrievers()
        self.setup_database()
        self.available_platforms = None
        self.model_name = None
    
    def setup_advanced_model(self):
        """Setup advanced local model"""
        print("🚀 Loading advanced local model...")
        
        # Try different models in order of preference
        models_to_try = [
            "microsoft/Phi-3-mini-4k-instruct",  # 3.8B parameters, very efficient
            "mistralai/Mistral-7B-Instruct-v0.1",  # 7B parameters, excellent performance
            "google/gemma-2b-it",  # 2B parameters, very fast
            "microsoft/DialoGPT-medium"  # Fallback
        ]
        
        for model_id in models_to_try:
            try:
                print(f"📦 Attempting to load {model_id}...")
                
                # Load tokenizer
                tokenizer = AutoTokenizer.from_pretrained(model_id)
                
                # Add padding token if not present
                if tokenizer.pad_token is None:
                    tokenizer.pad_token = tokenizer.eos_token
                
                # Load model with optimizations
                model = AutoModelForCausalLM.from_pretrained(
                    model_id,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    device_map="auto" if torch.cuda.is_available() else None,
                    low_cpu_mem_usage=True,
                    trust_remote_code=True
                )
                
                # Create pipeline with fixed configuration
                self.text_generator = pipeline(
                    "text-generation",
                    model=model,
                    tokenizer=tokenizer,
                    max_new_tokens=512,
                    temperature=0.3,
                    do_sample=True,
                    top_p=0.9,
                    repetition_penalty=1.1,
                    pad_token_id=tokenizer.eos_token_id,
                    return_full_text=False,  # This fixes the DynamicCache issue
                    clean_up_tokenization_spaces=True
                )
                
                # Load embeddings
                self.embeddings = SentenceTransformer("all-MiniLM-L6-v2")
                
                self.model_name = model_id
                print(f"✅ Successfully loaded {model_id}")
                print(f"🎮 Device: {'CUDA' if torch.cuda.is_available() else 'CPU'}")
                return
                
            except Exception as e:
                print(f"❌ Failed to load {model_id}: {e}")
                continue
        
        print("⚠️  All advanced models failed, using basic fallback")
        self.text_generator = None
        self.embeddings = SentenceTransformer("all-MiniLM-L6-v2")
    
    def setup_retrievers(self):
        """Setup ChromaDB retriever"""
        try:
            chroma_api_key = os.getenv("CHROMA_API_KEY")
            if not chroma_api_key:
                print("⚠️  CHROMA_API_KEY not found in environment variables")
                self.collection = None
                return
                
            self.chroma_client = chromadb.CloudClient(
                api_key=chroma_api_key,
                tenant=os.getenv("CHROMA_TENANT", '9277e225-7f59-4964-8453-a2838a7c48cc'),
                database=os.getenv("CHROMA_DATABASE", 'samudhraa')
            )
            
            self.collection = self.chroma_client.get_collection("data_insights")
            print("✅ ChromaDB connected")
            
        except Exception as e:
            print(f"❌ ChromaDB connection failed: {e}")
            self.collection = None
    
    def setup_database(self):
        """Setup PostgreSQL connection"""
        db_config = {
            "dbname": os.getenv("DB_NAME", "argo_db"),
            "user": os.getenv("DB_USER", "postgres"),
            "password": os.getenv("DB_PASSWORD", "Afrah#27"),
            "host": os.getenv("DB_HOST", "localhost"),
            "port": os.getenv("DB_PORT", "5432")
        }
        
        try:
            self.engine = create_engine(
                f"postgresql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['dbname']}"
            )
            print("✅ PostgreSQL connected")
        except Exception as e:
            print(f"❌ PostgreSQL connection failed: {e}")
            self.engine = None
    
    def get_available_platforms(self) -> List[str]:
        """Dynamically get available platforms from database"""
        if not self.engine:
            return []
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT DISTINCT platform_id FROM ocean_data LIMIT 20"))
                platforms = []
                for row in result.fetchall():
                    platform_id = str(row[0]).strip()
                    if platform_id.startswith("b'") and platform_id.endswith("'"):
                        platform_id = platform_id[2:-1].strip()
                    platforms.append(platform_id)
                return platforms
        except Exception as e:
            print(f"Failed to get platforms: {e}")
            return []
    
    def retrieve_documents(self, query: str, k: int = 5) -> List[Dict]:
        """Retrieve relevant documents"""
        if not self.collection:
            return []
        
        try:
            query_embedding = self.embeddings.encode(query).tolist()
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k
            )
            
            documents = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    documents.append({
                        "content": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "score": results['distances'][0][i] if results['distances'] else 0.0
                    })
            
            return documents
            
        except Exception as e:
            print(f"Document retrieval failed: {e}")
            return []
    
    def generate_advanced_sql(self, query: str) -> Optional[str]:
        """Generate advanced SQL query using intelligent analysis"""
        
        # Advanced prompt for SQL generation
        sql_prompt = f"""You are an expert oceanographic database analyst. Generate precise PostgreSQL queries for oceanographic data analysis.

USER QUERY: "{query}"

DATABASE SCHEMA:
Table: ocean_data
- id (integer, primary key)
- platform_id (varchar) - Argo float identifier
- date (date) - measurement date  
- temperature (float) - temperature in Celsius
- salinity (float) - salinity value
- latitude (float) - latitude coordinate
- longitude (float) - longitude coordinate
- depth (float) - depth in meters

GEOGRAPHIC REGIONS (±2° ranges):
- Arabian Sea: lat 13-17, lon 63-67
- Bay of Bengal: lat 13-17, lon 88-92
- Indian Ocean: lat -22 to -18, lon 78-82
- Pacific Ocean: lat -2 to 2, lon -162 to -158
- Atlantic Ocean: lat 23-27, lon -32 to -28
- Mediterranean Sea: lat 33-37, lon 16-20

QUERY EXAMPLES:
- "average temperature in Arabian Sea" → SELECT AVG(temperature) FROM ocean_data WHERE latitude BETWEEN 13 AND 17 AND longitude BETWEEN 63 AND 67;
- "platform 53546" → SELECT * FROM ocean_data WHERE platform_id = '53546';
- "temperature trends" → SELECT date, AVG(temperature) FROM ocean_data GROUP BY date ORDER BY date;
- "high temperature data" → SELECT * FROM ocean_data WHERE temperature > 25 ORDER BY temperature DESC LIMIT 100;

CRITICAL RULES:
1. Use proper geographic coordinates for regions
2. Use reasonable thresholds for "high/low" values (temperature > 25, salinity < 34)
3. Platform IDs are strings without quotes in WHERE clauses
4. Use proper date filtering with BETWEEN
5. Return ONLY the SQL query, no explanations

SQL QUERY:"""
        
        try:
            if self.text_generator:
                response = self.text_generator(
                    sql_prompt, 
                    max_new_tokens=200, 
                    do_sample=True, 
                    temperature=0.2,
                    top_p=0.9,
                    repetition_penalty=1.1
                )
                
                # Extract the generated text correctly
                if isinstance(response, list) and len(response) > 0:
                    sql_query = response[0]["generated_text"].strip()
                else:
                    sql_query = str(response).strip()
                
                # Clean up the SQL query
                sql_query = sql_query.split('\n')[0].strip()
                if sql_query.endswith(';'):
                    sql_query = sql_query[:-1]
                
                return sql_query
            else:
                return None
                
        except Exception as e:
            print(f"SQL generation failed: {e}")
            return None
    
    def execute_sql(self, sql_query: str) -> Dict[str, Any]:
        """Execute SQL query"""
        if not self.engine:
            return {"success": False, "error": "Database not connected"}
            
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(sql_query))
                rows = result.fetchall()
                columns = result.keys()
                
                data = [dict(zip(columns, row)) for row in rows]
                
                return {
                    "success": True,
                    "data": data,
                    "row_count": len(data),
                    "columns": list(columns),
                    "query": sql_query
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "query": sql_query
            }
    
    def analyze_retrieved_data(self, docs: List[Dict]) -> Dict[str, Any]:
        """Advanced data analysis"""
        if not docs:
            return {}
        
        analysis = {
            "platforms": set(),
            "temperature_range": {"min": float('inf'), "max": float('-inf')},
            "salinity_range": {"min": float('inf'), "max": float('-inf')},
            "locations": [],
            "date_range": {"min": None, "max": None},
            "depths": [],
            "statistics": {}
        }
        
        temperatures = []
        salinities = []
        
        for doc in docs:
            metadata = doc.get('metadata', {})
            
            # Extract platform
            if 'platform_id' in metadata:
                analysis["platforms"].add(str(metadata['platform_id']))
            
            # Extract temperature
            if 'temperature' in metadata:
                temp = float(metadata['temperature'])
                temperatures.append(temp)
                analysis["temperature_range"]["min"] = min(analysis["temperature_range"]["min"], temp)
                analysis["temperature_range"]["max"] = max(analysis["temperature_range"]["max"], temp)
            
            # Extract salinity
            if 'salinity' in metadata:
                sal = float(metadata['salinity'])
                salinities.append(sal)
                analysis["salinity_range"]["min"] = min(analysis["salinity_range"]["min"], sal)
                analysis["salinity_range"]["max"] = max(analysis["salinity_range"]["max"], sal)
            
            # Extract locations
            if 'latitude' in metadata and 'longitude' in metadata:
                analysis["locations"].append({
                    "lat": metadata['latitude'],
                    "lon": metadata['longitude']
                })
            
            # Extract dates
            if 'date' in metadata:
                date_str = metadata['date']
                if analysis["date_range"]["min"] is None or date_str < analysis["date_range"]["min"]:
                    analysis["date_range"]["min"] = date_str
                if analysis["date_range"]["max"] is None or date_str > analysis["date_range"]["max"]:
                    analysis["date_range"]["max"] = date_str
            
            # Extract depths
            if 'depth' in metadata:
                analysis["depths"].append(float(metadata['depth']))
        
        # Calculate statistics
        if temperatures:
            analysis["statistics"]["avg_temperature"] = sum(temperatures) / len(temperatures)
            analysis["statistics"]["temp_std"] = (sum((t - analysis["statistics"]["avg_temperature"])**2 for t in temperatures) / len(temperatures))**0.5
        
        if salinities:
            analysis["statistics"]["avg_salinity"] = sum(salinities) / len(salinities)
            analysis["statistics"]["sal_std"] = (sum((s - analysis["statistics"]["avg_salinity"])**2 for s in salinities) / len(salinities))**0.5
        
        # Convert sets to lists
        analysis["platforms"] = list(analysis["platforms"])
        
        return analysis
    
    def classify_query_type(self, query: str) -> str:
        """Classify query type to determine response format"""
        
        # Keywords that indicate analytical/visualization queries
        analytical_keywords = [
            "show", "plot", "graph", "chart", "visualize", "display", "trend", "trends",
            "pattern", "patterns", "distribution", "compare", "comparison", "analyze",
            "analysis", "correlation", "relationship", "over time", "by date", "by depth",
            "by location", "scatter", "line", "bar", "histogram", "map", "heatmap"
        ]
        
        # Keywords that indicate statistical queries
        statistical_keywords = [
            "average", "mean", "maximum", "minimum", "max", "min", "total", "sum",
            "count", "range", "standard deviation", "variance", "median", "percentile"
        ]
        
        query_lower = query.lower()
        
        # Check for analytical/visualization intent
        if any(keyword in query_lower for keyword in analytical_keywords):
            return "analytical"
        
        # Check for statistical intent
        if any(keyword in query_lower for keyword in statistical_keywords):
            return "statistical"
        
        # Check for comparison queries
        if "compare" in query_lower or "vs" in query_lower or "versus" in query_lower:
            return "comparison"
        
        # Default to textual for general questions
        return "textual"
    
    def extract_data_points(self, docs: List[Dict], query_type: str) -> Dict[str, Any]:
        """Extract data points for visualization based on query type"""
        
        if not docs:
            return {"data_points": [], "metadata": {}}
        
        data_points = []
        metadata = {
            "total_records": len(docs),
            "platforms": set(),
            "date_range": {"min": None, "max": None},
            "variables": set()
        }
        
        for doc in docs:
            doc_metadata = doc.get('metadata', {})
            
            # Extract basic info
            if 'platform_id' in doc_metadata:
                metadata["platforms"].add(str(doc_metadata['platform_id']))
            
            if 'date' in doc_metadata:
                date_str = doc_metadata['date']
                if metadata["date_range"]["min"] is None or date_str < metadata["date_range"]["min"]:
                    metadata["date_range"]["min"] = date_str
                if metadata["date_range"]["max"] is None or date_str > metadata["date_range"]["max"]:
                    metadata["date_range"]["max"] = date_str
            
            # Create data point based on query type
            data_point = {
                "id": doc_metadata.get('id', len(data_points)),
                "platform_id": str(doc_metadata.get('platform_id', '')).strip(),
                "date": doc_metadata.get('date'),
                "latitude": doc_metadata.get('latitude'),
                "longitude": doc_metadata.get('longitude'),
                "depth": doc_metadata.get('depth'),
                "temperature": doc_metadata.get('temperature'),
                "salinity": doc_metadata.get('salinity'),
                "score": doc.get('score', 0.0)
            }
            
            # Add variables to metadata
            if data_point["temperature"] is not None:
                metadata["variables"].add("temperature")
            if data_point["salinity"] is not None:
                metadata["variables"].add("salinity")
            
            data_points.append(data_point)
        
        # Convert sets to lists
        metadata["platforms"] = list(metadata["platforms"])
        metadata["variables"] = list(metadata["variables"])
        
        return {
            "data_points": data_points,
            "metadata": metadata
        }
    
    def determine_graph_type(self, query: str, data_points: List[Dict]) -> str:
        """Determine the most appropriate graph type based on query and data"""
        
        query_lower = query.lower()
        
        # Time-based queries
        if any(word in query_lower for word in ["trend", "over time", "by date", "temporal"]):
            return "line"
        
        # Distribution queries
        if any(word in query_lower for word in ["distribution", "histogram", "frequency"]):
            return "histogram"
        
        # Correlation queries
        if any(word in query_lower for word in ["correlation", "relationship", "scatter"]):
            return "scatter"
        
        # Geographic queries
        if any(word in query_lower for word in ["map", "location", "geographic", "spatial"]):
            return "map"
        
        # Comparison queries
        if any(word in query_lower for word in ["compare", "comparison", "vs", "versus"]):
            return "bar"
        
        # Default based on data characteristics
        if len(data_points) > 50:
            return "scatter"
        elif len(data_points) > 20:
            return "line"
        else:
            return "bar"
    
    def generate_json_response(self, query: str, docs: List[Dict], sql_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate structured JSON response for analytical queries"""
        
        # Extract data points
        data_extraction = self.extract_data_points(docs, "analytical")
        data_points = data_extraction["data_points"]
        metadata = data_extraction["metadata"]
        
        # Determine graph type
        graph_type = self.determine_graph_type(query, data_points)
        
        # Determine axes based on query
        query_lower = query.lower()
        
        # Default axes
        x_axis = "date"
        y_axis = "temperature"
        
        # Customize based on query
        if "salinity" in query_lower and "temperature" not in query_lower:
            y_axis = "salinity"
        elif "depth" in query_lower:
            x_axis = "depth"
            y_axis = "temperature" if "temperature" in query_lower else "salinity"
        elif "latitude" in query_lower or "longitude" in query_lower:
            x_axis = "latitude"
            y_axis = "longitude"
        
        # Create structured response
        json_response = {
            "query_type": "analytical",
            "response_format": "json",
            "graph_type": graph_type,
            "x_axis": x_axis,
            "y_axis": y_axis,
            "data_points": data_points,
            "metadata": {
                "total_records": metadata["total_records"],
                "platforms": metadata["platforms"],
                "date_range": metadata["date_range"],
                "variables": metadata["variables"],
                "query": query
            },
            "visualization_config": {
                "title": f"Oceanographic Analysis: {query}",
                "x_label": x_axis.replace("_", " ").title(),
                "y_label": y_axis.replace("_", " ").title(),
                "color_by": "platform_id" if len(metadata["platforms"]) > 1 else None
            }
        }
        
        return json_response
    
    def generate_intelligent_response(self, query: str, docs: List[Dict], sql_results: Dict[str, Any]) -> str:
        """Generate highly intelligent response using advanced model"""
        
        # Analyze the retrieved data
        data_analysis = self.analyze_retrieved_data(docs)
        
        # Build comprehensive context
        context_parts = []
        
        if data_analysis.get("platforms"):
            platforms = data_analysis["platforms"][:5]
            context_parts.append(f"Data from {len(platforms)} platforms: {', '.join(platforms)}")
        
        if data_analysis.get("temperature_range")["min"] != float('inf'):
            temp_range = data_analysis["temperature_range"]
            context_parts.append(f"Temperature range: {temp_range['min']:.2f}°C to {temp_range['max']:.2f}°C")
        
        if data_analysis.get("salinity_range")["min"] != float('inf'):
            sal_range = data_analysis["salinity_range"]
            context_parts.append(f"Salinity range: {sal_range['min']:.3f} to {sal_range['max']:.3f}")
        
        if data_analysis.get("statistics"):
            stats = data_analysis["statistics"]
            if "avg_temperature" in stats:
                context_parts.append(f"Average temperature: {stats['avg_temperature']:.2f}°C")
            if "avg_salinity" in stats:
                context_parts.append(f"Average salinity: {stats['avg_salinity']:.3f}")
        
        if data_analysis.get("locations"):
            context_parts.append(f"Geographic coverage: {len(data_analysis['locations'])} locations")
        
        if data_analysis.get("date_range")["min"]:
            date_range = data_analysis["date_range"]
            context_parts.append(f"Time period: {date_range['min']} to {date_range['max']}")
        
        if sql_results and sql_results.get("success"):
            context_parts.append(f"Database query returned {sql_results['row_count']} records")
        
        context_summary = ". ".join(context_parts)
        
        # Advanced prompt for intelligent response
        response_prompt = f"""You are Samudhraa, an advanced AI oceanographic analyst with deep expertise in marine science. Provide a comprehensive, scientifically accurate response.

USER QUERY: "{query}"

OCEANOGRAPHIC DATA ANALYSIS:
{context_summary}

DETAILED DATA INSIGHTS:
- Retrieved {len(docs)} oceanographic records
- Temperature measurements: {len([d for d in docs if 'temperature' in d.get('metadata', {})])} records
- Salinity measurements: {len([d for d in docs if 'salinity' in d.get('metadata', {})])} records
- Geographic distribution: {len(data_analysis.get('locations', []))} measurement points
- Depth profiles: {len(data_analysis.get('depths', []))} depth measurements

SCIENTIFIC ANALYSIS REQUIREMENTS:
1. Provide specific numerical insights from the actual data
2. Explain oceanographic significance of the measurements
3. Discuss spatial and temporal patterns observed
4. Relate findings to oceanographic processes (thermocline, halocline, circulation)
5. Mention data quality and coverage limitations
6. Suggest implications for oceanographic understanding

RESPONSE GUIDELINES:
- Use precise scientific terminology
- Include specific values and ranges from the data
- Explain the oceanographic significance
- Be comprehensive but accessible
- Highlight key findings and patterns

SCIENTIFIC RESPONSE:"""
        
        try:
            if self.text_generator:
                response = self.text_generator(
                    response_prompt, 
                    max_new_tokens=400, 
                    do_sample=True, 
                    temperature=0.3,
                    top_p=0.9,
                    repetition_penalty=1.2
                )
                
                # Extract the generated text correctly
                if isinstance(response, list) and len(response) > 0:
                    generated_text = response[0]["generated_text"].strip()
                else:
                    generated_text = str(response).strip()
                
                if generated_text and len(generated_text) > 30:
                    # Clean up the response
                    sentences = generated_text.split('.')
                    if len(sentences) > 1:
                        clean_sentences = []
                        for sentence in sentences[:-1]:
                            if len(sentence.strip()) > 15:
                                clean_sentences.append(sentence.strip())
                        
                        if clean_sentences:
                            return '. '.join(clean_sentences) + '.'
                    
                    return generated_text[:500]
                else:
                    # Enhanced fallback with scientific analysis
                    return self.generate_scientific_fallback(query, data_analysis, docs)
            else:
                return self.generate_scientific_fallback(query, data_analysis, docs)
                
        except Exception as e:
            print(f"Response generation failed: {e}")
            return self.generate_scientific_fallback(query, data_analysis, docs)
    
    def generate_scientific_fallback(self, query: str, data_analysis: Dict, docs: List[Dict]) -> str:
        """Generate scientific fallback response"""
        temp_range = data_analysis.get("temperature_range", {})
        sal_range = data_analysis.get("salinity_range", {})
        platforms = data_analysis.get("platforms", [])
        stats = data_analysis.get("statistics", {})
        
        if "temperature" in query.lower():
            if temp_range["min"] != float('inf'):
                avg_temp = stats.get("avg_temperature", (temp_range["min"] + temp_range["max"]) / 2)
                return f"Based on oceanographic analysis of {len(docs)} Argo float measurements, I found temperature variations from {temp_range['min']:.2f}°C to {temp_range['max']:.2f}°C (mean: {avg_temp:.2f}°C) across {len(platforms)} platforms. This temperature range indicates significant thermal stratification, with surface waters showing higher temperatures and deeper measurements revealing cooler conditions. The spatial distribution suggests regional oceanographic processes influencing thermal structure."
            else:
                return "I have access to comprehensive oceanographic temperature data from multiple Argo float platforms. The measurements reveal thermal stratification patterns typical of oceanographic conditions, with surface-to-deep temperature gradients indicating thermocline development and regional circulation influences."
        
        elif "salinity" in query.lower():
            if sal_range["min"] != float('inf'):
                avg_sal = stats.get("avg_salinity", (sal_range["min"] + sal_range["max"]) / 2)
                return f"Salinity analysis reveals values ranging from {sal_range['min']:.3f} to {sal_range['max']:.3f} (mean: {avg_sal:.3f}) across {len(platforms)} platforms. This salinity range indicates typical oceanic conditions with regional variations influenced by freshwater input, evaporation patterns, and circulation dynamics. The measurements provide insights into halocline structure and regional water mass characteristics."
            else:
                return "Salinity measurements from Argo floats reveal typical oceanic salinity patterns, with regional variations reflecting freshwater input, evaporation, and circulation processes that influence water mass characteristics."
        
        elif "platform" in query.lower():
            return f"Oceanographic data analysis from {len(platforms)} Argo float platforms reveals comprehensive measurements of temperature, salinity, and depth profiles. Each platform provides detailed time-series data enabling analysis of oceanographic processes, including thermal and haline stratification, circulation patterns, and regional variability."
        
        else:
            return f"Comprehensive oceanographic analysis reveals {len(docs)} measurements across {len(platforms)} platforms, providing insights into oceanographic processes including thermal stratification, salinity distribution, and regional circulation patterns. The data enables analysis of oceanographic phenomena and environmental variability."
    
    async def query(self, user_query: str) -> Dict[str, Any]:
        """Main query interface"""
        try:
            print(f"🔍 Processing query: '{user_query}'")
            
            # Retrieve documents
            docs = self.retrieve_documents(user_query)
            
            # Generate SQL
            sql_query = self.generate_advanced_sql(user_query)
            sql_results = None
            
            if sql_query:
                sql_results = self.execute_sql(sql_query)
            
            # Check for platform-specific queries
            if "platform" in user_query.lower():
                if self.available_platforms is None:
                    self.available_platforms = self.get_available_platforms()
                
                query_platform = None
                for word in user_query.split():
                    if word.isdigit():
                        query_platform = word
                        break
                
                if query_platform:
                    platform_found = False
                    clean_platforms = [p.strip() for p in self.available_platforms]
                    if query_platform in clean_platforms:
                        platform_found = True
                    else:
                        for doc in docs:
                            doc_platform = str(doc.get('metadata', {}).get('platform_id', ''))
                            if doc_platform.startswith("b'") and doc_platform.endswith("'"):
                                doc_platform = doc_platform[2:-1].strip()
                            if query_platform == doc_platform.strip():
                                platform_found = True
                                break
                    
                    if not platform_found:
                        clean_platforms = [p.strip() for p in self.available_platforms]
                        available_list = ', '.join(clean_platforms[:10])
                        remaining = max(0, len(self.available_platforms) - 10)
                        return {
                            "success": True,
                            "response": f"Platform {query_platform} was not found in the database. Available platforms include: {available_list}" + (f" (and {remaining} more)." if remaining > 0 else "."),
                            "query": user_query,
                            "sql_query": sql_query,
                            "sql_results": sql_results,
                            "retrieved_docs": docs,
                            "retrieved_docs_count": len(docs),
                            "metadata": {
                                "processing_time": datetime.now().isoformat(),
                                "system": "advanced_local_rag",
                                "model": self.model_name,
                                "note": "Platform not found",
                                "available_platforms_count": len(self.available_platforms)
                            }
                        }
            
            # Generate intelligent response
            # Classify query type
            query_type = self.classify_query_type(user_query)
            
            # Generate response based on query type
            if query_type in ["analytical", "comparison"]:
                # Generate JSON response for analytical queries
                json_response = self.generate_json_response(user_query, docs, sql_results)
                return {
                    "success": True,
                    "response": json_response,
                    "query": user_query,
                    "query_type": query_type,
                    "response_format": "json",
                    "sql_query": sql_query,
                    "sql_results": sql_results,
                    "retrieved_docs": docs,
                    "retrieved_docs_count": len(docs),
                    "data_analysis": self.analyze_retrieved_data(docs),
                    "metadata": {
                        "processing_time": datetime.now().isoformat(),
                        "system": "advanced_local_rag",
                        "model": self.model_name
                    }
                }
            else:
                # Generate textual response for other queries
                response = self.generate_intelligent_response(user_query, docs, sql_results)
                return {
                    "success": True,
                    "response": response,
                    "query": user_query,
                    "query_type": query_type,
                    "response_format": "text",
                    "sql_query": sql_query,
                    "sql_results": sql_results,
                    "retrieved_docs": docs,
                    "retrieved_docs_count": len(docs),
                    "data_analysis": self.analyze_retrieved_data(docs),
                    "metadata": {
                        "processing_time": datetime.now().isoformat(),
                        "system": "advanced_local_rag",
                        "model": self.model_name
                    }
                }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error processing your query."
            }

# Global instance
advanced_rag = AdvancedLocalRAG()

async def main():
    """Test the advanced RAG system"""
    print("🌊 Testing Advanced Local RAG System")
    print("=" * 60)
    print(f"🤖 Model: {advanced_rag.model_name}")
    print("=" * 60)
    
    test_queries = [
        "What is the average temperature in the Arabian Sea?",  # Textual
        "Show me temperature trends and patterns",  # Analytical - JSON
        "Plot salinity distribution by depth",  # Analytical - JSON
        "Compare temperature between platforms",  # Comparison - JSON
        "Find data from platform 53546",  # Textual
        "Analyze salinity distribution in the Indian Ocean",  # Analytical - JSON
        "What are the oceanographic conditions in the Bay of Bengal?"  # Textual
    ]
    
    for query in test_queries:
        print(f"\n🌊 Query: {query}")
        print("-" * 50)
        
        result = await advanced_rag.query(query)
        
        if result["success"]:
            query_type = result.get("query_type", "unknown")
            response_format = result.get("response_format", "text")
            
            print(f"🔍 Query Type: {query_type}")
            print(f"📄 Response Format: {response_format}")
            
            if response_format == "json":
                # Handle JSON response
                json_response = result['response']
                print(f"📊 Graph Type: {json_response.get('graph_type', 'N/A')}")
                print(f"📈 X-Axis: {json_response.get('x_axis', 'N/A')}")
                print(f"📉 Y-Axis: {json_response.get('y_axis', 'N/A')}")
                print(f"📋 Data Points: {len(json_response.get('data_points', []))}")
                
                # Show sample data points
                data_points = json_response.get('data_points', [])
                if data_points:
                    print("\n📊 Sample Data Points:")
                    for i, point in enumerate(data_points[:3]):
                        print(f"  {i+1}. Platform: {point.get('platform_id', 'N/A')}")
                        print(f"     Date: {point.get('date', 'N/A')}")
                        print(f"     Temperature: {point.get('temperature', 'N/A')}°C")
                        print(f"     Salinity: {point.get('salinity', 'N/A')}")
                        print(f"     Location: {point.get('latitude', 'N/A')}°N, {point.get('longitude', 'N/A')}°E")
                        print()
                
                # Show visualization config
                viz_config = json_response.get('visualization_config', {})
                if viz_config:
                    print(f"🎨 Visualization Config:")
                    print(f"   Title: {viz_config.get('title', 'N/A')}")
                    print(f"   X-Label: {viz_config.get('x_label', 'N/A')}")
                    print(f"   Y-Label: {viz_config.get('y_label', 'N/A')}")
                    print(f"   Color By: {viz_config.get('color_by', 'N/A')}")
            else:
                # Handle text response
                print(f"🧠 Response: {result['response']}")
            
            if result.get("sql_query"):
                print(f"🗄️ SQL Generated: {result['sql_query']}")
            if result.get("sql_results"):
                print(f"📊 SQL Results: {result['sql_results']['row_count']} rows")
            print(f"📈 Retrieved Docs: {result['retrieved_docs_count']}")
            
            # Display advanced data analysis
            if result.get("data_analysis"):
                analysis = result["data_analysis"]
                print(f"🔬 Data Analysis: {len(analysis.get('platforms', []))} platforms")
                if analysis.get("statistics"):
                    stats = analysis["statistics"]
                    if "avg_temperature" in stats:
                        print(f"🌡️  Avg Temperature: {stats['avg_temperature']:.2f}°C")
                    if "avg_salinity" in stats:
                        print(f"🧂 Avg Salinity: {stats['avg_salinity']:.3f}")
            
            # Display retrieved documents (only for text responses)
            if response_format == "text" and result.get("retrieved_docs"):
                print("\n📋 Retrieved Documents:")
                for i, doc in enumerate(result["retrieved_docs"]):
                    print(f"  {i+1}. Content: {doc['content'][:120]}...")
                    if doc.get('metadata'):
                        metadata = doc['metadata']
                        print(f"     🌡️  Temp: {metadata.get('temperature', 'N/A')}°C")
                        print(f"     🧂 Sal: {metadata.get('salinity', 'N/A')}")
                        print(f"     📍 Location: {metadata.get('latitude', 'N/A')}°N, {metadata.get('longitude', 'N/A')}°E")
                    print(f"     📊 Score: {doc.get('score', 'N/A')}")
                    print()
        else:
            print(f"❌ Error: {result['error']}")

if __name__ == "__main__":
    print("🚀 Starting Advanced RAG System...")
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"❌ Error running advanced RAG: {e}")
        import traceback
        traceback.print_exc()