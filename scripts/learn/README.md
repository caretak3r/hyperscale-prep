# scripts/learn — Learn (Socratic) builder

Builds the **Learn (Socratic)** section (`pages/learn/`): for each lesson, a narrated Socratic video, a walkthrough, a quiz, and an explain-it-back drill, all grounded in `pages/lessons/NN-*.mdx`.

## Pipeline

```
pages/lessons/NN-*.mdx ──context──▶ work/NN/context.md ──(author, AUTHORING.md)──▶ specs/NN.yaml
specs/NN.yaml ──check──▶ schema + grounding (every number must be in the lesson or under derived:)
              ──render─▶ work/NN/{slides/, narration.wav, captions.vtt, script.txt, poster.png, learn-<slug>.mp4}
              ──page───▶ pages/learn/<slug>.mdx, public/learn/<slug>-poster.png, public/learn/<slug>.vtt, index + _meta
              ──upload─▶ GitHub Release asset (tag learn-videos-v1) on caretak3r/hyperscale-prep
              ──verify─▶ download from the release URL, ffprobe, captions == script, optional --live page 200
```

## Commands

```bash
scripts/learn/setup.sh                 # once per box: Kokoro TTS venv + models (~350 MB) + static Inter fonts
scripts/learn/learn context 4-10       # authoring packs for lessons 4–10
#   …write specs/04.yaml … specs/10.yaml (see AUTHORING.md), then:
scripts/learn/learn check 4-10         # schema + grounding; fix every ERR
scripts/learn/learn ship 4-10          # check + render + page + index + upload + verify (one command)
npm run build && git add pages/learn public/learn scripts/learn && git commit && git push
scripts/learn/learn verify 4-10 --live # after the deploy: page 200 + video 200 + ffprobe
```

`ship` is idempotent: TTS is cached per sentence (`work/NN/tts/`), and uploads use `--clobber`.

## Settings (env)

| Var | Default | Meaning |
|---|---|---|
| `LEARN_VOICE` | `af_heart` | Kokoro voice (`am_michael`, `bf_emma`, `bm_george`, …) |
| `LEARN_SPEED` | `1.0` | Speech rate |
| `LEARN_RELEASE_TAG` | `learn-videos-v1` | Release holding the MP4s |
| `LEARN_TTS_HOME` | `/home/box/learn-tts` | venv, models, fonts |

`lexicon.yaml` fixes pronunciation (e.g. etcd → "et-see-dee"). It only affects the audio; captions keep the written form.

## Video format

1280×720 H.264 (CRF 28, stillimage) + AAC 64 kbps mono, `+faststart`, with a soft `mov_text` caption track. The page serves the same captions as a same-origin WebVTT `<track>`. Each question beat is followed by a "Pause and think" countdown (`pause:` seconds). The target is 3–6 minutes, which is about 650–800 narrated words with five questions. Pilot files are about 4.5–5 MB each.

`work/` is a gitignored build cache. Everything in it can be rebuilt from the spec.
