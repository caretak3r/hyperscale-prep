# Authoring a Learn spec (specs/NN.yaml)

Input: `work/NN/context.md` (from `learn context NN`). That file is the lesson MDX, minus talks and references. **Use only facts and numbers from it.** If you need arithmetic (capacity math, error budgets), put each computed number under `derived:` with the formula; `check` fails on any other number that isn't in the lesson.

Copy the shape of `specs/01.yaml`:

- `video`: 13 beats is typical. Use `title`, then 5 × (`question` → `answer`), with a `diagram` beat after the first answer, and end with a `recap` of the lesson's soundbites.
  - `question.q` is on screen. `say` is spoken (write numbers the way you'd say them aloud, e.g. "ten thousand plus nodes"). `pause` is 6–8 seconds.
  - `answer`: a heading, 3–5 short bullets (each ≤ ~70 chars), and a `say` of 70–130 words that *reasons*: why, then what, then the operator move.
  - Aim for 650–800 spoken words in total, so the video lands at 5–6 minutes. `check` warns outside 3–6 minutes.
  - Questions should climb: what is it → the map → a misconception/trap → an incident → security.
- `walkthrough`: 6–10 items of `{q, hint, answer}`, from first principles to operator depth. A hint points to *where in the lesson* to look; it doesn't give the answer away.
- `quiz`: 8–12 items. You need at least one each of `mc` (`options` + 0-based `answer` + `explain`), `scenario`, `capacity` and `security` (`answer` in markdown). Distractors must be plausible, but they must not state false "facts" as if they were the lesson's.
- `explain_back`: use the lesson's **Quick self-check** prompt, plus a ~150-word model answer in first person.
- Markdown is allowed in hint/answer/explain. Write inline code in backticks; `check` warns if the code isn't verbatim in the lesson.

Before shipping, read `work/NN/script.txt` (exactly what gets spoken) and look at a few `work/NN/slides/*.png`.
