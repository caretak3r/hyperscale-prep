// Runs before every site build. Resolves bonus lessons 91-95 by checking whether
// pages/lessons/9N-*.mdx exists, and writes components/course/course.generated.json.
// The daily lesson routine never needs to edit the course.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'course', 'course.json'), 'utf8'))
const lessonsDir = path.join(root, 'pages', 'lessons')
const files = fs.readdirSync(lessonsDir)

function lessonTitle(file) {
  const src = fs.readFileSync(path.join(lessonsDir, file), 'utf8')
  const fm = src.match(/^---[\s\S]*?title:\s*"?([^"\n]+)"?[\s\S]*?---/)
  if (fm) return fm[1].replace(/^\d+\s*[—-]\s*/, '').trim()
  const h = src.match(/^#\s+(.+)$/m)
  return h ? h[1].replace(/^Lesson\s+\d+\s*[—:-]\s*/, '').trim() : file
}

const course = { title: manifest.title, subtitle: manifest.subtitle, sections: [] }
for (const s of manifest.sections) {
  const lectures = []
  for (const l of s.lectures) {
    const lec = { ...l, section: s.id, id: s.id + '/' + l.slug }
    if (l.lessonNumber && l.bonus) {
      const nn = String(l.lessonNumber).padStart(2, '0')
      const f = files.find((x) => x.startsWith(nn + '-') && x.endsWith('.mdx'))
      if (f) {
        const slug = f.replace(/\.mdx$/, '')
        lec.coming = false
        lec.title = 'Lesson ' + l.lessonNumber + ': ' + lessonTitle(f)
        lec.links = [{ label: 'Read Lesson ' + l.lessonNumber, href: '/lessons/' + slug }]
        const learn = fs.existsSync(path.join(root, 'pages', 'learn', f))
        if (learn) lec.links.push({ label: 'Learn (Socratic) page for Lesson ' + l.lessonNumber, href: '/learn/' + slug })
      } else {
        lec.coming = true
      }
    }
    lectures.push(lec)
  }
  course.sections.push({ id: s.id, title: s.title, subtitle: s.subtitle, lectures })
}
fs.writeFileSync(path.join(root, 'components', 'course', 'course.generated.json'), JSON.stringify(course, null, 1) + '\n')
const bonus = course.sections.flatMap((s) => s.lectures).filter((l) => l.bonus)
console.log('course: resolved bonus lessons: ' + bonus.map((l) => l.lessonNumber + (l.coming ? '=coming' : '=live')).join(', '))
