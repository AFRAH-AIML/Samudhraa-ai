import json
import re
from datetime import datetime, timezone
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import torch
import support.mas_prompt_temp as MSPT
import support.model_schema_loader as MSL

# --- A. Load the LLM and Tokenizer ---
text_generator, tokenizer = MSL.load_model()

# --- B. Master Prompt Template with SQL Generation (FIXED) ---
MASTER_SQL_PROMPT_TEMPLATE = MSPT.MASTER_PROMPT_SQL_TEMP

# --- C. Core Query Generation Function ---
def generate_query_from_natural_language(user_query: str) -> dict:
    """Generate SQL query and metadata from natural language query"""
    current_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    prompt = MASTER_SQL_PROMPT_TEMPLATE.format(current_date=current_date, user_query=user_query)

    try:
        messages = [{"role": "user", "content": prompt}]
        prompt_formatted = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

        print("🧠 Generating query...")
        raw_output = text_generator(prompt_formatted)[0]['generated_text']

        # Extract the assistant's response
        if "<|start_header_id|>assistant<|end_header_id|>" in raw_output:
            response_part = raw_output.split("<|start_header_id|>assistant<|end_header_id|>")[1].strip()
        else:
            response_part = raw_output

        # Extract JSON from response
        json_match = re.search(r'\{.*\}', response_part, re.DOTALL)

        if json_match:
            json_string = json_match.group(0)
            result = json.loads(json_string)

            if "query_type" not in result or "sql_query" not in result:
                raise ValueError("Missing required fields in JSON response")

            return result
        else:
            print(f"❌ No JSON found in response: {response_part}")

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