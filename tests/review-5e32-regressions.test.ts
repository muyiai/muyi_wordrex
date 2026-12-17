import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  PROGRESS_KEY,
  PROGRESS_META_KEY,
  PROGRESS_MIGRATED_KEY,
  loadProgress,
  loadProgressResult,
  saveProgress,
  saveProgressResult,
} from '../miniprogram/lib/progress-store'
import { Rating, review } from '../miniprogram/lib/srs'
import { buildSession, studyWords } from '../miniprogram/lib/session'
import { displayTip, lexicalEntryFor, quizMeaning, shortMeaning, textbookMeaning } from '../miniprogram/lib/text'
import { Progress } from '../miniprogram/lib/progress'
import { Book, BookDict } from '../miniprogram/lib/types'
import { BOOKMARKS_KEY, loadBookmarks, toggleSavedWord } from '../miniprogram/lib/vocab-store'

const T0 = 1797451200000

const SAMPLE_BOOK: Book = {
  id: 'jh-yl-9a',
  stage: 'jh',
  edition: 'yl',
  editionName: '译林版',
  publisher: '译林社',
  grade: 9,
  term: 'a',
  volume: '九年级上册',
  units: [
    {
      name: 'Unit 6',
      words: [
        { id: 'record', hw: 'record', req: true, ipa: '/rɪˈkɔːd/', senses: [{ pos: 'vt.', zh: '录制，录（像），录（音）' }] },
        { id: 'done', hw: 'done', req: true, ipa: '/dʌn/', senses: [{ pos: 'adj.', zh: '完毕，结束' }] },
        { id: 'comedy', hw: 'comedy', req: true, ipa: '/ˈkɒmədi/', senses: [{ pos: 'n.', zh: '喜剧' }] },
        { id: 'creative', hw: 'creative', req: true, ipa: '/kriˈeɪtɪv/', senses: [{ pos: 'adj.', zh: '有创造力的' }] },
      ],
    },
  ],
}

const SAMPLE_DICT: BookDict = {
  record: { id: 'record', w: 'record', kind: 'word', uk: '/rɪˈkɔːd/', us: '/rɪˈkɔːrd/', senses: [{ pos: 'v.', zh: '录制' }], src: 'atlas', aid: 'record', m: 6 },
  done: { id: 'done', w: 'done', kind: 'word', uk: '/dʌn/', us: '/dʌn/', senses: [{ pos: 'adj.', zh: '完成的' }], src: 'atlas', aid: 'done', m: 6 },
  comedy: { id: 'comedy', w: 'comedy', kind: 'word', uk: '/ˈkɒmədi/', us: '/ˈkɑːmədi/', senses: [{ pos: 'n.', zh: '喜剧' }], src: 'atlas', aid: 'comedy', m: 6 },
  creative: { id: 'creative', w: 'creative', kind: 'word', uk: '/kriˈeɪtɪv/', us: '/kriˈeɪtɪv/', senses: [{ pos: 'adj.', zh: '有创造力的' }], src: 'atlas', aid: 'creative', m: 6 },
}

function makeLargeProgress(cardCount: number): Progress {
  const cards: Progress['cards'] = {}
  for (let i = 0; i < cardCount; i++) {
    cards[`w_${i}`] = {
      due: T0 + 86400000,
      s: 3.1,
      d: 5.0,
      el: 1,
      sd: 1,
      ls: 1,
      reps: 1,
      lapses: 0,
      st: 2,
      last: T0 - 86400000,
      seen: T0 - 86400000,
    }
  }
  return { version: 1, cards, days: {}, mistakes: [], session: null }
}

