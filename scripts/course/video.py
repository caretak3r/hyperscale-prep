#!/usr/bin/env python3
"""Course video builder for the Udemy-style CrowdStrike course.

Reuses the Learn (Socratic) pipeline in scripts/learn/learn.py: the same slides
(Pillow + Inter), Kokoro-82M TTS (voice af_heart), ffmpeg settings (1280x720
H.264 + AAC, soft mov_text captions) and the same number-grounding rule.

  scripts/course/course context            copy lab pages to work/context/ as authoring packs
  scripts/course/course check  [ids]       schema + grounding against the spec's sources
  scripts/course/course render [ids]       render MP4, poster and VTT into work/<id>/
  scripts/course/course upload [ids]       upload to the GitHub Release course-videos-v1
  scripts/course/course manifest           write durations, sizes and asset paths into course/course.json
  scripts/course/course verify [ids]       HEAD the release asset, download, ffprobe, captions == script

Ids are spec file stems, e.g. lab1-concepts. No ids means every spec.
"""
import importlib.util, json, os, re, shutil, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "scripts" / "course"
SPECS = HERE / "specs"
WORK = HERE / "work"
PUBLIC = REPO / "public" / "course"
MANIFEST = REPO / "course" / "course.json"
TAG = os.environ.get("COURSE_RELEASE_TAG", "course-videos-v1")

_spec = importlib.util.spec_from_file_location("learn", REPO / "scripts" / "learn" / "learn.py")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

def die(msg):
    print("ERROR: " + msg, file=sys.stderr); sys.exit(1)

def spec_ids():
    return sorted(p.stem for p in SPECS.glob("*.yaml"))

def load(i):
    return L.load_yaml(SPECS / (i + ".yaml"))

def source_text(spec):
    txt = []
    for s in spec.get("sources", []):
        p = REPO / s
        if not p.exists(): die("missing source %s" % s)
        txt.append(p.read_text())
    return "\n".join(txt)

def texts(spec):
    for i, b in enumerate(spec.get("video", [])):
        for k in ("heading", "sub", "say", "caption", "kicker"):
            if b.get(k): yield ("video[%d].%s" % (i, k), str(b[k]))
        for j, x in enumerate(b.get("bullets", []) or []):
            yield ("video[%d].bullets[%d]" % (i, j), str(x))
        for j, x in enumerate(b.get("lines", []) or []):
            yield ("video[%d].lines[%d]" % (i, j), str(x))

def check(i, quiet=False):
    spec = load(i)
    errs, warns = [], []
    if spec.get("id") != i: errs.append("id field != %s" % i)
    if not spec.get("sources"): errs.append("sources missing")
    vids = spec.get("video", [])
    if not vids or vids[0].get("slide") != "title": errs.append("first slide must be title")
    for j, b in enumerate(vids):
        if b.get("slide") not in ("title", "points", "code", "diagram", "recap"):
            errs.append("video[%d] unknown slide %r" % (j, b.get("slide")))
        if not b.get("say"): errs.append("video[%d] has no narration" % j)
    words = sum(len(L.strip_md(b.get("say", "")).split()) for b in vids)
    est = words / 2.55 + len(vids) * 1.1
    if not 200 <= est <= 500: warns.append("estimated length %.0fs outside 4-8 min (%d words)" % (est, words))
    src = source_text(spec)
    src_nums = {L.norm_num(m.group(1)) for m in L.NUM_RE.finditer(src)}
    declared = {L.norm_num(str(d["value"])).strip().rstrip("%").strip() for d in spec.get("derived", []) or []}
    # step, lab and lesson numbers are references, stripped below; calendar units are not facts
    allowed = set(declared) | {"24", "60", "7"}
    for v in list(src_nums):
        try:
            f = float(v)
            if 50 <= f < 100:
                allowed.add(("%.6f" % (100 - f)).rstrip("0").rstrip("."))
        except ValueError:
            pass
    ungrounded = {}
    for where, text in texts(spec):
        text = re.sub(r"\b(?:Lessons?|Labs?|Steps?|TODO|TODOs|Sections?|Section|Drills?|Weeks?)\s+\d+(?:\s*[–-]\s*\d+)?", "", text)
        for m in L.NUM_RE.finditer(text):
            v = L.norm_num(m.group(1)).rstrip(".")
            if v and v not in src_nums and v not in allowed:
                ungrounded.setdefault(v, where)
    for v, where in sorted(ungrounded.items()):
        errs.append("number '%s' (first at %s) not in sources; add to derived: with the arithmetic, or fix" % (v, where))
    for where, text in texts(spec):
        for code in re.findall(r"\x60([^\x60]+)\x60", text):
            if code not in src: warns.append("code '%s' at %s not found verbatim in sources" % (code, where))
    status = "OK" if not errs else "FAIL"
    if not quiet or errs or warns:
        print("%s check %s  (%d slides, ~%d words, est %ds)" % (i, status, len(vids), words, est))
        for e in errs: print("   ERR  " + e)
        for w in warns: print("   warn " + w)
    return spec, not errs

