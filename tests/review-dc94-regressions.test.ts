import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { emptyProgress, Progress } from '../miniprogram/lib/progress'
import {
  loadProgress,
  loadProgressResult,
  PROGRESS_KEY,
  PROGRESS_META_KEY,
  PROGRESS_MIGRATED_KEY,
  PROGRESS_SHARD_COUNT,
  saveProgressResult,
  shardSlotKey,
} from '../miniprogram/lib/progress-store'
import { buildSession, sessionStats, StudyWord } from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'
import { updateSettings } from '../miniprogram/lib/store'
import { Book, BookDict } from '../miniprogram/lib/types'
import { BOOKMARKS_KEY } from '../miniprogram/lib/vocab-store'

const g = globalThis as unknown as {
  wx?: Record<string, unknown>
  Page?: (def: Record<string, unknown>) => void
}

function clone<T>(v: T): T {
  return JSON.parse(JSON.stringify(v))
}

function makeMockWx(kv: Record<string, unknown>) {
  const toasts: string[] = []
  const audioContexts: Array<{
    src: string
    onPlayCb?: () => void
    onErrorCb?: (err?: unknown) => void
    onEndedCb?: () => void
    onStopCb?: () => void
    stopped: boolean
  }> = []

  const api: Record<string, unknown> = {
    env: { USER_DATA_PATH: '/mock' },
    getStorageSync(key: string) {
      return Object.prototype.hasOwnProperty.call(kv, key) ? clone(kv[key]) : ''
    },
    setStorageSync(key: string, val: unknown) {
      kv[key] = clone(val)
    },
    removeStorageSync(key: string) {
      delete kv[key]
    },
    getStorageInfoSync() {
      return { keys: Object.keys(kv) }
    },
    showToast(opt: { title?: string }) {
      if (opt?.title) toasts.push(opt.title)
    },
    setNavigationBarTitle() {},
    navigateBack() {},
    reLaunch() {},
    createInnerAudioContext() {
      const ctx = {
        src: '',
        stopped: false,
        onPlayCb: undefined as undefined | (() => void),
        onErrorCb: undefined as undefined | ((err?: unknown) => void),
        onEndedCb: undefined as undefined | (() => void),
        onStopCb: undefined as undefined | (() => void),
        onPlay(fn: () => void) { this.onPlayCb = fn },
        onError(fn: (err?: unknown) => void) { this.onErrorCb = fn },
        onEnded(fn: () => void) { this.onEndedCb = fn },
        onStop(fn: () => void) { this.onStopCb = fn },
        play() { this.onPlayCb?.() },
        stop() { this.stopped = true; this.onStopCb?.() },
        destroy() { this.stopped = true },
      }
      audioContexts.push(ctx)
      return ctx
    },
  }
  g.wx = api
  return { api, toasts, audioContexts }
}

function makeCards(n: number, baseNow: number): Progress {
  const p = emptyProgress()
  for (let i = 0; i < n; i++) {
    const c = review(undefined, Rating.Good, baseNow - 86_400_000)
    c.due = baseNow + 86_400_000
    p.cards[`word_${i}`] = c
  }
  return p
}

function makeSyntheticBook(count = 8): { book: Book; dict: BookDict } {
  const ids = ['ruler', 'pencil', 'eraser', 'crayon', 'bag', 'pen', 'book', 'eye', 'ear', 'nose'].slice(0, count)
  const meanings = ['尺子', '铅笔', '橡皮', '蜡笔', '书包', '钢笔', '书本', '眼睛', '耳朵', '鼻子']
  const book: Book = {
    id: 'ps-pep-3a',
    stage: 'ps',
    edition: 'pep',
    editionName: '人教版',
    publisher: '人民教育出版社',
    grade: 3,
    term: 'a',
    volume: '三年级上册',
    units: [
      {
        name: 'Unit 1',
        words: ids.map((id, idx) => ({
          id,
          hw: id,
          senses: [{ pos: 'n.', zh: meanings[idx] || `词义${idx}` }],
          req: true,
          art: 'wr1-000000000000000000000001',
        })),
      },
    ],
  }
  const dict: BookDict = {}
  ids.forEach((id, idx) => {
    const zh = meanings[idx] || `词义${idx}`
    dict[id] = {
      id,
      w: id,
      kind: 'word',
      src: 'atlas',
      aid: id,
      m: 6,
      uk: `/${id}/`,
      us: `/${id}/`,
      senses: [{ pos: 'n.', zh }],
      ex: [],
    }
  })
  return { book, dict }
}