function installWxMock(kv: Record<string, unknown>, opts?: { withStorageInfo?: boolean }) {
  const toasts: string[] = []
  const withInfo = opts?.withStorageInfo ?? true
  const g = globalThis as unknown as {
    wx: Record<string, unknown>
    Page: (def: Record<string, unknown>) => void
  }
  g.wx = {
    env: { USER_DATA_PATH: '/mock' },
    setNavigationBarTitle() {},
    showToast({ title }: { title: string }) {
      toasts.push(title)
    },
    createInnerAudioContext() {
      return {
        onPlay(fn: () => void) { (this as unknown as { _p?: () => void })._p = fn },
        onError() {},
        onEnded() {},
        onStop() {},
        play() { (this as unknown as { _p?: () => void })._p?.() },
        stop() {},
        destroy() {},
      }
    },
    getStorageSync(key: string) {
      return Object.prototype.hasOwnProperty.call(kv, key) ? JSON.parse(JSON.stringify(kv[key])) : ''
    },
    setStorageSync(key: string, value: unknown) {
      kv[key] = JSON.parse(JSON.stringify(value))
    },
    removeStorageSync(key: string) {
      delete kv[key]
    },
    ...(withInfo ? { getStorageInfoSync: () => ({ keys: Object.keys(kv) }) } : {}),
  }
  return { toasts }
}

async function mountLearnPage() {
  vi.resetModules()
  let def: Record<string, unknown> | null = null
  ;(globalThis as unknown as { Page: (d: Record<string, unknown>) => void }).Page = (d) => { def = d }
  const { source } = await import('../miniprogram/lib/source')
  source.book = async () => SAMPLE_BOOK
  source.bookDict = async () => SAMPLE_DICT
  await import('../miniprogram/pages/learn/learn')
  if (!def) throw new Error('learn Page did not register')
  const raw = def as Record<string, unknown> & { data: Record<string, unknown> }
  const page = {
    ...raw,
    data: JSON.parse(JSON.stringify(raw.data)),
    setData(patch: Record<string, unknown>) {
      Object.assign(this.data, patch)
    },
  } as Record<string, unknown> & {
    data: Record<string, unknown>
    onLoad: (q: Record<string, string>) => Promise<void>
    onUnload: () => void
    choose: (e: { currentTarget: { dataset: { id: string } } }) => void
    submitSpelling: () => void
    next: () => void
    retrySave: () => void
    retry: () => void
    setData: (patch: Record<string, unknown>) => void
  }
  return { page }
}

