#!/usr/bin/env python3
"""Learn (Socratic) builder for hyperscale-prep.

Turns a hand-reviewed lesson spec (scripts/learn/specs/NN.yaml) into:
  * a narrated Socratic video (slides + Kokoro TTS + ffmpeg, 1280x720 H.264/AAC, VTT captions)
  * a poster PNG and caption VTT in public/learn/
  * an MDX page in pages/learn/ (video, walkthrough, quiz, explain-it-back)
and keeps pages/learn/index.mdx + _meta.json in sync with what is built.

Run through the wrapper:  scripts/learn/learn <command> <range>
Commands: context | check | render | page | index | upload | verify | build | ship
Ranges:   1-3  |  4,7,9-12  |  all
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "scripts" / "learn"
SPECS = HERE / "specs"
WORK = HERE / "work"                      # gitignored render cache (MP4s live here on the box)
PAGES = REPO / "pages" / "learn"
PUBLIC = REPO / "public" / "learn"
LESSONS = REPO / "pages" / "lessons"
TTS_HOME = Path(os.environ.get("LEARN_TTS_HOME", "/home/box/learn-tts"))
GH_REPO = os.environ.get("LEARN_GH_REPO", "caretak3r/hyperscale-prep")
TAG = os.environ.get("LEARN_RELEASE_TAG", "learn-videos-v1")
VOICE = os.environ.get("LEARN_VOICE", "af_heart")
SPEED = float(os.environ.get("LEARN_SPEED", "1.0"))
BASE = "/hyperscale-prep"
SITE = "https://silent.engineer" + BASE
W, H = 1280, 720
SR = 24000

# ---------------------------------------------------------------- helpers

def die(msg):
    print("ERROR: " + msg, file=sys.stderr); sys.exit(1)

def load_yaml(p):
    import yaml
    return yaml.safe_load(Path(p).read_text())

def lesson_meta():
    return json.loads((LESSONS / "_meta.json").read_text())

def lesson_slug(n):
    for slug in lesson_meta():
        if slug.startswith("%02d-" % n):
            return slug
    die("no lesson %d in pages/lessons/_meta.json" % n)

def parse_range(r):
    slugs = lesson_meta()
    allnums = sorted(int(s[:2]) for s in slugs if re.match(r"^\d\d-", s))
    if r == "all":
        return allnums
    out = []
    for part in r.split(","):
        if "-" in part:
            a, b = part.split("-"); out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out

def lesson_src(n):
    return (LESSONS / (lesson_slug(n) + ".mdx")).read_text()

def lesson_png(n):
    m = re.search(r"!\[[^\]]*\]\((/[^)]+\.png)\)", lesson_src(n))
    return (REPO / "public" / m.group(1).lstrip("/")) if m else None

def spec_path(n):
    return SPECS / ("%02d.yaml" % n)

def strip_md(s):
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s.replace("**", "").replace("`", "").replace("*", "").strip()

def sentences(text):
    text = " ".join(text.split())
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'(])", text)
    return [p.strip() for p in parts if p.strip()]

def fmt_ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return "%02d:%02d:%06.3f" % (h, m, s)

def mmss(t):
    return "%d:%02d" % (int(t // 60), int(round(t % 60)) if round(t % 60) < 60 else 59)

# ---------------------------------------------------------------- context (authoring pack)

def cmd_context(n):
    src = lesson_src(n)
    src = re.sub(r"\n## Watch[^\n]*\(talks[\s\S]*?(?=\n## Quick self-check|\n## Self-check|$)", "\n", src)
    src = re.sub(r"\n## References[\s\S]*?(?=\n## |$)", "\n", src)
    d = WORK / ("%02d" % n); d.mkdir(parents=True, exist_ok=True)
    out = d / "context.md"
    out.write_text("<!-- authoring pack for lesson %02d; write specs/%02d.yaml from this ONLY (see AUTHORING.md) -->\n" % (n, n) + src)
    print("%02d context -> %s (%d chars)%s" % (n, out.relative_to(REPO), len(src), "" if spec_path(n).exists() else "  [spec missing]"))

# ---------------------------------------------------------------- check (schema + grounding)

NUM_RE = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(\s?%|\s?(?:GB|MB|ms|s|K))?")

def spec_texts(spec):
    """Yield (where, text) for every learner-facing string in a spec."""
    for i, b in enumerate(spec.get("video", [])):
        for k in ("heading", "sub", "q", "say", "caption"):
            if b.get(k): yield ("video[%d].%s" % (i, k), str(b[k]))
        for j, x in enumerate(b.get("bullets", []) or []):
            yield ("video[%d].bullets[%d]" % (i, j), str(x))
    for i, w in enumerate(spec.get("walkthrough", [])):
        for k in ("q", "hint", "answer"):
            yield ("walkthrough[%d].%s" % (i, k), str(w.get(k, "")))
    for i, q in enumerate(spec.get("quiz", [])):
        for k in ("q", "answer", "explain"):
            if q.get(k) is not None and not isinstance(q.get(k), int): yield ("quiz[%d].%s" % (i, k), str(q[k]))
        for j, o in enumerate(q.get("options", []) or []):
            yield ("quiz[%d].options[%d]" % (i, j), str(o))
    eb = spec.get("explain_back", {})
    for k in ("prompt", "answer"):
        if eb.get(k): yield ("explain_back." + k, str(eb[k]))

def norm_num(s):
    return s.replace(",", "")

def cmd_check(n, quiet=False):
    p = spec_path(n)
    if not p.exists(): die("missing %s" % p)
    spec = load_yaml(p)
    errs, warns = [], []
    if spec.get("lesson") != n: errs.append("lesson field != %d" % n)
    wt, qz = spec.get("walkthrough", []), spec.get("quiz", [])
    if not 6 <= len(wt) <= 10: errs.append("walkthrough needs 6-10 questions (has %d)" % len(wt))
    if not 8 <= len(qz) <= 12: errs.append("quiz needs 8-12 questions (has %d)" % len(qz))
    kinds = {q.get("kind") for q in qz}
    for need in ("mc", "scenario", "capacity", "security"):
        if need not in kinds: errs.append("quiz missing a '%s' question" % need)
    for i, q in enumerate(qz):
        if q.get("kind") == "mc":
            if not isinstance(q.get("answer"), int) or not (0 <= q["answer"] < len(q.get("options", []))):
                errs.append("quiz[%d] mc answer index out of range" % i)
            if not q.get("explain"): errs.append("quiz[%d] mc needs explain" % i)
        elif not q.get("answer"): errs.append("quiz[%d] needs answer" % i)
    for i, w in enumerate(wt):
        if not (w.get("q") and w.get("hint") and w.get("answer")): errs.append("walkthrough[%d] needs q/hint/answer" % i)
    if not spec.get("explain_back", {}).get("answer"): errs.append("explain_back.answer missing")
    vids = spec.get("video", [])
    nq = sum(1 for b in vids if b.get("slide") == "question")
    if nq < 3: errs.append("video needs >= 3 question beats (has %d)" % nq)
    words = sum(len(strip_md(b.get("say", "")).split()) for b in vids)
    est = words / 2.55 + sum(int(b.get("pause", 6)) for b in vids if b.get("slide") == "question") + len(vids) * 1.1
    if not 180 <= est <= 365: warns.append("estimated video length %.0fs outside 3-6 min (%d words)" % (est, words))
    # grounding: every number must appear in the lesson MDX or be listed under derived:
    src_nums = {norm_num(m.group(1)) for m in NUM_RE.finditer(lesson_src(n))}
    declared = {norm_num(str(d["value"])).strip().rstrip("%").strip() for d in spec.get("derived", []) or []}
    allowed = set(declared)
    allowed |= {str(n), "%02d" % n}
    # complements of percentages in the lesson (99.9% → 0.1) and calendar units are arithmetic, not new facts
    for v in list(src_nums):
        try:
            f = float(v)
            if 50 <= f < 100:
                c = ("%.6f" % (100 - f)).rstrip("0").rstrip(".")
                allowed.add(c)
        except ValueError:
            pass
    allowed |= {"24", "60", "7", "28", "30", "365", "1,000".replace(",", ""), "100"}
    ungrounded = {}
    for where, text in spec_texts(spec):
        text = re.sub(r"\bLessons? \d+(?:\s*[–-]\s*\d+)?", "", text)   # cross-lesson references are not facts
        for m in NUM_RE.finditer(text):
            v = norm_num(m.group(1)).rstrip(".")
            if v and v not in src_nums and v not in allowed:
                ungrounded.setdefault(v, where)
    used = {norm_num(m.group(1)).rstrip(".") for _, text in spec_texts(spec) for m in NUM_RE.finditer(text)}
    for dv in sorted(declared - used):
        warns.append("derived value '%s' is not used; remove it" % dv)
    for v, where in sorted(ungrounded.items()):
        errs.append("number '%s' (first at %s) not in lesson MDX; add to derived: with the arithmetic, or fix" % (v, where))
    # grounding: backticked identifiers must appear in the lesson
    src = lesson_src(n)
    for where, text in spec_texts(spec):
        for code in re.findall(r"`([^`]+)`", text):
            if code not in src: warns.append("code '%s' at %s not found verbatim in lesson" % (code, where))
    status = "OK" if not errs else "FAIL"
    if not quiet or errs or warns:
        print("%02d check %s  (walkthrough %d, quiz %d, video beats %d, ~%d words, est %ds)" % (n, status, len(wt), len(qz), len(vids), words, est))
        for e in errs: print("   ERR  " + e)
        for w_ in warns: print("   warn " + w_)
    if errs: sys.exit(2)
    return spec

# ---------------------------------------------------------------- slides

FONT_DIR = Path("/usr/share/fonts/truetype")
def font(size, weight="Regular", mono=False):
    from PIL import ImageFont
    if mono:
        return ImageFont.truetype(str(FONT_DIR / "dejavu/DejaVuSansMono.ttf"), size)
    static = TTS_HOME / "fonts" / ("Inter-%s.ttf" % weight)
    if static.exists():
        return ImageFont.truetype(str(static), size)
    return ImageFont.truetype(str(FONT_DIR / ("dejavu/DejaVuSans%s.ttf" % ("-Bold" if weight == "Bold" else ""))), size)

BG = (13, 17, 23); FG = (230, 237, 243); DIM = (139, 148, 158); ACC = (88, 166, 255); WARN = (240, 180, 80); OK = (63, 185, 80)

def wrap(draw, text, f, maxw):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split():
            t = (cur + " " + word).strip()
            if draw.textlength(t, font=f) <= maxw: cur = t
            else:
                if cur: lines.append(cur)
                cur = word
        lines.append(cur)
    return lines

def base_canvas(spec, idx, total, label=None):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.text((48, 28), "LESSON %02d · %s" % (spec["lesson"], spec["title"].upper()), font=font(18, "SemiBold"), fill=DIM)
    d.text((W - 48, 28), "Learn (Socratic)", font=font(18, "SemiBold"), fill=ACC, anchor="ra")
    if label: d.text((48, 74), label, font=font(22, "Bold"), fill=ACC)
    # progress bar
    d.rectangle([48, H - 30, W - 48, H - 26], fill=(33, 38, 45))
    if total: d.rectangle([48, H - 30, 48 + int((W - 96) * (idx + 1) / total), H - 26], fill=ACC)
    return im, d

def draw_block(d, lines, f, x, y, fill, lh):
    for ln in lines:
        d.text((x, y), ln, font=f, fill=fill); y += lh
    return y

def fit_text(d, text, maxw, maxh, sizes=(52, 46, 40, 36, 32, 28), weight="Bold"):
    for s in sizes:
        f = font(s, weight); lines = wrap(d, text, f, maxw)
        if len(lines) * int(s * 1.3) <= maxh: return f, lines, int(s * 1.3)
    f = font(sizes[-1], weight); return f, wrap(d, text, f, maxw), int(sizes[-1] * 1.3)

def render_slide(spec, b, idx, total, qnum=None, countdown=None, poster_dur=None):
    from PIL import Image
    kind = b["slide"]
    if kind == "title":
        im, d = base_canvas(spec, idx, total)
        d.text((80, 200), "Lesson %02d" % spec["lesson"], font=font(30, "SemiBold"), fill=ACC)
        f, lines, lh = fit_text(d, b.get("heading", spec["title"]), W - 160, 220, (64, 56, 48, 42))
        y = draw_block(d, lines, f, 80, 250, FG, lh)
        if b.get("sub"):
            f2 = font(28); draw_block(d, wrap(d, strip_md(b["sub"]), f2, W - 160), f2, 80, y + 24, DIM, 38)
        if poster_dur:
            d.rounded_rectangle([80, H - 150, 520, H - 90], radius=12, fill=(31, 111, 235))
            d.text((104, H - 135), "▶  Narrated Socratic walkthrough · %s" % mmss(poster_dur), font=font(22, "SemiBold"), fill=(255, 255, 255))
        return im
    if kind == "question":
        label = "QUESTION %d" % qnum
        im, d = base_canvas(spec, idx, total, label)
        f, lines, lh = fit_text(d, strip_md(b["q"]), W - 160, 360)
        y = 150 + max(0, (380 - len(lines) * lh) // 2)
        draw_block(d, lines, f, 80, y, FG if countdown is None else DIM, lh)
        if countdown is not None:
            d.rounded_rectangle([80, H - 170, W - 80, H - 70], radius=16, fill=(22, 27, 34), outline=WARN, width=2)
            d.text((110, H - 138), "Pause and think — answer it out loud before I do.", font=font(30, "SemiBold"), fill=WARN)
            d.text((W - 110, H - 150), str(countdown), font=font(64, "Bold"), fill=WARN, anchor="ra")
        return im
    if kind == "diagram":
        im, d = base_canvas(spec, idx, total, strip_md(b.get("heading", "The diagram")).upper())
        png = lesson_png(spec["lesson"])
        if png and png.exists():
            dg = Image.open(png).convert("RGB"); maxw, maxh = W - 96, H - 210
            sc = min(maxw / dg.width, maxh / dg.height); dg = dg.resize((int(dg.width * sc), int(dg.height * sc)), Image.LANCZOS)
            im.paste(dg, ((W - dg.width) // 2, 112))
        if b.get("caption"):
            d.text((W // 2, H - 52), strip_md(b["caption"]), font=font(22, "Medium"), fill=DIM, anchor="mb")
        return im
    # points / answer / recap
    label = {"answer": "REASONING", "recap": "RECAP", "points": None}.get(kind)
    im, d = base_canvas(spec, idx, total, label or strip_md(b.get("kicker", "")).upper() or None)
    y = 118
    if b.get("heading"):
        f, lines, lh = fit_text(d, strip_md(b["heading"]), W - 160, 130, (44, 40, 36, 32))
        y = draw_block(d, lines, f, 80, y, FG, lh) + 18
    bullets = [strip_md(x) for x in b.get("bullets", []) or []]
    for size in (36, 34, 32, 30, 28, 26, 24):
        fb = font(size, "Medium"); lh = int(size * 1.35); need = 0
        wrapped = [wrap(d, x, fb, W - 220) for x in bullets]
        need = sum(len(w_) * lh + 22 for w_ in wrapped)
        if need <= H - 70 - y: break
    y += max(0, (H - 70 - y - need) // 3)
    for w_ in wrapped:
        d.ellipse([92, y + lh // 2 - 5, 102, y + lh // 2 + 5], fill=ACC)
        y = draw_block(d, w_, fb, 124, y, FG, lh) + 22
    return im

# ---------------------------------------------------------------- tts

_kokoro = None
def tts(text, cache):
    import numpy as np, soundfile as sf
    global _kokoro
    lex = load_yaml(HERE / "lexicon.yaml") or {}
    spoken = text
    for k, v in lex.items():
        spoken = re.sub(r"(?<![\w-])" + re.escape(str(k)) + r"(?![\w-])", str(v), spoken)
    key = hashlib.sha1(("%s|%s|%s" % (VOICE, SPEED, spoken)).encode()).hexdigest()[:16]
    f = cache / (key + ".wav")
    if f.exists():
        a, _ = sf.read(str(f), dtype="float32"); return a
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(str(TTS_HOME / "models/kokoro-v1.0.onnx"), str(TTS_HOME / "models/voices-v1.0.bin"))
    a, sr = _kokoro.create(spoken, voice=VOICE, speed=SPEED, lang="en-us")
    assert sr == SR
    sf.write(str(f), a, SR)
    return a.astype("float32")

def cue_split(text, dur, maxc=84):
    """Split one sentence into balanced caption chunks (<= maxc chars each), timed by character share."""
    import math
    words = text.split(); k = max(1, math.ceil(len(text) / maxc))
    target = len(text) / k; chunks, cur = [], ""
    for w_ in words:
        if cur and (len(cur) + 1 + len(w_) > maxc or (len(chunks) < k - 1 and len(cur) >= target)):
            chunks.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur: chunks.append(cur)
    tot = sum(len(c) for c in chunks); t = 0.0; out = []
    for c in chunks:
        d_ = dur * len(c) / tot; out.append((t, t + d_, c)); t += d_
    return out

# ---------------------------------------------------------------- render

def cmd_render(n):
    import numpy as np, soundfile as sf
    spec = cmd_check(n, quiet=True)
    d = WORK / ("%02d" % n); slides = d / "slides"; cache = d / "tts"
    if slides.exists(): shutil.rmtree(slides)
    slides.mkdir(parents=True); cache.mkdir(parents=True, exist_ok=True)
    GAP_S, GAP_SLIDE, LEAD = 0.28, 0.7, 0.4
    audio, frames, cues = [], [], []
    t = 0.0; qn = 0; total = len(spec["video"])
    def sil(sec): return np.zeros(int(sec * SR), dtype="float32")
    script_lines = []
    for idx, b in enumerate(spec["video"]):
        if b["slide"] == "question": qn += 1
        say = strip_md(b.get("say") or b.get("q") or "")
        img = render_slide(spec, b, idx, total, qnum=qn)
        p = slides / ("s%03d.png" % idx); img.save(p)
        start = t
        seg = [sil(LEAD)]; t += LEAD
        for snt in sentences(say):
            a = tts(snt, cache); dur = len(a) / SR
            for (s0, s1, c) in cue_split(snt, dur): cues.append((t + s0, t + s1, c))
            seg += [a, sil(GAP_S)]; t += dur + GAP_S
            script_lines.append(snt)
        seg.append(sil(GAP_SLIDE)); t += GAP_SLIDE
        audio += seg; frames.append((p, t - start))
        if b["slide"] == "question":
            secs = int(b.get("pause", 6))
            cues.append((t, t + secs, "[Pause and think — %d seconds]" % secs))
            script_lines.append("[Pause and think — %d seconds]" % secs)
            for k in range(secs, 0, -1):
                pp = slides / ("s%03d_p%d.png" % (idx, k))
                render_slide(spec, b, idx, total, qnum=qn, countdown=k).save(pp)
                frames.append((pp, 1.0)); audio.append(sil(1.0)); t += 1.0
    wav = np.concatenate(audio); sf.write(str(d / "narration.wav"), wav, SR)
    total_t = len(wav) / SR
    # captions
    vtt = ["WEBVTT", ""]
    for i, (s0, s1, c) in enumerate(cues, 1):
        vtt += [str(i), "%s --> %s" % (fmt_ts(s0), fmt_ts(min(s1, total_t))), c, ""]
    (d / "captions.vtt").write_text("\n".join(vtt))
    (d / "script.txt").write_text("\n".join(script_lines) + "\n")
    # ffconcat
    lines = ["ffconcat version 1.0"]
    for p, dur in frames: lines += ["file '%s'" % p, "duration %.3f" % dur]
    lines += ["file '%s'" % frames[-1][0]]
    (d / "slides.ffconcat").write_text("\n".join(lines) + "\n")
    mp4 = d / video_name(n)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "slides.ffconcat"),
           "-i", str(d / "narration.wav"), "-i", str(d / "captions.vtt"),
           "-map", "0:v", "-map", "1:a", "-map", "2:s",
           "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-tune", "stillimage",
           "-profile:v", "high", "-x264-params", "keyint=240:min-keyint=24",
           "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "64k", "-ac", "1", "-ar", "48000",
           "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-metadata", "title=Lesson %02d — %s (Learn, Socratic)" % (n, spec["title"]),
           "-movflags", "+faststart", "-t", "%.3f" % total_t, str(mp4)]
    subprocess.run(cmd, check=True)
    poster = render_slide(spec, spec["video"][0] if spec["video"][0]["slide"] == "title" else {"slide": "title"}, 0, 0, poster_dur=total_t)
    poster.save(d / "poster.png", optimize=True)
    info = probe(mp4)
    (d / "render.json").write_text(json.dumps(info, indent=2))
    print("%02d render -> %s  %s  %.1f MB  audio=%s subs=%s" % (n, mp4.relative_to(REPO), mmss(info["duration"]), info["size"] / 1e6, info["audio"], info["subs"]))
    if info["size"] > 15e6: print("   warn: over 15 MB target")
    if not 180 <= info["duration"] <= 360: print("   warn: duration outside 3-6 min")

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,sample_rate",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    j = json.loads(out); st = j["streams"]
    v = next((s for s in st if s["codec_type"] == "video"), {})
    return {"duration": float(j["format"]["duration"]), "size": int(j["format"]["size"]),
            "video": "%s %sx%s" % (v.get("codec_name"), v.get("width"), v.get("height")),
            "audio": next(("%s %sHz" % (s["codec_name"], s["sample_rate"]) for s in st if s["codec_type"] == "audio"), None),
            "subs": next((s["codec_name"] for s in st if s["codec_type"] == "subtitle"), None)}

def video_name(n):
    return "learn-%s.mp4" % lesson_slug(n)

def video_url(n):
    return "https://github.com/%s/releases/download/%s/%s" % (GH_REPO, TAG, video_name(n))

# ---------------------------------------------------------------- page

def esc(s):
    """Escape MDX-significant chars outside inline code."""
    parts = re.split(r"(`[^`]*`)", str(s).strip())
    out = []
    for p in parts:
        if p.startswith("`"): out.append(p)
        else: out.append(p.replace("{", "\\{").replace("}", "\\}").replace("<", "&lt;").replace(">", "&gt;"))
    return "".join(out)

def details(summary, body):
    return "<details>\n<summary>%s</summary>\n\n%s\n\n</details>\n" % (summary, esc(body))

def cmd_page(n):
    spec = cmd_check(n, quiet=True)
    d = WORK / ("%02d" % n)
    info = json.loads((d / "render.json").read_text()) if (d / "render.json").exists() else None
    if not info: die("render lesson %02d first" % n)
    PUBLIC.mkdir(parents=True, exist_ok=True); PAGES.mkdir(parents=True, exist_ok=True)
    slug = lesson_slug(n)
    shutil.copy(d / "poster.png", PUBLIC / ("%s-poster.png" % slug))
    shutil.copy(d / "captions.vtt", PUBLIC / ("%s.vtt" % slug))
    L = []
    L.append("---\ntitle: \"%02d — %s (Learn)\"\n---\n" % (n, spec["title"].replace('"', "'")))
    L.append("import { MCQ } from '../../components/learn/Quiz'\n")
    L.append("# Learn %02d — %s\n" % (n, esc(spec["title"])))
    L.append("*Socratic companion to [Lesson %d — %s](/lessons/%s). Every fact here comes from that lesson.*\n" % (n, esc(spec["title"]), slug))
    L.append("**How to use this page:** watch the video and answer each question out loud during the pause. Then work the walkthrough (try before opening the hint, and open the answer last), take the quiz, and finish by saying the 60-second answer from memory.\n")
    L.append("## 1. Watch: narrated Socratic walkthrough (%s)\n" % mmss(info["duration"]))
    L.append('<video controls preload="metadata" playsInline poster="%s/learn/%s-poster.png" style={{width: "100%%", borderRadius: 8, background: "#0d1117"}}>\n'
             '  <source src="%s" type="video/mp4" />\n'
             '  <track kind="captions" src="%s/learn/%s.vtt" srcLang="en" label="English" default />\n'
             '</video>\n' % (BASE, slug, video_url(n), BASE, slug))
    L.append("Captions are on by default (CC button to toggle). If the video won't play inline, [download the MP4](%s) (%.1f MB).\n" % (video_url(n), info["size"] / 1e6))
    L.append("## 2. Socratic walkthrough\n")
    L.append("Work these in order. They build from first principles to operator depth.\n")
    for i, w_ in enumerate(spec["walkthrough"], 1):
        L.append("### Q%d. %s\n" % (i, esc(w_["q"])))
        L.append(details("Hint", w_["hint"]))
        L.append(details("Answer and reasoning", w_["answer"]))
    L.append("## 3. Quiz\n")
    L.append("Pick an answer to see whether you're right and why. Open-ended questions reveal a model answer when you click.\n")
    badge = {"mc": "Multiple choice", "scenario": "Scenario: what breaks / what would you do", "capacity": "Capacity math", "security": "Security"}
    for i, q in enumerate(spec["quiz"], 1):
        kind = q.get("kind", "mc")
        if kind == "mc" or q.get("options"):
            L.append("<MCQ n={%d} kind={%s} q={%s} options={%s} answer={%d}>\n\n%s\n\n</MCQ>\n" % (
                i, json.dumps(badge.get(kind, kind)), json.dumps(q["q"]), json.dumps(q["options"]), q["answer"], esc(q["explain"])))
        else:
            L.append("**%d. %s.** %s\n" % (i, badge.get(kind, kind.title()), esc(q["q"])))
            L.append(details("Show answer", q["answer"]))
    eb = spec["explain_back"]
    L.append("## 4. Explain it back (60 seconds)\n")
    L.append("Set a timer for 60 seconds and answer out loud, as you would in the interview:\n")
    L.append("> %s\n" % esc(eb["prompt"]))
    L.append(details("Model answer", eb["answer"]))
    L.append("## 5. Go deeper\n")
    L.append("- Full lesson: [Lesson %d — %s](/lessons/%s)\n" % (n, esc(spec["title"]), slug))
    L.append("- Video transcript: the [caption file](%s/learn/%s.vtt) is the exact narration.\n" % (BASE, slug))
    nxt = [x for x in lesson_meta() if x.startswith("%02d-" % (n + 1))]
    if nxt and (PAGES / (nxt[0] + ".mdx")).exists():
        L.append("- Next: [Learn %02d](/learn/%s)\n" % (n + 1, nxt[0]))
    else:
        L.append("- Back to the [Learn index](/learn)\n")
    (PAGES / (slug + ".mdx")).write_text("\n".join(L))
    print("%02d page -> pages/learn/%s.mdx" % (n, slug))

def cmd_index():
    meta = lesson_meta()
    built = {p.stem for p in PAGES.glob("[0-9][0-9]-*.mdx")}
    m = {"index": "Start here"}
    for slug in meta:
        if slug in built: m[slug] = meta[slug]
    (PAGES / "_meta.json").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
    rows = []
    for slug, title in meta.items():
        if not re.match(r"^\d\d-", slug): continue
        n = int(slug[:2]); t = re.sub(r"^\d+\s*—\s*", "", title)
        if slug in built:
            rows.append("| %d | [%s](/learn/%s) | [lesson](/lessons/%s) | ✅ ready |" % (n, esc(t), slug, slug))
        else:
            rows.append("| %d | %s | [lesson](/lessons/%s) | coming |" % (n, esc(t), slug))
    tmpl = (HERE / "index.template.mdx").read_text()
    ready, total = len(built), len(rows)
    if ready == total:
        status = "**All %d lessons are ready.** New lessons get a Learn page soon after they're published." % total
    else:
        status = "**%d of %d lessons are ready.** The rest are on the way and are marked *coming* below." % (ready, total)
    (PAGES / "index.mdx").write_text(tmpl.replace("{{STATUS}}", status).replace("{{TABLE}}", "\n".join(rows)))
    print("index -> pages/learn/index.mdx (%d ready of %d)" % (len(built), len(rows)))

# ---------------------------------------------------------------- upload / verify

def gh(*args, check=True):
    env = dict(os.environ); env.pop("GITHUB_TOKEN", None); env.pop("GH_TOKEN", None)
    return subprocess.run(["gh", *args], capture_output=True, text=True, env=env, check=check)

def cmd_upload(n):
    mp4 = WORK / ("%02d" % n) / video_name(n)
    if not mp4.exists(): die("render lesson %02d first" % n)
    if gh("release", "view", TAG, "-R", GH_REPO, check=False).returncode != 0:
        gh("release", "create", TAG, "-R", GH_REPO, "--title", "Learn (Socratic) videos v1",
           "--notes", "Narrated Socratic lesson videos embedded by the Learn section of https://silent.engineer/hyperscale-prep/learn/. Assets are build outputs of scripts/learn.")
        print("created release " + TAG)
    gh("release", "upload", TAG, str(mp4), "-R", GH_REPO, "--clobber")
    print("%02d upload -> %s" % (n, video_url(n)))

def cmd_verify(n, live=False):
    d = WORK / ("%02d" % n); tmp = d / "downloaded.mp4"
    code = subprocess.run(["curl", "-sL", "-o", str(tmp), "-w", "%{http_code}", video_url(n)], capture_output=True, text=True).stdout
    ok = code == "200"
    msg = "%02d video %s" % (n, code)
    if ok:
        info = probe(tmp); same = tmp.stat().st_size == (d / video_name(n)).stat().st_size
        msg += "  %s  %.1f MB  %s  audio=%s subs=%s  matches_local=%s" % (mmss(info["duration"]), info["size"] / 1e6, info["video"], info["audio"], info["subs"], same)
        # captions vs script: every scripted sentence must appear in the VTT
        vtt = " ".join(l for l in (PUBLIC / ("%s.vtt" % lesson_slug(n))).read_text().splitlines() if l and "-->" not in l and not l.isdigit())
        vtt = " ".join(vtt.split()); missing = [s for s in (d / "script.txt").read_text().splitlines() if s and " ".join(s.split()) not in vtt]
        msg += "  captions_match_script=%s" % (not missing)
        ok = ok and same and not missing and info["audio"] is not None
    if live:
        url = "%s/learn/%s/" % (SITE, lesson_slug(n))
        pc = subprocess.run(["curl", "-sL", "-o", "/dev/null", "-w", "%{http_code}", url], capture_output=True, text=True).stdout
        msg += "  page=%s" % pc; ok = ok and pc == "200"
    print(msg + ("" if ok else "  <-- FAIL"))
    return ok

# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["context", "check", "render", "page", "index", "upload", "verify", "build", "ship"])
    ap.add_argument("range", nargs="?", default="")
    ap.add_argument("--live", action="store_true", help="verify: also check the deployed page returns 200")
    a = ap.parse_args()
    if a.command == "index": return cmd_index()
    nums = parse_range(a.range) if a.range else die("give a lesson range, e.g. 1-3")
    bad = 0
    for n in nums:
        if a.command == "context": cmd_context(n)
        elif a.command == "check": cmd_check(n)
        elif a.command == "render": cmd_render(n)
        elif a.command == "page": cmd_page(n)
        elif a.command == "upload": cmd_upload(n)
        elif a.command == "verify": bad += not cmd_verify(n, a.live)
        elif a.command in ("build", "ship"):
            cmd_check(n); cmd_render(n); cmd_page(n)
            if a.command == "ship": cmd_upload(n)
    if a.command in ("page", "build", "ship"):
        cmd_index()
    if a.command == "ship":
        for n in nums: bad += not cmd_verify(n)
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