async function createLearnFactory(book: Book, dict: BookDict) {
  let def: Record<string, unknown> = {}
  g.Page = (d) => { def = d }
  if (!g.wx) g.wx = { env: { USER_DATA_PATH: '/mock' } }
  vi.resetModules()
  const { source } = await import('../miniprogram/lib/source')
  source.book = async () => clone(book)
  source.bookDict = async () => clone(dict)
  await import('../miniprogram/pages/learn/learn')
  return () => {
    const inst = {
      ...def,
      data: clone(def.data as Record<string, unknown>),
      setData(patch: Record<string, unknown>) {
        Object.assign(this.data, patch)
      },
    } as Record<string, unknown> & { data: Record<string, unknown> }
    return inst
  }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('dc94d77 P1 回归：单键迁移写前意图提交协议（orphan4）', () => {
  const now = 1797451200000

  it('4200 卡自动迁移：分片阶段崩溃与意图标记写入失败均保持旧单键完整可恢复，绝不提前提交 meta', () => {
    const base = makeCards(4200, now)
    base.cards.record = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
    const initialKv: Record<string, unknown> = { [PROGRESS_KEY]: clone(base) }

    // 1) 写第 8 片（shard 7）时模拟磁盘满/中断：未写 barrier、未写 meta，清理暂存后旧单键 100% 完好
    {
      const kv = clone(initialKv)
      const { api } = makeMockWx(kv)
      const loaded = loadProgressResult()
      expect(loaded.status).toBe('ok')
      const next = clone(loaded.progress)
      next.cards.record.due = now + 600_000
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      let metaWrites = 0
      let markerWrites = 0
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_META_KEY) metaWrites++
        if (k === PROGRESS_MIGRATED_KEY) markerWrites++
        if (k === shardSlotKey(7, 0)) throw new Error('disk full mid-shard')
        rawSet(k, v)
      }
      const res = saveProgressResult(next)
      expect(res.ok).toBe(false)
      expect(res.ok ? '' : res.reason).toBe('write_error')
      expect(metaWrites).toBe(0)
      expect(markerWrites).toBe(0)
      expect(kv[PROGRESS_META_KEY]).toBeUndefined()
      expect(kv[PROGRESS_MIGRATED_KEY]).toBeUndefined()
      expect(Object.keys(kv)).toEqual([PROGRESS_KEY])

      // 即使模拟突然断电导致未及清理的 0..6 暂存分片滞留，因无 barrier/meta/:b，仍明确判定为未提交并恢复健康旧单键
      api.setStorageSync = rawSet
      for (let i = 0; i < 7; i++) kv[shardSlotKey(i, 0)] = {}
      const recover = loadProgressResult()
      expect(recover.status).toBe('ok')
      expect(recover.progress.cards.record.due).toBe(1)
      // 空间恢复后重试迁移成功，并清理旧单键
      const next2 = recover.progress
      next2.cards.record.due = now + 600_000
      expect(saveProgressResult(next2).ok).toBe(true)
      expect(kv[PROGRESS_KEY]).toBeUndefined()
      expect(loadProgress().cards.record.due).toBe(now + 600_000)
    }

    // 2) markerAndCleanupLost：写 PROGRESS_MIGRATED_KEY 时磁盘满 -> 必须在提交 meta 之前中止，绝不把正确性寄托在提交后 best-effort
    {
      const kv = clone(initialKv)
      const { api } = makeMockWx(kv)
      const loaded = loadProgressResult()
      const next = loaded.progress
      next.cards.record.due = now + 600_000
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      const rawRm = api.removeStorageSync as (k: string) => void
      let metaWrites = 0
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_MIGRATED_KEY) throw new Error('marker full')
        if (k === PROGRESS_META_KEY) metaWrites++
        rawSet(k, v)
      }
      api.removeStorageSync = (k: string) => {
        if (k === PROGRESS_KEY) throw new Error('cleanup blocked')
        rawRm(k)
      }
      const res = saveProgressResult(next)
      expect(res.ok).toBe(false)
      expect(res.ok ? '' : res.reason).toBe('write_error')
      expect(metaWrites).toBe(0)
      expect(kv[PROGRESS_META_KEY]).toBeUndefined()
      expect(kv[PROGRESS_MIGRATED_KEY]).toBeUndefined()
      // 空间恢复后健康旧进度完整可读且重试提交成功
      api.setStorageSync = rawSet
      api.removeStorageSync = rawRm
      const check = loadProgressResult()
      expect(check.status).toBe('ok')
      expect(check.progress.cards.record.due).toBe(1)
      expect(saveProgressResult(next).ok).toBe(true)
      expect(loadProgress().cards.record.due).toBe(now + 600_000)
    }
  })

  it('4200 卡迁移：提交前已落盘 barrier，meta 同步失败可安全回滚；meta 刚提交崩溃后即使永久丢 meta 也绝不回退旧单键', () => {
    const base = makeCards(4200, now)
    base.cards.record = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }

    // 1) meta 同步抛错且核实未落盘 -> 自动清理 barrier 与暂存片，恢复为未提交旧单键
    {
      const kv: Record<string, unknown> = { [PROGRESS_KEY]: clone(base) }
      const { api } = makeMockWx(kv)
      const loaded = loadProgressResult()
      const next = loaded.progress
      next.cards.record.due = now + 600_000
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_META_KEY) throw new Error('meta disk full')
        rawSet(k, v)
      }
      const res = saveProgressResult(next)
      expect(res.ok).toBe(false)
      expect(kv[PROGRESS_META_KEY]).toBeUndefined()
      expect(kv[PROGRESS_MIGRATED_KEY]).toBeUndefined()
      expect(Object.keys(kv)).toEqual([PROGRESS_KEY])
      expect(loadProgressResult().status).toBe('ok')
      expect(loadProgress().cards.record.due).toBe(1)
    }

    // 2) crashRightAfterMeta（meta 已写入、未及升级 committed 与删除旧单键即断电）+ 随后永久丢 meta
    //    以及 crashRightBeforeMeta（barrier committing 已写、尚未写 meta 的歧义态）
    for (const point of ['beforeMetaAmbiguous', 'rightAfterMeta'] as const) {
      const kv: Record<string, unknown> = { [PROGRESS_KEY]: clone(base) }
      const { api } = makeMockWx(kv)
      const loaded = loadProgressResult()
      const next = loaded.progress
      next.cards.record.due = now + 600_000
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      let snapBeforeMeta: Record<string, unknown> = {}
      let snapRightAfterMeta: Record<string, unknown> = {}
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_META_KEY) snapBeforeMeta = clone(kv)
        rawSet(k, v)
        if (k === PROGRESS_META_KEY) snapRightAfterMeta = clone(kv)
      }
      expect(saveProgressResult(next).ok).toBe(true)
      api.setStorageSync = rawSet

      const snap = point === 'beforeMetaAmbiguous' ? snapBeforeMeta : snapRightAfterMeta
      // 若 meta 尚在（rightAfterMeta），可直接无损读回已提交 gen1
      if (point === 'rightAfterMeta') {
        for (const key of Object.keys(kv)) delete kv[key]
        Object.assign(kv, clone(snap))
        const okRead = loadProgressResult()
        expect(okRead.status).toBe('ok')
        expect(okRead.progress.cards.record.due).toBe(now + 600_000)
      }

      // 模拟 meta 缺失：两态均有 barrier(committing) 在盘，必须返回 partial、保留全盘原数据并拒绝写入，绝不回退旧单键
      const lostMeta = clone(snap)
      const savedMeta = lostMeta[PROGRESS_META_KEY]
      delete lostMeta[PROGRESS_META_KEY]
      for (const key of Object.keys(kv)) delete kv[key]
      Object.assign(kv, clone(lostMeta))
      const frozenDisk = clone(kv)

      const probed = loadProgressResult()
      expect(probed.status).toBe('partial')
      expect(probed.ok).toBe(false)
      expect(probed.error).toContain('未确认')
      expect(kv).toEqual(frozenDisk)
      expect(saveProgressResult(emptyProgress()).ok).toBe(false)
      expect(kv).toEqual(frozenDisk)

      // 若 meta 恢复（如瞬时丢失后重读），安全恢复已提交 gen1
      if (point === 'rightAfterMeta') {
        kv[PROGRESS_META_KEY] = savedMeta
        const restored = loadProgressResult()
        expect(restored.status).toBe('ok')
        expect(restored.progress.cards.record.due).toBe(now + 600_000)
      }
    }
  })

  it('小规模单键配额降级分片、双代槽位 CoW 写入失败回滚、单次静默空读与无校验旧分片兼容', () => {
    // 1) 小规模（10 卡 < 512KB）单键写入抛错降级到分片：同样受 write-ahead barrier 保护
    {
      const small = makeCards(10, now)
      const kv: Record<string, unknown> = { [PROGRESS_KEY]: clone(small) }
      const { api } = makeMockWx(kv)
      const loaded = loadProgressResult()
      const next = loaded.progress
      next.cards.word_0.due = now + 999
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      let snapAfterMeta: Record<string, unknown> = {}
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_KEY) throw new Error('single key quota')
        rawSet(k, v)
        if (k === PROGRESS_META_KEY) snapAfterMeta = clone(kv)
      }
      expect(saveProgressResult(next).ok).toBe(true)
      api.setStorageSync = rawSet
      expect(snapAfterMeta[PROGRESS_MIGRATED_KEY]).toBeDefined()
      delete snapAfterMeta[PROGRESS_META_KEY]
      for (const key of Object.keys(kv)) delete kv[key]
      Object.assign(kv, snapAfterMeta)
      expect(loadProgressResult().status).toBe('partial')
    }

    // 2) gen1 -> gen2 双缓冲槽位 (:b) 写分片失败时，gen1 活跃槽位完好可读且单次静默空读 meta 不会清空进度
    {
      const big = makeCards(4200, now)
      const kv: Record<string, unknown> = { [PROGRESS_KEY]: clone(big) }
      const { api } = makeMockWx(kv)
      const r1 = loadProgressResult()
      expect(saveProgressResult(r1.progress).ok).toBe(true)
      expect((kv[PROGRESS_META_KEY] as { gen: number }).gen).toBe(1)

      const r2 = loadProgressResult()
      const next2 = r2.progress
      next2.cards.word_0.due = now + 123_456
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      api.setStorageSync = (k: string, v: unknown) => {
        if (k.endsWith(':b')) throw new Error('gen2 shard full')
        rawSet(k, v)
      }
      expect(saveProgressResult(next2).ok).toBe(false)
      api.setStorageSync = rawSet
      expect((kv[PROGRESS_META_KEY] as { gen: number }).gen).toBe(1)
      expect(loadProgress().cards.word_0.due).toBe(now + 86_400_000)

      // 单次静默空读 meta（keys 中存在 meta 但 getStorageSync 返回 ''）必须报 read_error 且恢复后可正常保存 gen2
      const rawGet = api.getStorageSync as (k: string) => unknown
      let silentOnce = true
      api.getStorageSync = (k: string) => {
        if (k === PROGRESS_META_KEY && silentOnce) {
          silentOnce = false
          return ''
        }
        return rawGet(k)
      }
      const silentProbe = loadProgressResult()
      expect(silentProbe.status).toBe('read_error')
      api.getStorageSync = rawGet
      const r3 = loadProgressResult()
      expect(r3.status).toBe('ok')
      r3.progress.cards.word_0.due = now + 123_456
      expect(saveProgressResult(r3.progress).ok).toBe(true)
      expect((kv[PROGRESS_META_KEY] as { gen: number }).gen).toBe(2)
    }

    // 3) 兼容旧样式无 counts/digests/slots/gen 校验字段的分片存储（含遗留旧单键）
    {
      const kv: Record<string, unknown> = {
        [PROGRESS_META_KEY]: {
          version: 1,
          sharded: true,
          shardCount: PROGRESS_SHARD_COUNT,
          days: {},
          mistakes: [],
          session: null,
        },
        [PROGRESS_KEY]: emptyProgress(),
      }
      for (let i = 0; i < PROGRESS_SHARD_COUNT; i++) kv[shardSlotKey(i, 0)] = {}
      makeMockWx(kv)
      const r = loadProgressResult()
      expect(r.status).toBe('ok')
      r.progress.cards.apple = review(undefined, Rating.Good, now)
      expect(saveProgressResult(r.progress).ok).toBe(true)
      expect(kv[PROGRESS_KEY]).toBeUndefined()
      expect((kv[PROGRESS_MIGRATED_KEY] as { state: string }).state).toBe('committed')
      expect(loadProgress().cards.apple).toBeDefined()
    }
  })
})

