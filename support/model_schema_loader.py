import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline, BitsAndBytesConfig
from huggingface_hub import login

# Try to login to HuggingFace, but don't fail if not available
try:
    login()
    print("✅ HuggingFace login successful")
except Exception as e:
    print(f"⚠️  HuggingFace login failed: {e}")
    print("   You may need to run 'huggingface-cli login' first")

model_id = "meta-llama/Meta-Llama-3-8B-Instruct"

quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.bfloat16
)

# Global variables to store loaded model components
_tokenizer = None
_model = None
_text_generator = None

def load_model():
    global _tokenizer, _model, _text_generator
    
    # Check if model is already loaded
    if _text_generator is not None:
        print("--- Model already loaded ---")
        return _text_generator, _tokenizer
    
    print("--- Loading Model Components ---")
    # Load tokenizer and model
    _tokenizer = AutoTokenizer.from_pretrained(model_id)
    _model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=quantization_config,
        device_map="auto",
        torch_dtype="auto",
        trust_remote_code=True,
    )
    
    _text_generator = pipeline(
        "text-generation",
        model=_model,
        tokenizer=_tokenizer,
        max_new_tokens=1024,
        do_sample=False
    )
    
    print("--- Model Loaded Successfully ---")
    return _text_generator, _tokenizer

def get_tokenizer():
    """Get the loaded tokenizer"""
    global _tokenizer
    if _tokenizer is None:
        load_model()
    return _tokenizer

def get_text_generator():
    """Get the loaded text generator"""
    global _text_generator
    if _text_generator is None:
        load_model()
    return _text_generator