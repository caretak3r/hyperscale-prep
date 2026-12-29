// Generates pages/course/index.mdx and one MDX page per lecture from course/course.json.
// Run: node scripts/course/gen-pages.mjs   (then node scripts/course/resolve.mjs)
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'course', 'course.json'), 'utf8'))
const dir = path.join(root, 'pages', 'course')
fs.mkdirSync(dir, { recursive: true })

const q = (s) => JSON.stringify(s)
fs.writeFileSync(path.join(dir, 'index.mdx'), `---
title: "Course: CrowdStrike Agentic AI Platform"
---

import CourseHome from '../../components/course/CourseHome'
import course from '../../components/course/course.generated.json'

<CourseHome
  course={course}
  outcomes={[
    "Set up a kind cluster that gives pods access to your RTX 3090, with DCGM, Prometheus and Grafana metrics.",
    "Build a governed MCP tool gateway with SPIFFE identity, OpenFGA authorization, circuit breakers, scoped kill switches, signed human approvals, autonomy graduation and a tamper-evident audit log.",
    "Build an evaluation harness that catches prompt injection and data egress, and turn it into a release gate with MLflow, CI and a 5% canary that rolls back on its own.",
    "Fine-tune a small model with SFT and RLVR, spot and fix reward hacking, distill it, and serve it with vLLM.",
    "Load-test serving, find where p99 TTFT breaks, autoscale to zero with KEDA, and compute cost per resolved case.",
    "Run failure drills, measure recovery against SLOs, verify audit logs, and write a postmortem you can use as an interview story.",
  ]}
  audience="For you, preparing for CrowdStrike's Sr. Principal Engineer, Agentic AI Platform role. It builds on your platform, Kubernetes and identity background and spends extra time on the machine learning parts: evaluation, post-training and GPU serving."
  requirements={[
    "An NVIDIA RTX 3090 on Linux, or Windows with WSL2 (Labs 0 and 3 and Failure Day use the GPU; Labs 1 and 2 run on CPU).",
    "Docker Engine with Compose v2, kind, kubectl and Helm 3.",
    "Go, Make, Python 3.11 or newer, and git.",
    "Enough disk space for container images, model weights and monitoring.",
  ]}
/>
`)

const meta = { index: { title: 'Course overview', theme: { toc: false, sidebar: false } } }
for (const s of manifest.sections) {
  fs.mkdirSync(path.join(dir, s.id), { recursive: true })
  meta[s.id] = { title: s.title, theme: { sidebar: false, toc: false, breadcrumb: false, pagination: false } }
  fs.writeFileSync(path.join(dir, s.id, '_meta.json'), JSON.stringify({ '*': { display: 'hidden', theme: { toc: false, breadcrumb: false, pagination: false } } }, null, 2) + '\n')
  for (const l of s.lectures) {
    const id = s.id + '/' + l.slug
    fs.writeFileSync(path.join(dir, s.id, l.slug + '.mdx'), `---
title: ${q(l.title)}
---

import LecturePage from '../../../components/course/Lecture'
import course from '../../../components/course/course.generated.json'

<LecturePage course={course} id=${q(id)} />
`)
  }
}
fs.writeFileSync(path.join(dir, '_meta.json'), JSON.stringify(meta, null, 2) + '\n')
console.log('course pages generated')
