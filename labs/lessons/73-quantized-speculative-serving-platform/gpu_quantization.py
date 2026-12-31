#!/usr/bin/env python3
"""Compare precision and weight-only quantization on your RTX 3090 (CPU fallback).

Measures, for Qwen2.5-0.5B-Instruct:
  fp32, fp16/bf16   memory of the weights and perplexity on a small text sample
  int8, int4        weight-only quantization simulated in PyTorch (per-output-channel
                    symmetric quantization, dequantized back for compute)

The simulated quantization shows the memory and accuracy tradeoff. It does not
use FP8/NVFP4 tensor cores or quantized kernels, so it does not show their speed.
"""
import sys

import torch

import gpucommon

TEXT = (
    "Kubernetes schedules containers onto nodes and restarts them when they fail. "
    "A platform team defines service level objectives and watches error budgets. "
    "Inference servers batch requests to keep the GPU busy while meeting latency targets. "
    "The key value cache stores attention state so each new token does not recompute the past. "
) * 6


def weight_bytes(model):
    return sum(p.numel() * p.element_size() for p in model.parameters())


def quantize_weight_only(model, bits):
    """Symmetric per-output-channel quantization of 2-D weights, stored dequantized."""
    qmax = 2 ** (bits - 1) - 1
    stored = 0
    with torch.no_grad():
        for name, p in model.named_parameters():
            if p.dim() == 2 and "embed" not in name:
                w = p.float()
                scale = w.abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / qmax
                q = torch.clamp(torch.round(w / scale), -qmax - 1, qmax)
                p.copy_((q * scale).to(p.dtype))
                stored += p.numel() * bits / 8 + p.shape[0] * 2
            else:
                stored += p.numel() * p.element_size()
    return stored


def perplexity(tok, model, dev):
    ids = tok(TEXT, return_tensors="pt").input_ids.to(dev)
    with torch.no_grad():
        out = model(ids, labels=ids)
    return float(torch.exp(out.loss.float()))


def main():
    dev = gpucommon.device()
    gpucommon.banner(dev)
    rows = []
    configs = [("fp32", torch.float32, None), ("fp16", torch.float16, None), ("bf16", torch.bfloat16, None),
               ("int8 weight-only", torch.float16 if dev == "cuda" else torch.float32, 8),
               ("int4 weight-only", torch.float16 if dev == "cuda" else torch.float32, 4)]
    for name, dt, bits in configs:
        tok, model = gpucommon.load_causal(dev, dtype=dt)
        size = weight_bytes(model)
        if bits:
            size = quantize_weight_only(model, bits)
        ppl = perplexity(tok, model, dev)
        rows.append([name, "%.0f" % (size / 2**20), "%.2f" % ppl])
        del model
        if dev == "cuda":
            torch.cuda.empty_cache()
    header = ["configuration", "weight memory MiB", "perplexity"]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(header)]
    print("  ".join(h.ljust(w) for h, w in zip(header, widths)))
    for r in rows:
        print("  ".join(x.ljust(w) for x, w in zip(r, widths)))
    print()
    print("Lower perplexity is better. int4 saves the most memory and usually costs the most accuracy.")
    if dev == "cpu":
        print("CPU fallback: fp16 and bf16 run slowly or fall back on CPU; compare memory and perplexity, not speed.")


if __name__ == "__main__":
    sys.exit(main())