describe('dc94d77 P1 回归：学习页多实例隔离、双击防跳题、旧页 unload 隔离与答错总步数即时刷新（race4 + 6/16→6/17）', () => {
  const now = 1797451200000

  it('旧页迟到 choose/play/onUnload 不得改写新页进度或清掉新页 pendingSave，双击继续不跳未答题，重复 retrySave 不双写', async () => {
    const { book, dict } = makeSyntheticBook(6)
    const makeLearn = await createLearnFactory(book, dict)

    for (const mode of ['twice', 'stale-unload', 'stale-tap', 'repeated-retry', 'stale-audio'] as const) {
      const kv: Record<string, unknown> = {}
      const { api, audioContexts } = makeMockWx(kv)
      updateSettings({ bookId: book.id, dailyNew: 6, spell: true })

      // 构造 3 题 reviewOnly 会话（均非 intro）
      const p = emptyProgress()
      for (const id of ['ruler', 'pencil', 'eraser']) {
        p.cards[id] = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
      }
      const q: StudyWord[] = book.units[0].words.map((w, idx) => ({
        id: w.id, hw: w.hw, ipa: `/${w.id}/`, meaning: `${w.id}中文`, quizMeaning: `${w.id}中文`,
        pos: 'n.', unit: 0, order: idx, isPhrase: false, image: '', audio: `mock/${w.id}.mp3`,
      }))
      let seed = now
      while (buildSession(q, book.id, p, { dailyNew: 6, spell: false, retention: 0.9 }, seed, { reviewOnly: true }).steps[0]?.kind !== 'meaning') {
        seed++
      }
      vi.spyOn(Date, 'now').mockReturnValue(seed)
      p.session = buildSession(q, book.id, p, { dailyNew: 6, spell: false, retention: 0.9 }, seed, { reviewOnly: true })
      loadProgressResult()
      expect(saveProgressResult(p).ok).toBe(true)

      const stalePage = makeLearn()
      const activePage = makeLearn()
      if (mode.startsWith('stale')) await (stalePage.onLoad as (q: Record<string, string>) => Promise<void>)({})
      await (activePage.onLoad as (q: Record<string, string>) => Promise<void>)({})
      expect(activePage.data.wordId).toBe('ruler')

      if (mode === 'twice') {
        ;(activePage.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
        expect(activePage.data.answered).toBe(true)
        ;(activePage.next as () => void)()
        expect(activePage.data.wordId).toBe('pencil')
        expect(loadProgress().session?.index).toBe(1)
        // 第二次双击「继续」（未答 pencil）必须被拦截
        ;(activePage.next as () => void)()
        expect(activePage.data.wordId).toBe('pencil')
        expect(loadProgress().session?.index).toBe(1)
      } else if (mode === 'stale-tap') {
        ;(activePage.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
        ;(activePage.next as () => void)()
        expect(activePage.data.wordId).toBe('pencil')
        // 旧页迟到 choose 必须被拒绝，不得把新页 pencil 判错
        ;(stalePage.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
        expect(activePage.data.wordId).toBe('pencil')
        expect(activePage.data.answered).toBe(false)
        expect(loadProgress().session?.graded).toEqual({ ruler: Rating.Good })
        expect(loadProgress().session?.pending).toBeUndefined()
      } else if (mode === 'stale-unload' || mode === 'repeated-retry') {
        const rawGet = api.getStorageSync as (k: string) => unknown
        let hit = 0
        api.getStorageSync = (k: string) => {
          if (k === PROGRESS_KEY && !hit++) throw new Error('transient read')
          return rawGet(k)
        }
        ;(activePage.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
        api.getStorageSync = rawGet
        expect(activePage.data.saveErrorKind).toBe('retryable')
        if (mode === 'stale-unload') {
          ;(stalePage.onUnload as () => void)()
        }
        ;(activePage.retrySave as () => void)()
        ;(activePage.retrySave as () => void)()
        expect(activePage.data.answered).toBe(true)
        expect(activePage.data.saveError).toBe('')
        expect(loadProgress().session?.graded).toEqual({ ruler: Rating.Good })
        expect(loadProgress().session?.pending?.correct).toBe(true)
      } else if (mode === 'stale-audio') {
        const beforeCtxLen = audioContexts.length
        ;(stalePage.play as () => void)()
        expect(audioContexts.length).toBe(beforeCtxLen)
        // 旧页音频迟到 onError 不得影响新页 hasAudio / audioNotice
        if (audioContexts[0]) audioContexts[0].onErrorCb?.(new Error('late error'))
        expect(activePage.data.hasAudio).toBe(true)
        expect(activePage.data.audioNotice).toBe('')
      }
      ;(activePage.onUnload as () => void)()
    }
  })

  it('新词连点旧按钮事件不跳步、正常新词向前可用，且答错后总步数立即由 16 更新为 17 与续学一致、仍按首答计分', async () => {
    const { book, dict } = makeSyntheticBook(8)
    const makeLearn = await createLearnFactory(book, dict)

    const kv: Record<string, unknown> = {
      [BOOKMARKS_KEY]: [],
      'wordrex:settings': { bookId: book.id, dailyNew: 8, spell: false, retention: 0.9 },
    }
    makeMockWx(kv)
    vi.spyOn(Date, 'now').mockReturnValue(now)

    const learn = makeLearn()
    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
    // 8 个新词 -> 5 intro + 5 quiz + 3 intro + 3 quiz = 16 步
    expect(learn.data.state).toBe('step')
    expect(learn.data.total).toBe(16)
    expect(learn.data.kind).toBe('intro')
    const firstWord = learn.data.wordId as string
    const firstToken = learn.data.stepToken as number

    // 正常点击新词「认识了，下一个」（带 WXML dataset）前进到第 2 步
    ;(learn.next as (e: unknown) => void)({ currentTarget: { dataset: { step: 0, wordId: firstWord, stepToken: firstToken } } })
    expect(learn.data.index).toBe(1)
    const secondWord = learn.data.wordId as string
    expect(secondWord).not.toBe(firstWord)

    // 模拟真实指针连点/旧按钮迟到重复事件（仍带第 0 步的 dataset）：必须被拦截，不得跳过第 1 步新词！
    ;(learn.next as (e: unknown) => void)({ currentTarget: { dataset: { step: 0, wordId: firstWord, stepToken: firstToken } } })
    expect(learn.data.index).toBe(1)
    expect(learn.data.wordId).toBe(secondWord)

    // 正常走完前 5 个 intro 步，进入第 6 步（index=5，第一道作答题）
    while (learn.data.kind === 'intro') {
      ;(learn.next as () => void)()
    }
    expect(learn.data.index).toBe(5)
    expect(learn.data.total).toBe(16)
    const quizWord = learn.data.wordId as string
    const wrongOpt = (learn.data.options as Array<{ id: string }>).find((o) => o.id !== quizWord)!.id

    // 答错第 6 步：追加 1 次重练步，反馈界面 total 立即同步更新为 17（6 / 17），不再滞后为 6 / 16
    ;(learn.choose as (e: unknown) => void)({
      currentTarget: { dataset: { id: wrongOpt, step: learn.data.index, wordId: quizWord, stepToken: learn.data.stepToken } },
    })
    expect(learn.data.answered).toBe(true)
    expect(learn.data.correct).toBe(false)
    expect(learn.data.total).toBe(17)
    expect(loadProgress().session?.steps.length).toBe(17)

    // 冷启动续学同一步：仍显示 6 / 17，前后端完全一致；且统计仍按首次作答计分
    ;(learn.onUnload as () => void)()
    const resumed = makeLearn()
    await (resumed.onLoad as (q: Record<string, string>) => Promise<void>)({})
    expect(resumed.data.index).toBe(5)
    expect(resumed.data.total).toBe(17)
    expect(resumed.data.answered).toBe(true)
    expect(sessionStats(loadProgress().session!)).toEqual({ total: 1, correct: 0, accuracy: 0 })
    ;(resumed.onUnload as () => void)()
  })

  it('两题最短会话（twice4）：单键与 9419 分片下答对首题连续触发继续不得跳过末题或误判完成，重启待答并覆盖答对/答错补练/末题/旧版已评分反馈恢复', async () => {
    const { book, dict } = makeSyntheticBook(6)
    const makeLearn = await createLearnFactory(book, dict)
    const twoSteps = [
      { id: 'ruler', kind: 'meaning' as const, options: ['ruler', 'pencil', 'eraser', 'crayon'] },
      { id: 'pencil', kind: 'meaning' as const, options: ['pencil', 'ruler', 'eraser', 'crayon'] },
    ]

    for (const baseMode of ['single', 'sharded'] as const) {
      const base = baseMode === 'single' ? emptyProgress() : makeCards(9419, now)
      for (const id of ['ruler', 'pencil']) {
        base.cards[id] = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
      }
      base.session = {
        id: 's_two',
        bookId: book.id,
        started: now,
        steps: clone(twoSteps),
        index: 0,
        graded: {},
        newIds: [],
        reviewIds: ['ruler', 'pencil'],
      }
      const kv: Record<string, unknown> = {
        [BOOKMARKS_KEY]: [],
        'wordrex:settings': { bookId: book.id, dailyNew: 10, spell: false },
      }
      makeMockWx(kv)
      vi.spyOn(Date, 'now').mockReturnValue(now)
      loadProgressResult()
      expect(saveProgressResult(base).ok).toBe(true)

      // 1) 首题答对后连续两次 next()：必须停留在第 2 题 pencil，不得 finished
      const l1 = makeLearn()
      await (l1.onLoad as (q: Record<string, string>) => Promise<void>)({})
      expect(l1.data.wordId).toBe('ruler')
      ;(l1.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
      expect(l1.data.answered).toBe(true)
      ;(l1.next as () => void)()
      expect(l1.data.wordId).toBe('pencil')
      expect(l1.data.state).toBe('step')
      ;(l1.next as () => void)()
      expect(l1.data.wordId).toBe('pencil')
      expect(l1.data.state).toBe('step')
      expect(l1.data.answered).toBe(false)
      let disk = loadProgress()
      expect(disk.session?.index).toBe(1)
      expect(disk.session?.finished).toBeUndefined()
      expect(disk.session?.graded).toEqual({ ruler: Rating.Good })
      ;(l1.onUnload as () => void)()

      // 2) 冷重启后仍等待第 2 题 pencil 评分
      const l2 = makeLearn()
      await (l2.onLoad as (q: Record<string, string>) => Promise<void>)({})
      expect(l2.data.state).toBe('step')
      expect(l2.data.index).toBe(1)
      expect(l2.data.wordId).toBe('pencil')
      expect(l2.data.answered).toBe(false)

      // 3) 第 2 题答错：追加补练步，总步数由 2 立即变为 3；继续后进入补练步，连续触发继续不得跳过补练步
      ;(l2.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'eraser' } } })
      expect(l2.data.answered).toBe(true)
      expect(l2.data.correct).toBe(false)
      expect(l2.data.total).toBe(3)
      ;(l2.next as () => void)()
      expect(l2.data.state).toBe('step')
      expect(l2.data.index).toBe(2)
      expect(l2.data.wordId).toBe('pencil')
      expect(l2.data.retry).toBe(true)
      expect(l2.data.answered).toBe(false)
      ;(l2.next as () => void)()
      expect(l2.data.state).toBe('step')
      expect(l2.data.index).toBe(2)
      expect(loadProgress().session?.finished).toBeUndefined()

      // 4) 补练步答对（最后一题）：正常完成，finished 落盘，重复 next() 保持安全空操作
      ;(l2.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'pencil' } } })
      expect(l2.data.answered).toBe(true)
      expect(l2.data.correct).toBe(true)
      ;(l2.next as () => void)()
      expect(l2.data.state).toBe('done')
      disk = loadProgress()
      expect(disk.session?.finished).toBe(now)
      expect(disk.session?.graded).toEqual({ ruler: Rating.Good, pencil: Rating.Again })
      ;(l2.next as () => void)()
      expect(l2.data.state).toBe('done')
      ;(l2.onUnload as () => void)()
    }

    // 5) 真实旧版已评分反馈恢复（含 pending + graded + 追加补练步）：
    //    冷启恢复反馈，点击继续到下一题后，重复继续不得跳过下一未答题
    const legacy = emptyProgress()
    for (const id of ['ruler', 'pencil']) {
      legacy.cards[id] = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
    }
    legacy.session = {
      id: 's_legacy_pending',
      bookId: book.id,
      started: now - 10_000,
      steps: [
        { id: 'ruler', kind: 'meaning', options: ['ruler', 'pencil', 'eraser', 'crayon'] },
        { id: 'pencil', kind: 'meaning', options: ['pencil', 'ruler', 'eraser', 'crayon'] },
        { id: 'ruler', kind: 'meaning', retry: true, options: ['ruler', 'pencil', 'eraser', 'crayon'] },
      ],
      index: 0,
      graded: { ruler: Rating.Again },
      newIds: [],
      reviewIds: ['ruler', 'pencil'],
      pending: { correct: false, value: 'eraser' },
    }
    const kvLegacy: Record<string, unknown> = {
      [PROGRESS_KEY]: clone(legacy),
      [BOOKMARKS_KEY]: [],
      'wordrex:settings': { bookId: book.id, dailyNew: 10, spell: false },
    }
    makeMockWx(kvLegacy)
    vi.spyOn(Date, 'now').mockReturnValue(now)
    const resumed = makeLearn()
    await (resumed.onLoad as (q: Record<string, string>) => Promise<void>)({})
    expect(resumed.data.state).toBe('step')
    expect(resumed.data.index).toBe(0)
    expect(resumed.data.total).toBe(3)
    expect(resumed.data.answered).toBe(true)
    expect(resumed.data.correct).toBe(false)
    // 已有 pending 时再次 choose 不得重算
    ;(resumed.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
    expect(loadProgress().session?.graded).toEqual({ ruler: Rating.Again })
    // 第 1 次 next 进入未答第 2 题 pencil；第 2 次重复 next 必须被拦截
    ;(resumed.next as () => void)()
    expect(resumed.data.index).toBe(1)
    expect(resumed.data.wordId).toBe('pencil')
    expect(resumed.data.answered).toBe(false)
    ;(resumed.next as () => void)()
    expect(resumed.data.index).toBe(1)
    expect(resumed.data.wordId).toBe('pencil')
    expect(loadProgress().session?.finished).toBeUndefined()
    ;(resumed.onUnload as () => void)()
  })

  it('跨册迟到事件（late4）：单键与 9419 分片下切书后旧页 choose/next 不得篡改新书未答或已答对的 pending、graded 或误判完成', async () => {
    const bookA = makeSyntheticBook(6)
    const bookB: { book: Book; dict: BookDict } = {
      book: {
        ...bookA.book,
        id: 'jh-hj-9a',
        stage: 'jh',
        edition: 'hj',
        editionName: '沪教版',
        publisher: '沪教社',
        grade: 9,
        term: 'a',
        volume: '九年级上册',
        units: [
          {
            name: 'Unit 7',
            words: [
              { id: 'survey', hw: 'survey', senses: [{ pos: 'vt.', zh: '查看，审视' }], req: true, art: 'wr1-000000000000000000000002' },
              { id: 'report', hw: 'report', senses: [{ pos: 'n.', zh: '报告' }], req: true, art: 'wr1-000000000000000000000003' },
              { id: 'story', hw: 'story', senses: [{ pos: 'n.', zh: '故事' }], req: true, art: 'wr1-000000000000000000000004' },
              { id: 'novel', hw: 'novel', senses: [{ pos: 'n.', zh: '小说' }], req: true, art: 'wr1-000000000000000000000005' },
            ],
          },
        ],
      },
      dict: {
        survey: { id: 'survey', w: 'survey', kind: 'word', src: 'atlas', aid: 'survey', m: 6, uk: '/səˈveɪ/', us: '/sərˈveɪ/', senses: [{ pos: 'vt.', zh: '查看，审视' }], ex: [] },
        report: { id: 'report', w: 'report', kind: 'word', src: 'atlas', aid: 'report', m: 6, uk: '/rɪˈpɔːt/', us: '/rɪˈpɔːrt/', senses: [{ pos: 'n.', zh: '报告' }], ex: [] },
        story: { id: 'story', w: 'story', kind: 'word', src: 'atlas', aid: 'story', m: 6, uk: '/ˈstɔːri/', us: '/ˈstɔːri/', senses: [{ pos: 'n.', zh: '故事' }], ex: [] },
        novel: { id: 'novel', w: 'novel', kind: 'word', src: 'atlas', aid: 'novel', m: 6, uk: '/ˈnɒvl/', us: '/ˈnɑːvl/', senses: [{ pos: 'n.', zh: '小说' }], ex: [] },
      },
    }

    let def: Record<string, unknown> = {}
    g.Page = (d) => { def = d }
    if (!g.wx) g.wx = { env: { USER_DATA_PATH: '/mock' } }
    vi.resetModules()
    const { source } = await import('../miniprogram/lib/source')
    source.book = async (id: string) => clone(id === bookB.book.id ? bookB.book : bookA.book)
    source.bookDict = async (id: string) => clone(id === bookB.book.id ? bookB.dict : bookA.dict)
    await import('../miniprogram/pages/learn/learn')
    const makeLearn = () => ({
      ...def,
      data: clone(def.data as Record<string, unknown>),
      setData(patch: Record<string, unknown>) { Object.assign(this.data, patch) },
    }) as Record<string, unknown> & { data: Record<string, unknown> }

    for (const baseMode of ['single', 'sharded'] as const) {
      for (const mode of ['latePick', 'afterGood', 'oldNext'] as const) {
        const kv: Record<string, unknown> = {
          [BOOKMARKS_KEY]: [],
          'wordrex:settings': { bookId: bookA.book.id, dailyNew: 10, spell: false },
        }
        makeMockWx(kv)
        vi.spyOn(Date, 'now').mockReturnValue(now)
        const base = baseMode === 'single' ? emptyProgress() : makeCards(9419, now)
        for (const id of ['ruler', 'pencil', 'eraser']) {
          base.cards[id] = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
        }
        base.session = {
          id: 's_bookA',
          bookId: bookA.book.id,
          started: now,
          steps: [
            { id: 'ruler', kind: 'meaning', options: ['ruler', 'pencil', 'eraser', 'crayon'] },
            { id: 'pencil', kind: 'meaning', options: ['pencil', 'ruler', 'eraser', 'crayon'] },
          ],
          index: 0,
          graded: {},
          newIds: [],
          reviewIds: ['ruler', 'pencil'],
        }
        loadProgressResult()
        expect(saveProgressResult(base).ok).toBe(true)

        const oldPage = makeLearn()
        await (oldPage.onLoad as (q: Record<string, string>) => Promise<void>)({})
        expect(oldPage.data.wordId).toBe('ruler')
        if (mode === 'oldNext') {
          ;(oldPage.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
        }
        ;(oldPage.onUnload as () => void)()

        // 切书到 jh-hj-9a，仅 1 道到期题 survey
        updateSettings({ bookId: bookB.book.id })
        const cur = loadProgress()
        for (const c of Object.values(cur.cards)) c.due = now + 900_000
        cur.cards.survey = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
        expect(saveProgressResult(cur).ok).toBe(true)

        const nextPage = makeLearn()
        await (nextPage.onLoad as (q: Record<string, string>) => Promise<void>)({ unit: '0' })
        expect(nextPage.data.wordId).toBe('survey')
        if (mode === 'afterGood') {
          ;(nextPage.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'survey' } } })
          expect(nextPage.data.correct).toBe(true)
        }
        const beforeSess = clone(loadProgress().session!)
        expect(beforeSess.bookId).toBe(bookB.book.id)

        // 派发旧页迟到事件
        if (mode === 'oldNext') {
          ;(oldPage.next as () => void)()
        } else {
          ;(oldPage.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
        }

        const afterSess = loadProgress().session!
        expect(afterSess).toEqual(beforeSess)
        expect(afterSess.finished).toBeUndefined()
        expect(nextPage.data.wordId).toBe('survey')
        ;(nextPage.onUnload as () => void)()
      }
    }
  })

  it('听力未播放即离线且降级保存失败（offline4）：阻止盲选计分并可重试恢复；已实际播放后断网、离开重开、旧音频回调与已作答 pending 均边界正确', async () => {
    const { book, dict } = makeSyntheticBook(6)
    const makeLearn = await createLearnFactory(book, dict)

    const setupListen = (baseMode: 'single' | 'sharded', autoPlayStart: boolean) => {
      const kv: Record<string, unknown> = {
        [BOOKMARKS_KEY]: [],
        'wordrex:settings': { bookId: book.id, dailyNew: 10, spell: false },
      }
      const mock = makeMockWx(kv)
      // 模拟真实音频：未收到 onPlay 前不自动触发 onPlayCb
      mock.api.createInnerAudioContext = () => {
        const ctx = {
          src: '',
          stopped: false,
          onPlayCb: undefined as undefined | (() => void),
          onErrorCb: undefined as undefined | ((err?: unknown) => void),
          onEndedCb: undefined as undefined | (() => void),
          onStopCb: undefined as undefined | (() => void),
          onPlay(fn: () => void) { this.onPlayCb = fn },
          onError(fn: (err?: unknown) => void) { this.onErrorCb = fn },
          onEnded(fn: () => void) { this.onEndedCb = fn },
          onStop(fn: () => void) { this.onStopCb = fn },
          play() { if (autoPlayStart) this.onPlayCb?.() },
          stop() { this.stopped = true; this.onStopCb?.() },
          destroy() { this.stopped = true },
        }
        mock.audioContexts.push(ctx)
        return ctx
      }
      vi.spyOn(Date, 'now').mockReturnValue(now)
      const base = baseMode === 'single' ? emptyProgress() : makeCards(9419, now)
      base.cards.ruler = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
      base.session = {
        id: 's_listen',
        bookId: book.id,
        started: now,
        steps: [
          { id: 'ruler', kind: 'listen', options: ['ruler', 'pencil', 'eraser', 'crayon'] },
          { id: 'pencil', kind: 'meaning', options: ['pencil', 'ruler', 'eraser', 'crayon'] },
        ],
        index: 0,
        graded: {},
        newIds: [],
        reviewIds: ['ruler', 'pencil'],
      }
      loadProgressResult()
      expect(saveProgressResult(base).ok).toBe(true)
      return { kv, mock }
    }

    // 1) 正常离线降级：未 onPlay 即 onError -> 顺利转为 meaning 可作答
    {
      const { mock } = setupListen('single', false)
      const learn = makeLearn()
      await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
      expect(learn.data.kind).toBe('listen')
      mock.audioContexts.at(-1)!.onErrorCb?.(new Error('offline'))
      expect(learn.data.kind).toBe('meaning')
      expect(learn.data.saveError).toBe('')
      expect(learn.data.audioNotice).toContain('文字题')
      expect((learn.data.options as Array<{ id: string }>).length).toBe(4)
      expect(loadProgress().session?.steps[0].kind).toBe('meaning')
      ;(learn.onUnload as () => void)()
    }

    // 2) 单次读异常（once）与持续写满（full）：单键与分片均显示 saveError、清空 options 禁止盲答，恢复后 retrySave 成功切为 meaning
    for (const baseMode of ['single', 'sharded'] as const) {
      for (const failKind of ['once', 'full'] as const) {
        const { mock } = setupListen(baseMode, false)
        const learn = makeLearn()
        await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
        expect(learn.data.kind).toBe('listen')

        const rawGet = mock.api.getStorageSync as (k: string) => unknown
        const rawSet = mock.api.setStorageSync as (k: string, v: unknown) => void
        const targetKey = baseMode === 'single' ? PROGRESS_KEY : PROGRESS_META_KEY
        let hits = 0
        if (failKind === 'once') {
          mock.api.getStorageSync = (k: string) => {
            if (k === targetKey && hits++ === 0) throw new Error('once')
            return rawGet(k)
          }
        } else {
          mock.api.setStorageSync = () => {
            hits++
            throw new Error('full')
          }
        }

        mock.audioContexts.at(-1)!.onErrorCb?.(new Error('offline'))
        expect(hits).toBeGreaterThanOrEqual(1)
        expect(learn.data.kind).toBe('listen')
        expect(learn.data.hasAudio).toBe(false)
        expect(learn.data.listenHeard).toBe(false)
        expect(learn.data.saveErrorKind).toBe('retryable')
        expect(learn.data.saveError).not.toBe('')
        expect((learn.data.options as unknown[]).length).toBe(0)

        // 强行派发 choose 必须被完全拦截，不得判错或落盘 Again
        ;(learn.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'pencil' } } })
        expect(learn.data.answered).toBe(false)
        expect(loadProgress().session?.graded).toEqual({})
        expect(loadProgress().session?.pending).toBeUndefined()
        expect(loadProgress().mistakes).toEqual([])

        // 持续写满时点 retrySave 仍保持安全可重试，不损坏原盘
        if (failKind === 'full') {
          ;(learn.retrySave as () => void)()
          expect(learn.data.kind).toBe('listen')
          expect(learn.data.saveErrorKind).toBe('retryable')
          expect(loadProgress().session?.steps[0].kind).toBe('listen')
        }

        // 存储恢复后 retrySave 成功降级为 meaning，并可正常作答
        mock.api.getStorageSync = rawGet
        mock.api.setStorageSync = rawSet
        ;(learn.retrySave as () => void)()
        expect(learn.data.kind).toBe('meaning')
        expect(learn.data.saveError).toBe('')
        expect((learn.data.options as Array<{ id: string }>).length).toBe(4)
        expect(loadProgress().session?.steps[0].kind).toBe('meaning')
        ;(learn.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
        expect(learn.data.answered).toBe(true)
        expect(learn.data.correct).toBe(true)
        ;(learn.onUnload as () => void)()
      }
    }

    // 3) 已实际播放过（onPlay 已触发）后再断网重播：保留 listen 选项允许正常作答，不误清空也不误降级
    {
      const { mock } = setupListen('single', true)
      const learn = makeLearn()
      await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
      expect(learn.data.kind).toBe('listen')
      expect(learn.data.listenHeard).toBe(true)
      // 模拟点击再听时离线失败
      ;(learn.play as () => void)()
      mock.audioContexts.at(-1)!.onErrorCb?.(new Error('offline after heard'))
      expect(learn.data.kind).toBe('listen')
      expect(learn.data.hasAudio).toBe(false)
      expect(learn.data.listenHeard).toBe(true)
      expect(learn.data.saveError).toBe('')
      expect((learn.data.options as Array<{ id: string }>).length).toBe(4)
      ;(learn.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
      expect(learn.data.answered).toBe(true)
      expect(learn.data.correct).toBe(true)
      // 已作答 pending 后再收到延迟音频错误，绝不改判或降级
      mock.audioContexts.at(-1)!.onErrorCb?.(new Error('late after answer'))
      expect(loadProgress().session?.pending).toEqual({ correct: true, value: 'ruler' })
      expect(loadProgress().session?.graded).toEqual({ ruler: Rating.Good })
      ;(learn.onUnload as () => void)()
    }

    // 4) 降级保存失败后直接离开重开：盘上保持未答 listen，旧音频延迟回调不干扰新页
    {
      const { mock } = setupListen('single', false)
      const firstPage = makeLearn()
      await (firstPage.onLoad as (q: Record<string, string>) => Promise<void>)({})
      const oldAudioCtx = mock.audioContexts.at(-1)!
      const rawSet = mock.api.setStorageSync as (k: string, v: unknown) => void
      mock.api.setStorageSync = () => { throw new Error('full') }
      oldAudioCtx.onErrorCb?.(new Error('offline'))
      expect(firstPage.data.saveErrorKind).toBe('retryable')
      ;(firstPage.onUnload as () => void)()
      mock.api.setStorageSync = rawSet

      const reopened = makeLearn()
      await (reopened.onLoad as (q: Record<string, string>) => Promise<void>)({})
      expect(reopened.data.kind).toBe('listen')
      expect(reopened.data.hasAudio).toBe(true)
      expect(reopened.data.saveError).toBe('')
      // 旧页音频延迟回调不得篡改新页状态
      oldAudioCtx.onErrorCb?.(new Error('late stale'))
      expect(reopened.data.hasAudio).toBe(true)
      expect(reopened.data.audioNotice).toBe('')
      ;(reopened.onUnload as () => void)()
    }
  })

  it('learn.wxml 模板事件契约：options 循环使用 wx:for-index="optIdx" 不遮蔽步骤 index，动作按钮携带步骤身份且无声听音题隐藏选项', () => {
    const wxml = readFileSync(resolve(__dirname, '../miniprogram/pages/learn/learn.wxml'), 'utf8')
    expect(wxml).toContain('wx:for="{{options}}" wx:for-index="optIdx"')
    expect(wxml).toContain('data-id="{{item.id}}" data-step="{{index}}" data-word-id="{{wordId}}" data-step-token="{{stepToken}}" bindtap="choose"')
    expect(wxml).toContain('data-step="{{index}}" data-word-id="{{wordId}}" data-step-token="{{stepToken}}" bindtap="next"')
    expect(wxml).toContain('data-step="{{index}}" data-word-id="{{wordId}}" data-step-token="{{stepToken}}" data-error-token="{{errorToken}}" bindtap="retrySave"')
    expect(wxml).toContain('data-step="{{index}}" data-word-id="{{wordId}}" data-step-token="{{stepToken}}" bindtap="submitSpelling"')
    expect(wxml).toContain("!(kind === 'listen' && !answered && (!listenHeard || saveError))")
  })
})
