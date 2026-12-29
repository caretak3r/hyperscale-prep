import React, { useEffect, useState } from 'react'
import Link from 'next/link'
import type { Course, Lecture } from './types'
import { Curriculum, flatten, lectureHref } from './Curriculum'
import { TypeIcon } from './icons'
import { fmtLong, readLast, useProgress } from './progress'
// styles live in ./course.css, imported globally from pages/_app.tsx

export default function CourseHome({ course, outcomes, audience, requirements }: { course: Course; outcomes: string[]; audience: string; requirements: string[] }) {
  const all = flatten(course)
  const avail = all.filter((l) => !l.coming)
  const videos = all.filter((l) => l.type === 'video' && l.video)
  const runtime = videos.reduce((a, l) => a + (l.durationSec || 0), 0)
  const { progress, ready } = useProgress()
  const done = avail.filter((l) => progress[l.id]).length
  const pct = avail.length ? Math.round((done / avail.length) * 100) : 0
  const [target, setTarget] = useState<Lecture | undefined>(avail[0])
  const [started, setStarted] = useState(false)
  useEffect(() => {
    if (!ready) return
    const last = readLast()
    const lastLec = last ? avail.find((l) => l.id === last) : undefined
    if (done > 0 || lastLec) {
      setStarted(true)
      // Prefer the last lecture visited if it isn't finished; otherwise the first unfinished one.
      if (lastLec && !progress[lastLec.id]) setTarget(lastLec)
      else setTarget(avail.find((l) => !progress[l.id]) || lastLec || avail[0])
    } else {
      setStarted(false)
      setTarget(avail[0])
    }
  }, [ready, done])
  const counts = {
    video: all.filter((l) => l.type === 'video').length,
    hands: all.filter((l) => l.type === 'hands-on').length,
    quiz: all.filter((l) => l.type === 'quiz').length,
    reading: all.filter((l) => l.type === 'reading').length,
  }
  return (
    <div className="crs">
      <header className="crs-hero">
        <div className="crs-kicker">Video course · CrowdStrike Agentic AI Platform prep</div>
        <h1 className="crs-h1">{course.title}</h1>
        <p className="crs-sub">{course.subtitle}</p>
        <div className="crs-stats">
          <span><strong>{course.sections.length}</strong> sections</span>
          <span><strong>{avail.length}</strong> lectures</span>
          <span><strong>{videos.length}</strong> videos</span>
          <span><strong>{fmtLong(runtime)}</strong> of video</span>
        </div>
        <div className="crs-progress-wrap" aria-live="polite">
          <div className="crs-progress-label">
            <span>{done} of {avail.length} lectures complete</span>
            <span>{pct}%</span>
          </div>
          <div className="crs-progress" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
            <div className="crs-progress-fill" style={{ width: pct + '%' }} />
          </div>
        </div>
        {target ? (
          <Link href={lectureHref(target)} className="crs-cta">
            {started ? 'Continue where you left off' : 'Start course'}
            <span className="crs-cta-sub">{started ? 'Next: ' : ''}{target.title}</span>
          </Link>
        ) : null}
      </header>

      <section className="crs-block">
        <h2>What you'll be able to do</h2>
        <ul className="crs-outcomes">
          {outcomes.map((o, i) => (
            <li key={i}><span aria-hidden>✓</span> {o}</li>
          ))}
        </ul>
      </section>

      <section className="crs-two">
        <div className="crs-block">
          <h2>Who this is for</h2>
          <p>{audience}</p>
        </div>
        <div className="crs-block">
          <h2>Requirements</h2>
          <ul>
            {requirements.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      </section>

      <section className="crs-block">
        <h2>Course content</h2>
        <p className="crs-muted">
          {course.sections.length} sections · {avail.length} lectures · {counts.video} videos ({fmtLong(runtime)}) · {counts.hands} hands-on · {counts.quiz} quizzes · {counts.reading} readings.
          Video lengths come from the video files. Progress is saved in this browser only.
        </p>
        <div className="crs-legend">
          <span><TypeIcon type="video" /> Video</span>
          <span><TypeIcon type="reading" /> Reading</span>
          <span><TypeIcon type="hands-on" /> Hands-on</span>
          <span><TypeIcon type="quiz" /> Quiz</span>
        </div>
        <Curriculum course={course} defaultOpen={[course.sections[0]?.id]} />
      </section>
    </div>
  )
}
