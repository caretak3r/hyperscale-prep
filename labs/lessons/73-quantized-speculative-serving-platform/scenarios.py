"""Scenarios for the Lesson 73 lab: accuracy gates and speculative decoding."""
import labkit


def baseline(impl):
    """Gates and a good draft model."""
    labkit.heading("Baseline: quantized artifacts through the accuracy gate")
    rows = []
    for name, base, cand, signed in [("fp8 weights", 0.812, 0.809, True), ("int8 weight-only", 0.812, 0.806, True)]:
        g = impl.accuracy_gate(base, cand, signed=signed)
        rows.append([name, base, cand, "%.3f" % g["drop"], "pass" if g["passed"] else "fail"])
    labkit.table(rows, ["artifact", "base score", "candidate score", "drop", "gate"])
    r = impl.spec_decode(4, 0.85)
    print("speculative decoding, draft length 4, acceptance 85%%: acceptance rate %s, mean tokens per step %.2f, speedup %.2fx" % (
        labkit.pct(r["acceptance_rate"]), r["mean_accept_length"], r["speedup"]))


def drill(impl):
    """Break it: accuracy drops, unsigned artifacts, low acceptance."""
    labkit.heading("Drill A: release gates")
    rows = []
    for name, base, cand, signed in [("fp8", 0.812, 0.809, True), ("int4, large drop", 0.812, 0.771, True),
                                     ("int8 unsigned", 0.812, 0.807, False), ("int4 unsigned and large drop", 0.812, 0.760, False)]:
        g = impl.accuracy_gate(base, cand, signed=signed)
        rows.append([name, "%.3f" % g["drop"], "pass" if g["passed"] else "fail", ", ".join(g["reasons"]) or "-"])
    labkit.table(rows, ["artifact", "drop", "gate", "reasons"])

    labkit.heading("Drill B: speculative decoding speedup by acceptance and draft length")
    lens = (1, 2, 4, 8)
    rows = []
    for p in (0.95, 0.8, 0.6, 0.3):
        row = [labkit.pct(p)]
        for k in lens:
            row.append("%.2fx" % impl.spec_decode(k, p)["speedup"])
        rows.append(row)
    labkit.table(rows, ["accept prob"] + ["draft %d" % k for k in lens])
    print("Draft cost is 0.2 of a target pass per drafted token. Speedup below 1.00x means speculation slows decoding.")

    labkit.heading("Drill C: best draft length")
    rows = []
    for p in (0.95, 0.8, 0.6, 0.3):
        c = impl.choose_draft_len(p)
        rows.append([labkit.pct(p), c["best_len"], "%.2fx" % c["best_speedup"]])
    labkit.table(rows, ["accept prob", "best draft length", "speedup"])


def security(impl):
    """Hardening: release artifacts."""
    labkit.heading("Security: quantized release artifacts")
    rows = [("artifacts", "signed and pinned by digest", "ok"),
            ("artifacts", "downloaded from public hub without verification", "REVIEW"),
            ("quantization code", "pinned versions, reviewed", "ok"),
            ("eval suite", "pinned, results recorded per digest", "ok"),
            ("draft models", "same provenance checks as target models", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: acceptance and latency."""
    labkit.heading("SRE: SLIs from the lesson")
    r = impl.spec_decode(4, 0.8)
    print("acceptance rate %s; acceptance length %.2f" % (labkit.pct(r["acceptance_rate"]), r["mean_accept_length"]))
    print("inter-token latency p50: 9.8 ms without speculation, 6.1 ms with speculation (illustrative)")
    print("quality gate: 5 of 5 quantized artifacts passed on the pinned eval suite")
    print("Example SLOs: ITL within target per traffic class; every released artifact passes the quality gate.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
