import React, { useState } from 'react'
import Link from 'next/link'
import type { Course, Lecture } from './types'
import { TypeIcon, TYPE_LABEL } from './icons'
import { fmtDuration, fmtLong, useProgress } from './progress'

export function lectureHref(l: Lecture) {
  return '/course/' + l.section + '/' + l.slug
}

export function flatten(course: Course): Lecture[] {
  return course.sections.flatMap((s) => s.lectures)
}

export function Curriculum({
  course,
  currentId,
  collapsible = true,
  defaultOpen,
}: {
  course: Course
  currentId?: string
  collapsible?: boolean
  defaultOpen?: string[]
}) {
  const { progress } = useProgress()
  const currentSection = course.sections.find((s) => s.lectures.some((l) => l.id === currentId))?.id
  const [open, setOpen] = useState<Record<string, boolean>>(() => {
    const o: Record<string, boolean> = {}
    for (const s of course.sections) o[s.id] = !collapsible || (defaultOpen ? defaultOpen.includes(s.id) : s.id === currentSection)
    return o
  })
  return (
    <div className="crs-curriculum">
      {course.sections.map((s, si) => {
        const avail = s.lectures.filter((l) => !l.coming)
        const done = avail.filter((l) => progress[l.id]).length
        const vid = s.lectures.reduce((a, l) => a + (l.type === 'video' && l.durationSec ? l.durationSec : 0), 0)
        const isOpen = open[s.id]
        return (
          <div key={s.id} className="crs-section">
            <button
              type="button"
              className="crs-section-head"
              aria-expanded={isOpen}
              onClick={() => setOpen((o) => ({ ...o, [s.id]: !o[s.id] }))}
            >
              <span className={'crs-caret' + (isOpen ? ' open' : '')} aria-hidden>
                ▸
              </span>
              <span className="crs-section-title">
                <span>{s.title}</span>
                {s.subtitle ? <span className="crs-section-sub">{s.subtitle}</span> : null}
              </span>
              <span className="crs-section-meta">
                {done}/{avail.length}
                {vid ? ' · ' + fmtLong(vid) : ''}
              </span>
            </button>
            {isOpen ? (
              <ol className="crs-lectures">
                {s.lectures.map((l) => {
                  const isDone = !!progress[l.id]
                  const isCurrent = l.id === currentId
                  const inner = (
                    <>
                      <span className={'crs-check' + (isDone ? ' done' : '')} aria-label={isDone ? 'Completed' : 'Not completed'}>
                        {isDone ? '✓' : ''}
                      </span>
                      <span className="crs-type" title={TYPE_LABEL[l.type]}>
                        <TypeIcon type={l.type} />
                      </span>
                      <span className="crs-lec-title">{l.title}</span>
                      <span className="crs-lec-meta">
                        {l.coming ? 'Coming soon' : l.type === 'video' && l.durationSec ? fmtDuration(l.durationSec) : TYPE_LABEL[l.type]}
                      </span>
                    </>
                  )
                  return (
                    <li key={l.id} className={'crs-lecture' + (isCurrent ? ' current' : '') + (l.coming ? ' coming' : '')}>
                      {l.coming ? (
                        <span className="crs-lecture-row">{inner}</span>
                      ) : (
                        <Link href={lectureHref(l)} className="crs-lecture-row" aria-current={isCurrent ? 'page' : undefined}>
                          {inner}
                        </Link>
                      )}
                    </li>
                  )
                })}
              </ol>
            ) : null}
          </div>
        )
      })}
    </div>
  )
}
