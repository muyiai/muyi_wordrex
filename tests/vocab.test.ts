import { describe, expect, it } from 'vitest'
import { emptyProgress, Progress, sanitizeProgress } from '../miniprogram/lib/progress'
import { allStudyWords, answer, buildWordSetSession, StudySettings, studyWords } from '../miniprogram/lib/session'
import { MASTERED_STABILITY, Rating, review } from '../miniprogram/lib/srs'
import { Book, BookDict, BookWord } from '../miniprogram/lib/types'
import {
  addBookmark, bookmarkedWords, defaultVocabFilter, filterVocab, hasBookmark, parseVocabFilter, removeBookmark,
  sanitizeBookmarks, toggleBookmark, vocabSummary, wordStatus,
} from '../miniprogram/lib/vocab'

const NOW = Date.UTC(2026, 10, 21, 8)
const DAY = 86400000
const S: StudySettings = { dailyNew: 5, retention: 0.9, spell: true }

const bw = (id: string, zh: string, patch: Partial<BookWord> = {}): BookWord => ({
  id, hw: id.replace(/_/g, ' '), senses: [{ pos: 'n.', zh }], req: true, ...patch,
})

const book: Book = {
  id: 'ps-test-3a', stage: 'ps', edition: 'test', editionName: '测试版', publisher: '', grade: 3, term: 'a', volume: '三年级上册',
  units: [
    {
      name: 'Unit 1',
      words: [
        bw('ruler', '尺子'),
        bw('pencil', '铅笔'),
        bw('eraser', '橡皮'),
        bw('crayon', '蜡笔'),
        bw('Gina', '吉娜（女名）', { req: false, kind: 'name' }),
        bw('bag', '包', { req: false }),
      ],
    },
    {
      name: 'Unit 2',
      words: [
        bw('red', '红色'),
        bw('ruler', '尺子'), // 跨单元重词
        bw('bag', '包', { req: true }), // 跨单元从非 req 升级为 req
        bw('blue', '蓝色'),
      ],
    },
  ],
}

const dict: BookDict = {
  ruler: {
    id: 'ruler', w: 'ruler', kind: 'word', uk: '/ˈruːlə/', senses: [{ pos: 'n.', zh: '尺子' }], src: 'gen',
    ex: [{ en: 'I have a long ruler.', zh: '我有一把长尺子。' }],
  },
  pencil: { id: 'pencil', w: 'pencil', kind: 'word', uk: '/ˈpensl/', senses: [{ pos: 'n.', zh: '铅笔' }], src: 'gen' },
  Gina: { id: 'Gina', w: 'Gina', kind: 'name', senses: [{ pos: 'n.', zh: '吉娜（女名）' }], src: 'textbook' },
}

const masteredCard = (due: number) => ({
  ...review(undefined, Rating.Easy, NOW - 40 * DAY),
  st: 2 as const,
  s: MASTERED_STABILITY + 5,
  due,
})

describe('生词收藏与校验', () => {
  it('重复收藏幂等，取消收藏彻底移除，顺序稳定', () => {
    let ids = addBookmark([], 'ruler')
    ids = addBookmark(ids, 'pencil')
    ids = addBookmark(ids, 'ruler') // 重复收藏不产生重复项
    expect(ids).toEqual(['pencil', 'ruler'])
    expect(hasBookmark(ids, 'ruler')).toBe(true)

    const off = toggleBookmark(ids, 'ruler')
    expect(off.saved).toBe(false)
    expect(off.bookmarks).toEqual(['pencil'])

    const on = toggleBookmark(off.bookmarks, 'ruler')
    expect(on.saved).toBe(true)
    expect(on.bookmarks).toEqual(['ruler', 'pencil'])

    expect(removeBookmark(on.bookmarks, 'not-exist')).toEqual(['ruler', 'pencil'])
    expect(addBookmark(on.bookmarks, '   ')).toEqual(['ruler', 'pencil'])
  })

  it('校验脏存储数据：忽略非法值、空白与重复项', () => {
    expect(sanitizeBookmarks(null)).toEqual([])
    expect(sanitizeBookmarks('ruler')).toEqual([])
    expect(sanitizeBookmarks({ a: 1 })).toEqual([])
    expect(sanitizeBookmarks(['ruler', '', '  ', 42, null, 'pencil', 'ruler', ' eraser '])).toEqual([
      'ruler', 'pencil', 'eraser',
    ])
  })
})

