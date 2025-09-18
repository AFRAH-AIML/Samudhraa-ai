import chromadb
import os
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
        database='argo-data')
else:
    client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection(name="argo_data")

# -------------------------
# Helper: run semantic search
# -------------------------
def semantic_search(query_text, n_results=10):
    return collection.query(query_texts=[query_text], n_results=n_results)

# -------------------------
# Query Handlers
# -------------------------

def handle_data_retrieval(params):
    variable = params["variable"]
    date_start, date_end = params["date_start"], params["date_end"]
    loc = params.get("location") or {}
    
    query_text = f"Retrieve {variable} data between {date_start} and {date_end}"
    if loc.get("name"):
        query_text += f" at {loc['name']} (lat={loc['latitude']}, lon={loc['longitude']})"
    
    return semantic_search(query_text)

def handle_aggregate(params):
    variable = params["variable"]
    stat_type = params["stat_type"]
    date_start, date_end = params["date_start"], params["date_end"]
    loc = params.get("location") or {}
    
    query_text = f"{stat_type} {variable} between {date_start} and {date_end}"
    if loc.get("name"):
        query_text += f" at {loc['name']} (lat={loc['latitude']}, lon={loc['longitude']})"
    
    return semantic_search(query_text)

def handle_trend_analysis(params):
    variable = params["variable"]
    analysis_type = params["analysis_type"]
    time_period = params["time_period"]
    loc = params.get("location") or {}
    query_text = f"{analysis_type} of {variable} over {time_period}"
    if loc.get("name"):
        query_text += f" at {loc['name']} (lat={loc['latitude']}, lon={loc['longitude']})"
    
    return semantic_search(query_text)

def handle_specific_point(params):
    variable = params["variable"]
    date = params["date"]
    lat, lon, depth = params["latitude"], params["longitude"], params["depth"]
    
    query_text = f"{variable} on {date} at (lat={lat}, lon={lon}, depth={depth})"
    return semantic_search(query_text)

def handle_visualization(params):
    plot_type = params["plot_type"]
    x_axis, y_axis = params["x_axis"], params["y_axis"]
    time_period = params["time_period"]
    loc = params.get("location") or {}
    
    query_text = f"Visualize {plot_type} of {y_axis} vs {x_axis} during {time_period}"
    if loc.get("name"):
        query_text += f" at {loc['name']} (lat={loc['latitude']}, lon={loc['longitude']})"
    
    return semantic_search(query_text)

def handle_generic_knowledge(params):
    query_text = params["original_query"]
    return semantic_search(query_text)

def handle_recent_data(params):
    duration_days = params["duration_days"]
    variable = params.get("variable")
    loc = params.get("location") or {}
    
    query_text = f"Recent {duration_days} days of {variable or 'ARGO data'}"
    if loc.get("name"):
        query_text += f" at {loc['name']} (lat={loc['latitude']}, lon={loc['longitude']})"
    
    return semantic_search(query_text)

def handle_spatial(params):
    variable = params["variable"]
    date_start, date_end = params["date_start"], params["date_end"]
    region = params["region"]
    
    query_text = (
        f"{variable} data between {date_start} and {date_end} "
        f"for region lat {region['lat_min']}–{region['lat_max']} "
        f"lon {region['lon_min']}–{region['lon_max']}"
    )
    
    return semantic_search(query_text)

def handle_platform(params):
    platform_id = params["platform_id"]
    variable = params.get("variable")
    date_start, date_end = params["date_start"], params["date_end"]
    
    query_text = f"{variable or 'ARGO data'} from float {platform_id} between {date_start} and {date_end}"
    return semantic_search(query_text)

# -------------------------
# Dispatcher (always loops queries[])
# -------------------------
def dispatch_queries(query_response):
    results = []
    queries = query_response.get("queries", [])
    
    for q in queries:
        query_type = q.get("query_type")
        params = q.get("parameters", {})
        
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
        
        results.append({
            "query_type": query_type,
            "parameters": params,
            "result": result
        })
    
    return results