export type LectureType = 'video' | 'reading' | 'hands-on' | 'quiz'

export type Link = { label: string; href: string; external?: boolean }

export type Question = { q: string; options: string[]; answer: number; explain: string }

export type Lecture = {
  id: string
  section: string
  slug: string
  title: string
  type: LectureType
  durationSec?: number | null
  video?: { src: string; poster?: string; captions?: string; sizeMB?: number; origin?: string } | null
  summary?: string[]
  takeaways?: string[]
  commands?: string[]
  links?: Link[]
  steps?: { label: string; href: string; note?: string }[]
  quiz?: Question[]
  coming?: boolean
  lessonNumber?: number
}

export type Section = {
  id: string
  title: string
  subtitle?: string
  lectures: Lecture[]
}

export type Course = {
  title: string
  subtitle: string
  sections: Section[]
}
