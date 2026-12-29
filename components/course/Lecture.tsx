import React, { useEffect, useState } from 'react'
import Link from 'next/link'
import type { Course, Lecture, Question } from './types'
import { Curriculum, flatten, lectureHref } from './Curriculum'
import { TypeIcon, TYPE_LABEL } from './icons'
import { fmtDuration, rememberLast, useProgress } from './progress'
// styles live in ./course.css, imported globally from pages/_app.tsx

function Quiz({ id, questions, onFinish }: { id: string; questions: Question[]; onFinish: () => void }) {
  const [picked, setPicked] = useState<Record<number, number>>({})
  const answered = Object.keys(picked).length
  const score = questions.filter((q, i) => picked[i] === q.answer).length
  useEffect(() => {
    if (questions.length && answered === questions.length) onFinish()
  }, [answered])
  return (
    <div className="crs-quiz">
      {questions.map((q, i) => {
        const p = picked[i]
        const done = p !== undefined
        return (
          <div key={i} className="crs-q">
            <div className="crs-q-num">Question {i + 1} of {questions.length}</div>
            <div className="crs-q-text">{q.q}</div>
            <div className="crs-q-opts">
              {q.options.map((o, j) => {
                let cls = 'crs-opt'
                if (done && j === q.answer) cls += ' correct'
                else if (done && j === p) cls += ' wrong'
                return (
                  <button key={j} type="button" className={cls} disabled={done} onClick={() => setPicked((s) => ({ ...s, [i]: j }))}>
                    <strong>{String.fromCharCode(65 + j)}.</strong> {o}
                    {done && j === q.answer ? ' ✓' : ''}
                    {done && j === p && j !== q.answer ? ' ✗' : ''}
                  </button>
                )
              })}
            </div>
            {done ? (
              <div className="crs-q-explain">
                <strong>{p === q.answer ? 'Correct. ' : 'Not quite. '}</strong>
                {q.explain}
              </div>
            ) : null}
          </div>
        )
      })}
      {answered === questions.length ? (
        <div className="crs-score">
          Score: {score} / {questions.length}.{' '}
          <button type="button" className="crs-linkbtn" onClick={() => setPicked({})}>Retake quiz</button>
        </div>
      ) : (
        <div className="crs-muted">{answered} of {questions.length} answered</div>
      )}
    </div>
  )
}

function Nav({ lec, label, dir }: { lec?: Lecture; label: string; dir: 'prev' | 'next' }) {
  if (!lec) return <span className={'crs-navbtn disabled ' + dir}>{dir === 'prev' ? '← ' : ''}{label}{dir === 'next' ? ' →' : ''}</span>
  return (
    <Link href={lectureHref(lec)} className={'crs-navbtn ' + dir}>
      <span className="crs-nav-label">{dir === 'prev' ? '← ' : ''}{label}{dir === 'next' ? ' →' : ''}</span>
      <span className="crs-nav-title">{lec.title}</span>
    </Link>
  )
}

