#!/usr/bin/env python3
"""Multimodal serving costs on your RTX 3090 (CPU fallback).

Uses HuggingFaceTB/SmolVLM-256M-Instruct. Images are generated locally with
Pillow, so nothing is downloaded except the model.
  1. text-only vs image requests: prompt tokens and time to first token (TTFT)
  2. image resolution vs visual tokens and TTFT
  3. several images in one request
  4. repeated image: encoder output cached by image digest vs recomputed
  5. media admission: reject images above a pixel budget before decoding fully

Prints a table per experiment. Timings on the CPU fallback are illustrative.
"""
import hashlib
import io
import sys
import time

import torch
from PIL import Image, ImageDraw

import gpucommon

MODEL = "HuggingFaceTB/SmolVLM-256M-Instruct"
QUESTION = "Describe this image in one sentence."


def make_image(w, h, seed=0):
    img = Image.new("RGB", (w, h), (240, 240, 250))
    d = ImageDraw.Draw(img)
    for i in range(6):
        x = (seed * 37 + i * 53) % max(1, w - 40)
        y = (seed * 19 + i * 31) % max(1, h - 40)
        color = [(220, 40, 40), (40, 160, 60), (40, 80, 220)][i % 3]
        if i % 2:
            d.rectangle([x, y, x + 40, y + 40], fill=color)
        else:
            d.ellipse([x, y, x + 40, y + 40], fill=color)
    return img


def digest(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return hashlib.sha256(buf.getvalue()).hexdigest()[:12]


class Server:
    def __init__(self, dev):
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self.dev = dev
        self.proc = AutoProcessor.from_pretrained(MODEL)
        self.model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=gpucommon.dtype_for(dev)).to(dev).eval()
        self.cache = {}

    def inputs(self, images):
        content = [{"type": "image"} for _ in images] + [{"type": "text", "text": QUESTION if images else "What is a Kubernetes pod? Answer in one sentence."}]
        text = self.proc.apply_chat_template([{"role": "user", "content": content}], add_generation_prompt=True)
        return self.proc(text=text, images=images or None, return_tensors="pt").to(self.dev)

    def ttft(self, images, max_new=8):
        inp = self.inputs(images)
        gpucommon.sync(self.dev)
        t = time.perf_counter()
        with torch.no_grad():
            out = self.model.generate(**inp, max_new_tokens=max_new, do_sample=False)
        gpucommon.sync(self.dev)
        ms = (time.perf_counter() - t) * 1000
        tokens = int(inp["input_ids"].shape[1])
        answer = self.proc.batch_decode(out[:, tokens:], skip_special_tokens=True)[0].strip().replace("\n", " ")
        return tokens, ms, answer

    def encode(self, img, use_cache):
        key = digest(img)
        if use_cache and key in self.cache:
            return self.cache[key], True
        inp = self.inputs([img])
        with torch.no_grad():
            feats = self.model.model.get_image_features(pixel_values=inp["pixel_values"], pixel_attention_mask=inp.get("pixel_attention_mask"))
        feats = getattr(feats, "pooler_output", feats)
        if isinstance(feats, (tuple, list)):
            feats = feats[0]
        self.cache[key] = feats
        return feats, False


def admit(img_bytes, max_pixels):
    """Check dimensions from the header before decoding the pixels."""
    with Image.open(io.BytesIO(img_bytes)) as im:
        w, h = im.size
    if w * h > max_pixels:
        return False, "%dx%d = %d pixels exceeds %d" % (w, h, w * h, max_pixels)
    return True, "%dx%d = %d pixels" % (w, h, w * h)


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2]


def main():
    dev = gpucommon.device()
    gpucommon.banner(dev)
    print("vision-language model: %s" % MODEL)
    s = Server(dev)
    s.ttft([])

    print()
    print("1. text-only vs one image (median of 3)")
    for label, images in [("text only", []), ("one 512x512 image", [make_image(512, 512)])]:
        runs = [s.ttft(images) for _ in range(3)]
        print("  %-20s prompt tokens %5d, TTFT+decode %6.0f ms, answer: %s" % (label, runs[0][0], median([r[1] for r in runs]), runs[0][2][:60]))

    print()
    print("2. image size and processor settings vs prompt tokens and latency")
    ip = s.proc.image_processor
    default_split = ip.do_image_splitting
    for split in (True, False):
        ip.do_image_splitting = split
        for size in (256, 512, 1024, 2048):
            img = make_image(size, size, seed=size)
            inp = s.inputs([img])
            tiles = int(inp["pixel_values"].shape[1])
            runs = [s.ttft([img]) for _ in range(2)]
            print("  splitting %-3s %4dx%-4d tiles %2d, prompt tokens %5d, TTFT+decode %6.0f ms" % (
                "on" if split else "off", size, size, tiles, runs[0][0], median([r[1] for r in runs])))
    ip.do_image_splitting = default_split
    print("  With splitting on, the processor resizes every image to the same tile grid, so tokens per image stay flat.")
    print("  Processor settings, not the uploaded resolution, decide tokens per image; track prompt tokens per class.")

    print()
    print("3. several images in one request")
    for k in (1, 2, 4):
        imgs = [make_image(512, 512, seed=i) for i in range(k)]
        tokens, ms, _ = s.ttft(imgs)
        print("  %d image(s): prompt tokens %5d, TTFT+decode %6.0f ms" % (k, tokens, ms))

    print()
    print("4. encoder cache: same image requested again")
    img = make_image(1024, 1024, seed=5)
    rows = []
    for label, use_cache in [("first request", True), ("repeat, cache on", True), ("repeat, cache off", False)]:
        if label == "repeat, cache off":
            s.cache.clear()
            use_cache = False
        gpucommon.sync(dev)
        t = time.perf_counter()
        feats, hit = s.encode(img, use_cache)
        gpucommon.sync(dev)
        rows.append((label, hit, (time.perf_counter() - t) * 1000, tuple(feats.shape)))
    for label, hit, ms, shape in rows:
        print("  %-18s cache %s, encoder %6.2f ms, features %s" % (label, "hit " if hit else "miss", ms, shape))

    print()
    print("5. media admission by pixel budget (header check before full decode)")
    budget = 4_000_000
    for size in (1024, 2048, 8000):
        buf = io.BytesIO()
        make_image(size, size).save(buf, format="PNG")
        ok, why = admit(buf.getvalue(), budget)
        print("  %-8s %s: %s" % ("%dx%d" % (size, size), "admit " if ok else "REJECT", why))


if __name__ == "__main__":
    sys.exit(main())
