"""Local open-weight models served by Ollama (https://ollama.com).

Uses the raw completion endpoint (no chat template), exactly mirroring how the
original RoboEval paper prompted open models such as StarCoder / CodeLlama:
the model continues `prompt_prefix + task + prompt_suffix`.
"""
from concurrent.futures import ThreadPoolExecutor
from typing import List
import os
import time

import requests

from models.BaseModel import BaseModel


class OllamaModel(BaseModel):
    def __init__(self, model: str, host: str = None, max_workers: int = 4,
                 num_ctx: int = 4096, seed: int = None):
        self.model = model
        self.host = host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.max_workers = max_workers
        self.num_ctx = num_ctx
        self.seed = seed
        self._counter = 0

    def generate_one(self, prompt: str, stop_sequences: List[str], temperature: float,
                     top_p: float, max_tokens: int, seed: int = None) -> str:
        options = {
            "temperature": temperature,
            "top_p": top_p,
            "num_predict": max_tokens,
            "num_ctx": self.num_ctx,
            "stop": stop_sequences,
        }
        if seed is not None:
            options["seed"] = seed
        payload = {"model": self.model, "prompt": prompt, "raw": True,
                   "stream": False, "options": options, "keep_alive": "30m"}
        for attempt in range(5):
            try:
                r = requests.post(f"{self.host}/api/generate", json=payload, timeout=600)
                r.raise_for_status()
                return r.json()["response"]
            except Exception as e:  # transient server errors: retry with backoff
                print(f"Ollama error ({attempt}): {e}")
                time.sleep(2 ** attempt)
        raise RuntimeError("Ollama generation failed repeatedly")

    def generate(self, prompts: list, stop_sequences: List[str], temperature: float,
                 top_p: float, max_tokens: int):
        """Yields completions in the same order as `prompts` (runs requests concurrently)."""
        def job(i):
            seed = None if self.seed is None else self.seed + i
            return self.generate_one(prompts[i], stop_sequences, temperature, top_p,
                                     max_tokens, seed=seed)
        with ThreadPoolExecutor(max_workers=self.max_workers) as ex:
            for completion in ex.map(job, range(len(prompts))):
                yield completion
