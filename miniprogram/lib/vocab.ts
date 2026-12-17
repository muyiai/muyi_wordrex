// 生词收藏、学习状态分类与分组筛选（纯函数，不碰 wx，可单测）。
import { Progress } from './progress'
import { CardState, isMastered } from './srs'
import { displayHeadword, phonetics, shortMeaning } from './text'
import { Book, BookDict, BookWord } from './types'

export type WordStatus = 'due' | 'unseen' | 'learning' | 'mastered'
export type VocabFilter = 'all' | WordStatus

export const VOCAB_FILTERS: readonly VocabFilter[] = ['all', 'due', 'unseen', 'learning', 'mastered']

export const STATUS_LABELS: Record<WordStatus, string> = {
  due: '待复习',
  unseen: '未学',
  learning: '学习中',
  mastered: '记得牢',
}

export const MAX_BOOKMARKS = 20000

const STATUS_RANK: Record<WordStatus, number> = {
  due: 0,
  unseen: 1,
  learning: 2,
  mastered: 3,
}

export interface BookmarkedWordItem {
  id: string
  hw: string
  ipa: string
  meaning: string
  req: boolean
  unitIndex: number
  wordIndex: number
  unitName: string
  status: WordStatus
  statusLabel: string
  due?: number
}

export interface VocabSummary {
  items: BookmarkedWordItem[]
  counts: Record<VocabFilter, number>
  otherBookCount: number
}

export function sanitizeBookmarks(v: unknown): string[] {
  if (!Array.isArray(v)) return []
  const out: string[] = []
  const seen = new Set<string>()
  for (const item of v) {
    if (typeof item !== 'string') continue
    const id = item.trim()
    if (!id || seen.has(id)) continue
    seen.add(id)
    out.push(id)
    if (out.length >= MAX_BOOKMARKS) break
  }
  return out
}

export function hasBookmark(bookmarks: readonly string[], wordId: string): boolean {
  const id = wordId.trim()
  return !!id && bookmarks.includes(id)
}

export function addBookmark(bookmarks: readonly string[], wordId: string): string[] {
  const clean = sanitizeBookmarks(bookmarks)
  const id = wordId.trim()
  if (!id || clean.includes(id)) return clean
  return [id, ...clean].slice(0, MAX_BOOKMARKS)
}

export function removeBookmark(bookmarks: readonly string[], wordId: string): string[] {
  const clean = sanitizeBookmarks(bookmarks)
  const id = wordId.trim()
  if (!id) return clean
  return clean.filter((x) => x !== id)
}

export function toggleBookmark(bookmarks: readonly string[], wordId: string): { bookmarks: string[]; saved: boolean } {
  const clean = sanitizeBookmarks(bookmarks)
  const id = wordId.trim()
  if (!id) return { bookmarks: clean, saved: false }
  if (clean.includes(id)) return { bookmarks: clean.filter((x) => x !== id), saved: false }
  return { bookmarks: [id, ...clean].slice(0, MAX_BOOKMARKS), saved: true }
}

/** 单词学习状态：先看是否到期（即使曾经记得牢，到期仍需复习），再分未学 / 学习中 / 记得牢。 */
export function wordStatus(card: CardState | undefined, now: number): WordStatus {
  if (!card) return 'unseen'
  if (card.due <= now) return 'due'
  if (isMastered(card)) return 'mastered'
  return 'learning'
}

export function parseVocabFilter(raw?: string): VocabFilter | undefined {
  if (!raw) return undefined
  return (VOCAB_FILTERS as readonly string[]).includes(raw) ? (raw as VocabFilter) : undefined
}

export function defaultVocabFilter(counts: Record<VocabFilter, number>, requested?: string): VocabFilter {
  const parsed = parseVocabFilter(requested)
  if (parsed) return parsed
  return counts.due > 0 ? 'due' : 'all'
}

interface IndexedBookWord {
  word: BookWord
  unitIndex: number
  wordIndex: number
  unitName: string
}

function indexBookWords(book: Book): Map<string, IndexedBookWord> {
  const map = new Map<string, IndexedBookWord>()
  book.units.forEach((unit, unitIndex) => {
    unit.words.forEach((word, wordIndex) => {
      const existing = map.get(word.id)
      if (!existing || (!existing.word.req && word.req)) {
        map.set(word.id, { word, unitIndex, wordIndex, unitName: unit.name })
      }
    })
  })
  return map
}

const own = <T>(rec: Record<string, T>, key: string): T | undefined =>
  Object.prototype.hasOwnProperty.call(rec, key) ? rec[key] : undefined

/** 当前教材内已收藏的生词（按 wordId 去重，待复习优先且最早到期在前）。 */
export function bookmarkedWords(
  book: Book,
  dict: BookDict,
  bookmarks: readonly string[],
  progress: Progress,
  now: number,
): BookmarkedWordItem[] {
  const clean = sanitizeBookmarks(bookmarks)
  const byId = indexBookWords(book)
  const order = new Map<string, number>()
  const items: BookmarkedWordItem[] = []
  clean.forEach((id, idx) => {
    const loc = byId.get(id)
    if (!loc) return
    order.set(id, idx)
    const entry = own(dict, id)
    const card = own(progress.cards, id)
    const status = wordStatus(card, now)
    items.push({
      id,
      hw: displayHeadword(loc.word.hw),
      ipa: phonetics(loc.word, entry).uk,
      meaning: shortMeaning(loc.word, entry),
      req: loc.word.req,
      unitIndex: loc.unitIndex,
      wordIndex: loc.wordIndex,
      unitName: loc.unitName,
      status,
      statusLabel: STATUS_LABELS[status],
      due: card ? card.due : undefined,
    })
  })
  items.sort((a, b) => {
    if (STATUS_RANK[a.status] !== STATUS_RANK[b.status]) return STATUS_RANK[a.status] - STATUS_RANK[b.status]
    if (a.status === 'due' && a.due !== undefined && b.due !== undefined && a.due !== b.due) return a.due - b.due
    return (order.get(a.id) || 0) - (order.get(b.id) || 0)
  })
  return items
}

export function vocabSummary(
  book: Book,
  dict: BookDict,
  bookmarks: readonly string[],
  progress: Progress,
  now: number,
): VocabSummary {
  const clean = sanitizeBookmarks(bookmarks)
  const items = bookmarkedWords(book, dict, clean, progress, now)
  const counts: Record<VocabFilter, number> = { all: items.length, due: 0, unseen: 0, learning: 0, mastered: 0 }
  for (const item of items) counts[item.status] += 1
  return { items, counts, otherBookCount: Math.max(0, clean.length - items.length) }
}

export function filterVocab(items: readonly BookmarkedWordItem[], filter: VocabFilter): BookmarkedWordItem[] {
  return filter === 'all' ? [...items] : items.filter((item) => item.status === filter)
}
