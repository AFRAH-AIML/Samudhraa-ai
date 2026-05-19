"""Load Mistral / Llama instruct models with CUDA when available."""
import json
import os
from typing import List, Optional, Tuple

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from support.rag_settings import RagSettings, load_rag_settings


class LocalInstructLLM:
    def __init__(self, model_id: str, hf_token: Optional[str] = None, settings: Optional[RagSettings] = None):
        self.model_id = model_id
        self.settings = settings or load_rag_settings()
        tok_kw = {"trust_remote_code": True}
        if hf_token:
            tok_kw["token"] = hf_token
        self.tokenizer = AutoTokenizer.from_pretrained(model_id, **tok_kw)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        use_cuda = torch.cuda.is_available()
        m_kw = {"trust_remote_code": True, "low_cpu_mem_usage": True}
        if hf_token:
            m_kw["token"] = hf_token

        if use_cuda:
            dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            try:
                torch.backends.cuda.matmul.allow_tf32 = True
            except Exception:
                pass
            max_memory = None
            if self.settings.gpu_max_memory:
                max_memory = {0: self.settings.gpu_max_memory, "cpu": "16GiB"}
            self.model = AutoModelForCausalLM.from_pretrained(
                model_id,
                torch_dtype=dtype,
                device_map={"": 0},
                max_memory=max_memory,
                **m_kw,
            )
        else:
            print("CUDA not available — loading LLM on CPU (slow).")
            self.model = AutoModelForCausalLM.from_pretrained(
                model_id,
                torch_dtype=torch.float32,
                device_map="cpu",
                **m_kw,
            )

    def build_prompt(self, system: str, user: str) -> str:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        if getattr(self.tokenizer, "chat_template", None) is None:
            return f"{system}\n\n{user}"
        return self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )

    @torch.inference_mode()
    def generate(
        self,
        system: str,
        user: str,
        max_new_tokens: int = 512,
        temperature: float = 0.15,
    ) -> str:
        prompt = self.build_prompt(system, user)
        inputs = self.tokenizer(prompt, return_tensors="pt")
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
        gen_kw = dict(
            max_new_tokens=max_new_tokens,
            pad_token_id=self.tokenizer.pad_token_id,
            eos_token_id=self.tokenizer.eos_token_id,
        )
        if temperature and temperature > 0:
            gen_kw["do_sample"] = True
            gen_kw["temperature"] = temperature
            gen_kw["top_p"] = 0.9
        else:
            gen_kw["do_sample"] = False

        out = self.model.generate(**inputs, **gen_kw)
        gen_tokens = out[0][inputs["input_ids"].shape[-1] :]
        return self.tokenizer.decode(gen_tokens, skip_special_tokens=True).strip()


def try_load_first_model(
    candidates: List[str],
    hf_token: Optional[str],
    settings: Optional[RagSettings] = None,
) -> Tuple[Optional[LocalInstructLLM], Optional[str]]:
    settings = settings or load_rag_settings()
    for mid in candidates:
        try:
            print(f"Loading LLM: {mid} …")
            llm = LocalInstructLLM(mid, hf_token=hf_token, settings=settings)
            dev = next(llm.model.parameters()).device
            print(f"Loaded {mid} on {dev}")
            return llm, mid
        except Exception as e:
            print(f"Failed to load {mid}: {e}")
    return None, None


def preview_rows(rows: list, max_rows: int = 30, max_chars: int = 14000) -> str:
    if not rows:
        return ""
    chunk = rows[:max_rows]
    s = json.dumps(chunk, default=str, indent=2)
    if len(s) > max_chars:
        return s[: max_chars - 20] + "\n… (truncated)"
    return s
