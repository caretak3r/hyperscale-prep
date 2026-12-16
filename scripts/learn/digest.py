#!/usr/bin/env python3
# Condensed authoring digest of a lesson (sections most useful for Socratic specs).
import re, sys, json
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
meta = json.loads((REPO/'pages/lessons/_meta.json').read_text())
n = int(sys.argv[1]); lim = int(sys.argv[2]) if len(sys.argv) > 2 else 1100
slug = [s for s in meta if s.startswith('%02d-' % n)][0]
src = (REPO/'pages/lessons'/(slug+'.mdx')).read_text()
secs = re.split(r'\n(?=## )', src)
print('#', slug, '|', src.splitlines()[0][:160])
png = re.search(r'!\[[^\]]*\]\((/[^)]+\.png)\)', src); print('PNG', png.group(1) if png else None)
def clip(s, k): s = re.sub(r'\n{2,}', '\n', s.strip()); return s if len(s) <= k else s[:k] + ' …'
for s in secs[1:]:
    h = s.splitlines()[0]
    hl = h.lower()
    if any(x in hl for x in ('watch (talks', 'references', 'how this maps')): continue
    k = lim
    if 'soundbite' in hl or 'self-check' in hl: k = 1600
    elif 'failure' in hl: k = 2200
    elif 'security' in hl or 'sre focus' in hl: k = 1300
    elif 'diagram' in hl: k = 900
    # drop code blocks except mermaid, keep tables
    body = re.sub(r'```(?!mermaid)[\s\S]*?```', '[code]', s)
    print('\n' + clip(body, k))
