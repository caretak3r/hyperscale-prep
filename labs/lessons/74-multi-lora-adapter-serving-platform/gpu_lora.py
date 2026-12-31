#!/usr/bin/env python3
"""Train small LoRA adapters on your RTX 3090 (CPU fallback) and serve them.

Trains two rank-8 LoRA adapters on the attention projections of
Qwen2.5-0.5B-Instruct:
  adapter A learns to answer with a fixed prefix "PLATFORM: "
  adapter B learns to answer in upper case

Then it generates with the base model and each adapter, measures adapter
switch time, and estimates adapter memory. Set LAB_STEPS to change training steps.
"""
import os
import sys
import time

import torch
import torch.nn as nn

import gpucommon

STEPS = int(os.environ.get("LAB_STEPS", "60"))
RANK = 8

DATA_A = [("What is a pod?", "PLATFORM: A pod is the smallest deployable unit in Kubernetes."),
          ("What is a node?", "PLATFORM: A node is a machine that runs pods."),
          ("What is a service?", "PLATFORM: A service gives pods a stable network endpoint."),
          ("What is a deployment?", "PLATFORM: A deployment manages replica sets and rollouts.")]
DATA_B = [("Say hello", "HELLO, HOW CAN I HELP YOU TODAY?"),
          ("Say goodbye", "GOODBYE, HAVE A GREAT DAY."),
          ("Say thanks", "THANK YOU VERY MUCH."),
          ("Say welcome", "WELCOME TO THE PLATFORM.")]
PROMPTS = ["What is a pod?", "Say hello"]


class LoRALinear(nn.Module):
    def __init__(self, base, rank=RANK, alpha=16):
        super().__init__()
        self.base = base
        for p in self.base.parameters():
            p.requires_grad = False
        self.a = nn.Parameter(torch.zeros(rank, base.in_features))
        self.b = nn.Parameter(torch.zeros(base.out_features, rank))
        nn.init.kaiming_uniform_(self.a, a=5 ** 0.5)
        self.scale = alpha / rank
        self.enabled = True

    def forward(self, x):
        out = self.base(x)
        if self.enabled:
            out = out + (x.to(self.a.dtype) @ self.a.t() @ self.b.t()).to(out.dtype) * self.scale
        return out


def add_lora(model):
    layers = []
    for layer in model.model.layers:
        for name in ("q_proj", "v_proj"):
            lin = LoRALinear(getattr(layer.self_attn, name)).to(next(model.parameters()).device)
            setattr(layer.self_attn, name, lin)
            layers.append(lin)
    return layers


def set_adapter(layers, state, enabled=True):
    for lin, (a, b) in zip(layers, state):
        with torch.no_grad():
            lin.a.copy_(a)
            lin.b.copy_(b)
        lin.enabled = enabled


def snapshot(layers):
    return [(lin.a.detach().clone(), lin.b.detach().clone()) for lin in layers]


def chat_ids(tok, prompt, answer=None):
    msgs = [{"role": "user", "content": prompt}]
    prefix = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    if answer is None:
        return tok(prefix, return_tensors="pt").input_ids, None
    full = tok(prefix + answer + tok.eos_token, return_tensors="pt").input_ids
    plen = tok(prefix, return_tensors="pt").input_ids.shape[1]
    labels = full.clone()
    labels[:, :plen] = -100
    return full, labels


def train(tok, model, layers, data, dev):
    params = [p for lin in layers for p in (lin.a, lin.b)]
    opt = torch.optim.AdamW(params, lr=2e-3)
    losses = []
    for step in range(STEPS):
        prompt, answer = data[step % len(data)]
        ids, labels = chat_ids(tok, prompt, answer)
        out = model(ids.to(dev), labels=labels.to(dev))
        opt.zero_grad()
        out.loss.backward()
        opt.step()
        losses.append(out.loss.item())
    return losses


def generate(tok, model, prompt, dev, n=16):
    ids, _ = chat_ids(tok, prompt)
    with torch.no_grad():
        out = model.generate(ids.to(dev), max_new_tokens=n, do_sample=False, pad_token_id=tok.eos_token_id)
    return tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip().replace("\n", " ")


def main():
    dev = gpucommon.device()
    gpucommon.banner(dev)
    tok, model = gpucommon.load_causal(dev, dtype=torch.float32)
    for p in model.parameters():
        p.requires_grad = False
    layers = add_lora(model)
    n_lora = sum(lin.a.numel() + lin.b.numel() for lin in layers)
    print("LoRA layers: %d, trainable parameters: %d (%.2f MiB in fp32)" % (len(layers), n_lora, n_lora * 4 / 2**20))

    t = time.perf_counter()
    la = train(tok, model, layers, DATA_A, dev)
    state_a = snapshot(layers)
    lb = train(tok, model, layers, DATA_B, dev)
    state_b = snapshot(layers)
    print("training: %d steps per adapter, %.1f s total; loss A %.2f -> %.2f, loss B %.2f -> %.2f" % (
        STEPS, time.perf_counter() - t, la[0], la[-1], lb[0], lb[-1]))

    rows = []
    for prompt in PROMPTS:
        set_adapter(layers, state_a, enabled=False)
        base = generate(tok, model, prompt, dev)
        set_adapter(layers, state_a)
        a = generate(tok, model, prompt, dev)
        set_adapter(layers, state_b)
        b = generate(tok, model, prompt, dev)
        rows.append([prompt, base[:40], a[:40], b[:40]])
    header = ["prompt", "base", "adapter A", "adapter B"]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(header)]
    print()
    print("  ".join(h.ljust(w) for h, w in zip(header, widths)))
    for r in rows:
        print("  ".join(x.ljust(w) for x, w in zip(r, widths)))

    times = []
    for i in range(20):
        gpucommon.sync(dev)
        t = time.perf_counter()
        set_adapter(layers, state_a if i % 2 == 0 else state_b)
        gpucommon.sync(dev)
        times.append((time.perf_counter() - t) * 1000)
    times.sort()
    print()
    print("adapter switch (copy weights into LoRA layers): median %.3f ms" % times[len(times) // 2])
    print("Adapter A should start answers with PLATFORM:, adapter B should answer in upper case, after enough steps.")


if __name__ == "__main__":
    sys.exit(main())
