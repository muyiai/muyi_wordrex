// 学习进度：记忆卡片、每日统计、错词、进行中的这一轮。按全局 wordId 存，换书后学过的词不用重学。
// 纯数据和纯函数，不碰 wx；读写存储在 progress-store.ts。
import { CardState, Grade } from './srs'

export type QuizKind = 'meaning' | 'cloze' | 'listen' | 'spell'
export type Step = { id: string; kind: 'intro' } | { id: string; kind: QuizKind; retry?: boolean; options?: string[] }

export interface Session {
  id: string
  bookId: string
  unit?: number // 若由单元练习发起，记录单元索引以便续学/重入保持该单元词义、音标、插图与读音
  started: number
  steps: Step[]
  index: number
  graded: Record<string, Grade> // 每个词第一次作答的评分；重练不改
  newIds: string[]
  reviewIds: string[]
  pending?: { correct: boolean; value: string } // 已作答、还没点「继续」，退出再进来不会重复计分
  finished?: number
}

// 进程内进度修订号追踪（不改变 JSON 结构或结构相等语义），用于写前版本比对与防陈旧覆盖
const progressRevMap = new WeakMap<object, string>()

export function stampProgressRev(p: Progress, rev: string): void {
  progressRevMap.set(p, rev)
  if (p.cards && typeof p.cards === 'object') progressRevMap.set(p.cards, rev)
  if (p.days && typeof p.days === 'object') progressRevMap.set(p.days, rev)
  if (p.mistakes && typeof p.mistakes === 'object') progressRevMap.set(p.mistakes, rev)
  if (p.session && typeof p.session === 'object') progressRevMap.set(p.session, rev)
}

export function readProgressRev(p: Progress): string | undefined {
  const own = progressRevMap.get(p)
  if (own !== undefined) return own
  if (p.cards && typeof p.cards === 'object') {
    const r = progressRevMap.get(p.cards)
    if (r !== undefined) return r
  }
  if (p.days && typeof p.days === 'object') {
    const r = progressRevMap.get(p.days)
    if (r !== undefined) return r
  }
  if (p.mistakes && typeof p.mistakes === 'object') {
    const r = progressRevMap.get(p.mistakes)
    if (r !== undefined) return r
  }
  if (p.session && typeof p.session === 'object') {
    const r = progressRevMap.get(p.session)
    if (r !== undefined) return r
  }
  return undefined
}

export function inheritProgressRev(from: Progress, to: Progress): Progress {
  const rev = readProgressRev(from)
  if (rev !== undefined) progressRevMap.set(to, rev)
  return to
}

export interface DayStat {
  n: number // 新学
  r: number // 作答（首次）
  c: number // 答对（首次）
  t: number // 学习秒数
}

export interface Progress {
  version: 1
  cards: Record<string, CardState>
  days: Record<string, DayStat>
  mistakes: string[] // 最近答错的词，新的在前
  session: Session | null
}

export const emptyProgress = (): Progress => ({ version: 1, cards: {}, days: {}, mistakes: [], session: null })

export const dayKey = (d = new Date()) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

export function bumpDay(p: Progress, delta: Partial<DayStat>, day = dayKey()): Progress {
  const cur = p.days[day] || { n: 0, r: 0, c: 0, t: 0 }
  const next: DayStat = { n: cur.n + (delta.n || 0), r: cur.r + (delta.r || 0), c: cur.c + (delta.c || 0), t: cur.t + (delta.t || 0) }
  return inheritProgressRev(p, { ...p, days: { ...p.days, [day]: next } })
}

/** 连续学习天数：从今天（今天还没学就从昨天）往前数。 */
export function streak(p: Progress, today = new Date()): number {
  const studied = (d: Date) => (p.days[dayKey(d)]?.r || 0) > 0
  const d = new Date(today)
  if (!studied(d)) d.setDate(d.getDate() - 1)
  let n = 0
  while (studied(d)) {
    n += 1
    d.setDate(d.getDate() - 1)
  }
  return n
}

/* ---------- 校验：本地存的数据当作不可信输入（可能被别的版本写坏） ---------- */

const isObj = (v: unknown): v is Record<string, unknown> => !!v && typeof v === 'object' && !Array.isArray(v)
const num = (v: unknown, lo = -Infinity, hi = Infinity) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi

export function validCard(v: unknown): v is CardState {
  return (
    isObj(v) && num(v.due, 0) && num(v.s, 0) && num(v.d, 0, 11) && num(v.el, 0) && num(v.sd, 0) && num(v.ls, 0) &&
    num(v.reps, 0) && num(v.lapses, 0) && [0, 1, 2, 3].includes(v.st as number) &&
    (v.last === undefined || num(v.last, 0)) && num(v.seen, 0)
  )
}

export function validDayStat(v: unknown): v is DayStat {
  return isObj(v) && num(v.n, 0) && num(v.r, 0) && num(v.c, 0) && num(v.t, 0)
}

const QUIZ_KINDS = ['intro', 'meaning', 'cloze', 'listen', 'spell']

export function validSession(v: unknown): v is Session {
  return (
    isObj(v) && typeof v.id === 'string' && typeof v.bookId === 'string' && num(v.started, 0) &&
    Array.isArray(v.steps) && v.steps.every((s) => isObj(s) && typeof s.id === 'string' && QUIZ_KINDS.includes(s.kind as string)) &&
    num(v.index, 0) && isObj(v.graded) && Array.isArray(v.newIds) && Array.isArray(v.reviewIds)
  )
}

export function sanitizeSession(v: unknown): Session | null {
  if (!validSession(v)) return null
  const rawUnit = (v as unknown as Record<string, unknown>).unit
  if (rawUnit === undefined) return v
  if (typeof rawUnit === 'number' && Number.isInteger(rawUnit) && rawUnit >= 0) {
    return v
  }
  const clean: Session = { ...v }
  delete clean.unit
  return clean
}

export function sanitizeProgress(v: unknown): Progress {
  const out = emptyProgress()
  if (!isObj(v) || v.version !== 1) return out
  if (isObj(v.cards)) for (const [k, c] of Object.entries(v.cards)) if (validCard(c)) out.cards[k] = c
  if (isObj(v.days)) {
    for (const [k, d] of Object.entries(v.days)) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(k) && validDayStat(d)) {
        out.days[k] = { n: d.n, r: d.r, c: d.c, t: d.t }
      }
    }
  }
  if (Array.isArray(v.mistakes)) out.mistakes = v.mistakes.filter((x): x is string => typeof x === 'string').slice(0, 300)
  out.session = sanitizeSession(v.session)
  return out
}
