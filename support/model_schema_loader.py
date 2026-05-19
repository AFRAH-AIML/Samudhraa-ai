import os

import torch
from huggingface_hub import login
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

# Optional: used by sql_query_generator / qa pipelines (separate from main RAG LLM)
model_id = os.getenv("PIPELINE_LLM_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")

_hf = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN")
if _hf:
    try:
        login(token=_hf)
    except Exception as e:
        print(f"HuggingFace login: {e}")

_tokenizer = None
_model = None
_text_generator = None


def load_model():
    global _tokenizer, _model, _text_generator

    if _text_generator is not None:
        return _text_generator, _tokenizer

    print("--- Loading pipeline LLM (%s) ---" % model_id)
    try:
        _tokenizer = AutoTokenizer.from_pretrained(model_id, token=_hf, trust_remote_code=True)
        use_cuda = torch.cuda.is_available()
        dtype = torch.bfloat16 if use_cuda and torch.cuda.is_bf16_supported() else (
            torch.float16 if use_cuda else torch.float32
        )
        if use_cuda:
            print("Using CUDA +", dtype)
            _model = AutoModelForCausalLM.from_pretrained(
                model_id,
                token=_hf,
                trust_remote_code=True,
                torch_dtype=dtype,
                device_map={"": 0},
                low_cpu_mem_usage=True,
            )
        else:
            print("CUDA unavailable — loading on CPU (slow)")
            _model = AutoModelForCausalLM.from_pretrained(
                model_id,
                token=_hf,
                trust_remote_code=True,
                torch_dtype=torch.float32,
                device_map="cpu",
                low_cpu_mem_usage=True,
            )

        _text_generator = pipeline(
            "text-generation",
            model=_model,
            tokenizer=_tokenizer,
            max_new_tokens=1024,
            do_sample=False,
        )
        return _text_generator, _tokenizer
    except Exception as e:
        print(f"Pipeline LLM load failed: {e}")
        _tokenizer = None
        _model = None
        _text_generator = None
        return None, None


def get_tokenizer():
    global _tokenizer
    if _tokenizer is None:
        load_model()
    return _tokenizer


def get_text_generator():
    global _text_generator
    if _text_generator is None:
        load_model()
    return _text_generator