# ------------------------------------------------------------------ slides

def canvas(spec, idx, total, label=None):
    from PIL import Image, ImageDraw
    W, H = L.W, L.H
    im = Image.new("RGB", (W, H), L.BG); d = ImageDraw.Draw(im)
    d.text((48, 28), spec.get("kicker", "COURSE").upper(), font=L.font(18, "SemiBold"), fill=L.DIM)
    d.text((W - 48, 28), "CrowdStrike prep course", font=L.font(18, "SemiBold"), fill=L.ACC, anchor="ra")
    if label: d.text((48, 74), label, font=L.font(22, "Bold"), fill=L.ACC)
    d.rectangle([48, H - 30, W - 48, H - 26], fill=(33, 38, 45))
    if total: d.rectangle([48, H - 30, 48 + int((W - 96) * (idx + 1) / total), H - 26], fill=L.ACC)
    return im, d

def code_wrap(d, line, f, maxw):
    """Wrap a code line on spaces, then hard-break any token wider than maxw."""
    out = []
    for ln in L.wrap(d, line, f, maxw):
        if d.textlength(ln, font=f) <= maxw:
            out.append(ln); continue
        indent = " " * (len(ln) - len(ln.lstrip())) + "  "
        cur = ""
        for ch in ln:
            if cur and d.textlength(cur + ch, font=f) > maxw:
                cut = max(cur.rfind(c) for c in ",./:=")
                if cut > len(cur) // 2:
                    out.append(cur[:cut + 1]); cur = indent + cur[cut + 1:] + ch
                else:
                    out.append(cur); cur = indent + ch
            else:
                cur += ch
        if cur: out.append(cur)
    return out

