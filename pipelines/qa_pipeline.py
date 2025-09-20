import json
import re
from datetime import datetime, timezone
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import torch
import support.mas_prompt_temp as MSTP
import support.model_schema_loader as MSL

print("--- Loading Language Model ---")
text_generator, tokenizer = MSL.load_model()

def classify_and_extract(user_query: str) -> dict or None:
    # Check if model loaded successfully
    if text_generator is None or tokenizer is None:
        print("❌ Language model not available - QA pipeline disabled")
        print("   Please run 'huggingface-cli login' to authenticate")
        return None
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

    # Try to isolate assistant content across model templates and strip code fences
    response_part = raw_output
    for sep in [
        "<|start_header_id|>assistant<|end_header_id|>",  # Llama-style
        "<|im_start|>assistant",                         # Qwen-style
    ]:
        if sep in raw_output:
            response_part = raw_output.split(sep, 1)[1]
            break

    # Remove trailing template markers if present
    for end_sep in ["<|im_end|>"]:
        if end_sep in response_part:
            response_part = response_part.split(end_sep, 1)[0]

    # Strip markdown fences
    response_part = response_part.replace("```json", "").replace("```", "").strip()

    # Extract balanced JSON objects to avoid truncation from regex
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

    candidates = extract_balanced_json_objects(response_part)
    if candidates:
        chosen = None
        for c in reversed(candidates):
            if '"query_type"' in c:
                chosen = c
                break
        json_string = chosen or candidates[-1]
        try:
            return json.loads(json_string)
        except json.JSONDecodeError as e:
            print(f"Error: LLM returned invalid JSON ({e}).\nRaw candidate: {json_string}")
            return None
    print(f"Error: No JSON object found in the response.\nRaw output: {response_part}")
    return None