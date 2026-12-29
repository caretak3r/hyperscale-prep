// Shared course progress, stored in this browser's localStorage.
import { useCallback, useEffect, useState } from 'react'

export const STORAGE_KEY = 'hyperscale-prep:course:progress'
export const LAST_KEY = 'hyperscale-prep:course:last'
export const BASE = '/hyperscale-prep'

export type Progress = Record<string, boolean>

export function readProgress(): Progress {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : {}
  } catch {
    return {}
  }
}

export function writeProgress(p: Progress) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(p))
  } catch {
    // Keep in-memory state if storage is unavailable.
  }
  window.dispatchEvent(new Event('course-progress'))
}

export function useProgress() {
  const [progress, setProgress] = useState<Progress>({})
  const [ready, setReady] = useState(false)
  useEffect(() => {
    const load = () => setProgress(readProgress())
    load()
    setReady(true)
    window.addEventListener('storage', load)
    window.addEventListener('course-progress', load)
    return () => {
      window.removeEventListener('storage', load)
      window.removeEventListener('course-progress', load)
    }
  }, [])
  const setDone = useCallback((id: string, done: boolean) => {
    const next = { ...readProgress(), [id]: done }
    if (!done) delete next[id]
    writeProgress(next)
  }, [])
  return { progress, setDone, ready }
}

export function rememberLast(id: string) {
  try {
    window.localStorage.setItem(LAST_KEY, id)
  } catch {}
}

export function readLast(): string | null {
  try {
    return window.localStorage.getItem(LAST_KEY)
  } catch {
    return null
  }
}

export function fmtDuration(sec?: number | null): string {
  if (!sec || sec <= 0) return ''
  const s = Math.round(sec)
  const m = Math.floor(s / 60)
  const r = s % 60
  if (m >= 60) return Math.floor(m / 60) + ' hr ' + (m % 60) + ' min'
  return m + ':' + String(r).padStart(2, '0')
}

export function fmtLong(sec: number): string {
  const m = Math.round(sec / 60)
  if (m < 60) return m + ' min'
  const h = Math.floor(m / 60)
  const r = m % 60
  return h + ' hr' + (r ? ' ' + r + ' min' : '')
}
