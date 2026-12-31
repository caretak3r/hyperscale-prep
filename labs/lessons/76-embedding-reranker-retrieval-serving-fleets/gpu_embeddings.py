#!/usr/bin/env python3
"""Embedding and reranking on your RTX 3090 (CPU fallback).

Uses sentence-transformers/all-MiniLM-L6-v2 (22M parameters) through transformers:
  1. embed a small document set and a few queries, rank by cosine similarity
  2. compare single-item vs batched embedding throughput
  3. rerank the top 5 candidates with a cross-encoder reranker
     (cross-encoder/ms-marco-MiniLM-L-6-v2) and show the extra cost
  4. show what happens when documents and queries come from different spaces
     (documents embedded with mean pooling, queries with the wrong pooling)

Prints recall of the expected document at rank 1 and latency per batch.
"""
import sys
import time

import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

import gpucommon

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"

DOCS = [
    "Kubernetes schedules pods onto nodes based on resource requests.",
    "A GPU device plugin advertises nvidia.com/gpu resources to the kubelet.",
    "The KV cache stores attention keys and values so decoding does not recompute them.",
    "Prefix caching reuses KV blocks for requests that share a prompt prefix.",
    "Quantization stores weights in int8 or int4 to reduce memory.",
    "LoRA adapters are small trainable matrices added to a frozen base model.",
    "Autoscaling adds replicas when queue depth or utilization rises.",
    "Mutual TLS authenticates both sides of a connection with certificates.",
    "Object storage holds model weights and checkpoints durably.",
    "Prometheus scrapes metrics and evaluates alerting rules.",
    "Bread is baked from flour, water, yeast and salt.",
    "The Pacific Ocean is the largest ocean on Earth.",
]
QUERIES = [
    ("How does Kubernetes decide where to run pods?", 0),
    ("What lets pods request GPUs in Kubernetes?", 1),
    ("Why is decoding faster with cached keys and values?", 2),
    ("How can requests with the same system prompt share work?", 3),
    ("How do int4 weights save GPU memory?", 4),
    ("What are small trainable matrices on a frozen model?", 5),
    ("How does a service add replicas under load?", 6),
    ("How do both client and server prove identity with certificates?", 7),
]


def embed(tok, model, texts, dev, pooling="mean", batch=32):
    out = []
    for i in range(0, len(texts), batch):
        enc = tok(texts[i:i + batch], padding=True, truncation=True, max_length=128, return_tensors="pt").to(dev)
        with torch.no_grad():
            h = model(**enc).last_hidden_state
        if pooling == "mean":
            mask = enc["attention_mask"].unsqueeze(-1).to(h.dtype)
            e = (h * mask).sum(1) / mask.sum(1)
        else:
            e = h[:, 0]
        out.append(F.normalize(e.float(), dim=-1).cpu())
    return torch.cat(out)


def timed(dev, fn):
    gpucommon.sync(dev)
    t = time.perf_counter()
    r = fn()
    gpucommon.sync(dev)
    return r, (time.perf_counter() - t) * 1000


def main():
    dev = gpucommon.device()
    gpucommon.banner(dev)
    print("embedding model: %s" % MODEL)
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModel.from_pretrained(MODEL, dtype=gpucommon.dtype_for(dev)).to(dev).eval()
    embed(tok, model, ["warmup"], dev)

    docs, t_docs = timed(dev, lambda: embed(tok, model, DOCS, dev))
    queries = [q for q, _ in QUERIES]
    q, t_q = timed(dev, lambda: embed(tok, model, queries, dev))
    sims = q @ docs.T
    top1 = sims.argmax(1).tolist()
    hits = sum(1 for (_, want), got in zip(QUERIES, top1) if want == got)
    print()
    print("retrieval over %d documents: recall@1 %d of %d (embed documents %.0f ms, queries %.0f ms)" % (len(DOCS), hits, len(QUERIES), t_docs, t_q))
    for (text, want), got, row in zip(QUERIES, top1, sims):
        order = row.argsort(descending=True)[:3].tolist()
        print("  %-62s top1=%s  top3=%s" % (text[:62], "hit" if got == want else "miss (doc %d)" % got, order))

    print()
    print("throughput: single inputs vs batches")
    big = (DOCS * 8)[:96]
    for b in (1, 8, 32, 96):
        _, ms = timed(dev, lambda: embed(tok, model, big, dev, batch=b))
        print("  batch %3d: %6.0f ms for %d documents, %7.1f documents/s" % (b, ms, len(big), len(big) / (ms / 1000)))

    print()
    print("rerank: retrieve top 5 by embedding, then rescore the 5 candidates with a cross-encoder")
    from transformers import AutoModelForSequenceClassification
    rtok = AutoTokenizer.from_pretrained(RERANKER)
    reranker = AutoModelForSequenceClassification.from_pretrained(RERANKER, dtype=gpucommon.dtype_for(dev)).to(dev).eval()

    def rerank(text, cands):
        enc = rtok([text] * len(cands), [DOCS[c] for c in cands], padding=True, truncation=True, return_tensors="pt").to(dev)
        with torch.no_grad():
            return reranker(**enc).logits.float().view(-1).cpu()

    rr_hits = ret_hits = 0
    t_retr = t_rer = 0.0
    for text, want in QUERIES:
        qv, a = timed(dev, lambda: embed(tok, model, [text], dev))
        t_retr += a
        cands = (qv @ docs.T)[0].argsort(descending=True)[:5].tolist()
        scores, b = timed(dev, lambda: rerank(text, cands))
        t_rer += b
        best = cands[int(scores.argmax())]
        ret_hits += cands[0] == want
        rr_hits += best == want
        print("  %-62s retrieval top1 doc %d, reranked top1 doc %d (want %d)" % (text[:62], cands[0], best, want))
    print("  recall@1: retrieval %d of %d, after rerank %d of %d; retrieval %.0f ms, rerank %.0f ms total for %d queries" % (
        ret_hits, len(QUERIES), rr_hits, len(QUERIES), t_retr, t_rer, len(QUERIES)))

    print()
    print("space mismatch: the index was built with an older embedding version")
    # Simulate a re-embedding migration that only finished halfway: the first half of the
    # documents still holds vectors from the old embedding version (a different space,
    # represented here by fixed random unit vectors), the second half is re-embedded.
    gen = torch.Generator().manual_seed(1)
    docs_old = F.normalize(torch.randn(docs.shape, generator=gen), dim=-1)
    half = len(DOCS) // 2
    mixed = torch.cat([docs_old[:half], docs[half:]])
    mixed_hits = sum(1 for (_, want), got in zip(QUERIES, (q @ mixed.T).argmax(1).tolist()) if want == got)
    print("  recall@1 with a half-migrated index: %d of %d (fully migrated: %d of %d)" % (mixed_hits, len(QUERIES), hits, len(QUERIES)))
    print("  The embedding space is a contract: model, version, pooling and normalization must match between index and queries.")
    print("  During a re-embedding migration, serve queries from one complete index version and switch with an alias.")


if __name__ == "__main__":
    sys.exit(main())