export default function LecturePage({ course, id }: { course: Course; id: string }) {
  const all = flatten(course)
  const playable = all.filter((l) => !l.coming)
  const lec = all.find((l) => l.id === id)
  const { progress, setDone } = useProgress()
  const [sideOpen, setSideOpen] = useState(false)
  useEffect(() => {
    if (lec && !lec.coming) rememberLast(lec.id)
    setSideOpen(false)
  }, [id])
  if (!lec) return <p>Lecture not found.</p>
  const idx = playable.findIndex((l) => l.id === id)
  const prev = idx > 0 ? playable[idx - 1] : undefined
  const next = idx >= 0 && idx < playable.length - 1 ? playable[idx + 1] : undefined
  const section = course.sections.find((s) => s.id === lec.section)
  const done = !!progress[lec.id]
  const avail = playable.length
  const doneCount = playable.filter((l) => progress[l.id]).length

  return (
    <div className="crs crs-player">
      <div className="crs-main">
        <div className="crs-crumb">
          <Link href="/course">Course</Link> <span aria-hidden>›</span> <span>{section?.title}</span>
        </div>
        <h1 className="crs-lec-h1">{lec.title}</h1>
        <div className="crs-lec-tags">
          <span className="crs-tag"><TypeIcon type={lec.type} /> {TYPE_LABEL[lec.type]}</span>
          {lec.type === 'video' && lec.durationSec ? <span className="crs-tag">{fmtDuration(lec.durationSec)}</span> : null}
          <span className="crs-tag">Lecture {idx + 1} of {avail}</span>
        </div>

        {lec.coming ? (
          <div className="crs-block">This lesson hasn't been published yet. It will appear here automatically once it is.</div>
        ) : null}

        {lec.video ? (
          <div className="crs-video">
            <video key={lec.video.src} controls preload="metadata" playsInline poster={lec.video.poster} onEnded={() => setDone(lec.id, true)}>
              <source src={lec.video.src} type="video/mp4" />
              {lec.video.captions ? <track kind="captions" src={lec.video.captions} srcLang="en" label="English" default /> : null}
            </video>
            <div className="crs-video-foot">
              <span>Captions are on by default (CC to toggle). The lecture is marked complete when the video ends.</span>
              <a href={lec.video.src} download>Download MP4{lec.video.sizeMB ? ' (' + lec.video.sizeMB.toFixed(1) + ' MB)' : ''}</a>
            </div>
          </div>
        ) : null}

        {lec.type === 'video' && !lec.video && !lec.coming ? (
          <div className="crs-block crs-pending">The video for this lecture is being produced. The notes below cover the same material, and the hands-on steps link to the full lab.</div>
        ) : null}

        {lec.summary?.length ? (
          <section className="crs-block">
            <h2>{lec.type === 'hands-on' ? 'What you will do' : 'Summary'}</h2>
            {lec.summary.map((p, i) => (
              <p key={i}>{p}</p>
            ))}
          </section>
        ) : null}

        {lec.steps?.length ? (
          <section className="crs-block">
            <h2>Steps in this lecture</h2>
            <ol className="crs-steps">
              {lec.steps.map((s, i) => (
                <li key={i}>
                  <Link href={s.href}>{s.label}</Link>
                  {s.note ? <span className="crs-muted"> — {s.note}</span> : null}
                </li>
              ))}
            </ol>
          </section>
        ) : null}

        {lec.takeaways?.length ? (
          <section className="crs-block">
            <h2>Key takeaways</h2>
            <ul>
              {lec.takeaways.map((t, i) => (
                <li key={i}>{t}</li>
              ))}
            </ul>
          </section>
        ) : null}

        {lec.commands?.length ? (
          <section className="crs-block">
            <h2>Commands</h2>
            <pre className="crs-cmds"><code>{lec.commands.join('\n')}</code></pre>
          </section>
        ) : null}

        {lec.quiz?.length ? (
          <section className="crs-block">
            <h2>Quiz</h2>
            <p className="crs-muted">Pick an answer to see whether you're right and why. The quiz is marked complete once you've answered every question.</p>
            <Quiz id={lec.id} questions={lec.quiz} onFinish={() => setDone(lec.id, true)} />
          </section>
        ) : null}

        {lec.links?.length ? (
          <section className="crs-block">
            <h2>{lec.type === 'reading' ? 'Read' : 'Links'}</h2>
            <ul className="crs-links">
              {lec.links.map((l, i) => (
                <li key={i}>
                  {l.external ? <a href={l.href} target="_blank" rel="noreferrer">{l.label}</a> : <Link href={l.href}>{l.label}</Link>}
                </li>
              ))}
            </ul>
          </section>
        ) : null}

        <div className="crs-complete-row">
          <button type="button" className={'crs-complete' + (done ? ' done' : '')} onClick={() => setDone(lec.id, !done)}>
            {done ? '✓ Completed — mark incomplete' : 'Mark complete'}
          </button>
          {next && done ? (
            <Link href={lectureHref(next)} className="crs-next-cta">Next lecture →</Link>
          ) : null}
        </div>

        <nav className="crs-nav" aria-label="Lecture navigation">
          <Nav lec={prev} label="Previous" dir="prev" />
          <Nav lec={next} label="Next" dir="next" />
        </nav>
      </div>

      <aside className="crs-side">
        <button type="button" className="crs-side-toggle" aria-expanded={sideOpen} onClick={() => setSideOpen((v) => !v)}>
          Course content · {doneCount}/{avail} complete <span aria-hidden>{sideOpen ? '▴' : '▾'}</span>
        </button>
        <div className={'crs-side-body' + (sideOpen ? ' open' : '')}>
          <div className="crs-side-head">
            <Link href="/course">Course overview</Link>
            <span>{doneCount}/{avail}</span>
          </div>
          <div className="crs-progress small">
            <div className="crs-progress-fill" style={{ width: (avail ? (doneCount / avail) * 100 : 0) + '%' }} />
          </div>
          <Curriculum course={course} currentId={lec.id} />
        </div>
      </aside>
    </div>
  )
}