describe('5e3231c round-3 regressions', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('orphan3: legacy key cleanup failure + transient or permanent meta loss never falls back to stale legacy key', () => {
    for (const withStorageInfo of [true, false]) {
      const kv: Record<string, unknown> = {}
      installWxMock(kv, { withStorageInfo })
      const p = makeLargeProgress(4200)
      p.cards.record = { ...review(undefined, Rating.Again, T0 - 5 * 86400000), due: 1 }
      kv[PROGRESS_KEY] = JSON.parse(JSON.stringify(p))

      const loaded = loadProgressResult()
      expect(loaded.ok).toBe(true)
      expect(loaded.status).toBe('ok')

      // Simulate removeStorageSync failing on legacy PROGRESS_KEY during forced migration
      const origRm = (globalThis as unknown as { wx: { removeStorageSync: (k: string) => void } }).wx.removeStorageSync
      ;(globalThis as unknown as { wx: { removeStorageSync: (k: string) => void } }).wx.removeStorageSync = (k: string) => {
        if (k === PROGRESS_KEY) throw new Error('cleanup failure')
        origRm(k)
      }

      const nextCard = review(loaded.progress.cards.record, Rating.Good, T0)
      const ok = saveProgress({ ...loaded.progress, cards: { ...loaded.progress.cards, record: nextCard } })
      expect(ok).toBe(true)
      expect(kv[PROGRESS_META_KEY]).toBeTruthy()
      expect(kv[PROGRESS_MIGRATED_KEY]).toBeTruthy()
      expect(kv[PROGRESS_KEY]).toBeTruthy() // orphaned legacy key still exists

      ;(globalThis as unknown as { wx: { removeStorageSync: (k: string) => void } }).wx.removeStorageSync = origRm

      // Case A: single transient empty meta read -> must report read_error/partial, NOT fall back to stale legacy
      const origGet = (globalThis as unknown as { wx: { getStorageSync: (k: string) => unknown } }).wx.getStorageSync
      let hits = 0
      ;(globalThis as unknown as { wx: { getStorageSync: (k: string) => unknown } }).wx.getStorageSync = (k: string) => {
        if (k === PROGRESS_META_KEY && ++hits === 1) return ''
        return origGet(k)
      }
      const resTransient = loadProgressResult()
      expect(resTransient.ok).toBe(false)
      expect(resTransient.status === 'read_error' || resTransient.status === 'partial').toBe(true)

      // Recovery on retry -> gets committed sharded card, NOT stale legacy
      ;(globalThis as unknown as { wx: { getStorageSync: (k: string) => unknown } }).wx.getStorageSync = origGet
      const resRecovered = loadProgressResult()
      expect(resRecovered.ok).toBe(true)
      expect(resRecovered.progress.cards.record.due).toBe(nextCard.due)

      // Case B: permanent meta deletion -> must return partial, never fall back to stale legacy
      delete kv[PROGRESS_META_KEY]
      const resPermanent = loadProgressResult()
      expect(resPermanent.ok).toBe(false)
      expect(resPermanent.status).toBe('partial')
      // Attempt to save stale data must be blocked
      expect(saveProgress(p)).toBe(false)
    }
  })

  it('orphan3: first-migration interrupted before meta commit still recovers valid legacy key', () => {
    const kv: Record<string, unknown> = {}
    installWxMock(kv)
    const p = makeLargeProgress(4200)
    kv[PROGRESS_KEY] = JSON.parse(JSON.stringify(p))
    // Simulate crash after writing 8 :a staging shards (no meta, no migrated marker, no :b)
    for (let i = 0; i < 8; i++) kv[`wordrex:progress:cards:${i}:a`] = {}

    const res = loadProgressResult()
    expect(res.ok).toBe(true)
    expect(Object.keys(res.progress.cards)).toHaveLength(4200)
  })

  it('midread3: single transient read error on submit halts advancement, blocks fake done, and retrySave commits without double-grading', async () => {
    for (const base of ['single', 'sharded'] as const) {
      const kv: Record<string, unknown> = {}
      installWxMock(kv)
      const { updateSettings } = await import('../miniprogram/lib/store')
      updateSettings({ bookId: 'jh-yl-9a' })

      const q = studyWords(SAMPLE_BOOK, SAMPLE_DICT, 'mock/media', 0)
      const p: Progress = base === 'single'
        ? { version: 1, cards: {}, days: {}, mistakes: [], session: null }
        : makeLargeProgress(4200)
      for (const w of q.slice(0, 3)) {
        p.cards[w.id] = { ...review(undefined, Rating.Again, T0 - 5 * 86400000), due: 1 }
      }
      p.session = buildSession(q, 'jh-yl-9a', p, { dailyNew: 10, spell: true, retention: 0.9 }, T0, { unit: 0, reviewOnly: true })
      expect(p.session.steps).toHaveLength(3)
      loadProgressResult()
      expect(saveProgress(p)).toBe(true)

      const { page: learn } = await mountLearnPage()
      await learn.onLoad({})
      expect(learn.data.state).toBe('step')
      const firstId = learn.data.wordId as string
      const beforeSnapshot = JSON.stringify(kv)

      // Inject ONE read failure on the active root key during submit
      const rootKey = base === 'single' ? PROGRESS_KEY : PROGRESS_META_KEY
      const origGet = (globalThis as unknown as { wx: { getStorageSync: (k: string) => unknown } }).wx.getStorageSync
      let failedOnce = false
      ;(globalThis as unknown as { wx: { getStorageSync: (k: string) => unknown } }).wx.getStorageSync = (k: string) => {
        if (k === rootKey && !failedOnce) {
          failedOnce = true
          throw new Error('transient read error')
        }
        return origGet(k)
      }

      if (learn.data.kind === 'spell') {
        learn.setData({ typed: learn.data.hw })
        learn.submitSpelling()
      } else {
        learn.choose({ currentTarget: { dataset: { id: firstId } } })
      }
      ;(globalThis as unknown as { wx: { getStorageSync: (k: string) => unknown } }).wx.getStorageSync = origGet

      // Must stay on step, not answered, not done, zero writes, retryable banner visible
      expect(learn.data.state).toBe('step')
      expect(learn.data.answered).toBe(false)
      expect(learn.data.saveErrorKind).toBe('retryable')
      expect(String(learn.data.saveError)).not.toBe('')
      expect(JSON.stringify(kv)).toBe(beforeSnapshot)

      // Rapid duplicate click while saveError is active must be ignored
      learn.next()
      expect(learn.data.state).toBe('step')
      expect(JSON.stringify(kv)).toBe(beforeSnapshot)

      // Retry after read recovers -> commits exact graded answer once (no double grading!)
      learn.retrySave()
      expect(learn.data.saveError).toBe('')
      expect(learn.data.answered).toBe(true)
      expect(learn.data.correct).toBe(true)
      const afterRetry = loadProgress()
      expect(afterRetry.session?.graded[firstId]).toBe(Rating.Good)
      expect(afterRetry.cards[firstId].reps).toBe(2) // exactly 1 review applied, not 2

      // Complete remaining steps cleanly
      learn.next()
      while (learn.data.state === 'step') {
        if (learn.data.kind === 'spell') {
          learn.setData({ typed: learn.data.hw })
          learn.submitSpelling()
        } else {
          learn.choose({ currentTarget: { dataset: { id: learn.data.wordId as string } } })
        }
        expect(learn.data.answered).toBe(true)
        learn.next()
      }
      expect(learn.data.state).toBe('done')
      expect(Object.keys(loadProgress().session?.graded || {})).toHaveLength(3)
      learn.onUnload()
    }
  })

  it('midread3: persistent diskFull on final next() blocks fake done until retrySave succeeds', async () => {
    const kv: Record<string, unknown> = {}
    installWxMock(kv)
    const { updateSettings } = await import('../miniprogram/lib/store')
    updateSettings({ bookId: 'jh-yl-9a' })

    const q = studyWords(SAMPLE_BOOK, SAMPLE_DICT, 'mock/media', 0)
    const p: Progress = { version: 1, cards: {}, days: {}, mistakes: [], session: null }
    p.cards[q[0].id] = { ...review(undefined, Rating.Again, T0 - 5 * 86400000), due: 1 }
    p.session = buildSession(q, 'jh-yl-9a', p, { dailyNew: 10, spell: true, retention: 0.9 }, T0, { unit: 0, reviewOnly: true })
    expect(p.session.steps).toHaveLength(1)
    loadProgressResult()
    expect(saveProgress(p)).toBe(true)

    const { page: learn } = await mountLearnPage()
    await learn.onLoad({})
    if (learn.data.kind === 'spell') {
      learn.setData({ typed: learn.data.hw })
      learn.submitSpelling()
    } else {
      learn.choose({ currentTarget: { dataset: { id: learn.data.wordId as string } } })
    }
    expect(learn.data.answered).toBe(true)

    // Inject persistent diskFull right before final next()
    const origSet = (globalThis as unknown as { wx: { setStorageSync: (k: string, v: unknown) => void } }).wx.setStorageSync
    ;(globalThis as unknown as { wx: { setStorageSync: (k: string, v: unknown) => void } }).wx.setStorageSync = () => {
      throw new Error('disk full')
    }

    learn.next()
    // MUST NOT fake done!
    expect(learn.data.state).toBe('step')
    expect(learn.data.saveErrorKind).toBe('retryable')
    expect(loadProgress().session?.finished).toBeUndefined()

    // Free space and retry -> now finishes cleanly
    ;(globalThis as unknown as { wx: { setStorageSync: (k: string, v: unknown) => void } }).wx.setStorageSync = origSet
    learn.retrySave()
    expect(learn.data.state).toBe('done')
    expect(learn.data.saveError).toBe('')
    expect(loadProgress().session?.finished).toBeTypeOf('number')
    learn.onUnload()
  })

  it('midread3: external version conflict reports conflict kind and refuses overwriting newer state', async () => {
    const kv: Record<string, unknown> = {}
    installWxMock(kv)
    const { updateSettings } = await import('../miniprogram/lib/store')
    updateSettings({ bookId: 'jh-yl-9a' })

    const q = studyWords(SAMPLE_BOOK, SAMPLE_DICT, 'mock/media', 0)
    const p: Progress = { version: 1, cards: {}, days: {}, mistakes: [], session: null }
    p.cards[q[0].id] = { ...review(undefined, Rating.Again, T0 - 5 * 86400000), due: 1 }
    p.session = buildSession(q, 'jh-yl-9a', p, { dailyNew: 10, spell: true, retention: 0.9 }, T0, { unit: 0, reviewOnly: true })
    loadProgressResult()
    expect(saveProgress(p)).toBe(true)

    const { page: learn } = await mountLearnPage()
    await learn.onLoad({})

    // Simulate another page committing a newer revision on disk
    const external = loadProgressResult()
    expect(external.ok).toBe(true)
    const extSaved = saveProgressResult({ ...external.progress, days: { '2026-12-17': { n: 5, r: 2, c: 2, t: 30 } } })
    expect(extSaved.ok).toBe(true)

    if (learn.data.kind === 'spell') {
      learn.setData({ typed: learn.data.hw })
      learn.submitSpelling()
    } else {
      learn.choose({ currentTarget: { dataset: { id: learn.data.wordId as string } } })
    }
    expect(learn.data.state).toBe('step')
    expect(learn.data.answered).toBe(false)
    expect(learn.data.saveErrorKind).toBe('conflict')
    expect(loadProgress().days['2026-12-17']?.n).toBe(5)
    learn.onUnload()
  })

  it('midread3: scoped bookmark practice preserves preservedSession and bookmarks across save failure + retry', async () => {
    const kv: Record<string, unknown> = {}
    installWxMock(kv)
    const { updateSettings } = await import('../miniprogram/lib/store')
    updateSettings({ bookId: 'jh-yl-9a' })
    expect(toggleSavedWord('record').ok).toBe(true)
    expect(toggleSavedWord('comedy').ok).toBe(true)

    const q = studyWords(SAMPLE_BOOK, SAMPLE_DICT, 'mock/media', 0)
    const p: Progress = { version: 1, cards: {}, days: {}, mistakes: [], session: null }
    for (const id of ['record', 'comedy']) {
      p.cards[id] = { ...review(undefined, Rating.Again, T0 - 5 * 86400000), due: 1 }
    }
    p.session = buildSession(q, 'jh-yl-9a', p, { dailyNew: 10, spell: true, retention: 0.9 }, T0, { unit: 0 })
    const preservedStart = p.session.started
    loadProgressResult()
    expect(saveProgress(p)).toBe(true)

    const { page: learn } = await mountLearnPage()
    await learn.onLoad({ scope: 'bookmarks' })
    expect(learn.data.state).toBe('step')
    if (learn.data.kind === 'intro') learn.next()
    expect(learn.data.kind).not.toBe('intro')

    const origSet = (globalThis as unknown as { wx: { setStorageSync: (k: string, v: unknown) => void } }).wx.setStorageSync
    ;(globalThis as unknown as { wx: { setStorageSync: (k: string, v: unknown) => void } }).wx.setStorageSync = () => {
      throw new Error('transient write fail')
    }
    if (learn.data.kind === 'spell') {
      learn.setData({ typed: learn.data.hw })
      learn.submitSpelling()
    } else {
      learn.choose({ currentTarget: { dataset: { id: learn.data.wordId as string } } })
    }
    expect(learn.data.answered).toBe(false)
    expect(learn.data.saveErrorKind).toBe('retryable')

    ;(globalThis as unknown as { wx: { setStorageSync: (k: string, v: unknown) => void } }).wx.setStorageSync = origSet
    learn.retrySave()
    expect(learn.data.answered).toBe(true)
    // Preserved main session and bookmarks stay intact
    expect(loadProgress().session?.started).toBe(preservedStart)
    expect(loadBookmarks()).toEqual(expect.arrayContaining(['record', 'comedy']))
    expect(kv[BOOKMARKS_KEY]).toBeTruthy()
    learn.onUnload()
  })

  it('displayTip strips misleading deictic pronunciation claims while preserving objective POS info', () => {
    expect(displayTip('所列为名词音；动词英音/prəˈtest/，常接against。')).toBe(
      '名词重音在前，读/ˈprəʊtest/；动词重音在后，英音/prəˈtest/，常接against。',
    )
    expect(displayTip('上列为名词音标；动词重音后移，英/t/前为/n/。')).toBe(
      '名词重音在前，读/ˈtrænspɔːt/；动词重音在后，读/trænˈspɔːt/。',
    )
    expect(displayTip('名词重音在前，动词重音在后；音标按此顺序列出。')).toBe(
      '名词重音在前，动词重音在后。',
    )
    expect(displayTip('动词重音在后，名词重音在前；反义词是upload。')).toBe(
      '动词重音在后，名词重音在前；反义词是upload。',
    )
  })

  it('lexicalEntryFor isolates 11 spaced phrases from cached solid/hyphenated Atlas entries while keeping workout & take away', () => {
    const atlasHandout = { id: 'hand_out', w: 'hand out', kind: 'phrase' as const, senses: [{ pos: 'n.', zh: '讲义' }], src: 'atlas' as const, aid: 'handout', m: 14 }
    const ecdictHandOut = { id: 'hand_out', w: 'hand out', kind: 'phrase' as const, senses: [{ pos: '', zh: '分发' }], src: 'ecdict' as const }
    const wHandOut = { id: 'hand_out', hw: 'hand out', kind: 'phrase' as const, req: true, senses: [{ pos: '', zh: '分发' }] }
    expect(lexicalEntryFor(wHandOut, atlasHandout)).toBeUndefined()
    expect(lexicalEntryFor(wHandOut, ecdictHandOut)).toBe(ecdictHandOut)

    const atlasWorkout = { id: 'workout', w: 'workout', kind: 'word' as const, senses: [{ pos: 'n.', zh: '锻炼' }], src: 'atlas' as const, aid: 'workout', m: 14 }
    const wWorkout = { id: 'workout', hw: 'workout', req: false, senses: [{ pos: 'n.', zh: '训练，锻炼' }] }
    expect(lexicalEntryFor(wWorkout, atlasWorkout)).toBe(atlasWorkout)

    const atlasTakeAway = { id: 'take_away', w: 'take away', kind: 'phrase' as const, senses: [{ pos: 'phr.', zh: '外带' }], src: 'atlas' as const, aid: 'take-away', m: 14 }
    const wTakeAway = { id: 'take_away', hw: 'take away', kind: 'phrase' as const, req: true, senses: [{ pos: '', zh: '带走' }] }
    expect(lexicalEntryFor(wTakeAway, atlasTakeAway)).toBe(atlasTakeAway)
  })

  it('strips duplicate leading POS prefix on jh-bsd-7a all in display/quiz layer without modifying raw data', () => {
    const wAll = {
      id: 'all',
      hw: 'all',
      req: true,
      senses: [{ pos: 'det. & pron.', zh: 'det.，pron. 所有；一切；全部' }],
    }
    expect(textbookMeaning(wAll)).toBe('det. & pron. 所有；一切；全部')
    expect(shortMeaning(wAll)).toBe('det. & pron. 所有；一切；全部')
    expect(quizMeaning(wAll)).toBe('det. & pron. 所有；一切；全部')
    // Non-duplicate POS stays untouched
    const wNormal = {
      id: 'test',
      hw: 'test',
      req: true,
      senses: [{ pos: 'n.', zh: '测试；检验' }],
    }
    expect(shortMeaning(wNormal)).toBe('n. 测试；检验')
  })
})
