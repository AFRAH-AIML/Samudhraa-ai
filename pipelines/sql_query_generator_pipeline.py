import json
import re
from datetime import datetime, timezone
from support.gemini_client import GeminiClient
import support.mas_prompt_temp as MSPT
import support.model_schema_loader as MSL

# --- A. Initialize Gemini Client ---
try:
    gemini_client = GeminiClient()
    print("✅ Using Gemini API for SQL generation")
except Exception as e:
    print(f"⚠️ Gemini not available, falling back to local model: {e}")
    # Fallback to local model
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch
    text_generator, tokenizer = MSL.load_model()
    gemini_client = None

# --- B. Master Prompt Template with SQL Generation (FIXED) ---
MASTER_SQL_PROMPT_TEMPLATE = MSPT.MASTER_PROMPT_SQL_TEMP

# --- C. Core Query Generation Function ---
def generate_query_from_natural_language(user_query: str) -> dict:
    """Generate SQL query and metadata from natural language query"""
    
    # Try Gemini API first
    if gemini_client:
        try:
            print("🧠 Generating query using Gemini API...")
            result = gemini_client.generate_sql_query(user_query, {"table": "ocean_data"})
            print(f"✅ Gemini generated: {result['query_type']}")
            return result
        except Exception as e:
            print(f"⚠️ Gemini failed, falling back to local model: {e}")
    
    # Fallback to local model
    current_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    prompt = MASTER_SQL_PROMPT_TEMPLATE.format(current_date=current_date, user_query=user_query)

    try:
        messages = [{"role": "user", "content": prompt}]
        prompt_formatted = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

        print("🧠 Generating query...")
        raw_output = text_generator(prompt_formatted)[0]['generated_text']

        # Normalize across templates and strip code fences
        response_part = raw_output
        for sep in [
            "<|start_header_id|>assistant<|end_header_id|>",  # Llama-style
            "<|im_start|>assistant",                          # Qwen-style
        ]:
            if sep in raw_output:
                response_part = raw_output.split(sep, 1)[1]
                break
        for end_sep in ["<|im_end|>"]:
            if end_sep in response_part:
                response_part = response_part.split(end_sep, 1)[0]
        response_part = response_part.replace("```json", "").replace("```", "").strip()

        # Extract balanced JSON object(s) to avoid truncation
        def extract_balanced_json_objects(text: str):
            objs = []
            depth = 0
            start = -1
            for i, ch in enumerate(text):
                if ch == '{':
                    if depth == 0:
                        start = i
                    depth += 1
                elif ch == '}':
                    if depth > 0:
                        depth -= 1
                        if depth == 0 and start != -1:
                            objs.append(text[start:i+1])
                            start = -1
            return objs

        result = None
        for obj in reversed(extract_balanced_json_objects(response_part)):
            if '"query_type"' in obj and '"sql_query"' in obj:
                try:
                    result = json.loads(obj)
                    break
                except json.JSONDecodeError:
                    continue

        if result is not None:

            if "query_type" not in result or "sql_query" not in result:
                raise ValueError("Missing required fields in JSON response")

            return result
        else:
            print(f"❌ No valid JSON found in response: {response_part}")

    except Exception as e:
        print(f"❌ Error in processing: {e}")
        print(f"Raw output: {raw_output if 'raw_output' in locals() else 'N/A'}")

    return None

# --- D. Pretty Print Results ---
def print_query_results(result: dict):
    """Display the generated query results in a readable format"""
    if not result:
        print("❌ No results to display")
        return

    print("\n" + "="*80)
    print("🎯 QUERY GENERATION RESULTS")
    print("="*80)

    print(f"📊 Query Type: {result.get('query_type', 'Unknown')}")

    print("\n📋 Parameters:")
    print(json.dumps(result.get('parameters', {}), indent=2))

    sql_query = result.get('sql_query', '')
    print(f"\n⚡ Generated SQL Query:")
    print("-" * 60)
    print(sql_query)
    print("-" * 60)

    print("="*80)

# --- F. Debug Function ---
def debug_single_query(user_query: str):
    """Debug a single query with more detailed output"""
    print(f"🔍 Debugging: '{user_query}'")

    current_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    prompt = MASTER_SQL_PROMPT_TEMPLATE.format(current_date=current_date, user_query=user_query)

    print("\n📝 Generated Prompt:")
    print("-" * 40)
    print(prompt)
    print("-" * 40)

    result = generate_query_from_natural_language(user_query)
    if result:
        print_query_results(result)
    else:
        print("❌ Query generation failed")