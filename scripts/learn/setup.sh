#!/usr/bin/env bash
# One-time setup: Kokoro-82M TTS (Apache-2.0, offline, ONNX on CPU), Python deps and static Inter fonts.
# Lives outside the repo (models are ~350 MB). Idempotent.
set -euo pipefail
HOME_TTS="${LEARN_TTS_HOME:-/home/box/learn-tts}"
mkdir -p "$HOME_TTS/models" "$HOME_TTS/fonts"
[ -x "$HOME_TTS/venv/bin/python" ] || python3 -m venv "$HOME_TTS/venv"
"$HOME_TTS/venv/bin/pip" install -q kokoro-onnx soundfile pillow pyyaml numpy fonttools
cd "$HOME_TTS/models"
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s kokoro-v1.0.onnx ] || curl -sSLO "$base/kokoro-v1.0.onnx"
[ -s voices-v1.0.bin ] || curl -sSLO "$base/voices-v1.0.bin"
# Static Inter weights for slides (Pillow mixes weights when one variable font is used at several weights)
VF=$(fc-list : file | grep -m1 'Inter-VariableFont' | cut -d: -f1 || true)
if [ -n "$VF" ]; then
  for pair in 400:Regular 500:Medium 600:SemiBold 700:Bold; do
    wght="${pair%%:*}"; name="${pair##*:}"; out="$HOME_TTS/fonts/Inter-$name.ttf"
    [ -s "$out" ] || "$HOME_TTS/venv/bin/python" -m fontTools.varLib.instancer "$VF" "wght=$wght" "opsz=32" -q -o "$out"
  done
else
  echo "warn: Inter variable font not found; slides fall back to DejaVu Sans" >&2
fi
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "need ffmpeg + ffprobe" >&2; exit 1; }
command -v gh >/dev/null || { echo "need gh (authenticated as the repo owner) for upload" >&2; exit 1; }
echo "ok: $HOME_TTS"
