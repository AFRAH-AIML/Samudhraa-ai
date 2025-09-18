import json
import re
from datetime import datetime, timezone
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline, BitsAndBytesConfig
import torch
import support.mas_prompt_temp as MSTP
import support.model_schema_loader as MSL

print("--- Loading Language Model ---")
text_generator, tokenizer = MSL.load_model()

def classify_and_extract(user_query: str) -> dict or None:
    # Get the current date in UTC to resolve relative time queries
    current_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')

    # The master f-string prompt
    system_prompt_content = MSTP.MASTER_PROMPT_TEMP
    messages = [
        {"role": "system", "content": system_prompt_content},
        {"role": "user", "content": user_query},
    ]

    prompt_formatted = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    raw_output = text_generator(prompt_formatted)[0]['generated_text']

    # Extract only the assistant's response
    try:
        response_part = raw_output.split("<|start_header_id|>assistant<|end_header_id|>\n\n")[1].strip()
    except IndexError:
        print(f"Error: Could not parse assistant response from raw output.\nRaw output: {raw_output}")
        return None

    # This regex now correctly finds a JSON structure whether it starts with { or [
    json_match = re.search(r'\{.*\}', response_part, re.DOTALL)

    if json_match:
        json_string = json_match.group(0)
        try:
            # The result can be a single dict or a dict containing a list of queries
            return json.loads(json_string)
        except json.JSONDecodeError:
            print(f"Error: LLM returned invalid JSON.\nRaw output: {json_string}")
            return None
    else:
        print(f"Error: No JSON object found in the response.\nRaw output: {response_part}")
        return None