describe('学习状态与历史进度', () => {
  it('区分未学、待复习、学习中、记得牢；已掌握词到期后重新归入待复习', () => {
    const dueCard = { ...review(undefined, Rating.Good, NOW - 5 * DAY), due: NOW - 1000 }
    const learningCard = { ...review(undefined, Rating.Good, NOW - 1000), due: NOW + 2 * DAY, s: 3 }
    const stillMastered = masteredCard(NOW + 10 * DAY)
    const overdueMastered = masteredCard(NOW - 500)

    expect(wordStatus(undefined, NOW)).toBe('unseen')
    expect(wordStatus(dueCard, NOW)).toBe('due')
    expect(wordStatus(learningCard, NOW)).toBe('learning')
    expect(wordStatus(stillMastered, NOW)).toBe('mastered')
    expect(wordStatus(overdueMastered, NOW)).toBe('due')
  })

  it('兼容历史版本 Progress（无新字段），按到期时间排序待复习词', () => {
    const legacy = sanitizeProgress({
      version: 1,
      cards: {
        ruler: { ...review(undefined, Rating.Good, NOW - 10 * DAY), due: NOW - 3 * DAY },
        pencil: { ...review(undefined, Rating.Good, NOW - 10 * DAY), due: NOW - 1 * DAY },
        eraser: { ...review(undefined, Rating.Good, NOW), due: NOW + 3 * DAY, s: 3 },
        red: masteredCard(NOW + 15 * DAY),
      },
      days: { '2026-11-20': { n: 4, r: 4, c: 4, t: 120 } },
      mistakes: ['ruler'],
      session: null,
    })

    const summary = vocabSummary(book, dict, ['red', 'blue', 'eraser', 'pencil', 'ruler'], legacy, NOW)
    expect(summary.counts).toEqual({ all: 5, due: 2, unseen: 1, learning: 1, mastered: 1 })
    // 排序：待复习（最早到期在前）→ 未学 → 学习中 → 记得牢
    expect(summary.items.map((x) => x.id)).toEqual(['ruler', 'pencil', 'blue', 'eraser', 'red'])
    expect(filterVocab(summary.items, 'due').map((x) => x.id)).toEqual(['ruler', 'pencil'])
    expect(defaultVocabFilter(summary.counts)).toBe('due')
    expect(parseVocabFilter('due')).toBe('due')
    expect(parseVocabFilter('invalid')).toBeUndefined()
  })
})

describe('跨单元重词、空集合与跨教材收藏', () => {
  it('跨单元重词去重不重复计数；由非 req 升级为 req 时保留要求掌握标记与单元位置', () => {
    const items = bookmarkedWords(book, dict, ['ruler', 'bag', 'ruler'], emptyProgress(), NOW)
    expect(items.map((x) => x.id)).toEqual(['ruler', 'bag'])
    expect(items[0]).toMatchObject({ id: 'ruler', unitIndex: 0, wordIndex: 0, req: true })
    expect(items[1]).toMatchObject({ id: 'bag', unitIndex: 1, wordIndex: 2, req: true })
  })

  it('空集合、无待复习词以及仅含其他教材收藏词时行为安全', () => {
    const empty = vocabSummary(book, dict, [], emptyProgress(), NOW)
    expect(empty.items).toEqual([])
    expect(empty.counts).toEqual({ all: 0, due: 0, unseen: 0, learning: 0, mastered: 0 })
    expect(empty.otherBookCount).toBe(0)
    expect(defaultVocabFilter(empty.counts)).toBe('all')

    const crossBook = vocabSummary(book, dict, ['other_book_word_1', 'other_book_word_2', 'blue'], emptyProgress(), NOW)
    expect(crossBook.items.map((x) => x.id)).toEqual(['blue'])
    expect(crossBook.counts).toEqual({ all: 1, due: 0, unseen: 1, learning: 0, mastered: 0 })
    expect(crossBook.otherBookCount).toBe(2)
    // 无待复习词时默认回落到 all，避免一打开就看到空列表
    expect(defaultVocabFilter(crossBook.counts)).toBe('all')
    expect(filterVocab(crossBook.items, 'due')).toEqual([])

    // 原型属性名作为 wordId 时不会被误判为已学/已查到词典
    const protoBook: Book = {
      ...book,
      units: [{ name: 'Unit 1', words: [bw('constructor', '构造者'), bw('toString', '字符串')] }],
    }
    const protoSummary = vocabSummary(protoBook, {}, ['constructor', 'toString'], emptyProgress(), NOW)
    expect(protoSummary.counts).toEqual({ all: 2, due: 0, unseen: 2, learning: 0, mastered: 0 })
    const protoSess = buildWordSetSession(allStudyWords(protoBook, {}, ''), ['constructor'], protoBook.id, emptyProgress(), S, NOW)
    expect(protoSess.newIds).toEqual(['constructor'])
    expect(protoSess.reviewIds).toEqual([])
  })
})

