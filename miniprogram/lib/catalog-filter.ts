import { BookMeta, Edition, Stage } from './types'

export interface StageFilterOption {
  key: string
  label: string
  count: number
}

export interface DisplayBookMeta extends BookMeta {
  titleMain: string
  titleSub: string
}

export interface FilteredEdition extends Omit<Edition, 'books'> {
  books: DisplayBookMeta[]
}

export interface StageFilterResult {
  options: StageFilterOption[]
  activeKey: string
  editions: FilteredEdition[]
  totalBooks: number
  filteredBooks: number
}

const GRADE_LABELS: Record<number, string> = {
  1: '一年级',
  2: '二年级',
  3: '三年级',
  4: '四年级',
  5: '五年级',
  6: '六年级',
  7: '七年级',
  8: '八年级',
  9: '九年级',
}

/** 仅用于选书卡片排版：把“必修 第一册”“选择性必修 第一册”在课程与册次间分行、把“九年级全一册”在“九年级”与“全一册”间分行，避免 320px 屏末字孤行；不改 book.title。 */
export function splitBookTitle(title: string): { main: string; sub: string } {
  const idx = title.indexOf(' ')
  if (idx > 0 && idx < title.length - 1) {
    return { main: title.slice(0, idx), sub: title.slice(idx + 1).trim() }
  }
  const fullVol = title.match(/^(.+年级)(全一册)$/)
  if (fullVol) {
    return { main: fullVol[1], sub: fullVol[2] }
  }
  return { main: title, sub: '' }
}

/** 高中按课程分类（必修 / 选择性必修），绝不把选择性必修归入必修，也不推测高一/高二年级。 */
export function seniorCourseKey(book: Pick<BookMeta, 'id' | 'title'>): 'selective' | 'compulsory' | '' {
  const t = book.title.trim()
  if (t.startsWith('选择性必修')) return 'selective'
  if (t.startsWith('必修')) return 'compulsory'
  if (/-x\d+$/i.test(book.id)) return 'selective'
  if (/-b\d+$/i.test(book.id)) return 'compulsory'
  return ''
}

export function bookFilterKey(stageCode: Stage['code'], book: Pick<BookMeta, 'id' | 'title' | 'grade'>): string {
  if (stageCode === 'sh') return seniorCourseKey(book)
  return Number.isInteger(book.grade) && book.grade > 0 ? String(book.grade) : ''
}

export function stageFilterOptions(stage?: Stage): StageFilterOption[] {
  if (!stage) return []
  const books: BookMeta[] = []
  for (const ed of stage.editions) {
    for (const b of ed.books) books.push(b)
  }
  const options: StageFilterOption[] = [{ key: 'all', label: '全部', count: books.length }]
  if (stage.code === 'sh') {
    const comp = books.filter((b) => seniorCourseKey(b) === 'compulsory').length
    const sel = books.filter((b) => seniorCourseKey(b) === 'selective').length
    if (comp > 0) options.push({ key: 'compulsory', label: '必修', count: comp })
    if (sel > 0) options.push({ key: 'selective', label: '选择性必修', count: sel })
    return options
  }
  const counts = new Map<number, number>()
  for (const b of books) {
    if (Number.isInteger(b.grade) && b.grade > 0) {
      counts.set(b.grade, (counts.get(b.grade) || 0) + 1)
    }
  }
  for (const grade of Array.from(counts.keys()).sort((a, b) => a - b)) {
    options.push({
      key: String(grade),
      label: GRADE_LABELS[grade] || `${grade}年级`,
      count: counts.get(grade) || 0,
    })
  }
  return options
}

export function filterStageCatalog(stage: Stage | undefined, requestedKey: string): StageFilterResult {
  if (!stage) {
    return { options: [], activeKey: 'all', editions: [], totalBooks: 0, filteredBooks: 0 }
  }
  const options = stageFilterOptions(stage)
  const validKeys = new Set(options.map((o) => o.key))
  const activeKey = validKeys.has(requestedKey) ? requestedKey : 'all'
  let totalBooks = 0
  let filteredBooks = 0
  const editions: FilteredEdition[] = []
  for (const ed of stage.editions) {
    totalBooks += ed.books.length
    const matched = activeKey === 'all'
      ? ed.books
      : ed.books.filter((b) => bookFilterKey(stage.code, b) === activeKey)
    if (!matched.length) continue
    filteredBooks += matched.length
    editions.push({
      code: ed.code,
      name: ed.name,
      publisher: ed.publisher,
      books: matched.map((b) => {
        const { main, sub } = splitBookTitle(b.title)
        return { ...b, titleMain: main, titleSub: sub }
      }),
    })
  }
  return { options, activeKey, editions, totalBooks, filteredBooks }
}
