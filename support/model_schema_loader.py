import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from huggingface_hub import login

# Try to login to HuggingFace, but don't fail if not available
try:
    login()
    print("✅ HuggingFace login successful")
except Exception as e:
    print(f"⚠️  HuggingFace login failed: {e}")
    print("   You may need to run 'huggingface-cli login' first")
    print("   Continuing without authentication - some models may not be accessible")

model_id = "Qwen/Qwen2.5-3B-Instruct"
quantization_config = None  # Disable 4-bit quantization on Windows; use FP16 CUDA instead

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
    
    try:
        # Load tokenizer and model
        _tokenizer = AutoTokenizer.from_pretrained(model_id)

        # Prefer GPU explicitly when available; cap VRAM to avoid CPU fallback
        use_cuda = torch.cuda.is_available()
        if use_cuda:
            try:
                gpu_name = torch.cuda.get_device_name(0)
            except Exception:
                gpu_name = "CUDA device 0"
            print(f"🔧 Loading model on CUDA:0 ({gpu_name}) in FP16")
            max_memory = {0: "7GiB", "cpu": "8GiB"}
            # Hint PyTorch to use TensorFloat-32 where available
            try:
                torch.backends.cuda.matmul.allow_tf32 = True
            except Exception:
                pass

            _model = AutoModelForCausalLM.from_pretrained(
                model_id,
                device_map={"": 0},
                max_memory=max_memory,
                torch_dtype=torch.float16,
                low_cpu_mem_usage=True,
                trust_remote_code=True,
            )
        else:
            print("⚠️  CUDA not available. Loading model on CPU (this will be slow).")
            _model = AutoModelForCausalLM.from_pretrained(
                model_id,
                device_map="cpu",
                torch_dtype=torch.float16,
                low_cpu_mem_usage=True,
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
        
    except Exception as e:
        print(f"❌ Failed to load model: {e}")
        print("⚠️  Model loading failed - QA pipeline will not be available")
        print("   This is likely due to HuggingFace authentication issues")
        print("   Run 'huggingface-cli login' to authenticate")
        
        # Return None values to indicate failure
        _tokenizer = None
        _model = None
        _text_generator = None
        return None, None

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