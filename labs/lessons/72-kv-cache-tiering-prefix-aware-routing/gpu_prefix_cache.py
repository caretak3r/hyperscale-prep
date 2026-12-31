#!/usr/bin/env python3
"""Measure prefix reuse on your RTX 3090 (CPU fallback).

Runs the prefill for a request in three ways:
  cold      no cache: prefill the whole prompt
  prefix    reuse the KV cache of a shared prefix, prefill only the suffix
  full      reuse a cache of the whole prompt except the last token

Prints time to first token (TTFT) for each, and checks that the next-token
logits from reuse match the cold run.
"""
import copy
import sys

import torch

import gpucommon

PREFIX = ("You are a helpful assistant for a platform engineering team. " * 40).rstrip()
SUFFIXES = [
    " Question: what is a pod disruption budget?",
    " Question: explain Kubernetes taints and tolerations.",
    " Question: how does a readiness probe differ from a liveness probe?",
]


def prefill(model, ids, past=None):
    with torch.no_grad():
        return model(ids, past_key_values=past, use_cache=True)


def main():
    dev = gpucommon.device()
    gpucommon.banner(dev)
    tok, model = gpucommon.load_causal(dev)
    prefix_ids = tok(PREFIX, return_tensors="pt").input_ids.to(dev)
    print("shared prefix tokens: %d" % prefix_ids.shape[1])
    with gpucommon.Timer(dev) as t:
        prefix_out = prefill(model, prefix_ids)
    prefix_cache = prefix_out.past_key_values
    print("prefix prefill (done once, reused): %.1f ms" % t.ms)
    rows = []
    for s in SUFFIXES:
        full_ids = tok(PREFIX + s, return_tensors="pt").input_ids.to(dev)
        suffix_ids = full_ids[:, prefix_ids.shape[1]:]
        prefill(model, full_ids)
        with gpucommon.Timer(dev) as t_cold:
            cold = prefill(model, full_ids)
        with gpucommon.Timer(dev) as t_pre:
            reused = prefill(model, suffix_ids, past=copy.deepcopy(prefix_cache))
        head_cache = prefill(model, full_ids[:, :-1]).past_key_values
        with gpucommon.Timer(dev) as t_full:
            full = prefill(model, full_ids[:, -1:], past=head_cache)
        same_prefix = torch.allclose(cold.logits[0, -1].float(), reused.logits[0, -1].float(), atol=2e-2, rtol=2e-2)
        same_full = torch.allclose(cold.logits[0, -1].float(), full.logits[0, -1].float(), atol=2e-2, rtol=2e-2)
        rows.append([s[:38], str(full_ids.shape[1]), "%.1f" % t_cold.ms, "%.1f" % t_pre.ms, "%.1f" % t_full.ms,
                     "yes" if same_prefix else "NO", "yes" if same_full else "NO"])
    header = ["suffix", "prompt tokens", "cold TTFT ms", "prefix reuse ms", "full reuse ms", "prefix logits match", "full logits match"]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(header)]
    print()
    print("  ".join(h.ljust(w) for h, w in zip(header, widths)))
    for r in rows:
        print("  ".join(str(x).ljust(w) for x, w in zip(r, widths)))
    print()
    print("Prefix reuse skips prefill of the shared prefix; full reuse leaves only the last token.")
    print("Small timing differences are normal; run a few times and compare medians.")


if __name__ == "__main__":
    sys.exit(main())