describe('定向生词练习范围（allStudyWords & buildWordSetSession）', () => {
  it('allStudyWords 保留非 req 词以便复习已收藏拓展词，同时原 studyWords 仍只含 req 词', () => {
    const reqOnly = studyWords(book, dict, '')
    const all = allStudyWords(book, dict, '')
    expect(reqOnly.some((w) => w.id === 'Gina')).toBe(false)
    expect(all.some((w) => w.id === 'Gina')).toBe(true)
    expect(all.filter((w) => w.id === 'ruler')).toHaveLength(1)
    expect(all.filter((w) => w.id === 'bag')).toHaveLength(1)
  })

  it('按待复习筛选建轮：只练已收藏且到期的词，不混入未收藏到期词或未学词', () => {
    const pool = allStudyWords(book, dict, '')
    const p: Progress = {
      ...emptyProgress(),
      cards: {
        ruler: { ...review(undefined, Rating.Good, NOW - 10 * DAY), due: NOW - 2 * DAY },
        crayon: { ...review(undefined, Rating.Good, NOW - 10 * DAY), due: NOW - 5 * DAY }, // 到期但未收藏
        pencil: { ...review(undefined, Rating.Good, NOW), due: NOW + 2 * DAY, s: 3 }, // 已收藏但未到期
      },
    }
    const summary = vocabSummary(book, dict, ['ruler', 'pencil', 'blue', 'Gina'], p, NOW)
    const dueTargets = filterVocab(summary.items, 'due').map((x) => x.id)
    expect(dueTargets).toEqual(['ruler'])

    const sess = buildWordSetSession(pool, dueTargets, book.id, p, S, NOW)
    expect(sess.reviewIds).toEqual(['ruler'])
    expect(sess.newIds).toEqual([])
    expect(sess.steps).toHaveLength(1)
    expect(sess.steps[0].id).toBe('ruler')
    expect(sess.steps[0].kind).not.toBe('intro')
    if (sess.steps[0].kind !== 'intro' && sess.steps[0].kind !== 'spell') {
      expect(sess.steps[0].options).toContain('ruler')
      expect(sess.steps[0].options).toHaveLength(4)
    }
  })

  it('可练习已收藏的非 req 词和未学生词，即使今日新词额度已用完', () => {
    const pool = allStudyWords(book, dict, '')
    const p: Progress = {
      ...emptyProgress(),
      days: { '2026-11-21': { n: 5, r: 5, c: 5, t: 100 } }, // 今日新词额度已满
    }
    const sess = buildWordSetSession(pool, ['Gina', 'Gina', 'nonexistent_id'], book.id, p, S, NOW)
    expect(sess.reviewIds).toEqual([])
    expect(sess.newIds).toEqual(['Gina'])
    expect(sess.steps.map((x) => x.kind)).toHaveLength(2)
    expect(sess.steps[0]).toEqual({ id: 'Gina', kind: 'intro' })
    expect(sess.steps[1].id).toBe('Gina')
    if (sess.steps[1].kind !== 'intro' && sess.steps[1].kind !== 'spell') {
      expect(sess.steps[1].options).toContain('Gina')
      expect(sess.steps[1].options).toHaveLength(4)
    }
  })

  it('空目标集合建出空会话；复习答对后该词立即离开待复习分组', () => {
    const pool = allStudyWords(book, dict, '')
    expect(buildWordSetSession(pool, [], book.id, emptyProgress(), S, NOW).steps).toEqual([])

    const before: Progress = {
      ...emptyProgress(),
      cards: {
        ruler: { ...review(undefined, Rating.Good, NOW - 10 * DAY), due: NOW - 2 * DAY },
      },
    }
    const sess = buildWordSetSession(pool, ['ruler'], book.id, before, S, NOW)
    const after = answer({ ...before, session: sess }, pool, sess.steps[0], true, Rating.Good, 'ruler', NOW)
    const summaryAfter = vocabSummary(book, dict, ['ruler'], after, NOW)
    expect(summaryAfter.counts.due).toBe(0)
    expect(summaryAfter.counts.learning + summaryAfter.counts.mastered).toBe(1)
  })
})
