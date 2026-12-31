#!/usr/bin/env python3
"""Speech recognition latency on your RTX 3090 (CPU fallback).

Uses openai/whisper-tiny. Audio is generated locally: ffmpeg's flite filter
synthesizes a sentence, so no audio download or TTS model is needed.
  1. transcribe the utterance and measure latency and real-time factor (RTF)
  2. streaming simulation: transcribe growing prefixes (partial results) and
     show partial latency as audio accumulates
  3. batch several utterances and compare throughput with one at a time
  4. a simple energy-based end-of-turn detector and its silence timeout

RTF = compute time / audio duration. RTF below 1 means faster than real time.
"""
import subprocess
import sys
import time
import wave

import numpy as np
import torch

import gpucommon

MODEL = "openai/whisper-tiny"
SENTENCE = "Please schedule the training job on four GPUs and send me the results when it finishes."


def synth(path, text=SENTENCE):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
                    "-i", "flite=text='%s':voice=awb" % text.replace("'", ""), "-ar", "16000", "-ac", "1", path], check=True)


def read_wav(path):
    with wave.open(path, "rb") as w:
        assert w.getframerate() == 16000 and w.getnchannels() == 1
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return data


class ASR:
    def __init__(self, dev):
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        self.dev = dev
        self.proc = WhisperProcessor.from_pretrained(MODEL)
        self.model = WhisperForConditionalGeneration.from_pretrained(MODEL, dtype=gpucommon.dtype_for(dev)).to(dev).eval()

    def transcribe(self, audios):
        feats = self.proc(audios, sampling_rate=16000, return_tensors="pt").input_features.to(self.dev, gpucommon.dtype_for(self.dev))
        with torch.no_grad():
            ids = self.model.generate(feats, language="en", task="transcribe", max_new_tokens=64)
        return [t.strip() for t in self.proc.batch_decode(ids, skip_special_tokens=True)]


def timed(dev, fn):
    gpucommon.sync(dev)
    t = time.perf_counter()
    r = fn()
    gpucommon.sync(dev)
    return r, time.perf_counter() - t


def wer(ref, hyp):
    r = [w.strip(".,!?").lower() for w in ref.split()]
    h = [w.strip(".,!?").lower() for w in hyp.split()]
    d = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        prev, d[0] = d[0], i
        for j, hw in enumerate(h, 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (rw != hw))
            prev, d[j] = d[j], cur
    return d[len(h)] / max(1, len(r))


def end_of_turn(audio, sr=16000, frame_ms=20, silence_ms=600, threshold=0.01):
    """Return the time (s) at which silence_ms of low-energy audio followed speech."""
    n = int(sr * frame_ms / 1000)
    spoke, silent = False, 0
    for i in range(0, len(audio) - n + 1, n):
        rms = float(np.sqrt(np.mean(audio[i:i + n] ** 2)))
        if rms >= threshold:
            spoke, silent = True, 0
        elif spoke:
            silent += frame_ms
            if silent >= silence_ms:
                return (i + n) / sr
    return None


def main():
    dev = gpucommon.device()
    gpucommon.banner(dev)
    print("speech model: %s" % MODEL)
    synth("lab78_utterance.wav")
    audio = read_wav("lab78_utterance.wav")
    dur = len(audio) / 16000
    asr = ASR(dev)
    asr.transcribe([audio])

    print()
    print("1. full utterance: %.2f s of audio" % dur)
    runs = []
    for _ in range(3):
        text, t = timed(dev, lambda: asr.transcribe([audio]))
        runs.append(t)
    t = sorted(runs)[1]
    print("  transcript: %s" % text[0])
    print("  WER vs the synthesized sentence: %.2f; latency %.0f ms; RTF %.3f" % (wer(SENTENCE, text[0]), t * 1000, t / dur))

    print()
    print("2. streaming simulation: partial transcripts on growing prefixes")
    print("  audio so far  partial latency  partial transcript")
    for frac in (0.25, 0.5, 0.75, 1.0):
        part = audio[: int(len(audio) * frac)]
        text, t = timed(dev, lambda: asr.transcribe([part]))
        print("  %8.2f s  %11.0f ms  %s" % (len(part) / 16000, t * 1000, text[0][:70]))
    print("  Whisper pads every input to 30 s, so partial latency stays roughly flat as audio grows.")

    print()
    print("3. batching: 8 utterances")
    batch = [audio] * 8
    _, t1 = timed(dev, lambda: [asr.transcribe([a]) for a in batch])
    _, tb = timed(dev, lambda: asr.transcribe(batch))
    print("  one at a time: %.0f ms total, %.2f utterances/s" % (t1 * 1000, 8 / t1))
    print("  batch of 8:    %.0f ms total, %.2f utterances/s" % (tb * 1000, 8 / tb))

    print()
    print("4. end-of-turn detection by trailing silence")
    silence = np.zeros(int(16000 * 1.5), dtype=np.float32)
    padded = np.concatenate([audio, silence])
    for timeout in (300, 600, 1200):
        eot = end_of_turn(padded, silence_ms=timeout)
        print("  silence timeout %4d ms: end of turn declared at %s s (audio ends at %.2f s)" % (
            timeout, "%.2f" % eot if eot is not None else "never", dur))
    print("  A longer timeout adds dead air before the agent responds; a shorter one cuts off pauses mid-sentence.")


if __name__ == "__main__":
    sys.exit(main())
