import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline, BitsAndBytesConfig
from huggingface_hub import login
login()

model_id = "meta-llama/Meta-Llama-3-8B-Instruct"

quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.bfloat16
)

def load_model():
    # Check if tokenizer and model are already loaded to save time
    if 'tokenizer' not in locals() or 'model' not in locals():
        # This assumes you have already logged in to Hugging Face
        tokenizer = AutoTokenizer.from_pretrained(model_id)
        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            quantization_config=quantization_config,
            device_map="auto",
            torch_dtype="auto",
            trust_remote_code=True,
        )
        text_generator = pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
            max_new_tokens=1024, # Increased max tokens for potentially complex JSON
            do_sample=False
        )
        print("--- Model Loaded Successfully ---")
    else:
        print("--- Model already loaded ---")
    return text_generator