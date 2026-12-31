#!/usr/bin/env python3
"""Compare free generation with schema-constrained decoding on your RTX 3090 (CPU fallback).

Asks Qwen2.5-0.5B-Instruct for a JSON object with fields name (string),
replicas (integer) and healthy (boolean), in two modes:
  free         normal generation, then try to parse JSON
  constrained  at every step, mask tokens that cannot continue a valid JSON
               object for the schema (a small character-level grammar)

Prints each output, whether it is valid against the schema, and the time.
The constrained mode is a teaching implementation: it checks candidates by
decoding them, so it is slower per token than production grammar engines.
"""
import json
import sys
import time

import torch

import gpucommon

PROMPTS = [
    "Describe a deployment named web with 3 replicas that is healthy as JSON.",
    "Give JSON for a deployment called api, 5 replicas, not healthy.",
    "Write JSON for the payments deployment with 12 replicas, healthy.",
]
KEYS = ["name", "replicas", "healthy"]


def valid_prefix(s):
    """Return (ok, complete): can s still become a valid object, and is it complete?"""
    i, n = 0, len(s)

    def skip_ws(i):
        while i < n and s[i] in " \n\t":
            i += 1
        return i

    i = skip_ws(i)
    if i == n:
        return True, False
    if s[i] != "{":
        return False, False
    i += 1
    for ki, key in enumerate(KEYS):
        i = skip_ws(i)
        if i == n:
            return True, False
        want = '"%s"' % key
        got = s[i:i + len(want)]
        if not want.startswith(got):
            return False, False
        if len(got) < len(want):
            return True, False
        i += len(want)
        i = skip_ws(i)
        if i == n:
            return True, False
        if s[i] != ":":
            return False, False
        i += 1
        i = skip_ws(i)
        if i == n:
            return True, False
        if key == "name":
            if s[i] != '"':
                return False, False
            j = s.find('"', i + 1)
            if j == -1:
                return all(c.isalnum() or c in "-_ " for c in s[i + 1:]), False
            if not all(c.isalnum() or c in "-_ " for c in s[i + 1:j]):
                return False, False
            i = j + 1
        elif key == "replicas":
            j = i
            while j < n and s[j].isdigit():
                j += 1
            if j == i and j < n:
                return False, False
            if j == n:
                return True, False
            i = j
        else:
            matched = False
            for lit in ("true", "false"):
                got = s[i:i + len(lit)]
                if lit.startswith(got):
                    if len(got) == len(lit):
                        i += len(lit)
                        matched = True
                        break
                    return True, False
            if not matched:
                return False, False
        i = skip_ws(i)
        if ki < len(KEYS) - 1:
            if i == n:
                return True, False
            if s[i] != ",":
                return False, False
            i += 1
    i = skip_ws(i)
    if i == n:
        return True, False
    if s[i] != "}":
        return False, False
    i += 1
    return s[i:].strip() == "", True


def schema_ok(text):
    try:
        obj = json.loads(text)
    except Exception:
        return False
    return (isinstance(obj, dict) and list(obj.keys()) == KEYS and isinstance(obj["name"], str)
            and isinstance(obj["replicas"], int) and not isinstance(obj["replicas"], bool) and isinstance(obj["healthy"], bool))


def chat(tok, prompt, dev):
    msgs = [{"role": "system", "content": "You answer with JSON only."}, {"role": "user", "content": prompt}]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return tok(text, return_tensors="pt").input_ids.to(dev)


def free(tok, model, prompt, dev, max_new=48):
    ids = chat(tok, prompt, dev)
    with torch.no_grad():
        out = model.generate(ids, max_new_tokens=max_new, do_sample=False, pad_token_id=tok.eos_token_id)
    return tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()


def constrained(tok, model, prompt, dev, candidates, max_new=48):
    ids = chat(tok, prompt, dev)
    past, text, steps = None, "", 0
    cur = ids
    eos = tok.eos_token_id
    for _ in range(max_new):
        with torch.no_grad():
            out = model(cur, past_key_values=past, use_cache=True)
        past = out.past_key_values
        logits = out.logits[0, -1].float()
        order = torch.argsort(logits, descending=True)[:200].tolist()
        chosen = None
        for tid in order:
            steps += 1
            if tid == eos:
                if valid_prefix(text)[1]:
                    chosen = "eos"
                    break
                continue
            piece = tok.decode([tid])
            ok, _ = valid_prefix(text + piece)
            if ok:
                chosen = tid
                break
        if chosen is None or chosen == "eos":
            break
        text += tok.decode([chosen])
        cur = torch.tensor([[chosen]], device=dev)
    return text.strip(), steps


def main():
    dev = gpucommon.device()
    gpucommon.banner(dev)
    tok, model = gpucommon.load_causal(dev)
    rows = []
    for p in PROMPTS:
        gpucommon.sync(dev)
        t = time.perf_counter()
        f = free(tok, model, p, dev)
        gpucommon.sync(dev)
        tf = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        c, checks = constrained(tok, model, p, dev, None)
        gpucommon.sync(dev)
        tc = (time.perf_counter() - t) * 1000
        rows.append((p, f, schema_ok(f), tf, c, schema_ok(c), tc, checks))
    for p, f, fok, tf, c, cok, tc, checks in rows:
        print()
        print("prompt: %s" % p)
        print("  free:        %r" % f[:120])
        print("               valid=%s, %.0f ms" % ("yes" if fok else "no", tf))
        print("  constrained: %r" % c[:120])
        print("               valid=%s, %.0f ms, candidate checks %d" % ("yes" if cok else "no", tc, checks))
    fv = sum(1 for r in rows if r[2])
    cv = sum(1 for r in rows if r[5])
    print()
    print("valid outputs: free %d of %d, constrained %d of %d" % (fv, len(rows), cv, len(rows)))


if __name__ == "__main__":
    sys.exit(main())
