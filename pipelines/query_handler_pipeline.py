import chromadb
import os
import json
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# -------------------------
# Connect to Chroma
# -------------------------
chroma_api_key = os.getenv("CHROMA_API_KEY")

# Use cloud client if API key is available, otherwise use persistent client
if chroma_api_key:
    client = chromadb.CloudClient(
        api_key='ck-7EWu2diajE881W2a65NDLh4CEfxAuyLh7wPie4PNm4yB',
        tenant='9277e225-7f59-4964-8453-a2838a7c48cc',
        database='samudhraa')
else:
    client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection(name="argo_data")

# -------------------------
# Intelligent Query Text Generation
# -------------------------

def generate_intelligent_query_text(query_type: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> str:
    """
    Generate intelligent, context-aware query text for semantic search.
    
    Args:
        query_type: Type of query (Data Retrieval, Aggregate, etc.)
        params: Query parameters
        context: Additional context for intelligent generation
    
    Returns:
        Intelligent query text optimized for semantic search
    """
    
    # Base templates with intelligent enhancements
    templates = {
        "Data Retrieval": {
            "base": "Retrieve {variable} data",
            "time": " from {date_start} to {date_end}",
            "location": " in {location_name} region (lat: {lat_range}, lon: {lon_range})",
            "platform": " from platform {platform_id}",
            "depth": " at depth {depth_range}",
            "quality": " with quality indicators"
        },
        "Aggregate": {
            "base": "Calculate {stat_type} of {variable}",
            "time": " over period {date_start} to {date_end}",
            "location": " in {location_name} region",
            "platform": " from platform {platform_id}",
            "comparison": " compared to historical averages"
        },
        "Trend/Analysis": {
            "base": "Analyze {analysis_type} of {variable}",
            "time": " over {time_period}",
            "location": " in {location_name} region",
            "pattern": " showing seasonal patterns and variations",
            "correlation": " with correlation to other oceanographic parameters"
        },
        "Visualization": {
            "base": "Visualize {plot_type} of {y_axis} vs {x_axis}",
            "time": " during {time_period}",
            "location": " in {location_name} region",
            "style": " with appropriate scaling and annotations"
        },
        "Platform": {
            "base": "Platform {platform_id} data",
            "variable": " focusing on {variable}",
            "time": " from {date_start} to {date_end}",
            "trajectory": " showing platform trajectory and measurements"
        }
    }
    
    # Get template for query type
    template_parts = templates.get(query_type, templates["Data Retrieval"])
    
    # Build intelligent query text
    query_parts = [template_parts["base"]]
    
    # Add intelligent context based on parameters
    if query_type == "Data Retrieval":
        variable = params.get("variable", "oceanographic data")
        query_parts[0] = query_parts[0].format(variable=variable)
        
        # Add time context
        if params.get("date_start") and params.get("date_end"):
            time_context = template_parts["time"].format(
                date_start=params["date_start"],
                date_end=params["date_end"]
            )
            query_parts.append(time_context)
        
        # Add location context with intelligent formatting
        if params.get("location"):
            loc = params["location"]
            if loc.get("name"):
                lat_range = f"{loc.get('latitude', 0):.1f}±2°" if loc.get('latitude') else "unknown"
                lon_range = f"{loc.get('longitude', 0):.1f}±2°" if loc.get('longitude') else "unknown"
                location_context = template_parts["location"].format(
                    location_name=loc["name"],
                    lat_range=lat_range,
                    lon_range=lon_range
                )
                query_parts.append(location_context)
    
    elif query_type == "Aggregate":
        variable = params.get("variable", "oceanographic parameter")
        stat_type = params.get("stat_type", "statistical measure")
        query_parts[0] = query_parts[0].format(variable=variable, stat_type=stat_type)
        
        # Add intelligent time context
        if params.get("date_start") and params.get("date_end"):
            time_context = template_parts["time"].format(
                date_start=params["date_start"],
                date_end=params["date_end"]
            )
            query_parts.append(time_context)
        
        # Add comparison context for better results
        query_parts.append(template_parts["comparison"])
    
    elif query_type == "Trend/Analysis":
        variable = params.get("variable", "oceanographic parameter")
        analysis_type = params.get("analysis_type", "trend")
        query_parts[0] = query_parts[0].format(variable=variable, analysis_type=analysis_type)
        
        # Add time period context
        if params.get("time_period"):
            time_context = template_parts["time"].format(time_period=params["time_period"])
            query_parts.append(time_context)
        
        # Add pattern analysis context
        query_parts.append(template_parts["pattern"])
        query_parts.append(template_parts["correlation"])
    
    elif query_type == "Visualization":
        plot_type = params.get("plot_type", "chart")
        x_axis = params.get("x_axis", "x-axis")
        y_axis = params.get("y_axis", "y-axis")
        query_parts[0] = query_parts[0].format(plot_type=plot_type, x_axis=x_axis, y_axis=y_axis)
        
        # Add time and location context
        if params.get("time_period"):
            query_parts.append(template_parts["time"].format(time_period=params["time_period"]))
        
        if params.get("location", {}).get("name"):
            query_parts.append(template_parts["location"].format(location_name=params["location"]["name"]))
        
        query_parts.append(template_parts["style"])
    
    elif query_type == "Platform":
        platform_id = params.get("platform_id", "unknown platform")
        variable = params.get("variable", "oceanographic data")
        query_parts[0] = query_parts[0].format(platform_id=platform_id)
        
        # Add variable focus
        query_parts.append(template_parts["variable"].format(variable=variable))
        
        # Add time context
        if params.get("date_start") and params.get("date_end"):
            time_context = template_parts["time"].format(
                date_start=params["date_start"],
                date_end=params["date_end"]
            )
            query_parts.append(time_context)
        
        # Add trajectory context
        query_parts.append(template_parts["trajectory"])
    
    # Join all parts and add intelligent enhancements
    query_text = " ".join(query_parts)
    
    # Add intelligent enhancements based on context
    if context:
        if context.get("season"):
            query_text += f" during {context['season']} season"
        if context.get("depth_category"):
            query_text += f" in {context['depth_category']} waters"
        if context.get("data_quality"):
            query_text += f" with {context['data_quality']} quality data"
    
    return query_text

def get_query_context(params: Dict[str, Any]) -> Dict[str, Any]:
    """Extract intelligent context from query parameters"""
    context = {}
    
    # Determine season based on date
    if params.get("date_start"):
        try:
            date_obj = datetime.strptime(params["date_start"], "%Y-%m-%d")
            month = date_obj.month
            if month in [12, 1, 2]:
                context["season"] = "winter"
            elif month in [3, 4, 5]:
                context["season"] = "spring"
            elif month in [6, 7, 8]:
                context["season"] = "summer"
            else:
                context["season"] = "autumn"
        except:
            pass
    
    # Determine depth category based on depth parameter
    if params.get("depth"):
        depth = float(params["depth"])
        if depth < 50:
            context["depth_category"] = "shallow"
        elif depth < 200:
            context["depth_category"] = "intermediate"
        else:
            context["depth_category"] = "deep"
    
    # Determine data quality expectations
    if params.get("stat_type") in ["max", "min", "average"]:
        context["data_quality"] = "high-quality"
    
    return context

# -------------------------
# Enhanced Query Handlers with Intelligence
# -------------------------

def handle_data_retrieval(params):
    """Enhanced data retrieval with intelligent query generation"""
    context = get_query_context(params)
    query_text = generate_intelligent_query_text("Data Retrieval", params, context)
    return semantic_search(query_text)

def handle_aggregate(params):
    """Enhanced aggregate queries with intelligent context"""
    context = get_query_context(params)
    query_text = generate_intelligent_query_text("Aggregate", params, context)
    return semantic_search(query_text)

def handle_trend_analysis(params):
    """Enhanced trend analysis with intelligent patterns"""
    context = get_query_context(params)
    query_text = generate_intelligent_query_text("Trend/Analysis", params, context)
    return semantic_search(query_text)

def handle_specific_point(params):
    """Enhanced specific point queries with location intelligence"""
    variable = params["variable"]
    date = params["date"]
    lat, lon, depth = params["latitude"], params["longitude"], params["depth"]
    
    # Generate intelligent query with location context
    query_text = f"Specific {variable} measurement on {date} at coordinates (lat: {lat:.2f}, lon: {lon:.2f})"
    if depth:
        query_text += f" at depth {depth}m"
    
    # Add regional context
    if lat and lon:
        if 13 <= lat <= 17 and 63 <= lon <= 67:
            query_text += " in Arabian Sea region"
        elif 13 <= lat <= 17 and 88 <= lon <= 92:
            query_text += " in Bay of Bengal region"
        elif -22 <= lat <= -18 and 78 <= lon <= 82:
            query_text += " in Indian Ocean region"
    
    return semantic_search(query_text)

def handle_visualization(params):
    """Enhanced visualization queries with intelligent chart context"""
    context = get_query_context(params)
    query_text = generate_intelligent_query_text("Visualization", params, context)
    return semantic_search(query_text)

def handle_generic_knowledge(params):
    """Enhanced generic knowledge with context awareness"""
    original_query = params["original_query"]
    
    # Add intelligent enhancements to generic queries
    enhanced_query = f"Oceanographic knowledge: {original_query}"
    
    # Add context based on query content
    if "temperature" in original_query.lower():
        enhanced_query += " including temperature patterns and variations"
    if "salinity" in original_query.lower():
        enhanced_query += " including salinity distribution and trends"
    if "depth" in original_query.lower():
        enhanced_query += " including depth-related oceanographic processes"
    
    return semantic_search(enhanced_query)

def handle_recent_data(params):
    """Enhanced recent data queries with temporal intelligence"""
    duration_days = params["duration_days"]
    variable = params.get("variable")
    loc = params.get("location") or {}
    
    # Generate intelligent recent data query
    query_text = f"Recent oceanographic data from last {duration_days} days"
    if variable:
        query_text += f" focusing on {variable} measurements"
    
    if loc.get("name"):
        query_text += f" in {loc['name']} region"
        if loc.get("latitude") and loc.get("longitude"):
            query_text += f" (lat: {loc['latitude']:.1f}, lon: {loc['longitude']:.1f})"
    
    # Add temporal context
    query_text += " showing latest trends and patterns"
    
    return semantic_search(query_text)

def handle_spatial(params):
    """Enhanced spatial queries with regional intelligence"""
    variable = params["variable"]
    date_start, date_end = params["date_start"], params["date_end"]
    region = params["region"]
    
    # Generate intelligent spatial query
    query_text = f"Spatial analysis of {variable} data"
    query_text += f" from {date_start} to {date_end}"
    query_text += f" in region bounded by latitude {region['lat_min']} to {region['lat_max']}"
    query_text += f" and longitude {region['lon_min']} to {region['lon_max']}"
    
    # Add regional intelligence
    lat_center = (region['lat_min'] + region['lat_max']) / 2
    lon_center = (region['lon_min'] + region['lon_max']) / 2
    
    if 13 <= lat_center <= 17 and 63 <= lon_center <= 67:
        query_text += " in Arabian Sea region"
    elif 13 <= lat_center <= 17 and 88 <= lon_center <= 92:
        query_text += " in Bay of Bengal region"
    elif -22 <= lat_center <= -18 and 78 <= lon_center <= 82:
        query_text += " in Indian Ocean region"
    
    query_text += " showing spatial distribution patterns"
    
    return semantic_search(query_text)

def handle_platform(params):
    """Enhanced platform queries with trajectory intelligence"""
    context = get_query_context(params)
    query_text = generate_intelligent_query_text("Platform", params, context)
    return semantic_search(query_text)

# -------------------------
# Helper: run semantic search
# -------------------------
def semantic_search(query_text, n_results=10):
    """Enhanced semantic search with intelligent result processing"""
    try:
        results = collection.query(query_texts=[query_text], n_results=n_results)
        
        # Add intelligent metadata to results
        if results and 'metadatas' in results and results['metadatas']:
            for i, metadata in enumerate(results['metadatas'][0]):
                if metadata:
                    metadata['search_query'] = query_text
                    metadata['search_timestamp'] = datetime.now(timezone.utc).isoformat()
                    metadata['result_rank'] = i + 1
        
        return results
    except Exception as e:
        print(f"Error in semantic search: {e}")
        return {"error": str(e), "query": query_text}

# -------------------------
# Enhanced Dispatcher with Intelligence
# -------------------------
def dispatch_queries(query_response):
    """Enhanced dispatcher with intelligent error handling and suggestions"""
    results = []
    queries = query_response.get("queries", [])
    
    for q in queries:
        query_type = q.get("query_type")
        params = q.get("parameters", {})
        
        try:
            # Route to appropriate handler
            if query_type == "Data Retrieval":
                result = handle_data_retrieval(params)
            elif query_type == "Aggregate":
                result = handle_aggregate(params)
            elif query_type == "Trend/Analysis":
                result = handle_trend_analysis(params)
            elif query_type == "Specific Point Data":
                result = handle_specific_point(params)
            elif query_type == "Visualization":
                result = handle_visualization(params)
            elif query_type == "Generic/Knowledge":
                result = handle_generic_knowledge(params)
            elif query_type == "Recent Data":
                result = handle_recent_data(params)
            elif query_type == "Spatial":
                result = handle_spatial(params)
            elif query_type == "Platform":
                result = handle_platform(params)
            else:
                result = {"error": f"Unknown query_type: {query_type}"}
            
            # Add intelligent result processing
            if isinstance(result, dict) and "error" not in result:
                result["query_intelligence"] = {
                    "query_type": query_type,
                    "parameters_processed": len(params),
                    "context_enhanced": True,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            
        except Exception as e:
            result = {
                "error": f"Processing error for {query_type}: {str(e)}",
                "suggestions": get_error_suggestions(query_type, params, str(e))
            }
        
        results.append({
            "query_type": query_type,
            "parameters": params,
            "result": result
        })
    
    return results

def get_error_suggestions(query_type: str, params: Dict[str, Any], error: str) -> List[str]:
    """Generate intelligent error recovery suggestions"""
    suggestions = []
    
    if "connection" in error.lower():
        suggestions.extend([
            "Check ChromaDB connection",
            "Verify database accessibility",
            "Try again in a few moments"
        ])
    
    if query_type == "Data Retrieval":
        if not params.get("variable"):
            suggestions.append("Specify a variable (temperature, salinity, etc.)")
        if not params.get("date_start"):
            suggestions.append("Provide a date range for the query")
    
    elif query_type == "Aggregate":
        if not params.get("stat_type"):
            suggestions.append("Specify statistical operation (max, min, average)")
        if not params.get("variable"):
            suggestions.append("Specify the variable to analyze")
    
    elif query_type == "Platform":
        if not params.get("platform_id"):
            suggestions.append("Provide a valid platform ID")
    
    # Generic suggestions
    suggestions.extend([
        "Try rephrasing your query",
        "Check parameter values are valid",
        "Use simpler query structure"
    ])
    
    return suggestions[:5]  # Limit to 5 suggestions