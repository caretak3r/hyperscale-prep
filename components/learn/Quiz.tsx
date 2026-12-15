import React, { useState } from 'react'

function Inline({ text }: { text: string }) {
  const parts = text.split(/(`[^`]*`)/g)
  return (
    <>
      {parts.map((p, i) =>
        p.startsWith('`') && p.endsWith('`') && p.length > 1 ? <code key={i}>{p.slice(1, -1)}</code> : <React.Fragment key={i}>{p}</React.Fragment>
      )}
    </>
  )
}

type Props = { n: number; kind?: string; q: string; options: string[]; answer: number; children?: React.ReactNode }

export function MCQ({ n, kind, q, options, answer, children }: Props) {
  const [picked, setPicked] = useState<number | null>(null)
  const [revealed, setRevealed] = useState(false)
  const done = picked !== null || revealed
  const border = 'rgba(127,127,127,0.35)'
  return (
    <div style={{ border: `1px solid ${border}`, borderRadius: 10, padding: '14px 16px', margin: '18px 0' }}>
      <div style={{ fontSize: 12, textTransform: 'uppercase', letterSpacing: '0.06em', opacity: 0.7, marginBottom: 6 }}>
        {n}. {kind ?? 'Multiple choice'}
      </div>
      <div style={{ fontWeight: 600, marginBottom: 10 }}>
        <Inline text={q} />
      </div>
      <div style={{ display: 'grid', gap: 8 }}>
        {options.map((o, i) => {
          const correct = i === answer
          let bg = 'transparent'
          let bc = border
          if (done && correct) { bg = 'rgba(46,160,67,0.15)'; bc = 'rgba(46,160,67,0.8)' }
          else if (picked === i && !correct) { bg = 'rgba(248,81,73,0.12)'; bc = 'rgba(248,81,73,0.8)' }
          return (
            <button
              key={i}
              type="button"
              disabled={done}
              onClick={() => setPicked(i)}
              style={{ textAlign: 'left', padding: '8px 12px', borderRadius: 8, border: `1px solid ${bc}`, background: bg, cursor: done ? 'default' : 'pointer', color: 'inherit', font: 'inherit' }}
            >
              <strong>{String.fromCharCode(65 + i)}.</strong> <Inline text={o} />
              {done && correct ? '  ✓' : ''}
              {picked === i && !correct ? '  ✗' : ''}
            </button>
          )
        })}
      </div>
      {!done && (
        <button type="button" onClick={() => setRevealed(true)} style={{ marginTop: 10, fontSize: 13, opacity: 0.75, background: 'none', border: 'none', color: 'inherit', textDecoration: 'underline', cursor: 'pointer', padding: 0 }}>
          Just show me the answer
        </button>
      )}
      {done && (
        <div style={{ marginTop: 12, paddingTop: 10, borderTop: `1px dashed ${border}` }}>
          <strong>{picked === null ? 'Answer' : picked === answer ? 'Correct.' : 'Not quite.'}</strong> The answer is {String.fromCharCode(65 + answer)}.
          <div>{children}</div>
          <button type="button" onClick={() => { setPicked(null); setRevealed(false) }} style={{ fontSize: 13, opacity: 0.75, background: 'none', border: 'none', color: 'inherit', textDecoration: 'underline', cursor: 'pointer', padding: 0 }}>
            Try again
          </button>
        </div>
      )}
    </div>
  )
}