def slide(spec, b, idx, total, poster_dur=None):
    from PIL import Image
    W, H = L.W, L.H
    kind = b["slide"]
    if kind == "title":
        im, d = canvas(spec, idx, total)
        d.text((80, 190), spec.get("label", ""), font=L.font(30, "SemiBold"), fill=L.ACC)
        f, lines, lh = L.fit_text(d, b.get("heading", spec["title"]), W - 160, 220, (60, 54, 48, 42, 36))
        y = L.draw_block(d, lines, f, 80, 240, L.FG, lh)
        if b.get("sub"):
            f2 = L.font(28); L.draw_block(d, L.wrap(d, L.strip_md(b["sub"]), f2, W - 160), f2, 80, y + 24, L.DIM, 38)
        if poster_dur:
            d.rounded_rectangle([80, H - 150, 470, H - 90], radius=12, fill=(31, 111, 235))
            d.text((104, H - 135), "▶  Narrated lecture · %s" % L.mmss(poster_dur), font=L.font(22, "SemiBold"), fill=(255, 255, 255))
        return im
    if kind == "diagram":
        im, d = canvas(spec, idx, total, L.strip_md(b.get("heading", "Architecture")).upper())
        png = REPO / "public" / b["image"].lstrip("/")
        if png.exists():
            dg = Image.open(png).convert("RGB"); maxw, maxh = W - 96, H - 210
            sc = min(maxw / dg.width, maxh / dg.height); dg = dg.resize((int(dg.width * sc), int(dg.height * sc)), Image.LANCZOS)
            im.paste(dg, ((W - dg.width) // 2, 112))
        if b.get("caption"):
            d.text((W // 2, H - 52), L.strip_md(b["caption"]), font=L.font(22, "Medium"), fill=L.DIM, anchor="mb")
        return im
    if kind == "code":
        im, d = canvas(spec, idx, total, L.strip_md(b.get("kicker", "COMMANDS")).upper())
        y = 118
        if b.get("heading"):
            f, lines, lh = L.fit_text(d, L.strip_md(b["heading"]), W - 160, 110, (42, 38, 34, 30))
            y = L.draw_block(d, lines, f, 80, y, L.FG, lh) + 16
        lines = [str(x) for x in b.get("lines", [])]
        wrapped = []
        for size in (30, 28, 26, 24, 22, 20, 18):
            fm = L.font(size, mono=True); lh = int(size * 1.45)
            wrapped = []
            for ln in lines:
                wrapped += code_wrap(d, ln, fm, W - 230) if ln.strip() else [""]
            if len(wrapped) * lh + 40 <= H - 70 - y: break
        box_h = len(wrapped) * lh + 36
        d.rounded_rectangle([80, y, W - 80, y + box_h], radius=12, fill=(22, 27, 34), outline=(48, 54, 61), width=2)
        yy = y + 18
        for ln in wrapped:
            col = L.DIM if ln.strip().startswith("#") else (165, 214, 255)
            d.text((106, yy), ln, font=fm, fill=col); yy += lh
        return im
    label = "RECAP" if kind == "recap" else (L.strip_md(b.get("kicker", "")).upper() or None)
    im, d = canvas(spec, idx, total, label)
    y = 118
    if b.get("heading"):
        f, lines, lh = L.fit_text(d, L.strip_md(b["heading"]), W - 160, 130, (44, 40, 36, 32))
        y = L.draw_block(d, lines, f, 80, y, L.FG, lh) + 18
    bullets = [L.strip_md(x) for x in b.get("bullets", []) or []]
    wrapped = []
    for size in (36, 34, 32, 30, 28, 26, 24, 22):
        fb = L.font(size, "Medium"); lh = int(size * 1.35)
        wrapped = [L.wrap(d, x, fb, W - 220) for x in bullets]
        need = sum(len(w_) * lh + 22 for w_ in wrapped)
        if need <= H - 70 - y: break
    y += max(0, (H - 70 - y - need) // 3)
    for w_ in wrapped:
        d.ellipse([92, y + lh // 2 - 5, 102, y + lh // 2 + 5], fill=L.OK if kind == "recap" else L.ACC)
        y = L.draw_block(d, w_, fb, 124, y, L.FG, lh) + 22
    return im

def render(i):
    import numpy as np, soundfile as sf
    spec, ok = check(i, quiet=True)
    if not ok: check(i); die("check failed for " + i)
    d = WORK / i; slides = d / "slides"; cache = d / "tts"
    if slides.exists(): shutil.rmtree(slides)
    slides.mkdir(parents=True); cache.mkdir(parents=True, exist_ok=True)
    GAP_S, GAP_SLIDE, LEAD = 0.28, 0.7, 0.4
    audio, frames, cues, script_lines = [], [], [], []
    t = 0.0; total = len(spec["video"])
    def sil(sec): return np.zeros(int(sec * L.SR), dtype="float32")
    for idx, b in enumerate(spec["video"]):
        say = L.strip_md(b.get("say", ""))
        p = slides / ("s%03d.png" % idx); slide(spec, b, idx, total).save(p)
        start = t
        seg = [sil(LEAD)]; t += LEAD
        for snt in L.sentences(say):
            a = L.tts(snt, cache); dur = len(a) / L.SR
            for (s0, s1, c) in L.cue_split(snt, dur): cues.append((t + s0, t + s1, c))
            seg += [a, sil(GAP_S)]; t += dur + GAP_S
            script_lines.append(snt)
        seg.append(sil(GAP_SLIDE)); t += GAP_SLIDE
        audio += seg; frames.append((p, t - start))
    wav = np.concatenate(audio); sf.write(str(d / "narration.wav"), wav, L.SR)
    total_t = len(wav) / L.SR
    vtt = ["WEBVTT", ""]
    for k, (s0, s1, c) in enumerate(cues, 1):
        vtt += [str(k), "%s --> %s" % (L.fmt_ts(s0), L.fmt_ts(min(s1, total_t))), c, ""]
    (d / "captions.vtt").write_text("\n".join(vtt))
    (d / "script.txt").write_text("\n".join(script_lines) + "\n")
    lines = ["ffconcat version 1.0"]
    for p, dur in frames: lines += ["file '%s'" % p, "duration %.3f" % dur]
    lines += ["file '%s'" % frames[-1][0]]
    (d / "slides.ffconcat").write_text("\n".join(lines) + "\n")
    mp4 = d / ("course-%s.mp4" % i)
    # mov_text drops <placeholder> tokens as if they were tags; escape them for the embedded track only.
    # The sidecar .vtt served to the page keeps the original text.
    embed = d / "captions.embed.vtt"
    embed.write_text("\n".join(ln if "-->" in ln else ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") for ln in (d / "captions.vtt").read_text().splitlines()) + "\n")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "slides.ffconcat"),
           "-i", str(d / "narration.wav"), "-i", str(embed),
           "-map", "0:v", "-map", "1:a", "-map", "2:s",
           "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-tune", "stillimage",
           "-profile:v", "high", "-x264-params", "keyint=240:min-keyint=24",
           "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "64k", "-ac", "1", "-ar", "48000",
           "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-metadata", "title=%s" % spec["title"],
           "-movflags", "+faststart", "-t", "%.3f" % total_t, str(mp4)]
    subprocess.run(cmd, check=True)
    slide(spec, spec["video"][0], 0, 0, poster_dur=total_t).save(d / "poster.png", optimize=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    shutil.copy(d / "poster.png", PUBLIC / ("%s-poster.png" % i))
    shutil.copy(d / "captions.vtt", PUBLIC / ("%s.vtt" % i))
    info = L.probe(mp4)
    (d / "render.json").write_text(json.dumps(info, indent=2))
    print("%s render -> %s  %s  %.1f MB  %s audio=%s subs=%s" % (i, mp4.relative_to(REPO), L.mmss(info["duration"]), info["size"] / 1e6, info["video"], info["audio"], info["subs"]))
    if not 240 <= info["duration"] <= 480: print("   warn: duration outside 4-8 min")

def gh(*args, check=True):
    env = dict(os.environ); env.pop("GITHUB_TOKEN", None)
    return subprocess.run(["gh", *args], env=env, check=check, capture_output=True, text=True)

def ensure_release():
    r = gh("release", "view", TAG, "-R", L.GH_REPO, check=False)
    if r.returncode != 0:
        gh("release", "create", TAG, "-R", L.GH_REPO, "--title", "Course videos v1",
           "--notes", "Narrated video lectures for the CrowdStrike Agentic AI Platform hands-on course (/hyperscale-prep/course/).")
        print("created release " + TAG)

def url(i):
    return "https://github.com/%s/releases/download/%s/course-%s.mp4" % (L.GH_REPO, TAG, i)

def upload(i):
    mp4 = WORK / i / ("course-%s.mp4" % i)
    if not mp4.exists(): die("render %s first" % i)
    ensure_release()
    gh("release", "upload", TAG, str(mp4), "-R", L.GH_REPO, "--clobber")
    print("%s uploaded -> %s" % (i, url(i)))

def manifest():
    m = json.loads(MANIFEST.read_text())
    n = 0
    for s in m["sections"]:
        for lec in s["lectures"]:
            key = lec.get("videoKey")
            if not key: continue
            rj = WORK / key / "render.json"
            if not rj.exists():
                lec["video"] = None; lec["durationSec"] = None; continue
            info = json.loads(rj.read_text())
            lec["video"] = {"src": url(key), "poster": "/hyperscale-prep/course/%s-poster.png" % key,
                            "captions": "/hyperscale-prep/course/%s.vtt" % key, "sizeMB": round(info["size"] / 1e6, 2), "origin": "course"}
            lec["durationSec"] = round(info["duration"], 3)
            n += 1
    MANIFEST.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    print("manifest: %d course videos attached" % n)

def verify(i):
    mp4 = WORK / i / ("course-%s.mp4" % i)
    u = url(i)
    code = subprocess.run(["curl", "-sIL", "-o", "/dev/null", "-w", "%{http_code}", u], capture_output=True, text=True).stdout
    dl = WORK / i / "downloaded.mp4"
    subprocess.run(["curl", "-sL", "-o", str(dl), u], check=True)
    same = dl.exists() and mp4.exists() and dl.stat().st_size == mp4.stat().st_size
    ok = code == "200" and same
    info = L.probe(dl) if dl.exists() and dl.stat().st_size > 1000 else {}
    msg = "%s release=%s bytes_match=%s" % (i, code, same)
    if info:
        subs = subprocess.run(["ffmpeg", "-v", "error", "-i", str(dl), "-map", "0:s:0", "-f", "webvtt", "-"], capture_output=True, text=True).stdout
        # cues split long sentences across lines; drop cue numbers and timestamps before comparing
        kept = [ln for ln in subs.splitlines() if ln.strip() and ln.strip() != "WEBVTT" and "-->" not in ln and not ln.strip().isdigit()]
        norm = " ".join(" ".join(kept).split())
        missing = [s for s in (WORK / i / "script.txt").read_text().splitlines() if s and " ".join(s.split()) not in norm]
        msg += "  %s %s audio=%s subs=%s captions_match_script=%s" % (L.mmss(info["duration"]), info["video"], info["audio"], info["subs"], not missing)
        ok = ok and info["audio"] is not None and info["subs"] is not None and not missing and info["video"].startswith("h264 1280x720")
    print(msg + ("" if ok else "  <-- FAIL"))
    return ok

def context():
    out = WORK / "context"; out.mkdir(parents=True, exist_ok=True)
    for f in sorted((REPO / "pages" / "labs").glob("*.mdx")):
        shutil.copy(f, out / f.name)
    print("context -> %s" % out.relative_to(REPO))

def main():
    if len(sys.argv) < 2: die(__doc__)
    cmd = sys.argv[1]; ids = sys.argv[2:] or spec_ids()
    if cmd == "context": return context()
    if cmd == "manifest": return manifest()
    bad = 0
    for i in ids:
        if cmd == "check": bad += not check(i)[1]
        elif cmd == "render": render(i)
        elif cmd == "upload": upload(i)
        elif cmd == "verify": bad += not verify(i)
        else: die("unknown command " + cmd)
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
