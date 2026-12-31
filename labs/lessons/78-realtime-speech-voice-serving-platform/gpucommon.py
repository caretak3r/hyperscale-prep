#!/usr/bin/env python3
"""GPU helpers for the per-lesson labs.

The main path runs on your RTX 3090. If CUDA is not available, or LAB_DEVICE=cpu
is set, the same code runs on the CPU. CPU runs are slower and some numbers
(memory, throughput) differ from the GPU, so compare shapes, not absolutes.
"""
import os
import time

MODEL_ID = os.environ.get("LAB_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")


def device():
    want = os.environ.get("LAB_DEVICE", "auto")
    try:
        import torch
    except ImportError:
        raise SystemExit("PyTorch is not installed. Create a venv and run: pip install torch transformers")
    if want == "cpu":
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    if want == "cuda":
        raise SystemExit("LAB_DEVICE=cuda but CUDA is not available")
    return "cpu"


def dtype_for(dev):
    import torch
    return torch.float16 if dev == "cuda" else torch.float32


def load_causal(dev=None, dtype=None, model_id=None):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    dev = dev or device()
    dtype = dtype or dtype_for(dev)
    mid = model_id or MODEL_ID
    tok = AutoTokenizer.from_pretrained(mid)
    model = AutoModelForCausalLM.from_pretrained(mid, dtype=dtype).to(dev).eval()
    return tok, model


def sync(dev):
    import torch
    if dev == "cuda":
        torch.cuda.synchronize()


def gpu_memory_mb(dev):
    import torch
    if dev == "cuda":
        return torch.cuda.max_memory_allocated() / 2**20
    return None


class Timer:
    def __init__(self, dev):
        self.dev = dev

    def __enter__(self):
        sync(self.dev)
        self.t = time.perf_counter()
        return self

    def __exit__(self, *a):
        sync(self.dev)
        self.ms = (time.perf_counter() - self.t) * 1000


def banner(dev):
    import torch
    name = torch.cuda.get_device_name(0) if dev == "cuda" else "CPU"
    print("device: %s (%s), torch %s, model %s" % (dev, name, torch.__version__, MODEL_ID))
    if dev == "cpu":
        print("CPU fallback: timings and memory differ from the RTX 3090; compare trends, not absolute numbers.")
