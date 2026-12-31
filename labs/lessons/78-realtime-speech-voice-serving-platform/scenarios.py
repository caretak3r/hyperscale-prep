"""Scenarios for the Lesson 78 lab: turn latency, barge-in and stream slots."""
import random

import labkit


def baseline(impl):
    """A healthy voice turn."""
    labkit.heading("Baseline: turn latency budget of 1,200 ms")
    stages = {"endpoint": 500, "asr": 150, "llm_ttft": 250, "tts_first_audio": 120, "network": 60}
    r = impl.turn_latency(stages)
    labkit.table([[k, v] for k, v in stages.items()] + [["total", r["total_ms"]]], ["stage", "ms"])
    print("within budget: %s; largest stage: %s" % ("yes" if r["within_budget"] else "no", r["largest_stage"]))


def drill(impl):
    """Break it: slow turns, buffered audio and leaked slots."""
    labkit.heading("Drill A: turn latency under slow stages")
    cases = [("healthy", {"endpoint": 500, "asr": 150, "llm_ttft": 250, "tts_first_audio": 120, "network": 60}),
             ("turn-detector fallback", {"endpoint": 1100, "asr": 150, "llm_ttft": 250, "tts_first_audio": 120, "network": 60}),
             ("LLM TTFT tail", {"endpoint": 500, "asr": 150, "llm_ttft": 900, "tts_first_audio": 120, "network": 60}),
             ("slow TTS first audio", {"endpoint": 500, "asr": 150, "llm_ttft": 250, "tts_first_audio": 450, "network": 60})]
    rows = []
    for label, stages in cases:
        r = impl.turn_latency(stages)
        rows.append([label, r["total_ms"], "yes" if r["within_budget"] else "no", r["over_ms"], r["largest_stage"]])
    labkit.table(rows, ["case", "turn ms", "within budget", "over ms", "largest stage"])

    labkit.heading("Drill B: barge-in with audio buffered ahead of real time")
    rows = []
    for label, buffered in (("small buffer", 100), ("moderate buffer", 400), ("TTS runs far ahead", 1200)):
        events = [{"time_ms": i, "buffered_ms": buffered + (i % 5) * 20} for i in range(40)]
        r = impl.barge_in(events)
        rows.append([label, r["p95_ms"], r["max_ms"]])
    labkit.table(rows, ["case", "stop latency p95 ms", "max ms"])

    labkit.heading("Drill C: leaked stream slots")
    rows = []
    for leak_share in (0.0, 0.05, 0.2):
        rng = random.Random(8)
        events, live, sid = [], [], 0
        for _ in range(400):
            if live and rng.random() < 0.5:
                s = live.pop(rng.randrange(len(live)))
                events.append(("leak" if rng.random() < leak_share else "end", s))
            else:
                sid += 1
                events.append(("start", sid))
                live.append(sid)
        r = impl.slot_capacity(events, 40)
        rows.append([labkit.pct(leak_share), r["admitted"], r["rejected"], r["leaked"], labkit.pct(r["saturation"])])
    labkit.table(rows, ["leak share", "admitted", "rejected", "leaked slots", "final saturation"])
    print("Capacity 40 slots.")


def security(impl):
    """Hardening: voice sessions."""
    labkit.heading("Security: realtime voice sessions")
    rows = [("stream tokens", "ephemeral, scoped, short TTL, minted server-side", "ok"),
            ("stream tokens", "long-lived tokens embedded in clients", "REVIEW"),
            ("TURN", "ephemeral credentials, no private or metadata peers", "ok"),
            ("abuse", "limits on session length and audio faster than real time", "ok"),
            ("recordings", "encrypted, retention enforced, recorder-only access", "ok"),
            ("voice cloning", "consent and provenance recorded per voice", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: turn latency, barge-in and slots."""
    labkit.heading("SRE: SLIs from the lesson")
    r = impl.turn_latency({"endpoint": 520, "asr": 160, "llm_ttft": 280, "tts_first_audio": 130, "network": 70})
    print("turn latency: %d ms, within 1,200 ms budget: %s" % (r["total_ms"], "yes" if r["within_budget"] else "no"))
    b = impl.barge_in([{"time_ms": i, "buffered_ms": 150 + (i % 7) * 30} for i in range(50)])
    print("barge-in stop latency p95: %d ms" % b["p95_ms"])
    s = impl.slot_capacity([("start", i) for i in range(30)], 40)
    print("stream-slot saturation: %s" % labkit.pct(s["saturation"]))
    print("ASR real-time factor comes from the GPU step; TTS time to first audio comes from the TTS tier.")
    print("Example SLOs: turn latency p95 within budget per tier; barge-in stop latency within target; slot saturation below 85%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
