import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { DEFAULT_PLAY_TIMEOUT_MS } from '../miniprogram/lib/audio'
import { emptyProgress, Progress } from '../miniprogram/lib/progress'
import {
  loadProgress,
  loadProgressResult,
  PROGRESS_KEY,
  PROGRESS_META_KEY,
  PROGRESS_MIGRATED_KEY,
  PROGRESS_SHARD_PREFIX,
  saveProgressResult,
} from '../miniprogram/lib/progress-store'
import { Rating, review } from '../miniprogram/lib/srs'
import { updateSettings } from '../miniprogram/lib/store'
import { Book, BookDict } from '../miniprogram/lib/types'
import { BOOKMARKS_KEY, loadBookmarks } from '../miniprogram/lib/vocab-store'

const g = globalThis as unknown as {
  wx?: Record<string, unknown>
  Page?: (def: Record<string, unknown>) => void
}

function clone<T>(v: T): T {
  return JSON.parse(JSON.stringify(v))
}

interface MockAudioCtx {
  src: string
  stopped: boolean
  onPlayCb?: () => void
  onErrorCb?: (err?: unknown) => void
  onEndedCb?: () => void
  onStopCb?: () => void
  onPlay(fn: () => void): void
  onError(fn: (err?: unknown) => void): void
  onEnded(fn: () => void): void
  onStop(fn: () => void): void
  play(): void
  stop(): void
  destroy(): void
}

function makeMockWx(kv: Record<string, unknown>, autoPlayStart = true) {
  const toasts: string[] = []
  const navCalls: string[] = []
  const audioContexts: MockAudioCtx[] = []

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
    navigateBack() {
      navCalls.push('navigateBack')
    },
    reLaunch(opt?: { url?: string }) {
      navCalls.push(`reLaunch:${opt?.url || ''}`)
    },
    createInnerAudioContext() {
      const ctx: MockAudioCtx = {
        src: '',
        stopped: false,
        onPlay(fn) { this.onPlayCb = fn },
        onError(fn) { this.onErrorCb = fn },
        onEnded(fn) { this.onEndedCb = fn },
        onStop(fn) { this.onStopCb = fn },
        play() {
          if (autoPlayStart) this.onPlayCb?.()
        },
        stop() {
          this.stopped = true
          this.onStopCb?.()
        },
        destroy() {
          this.stopped = true
        },
      }
      audioContexts.push(ctx)
      return ctx
    },
  }
  g.wx = api
  return { api, toasts, navCalls, audioContexts }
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

function makeSyntheticBook(bookId = 'jh-yl-9a'): { book: Book; dict: BookDict } {
  const ids = ['record', 'done', 'comedy', 'remain', 'concert', 'control']
  const meanings = ['录制，录音', '完毕，结束', '喜剧', '保持，剩余', '音乐会', '控制，支配']
  const book: Book = {
    id: bookId,
    stage: 'jh',
    edition: 'yl',
    editionName: '译林版',
    publisher: '译林出版社',
    grade: 9,
    term: 'a',
    volume: '九年级上册',
    units: [
      {
        name: 'Unit 6',
        words: ids.map((id, idx) => ({
          id,
          hw: id,
          senses: [{ pos: 'n.', zh: meanings[idx] }],
          req: true,
          art: 'wr1-000000000000000000000001',
        })),
      },
    ],
  }
  const dict: BookDict = {}
  ids.forEach((id, idx) => {
    dict[id] = {
      id,
      w: id,
      kind: 'word',
      src: 'atlas',
      aid: id,
      m: 6,
      uk: `/${id}/`,
      us: `/${id}/`,
      senses: [{ pos: 'n.', zh: meanings[idx] }],
      ex: [],
    }
  })
  return { book, dict }
}

async function createLearnFactory(
  books: Record<string, { book: Book; dict: BookDict }>,
  opts?: { bookLoader?: (id: string) => Promise<Book> },
) {
  let def: Record<string, unknown> = {}
  g.Page = (d) => { def = d }
  if (!g.wx) g.wx = { env: { USER_DATA_PATH: '/mock' } }
  vi.resetModules()
  const { source } = await import('../miniprogram/lib/source')
  source.book = opts?.bookLoader || (async (id: string) => clone(books[id].book))
  source.bookDict = async (id: string) => clone(books[id].dict)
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

function stepDataset(page: { data: Record<string, unknown> }, extra?: Record<string, unknown>) {
  return {
    currentTarget: {
      dataset: {
        step: page.data.index,
        wordId: page.data.wordId,
        stepToken: page.data.stepToken,
        errorToken: page.data.errorToken,
        ...extra,
      },
    },
  }
}

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('af5aa25 五审回归：听音等待态隔离、会话内重载保护、迟到事件幂等与迁移复合加固', () => {
  const now = 1797451200000

  it('听音题未触发 onPlay 前禁止盲选评分（exposed5），支持真实开播解锁、弱网超时自动切文字题、手动切文字题与防旧步 onPlay 串扰', async () => {
    const { book, dict } = makeSyntheticBook('jh-yl-9a')
    const makeLearn = await createLearnFactory({ [book.id]: { book, dict } })

    const seedListen = (baseMode: 'single' | 'sharded', autoPlayStart = false) => {
      const kv: Record<string, unknown> = {
        [BOOKMARKS_KEY]: ['record'],
        'wordrex:settings': { bookId: book.id, dailyNew: 8, spell: false, reqOnly: true },
      }
      const mock = makeMockWx(kv, autoPlayStart)
      vi.spyOn(Date, 'now').mockReturnValue(now)
      const base = baseMode === 'single' ? emptyProgress() : makeCards(9419, now)
      for (const id of ['record', 'done']) {
        base.cards[id] = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
      }
      base.session = {
        id: 's_listen5',
        bookId: book.id,
        started: now,
        steps: [
          { id: 'record', kind: 'listen', options: ['record', 'done', 'comedy', 'remain'] },
          { id: 'done', kind: 'listen', options: ['done', 'record', 'comedy', 'remain'] },
        ],
        index: 0,
        graded: {},
        newIds: [],
        reviewIds: ['record', 'done'],
      }
      loadProgressResult()
      expect(saveProgressResult(base).ok).toBe(true)
      return { kv, mock }
    }

    // 1) 单键与 9419 分片：未 onPlay 即点选项（pending / readBeforeErr）必须被完全拦截，随后 onError 转为可答 meaning
    for (const baseMode of ['single', 'sharded'] as const) {
      for (const mode of ['pending', 'readBeforeErr'] as const) {
        const { mock } = seedListen(baseMode, false)
        const learn = makeLearn()
        await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
        expect(learn.data.kind).toBe('listen')
        expect(learn.data.hasAudio).toBe(true)
        expect(learn.data.listenHeard).toBe(false)

        const rawGet = mock.api.getStorageSync as (k: string) => unknown
        let faultHits = 0
        if (mode === 'readBeforeErr') {
          const targetKey = baseMode === 'single' ? PROGRESS_KEY : PROGRESS_META_KEY
          mock.api.getStorageSync = (k: string) => {
            if (k === targetKey && !faultHits++) throw new Error('read fault')
            return rawGet(k)
          }
        }

        // 未开播期间尝试点击错误选项：必须零写盘、零判错、零错题
        ;(learn.choose as (e: unknown) => void)(stepDataset(learn, { id: 'remain' }))
        mock.api.getStorageSync = rawGet
        expect(faultHits).toBe(0)
        expect(learn.data.answered).toBe(false)
        expect(loadProgress().session?.graded).toEqual({})
        expect(loadProgress().session?.pending).toBeUndefined()
        expect(loadProgress().mistakes).toEqual([])

        // 随后音频失败：无故障直接转为 meaning，可正常作答
        mock.audioContexts.at(-1)!.onErrorCb?.(new Error('offline'))
        expect(learn.data.kind).toBe('meaning')
        expect(learn.data.answered).toBe(false)
        expect((learn.data.options as unknown[]).length).toBe(4)
        expect(loadProgress().session?.steps[0].kind).toBe('meaning')
        ;(learn.onUnload as () => void)()
      }
    }

    // 2) 真实 onPlay 后才允许作答，且切到下一听音题时，上一题延迟 onPlay 绝不能解锁新题
    {
      const { mock } = seedListen('single', false)
      const learn = makeLearn()
      await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
      const step0Audio = mock.audioContexts.at(-1)!
      step0Audio.onPlayCb?.()
      expect(learn.data.listenHeard).toBe(true)
      ;(learn.choose as (e: unknown) => void)(stepDataset(learn, { id: 'record' }))
      expect(learn.data.answered).toBe(true)
      expect(learn.data.correct).toBe(true)
      ;(learn.next as (e: unknown) => void)(stepDataset(learn))

      expect(learn.data.index).toBe(1)
      expect(learn.data.wordId).toBe('done')
      expect(learn.data.kind).toBe('listen')
      expect(learn.data.listenHeard).toBe(false)
      // 模拟上一题（step 0）延迟触发 onPlay：必须被 AudioPlayer token 与 stepToken 双重拦截
      step0Audio.onPlayCb?.()
      expect(learn.data.listenHeard).toBe(false)
      ;(learn.choose as (e: unknown) => void)(stepDataset(learn, { id: 'comedy' }))
      expect(learn.data.answered).toBe(false)
      expect(loadProgress().session?.graded).toEqual({ record: Rating.Good })

      // 本题手动点击「听不到，切换文字题」：取消慢音频并转为 meaning
      ;(learn.switchListenToText as (e: unknown) => void)(stepDataset(learn))
      expect(learn.data.kind).toBe('meaning')
      expect(learn.data.audioNotice).toBe('已切换为文字题')
      expect((learn.data.options as unknown[]).length).toBe(4)
      ;(learn.onUnload as () => void)()
    }

    // 3) 弱网挂起既无 onPlay 也无 onError：超过 AudioPlayer 默认超时自动降级为可答文字题，不会永久卡死
    {
      vi.useFakeTimers()
      seedListen('single', false)
      const learn = makeLearn()
      await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
      expect(learn.data.kind).toBe('listen')
      expect(learn.data.listenHeard).toBe(false)
      vi.advanceTimersByTime(DEFAULT_PLAY_TIMEOUT_MS + 50)
      expect(learn.data.kind).toBe('meaning')
      expect(learn.data.audioNotice).toContain('文字题')
      expect((learn.data.options as unknown[]).length).toBe(4)
      ;(learn.onUnload as () => void)()
      vi.useRealTimers()
    }
  })

  it('会话内保存失败点击「重新加载」（reload5）与迟到 retry/toggleBookmark/goHome（exposed5）：恢复最后提交会话不丢补练，真正首次加载失败仍可重试', async () => {
    const bookA = makeSyntheticBook('jh-yl-9a')
    const bookB = makeSyntheticBook('jh-hj-9a')
    const makeLearnShared = await createLearnFactory({ [bookA.book.id]: bookA, [bookB.book.id]: bookB })
    const baseSharded9419 = makeCards(9419, now)

    // 1) reload5：单键与 9419 分片 × explicit / review / default / cross-day / bookmarks
    for (const baseMode of ['single', 'sharded'] as const) {
      for (const scope of ['explicit', 'review', 'default', 'crossDay'] as const) {
        const kv: Record<string, unknown> = {
          [BOOKMARKS_KEY]: ['record', 'done'],
          'wordrex:settings': { bookId: bookA.book.id, dailyNew: 8, spell: false, reqOnly: true },
        }
        const mock = makeMockWx(kv, true)
        let currentNow = now
        vi.spyOn(Date, 'now').mockImplementation(() => currentNow)

        const base = baseMode === 'single' ? emptyProgress() : clone(baseSharded9419)
        for (const id of ['record', 'done']) {
          base.cards[id] = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
        }
        base.session = {
          id: 's_seed',
          bookId: bookA.book.id,
          started: now,
          unit: scope === 'explicit' ? 0 : undefined,
          steps: [
            { id: 'record', kind: 'meaning', options: ['record', 'done', 'comedy', 'remain'] },
            { id: 'done', kind: 'meaning', options: ['done', 'record', 'comedy', 'remain'] },
          ],
          index: 0,
          graded: {},
          newIds: [],
          reviewIds: ['record', 'done'],
        }
        loadProgressResult()
        expect(saveProgressResult(base).ok).toBe(true)

        const learn = makeLearnShared()
        const query: Record<string, string> = scope === 'explicit' ? { unit: '0' } : scope === 'review' ? { review: '1' } : {}
        await (learn.onLoad as (q: Record<string, string>) => Promise<void>)(query)
        expect(learn.data.wordId).toBe('record')

        // 答错 record：落盘 pending + graded.record=1 + record.retry
        ;(learn.choose as (e: unknown) => void)(stepDataset(learn, { id: 'comedy' }))
        const committed = clone(loadProgress())
        expect(committed.session?.pending?.correct).toBe(false)
        expect(committed.session?.graded).toEqual({ record: Rating.Again })
        expect(committed.session?.steps.some((s) => s.id === 'record' && s.kind !== 'intro' && !!s.retry)).toBe(true)

        // 点击继续触发一次读错 -> 显示 saveError，捕获可见「重新加载」按钮事件
        const rawGet = mock.api.getStorageSync as (k: string) => unknown
        const targetKey = baseMode === 'single' ? PROGRESS_KEY : PROGRESS_META_KEY
        let hits = 0
        mock.api.getStorageSync = (k: string) => {
          if (k === targetKey && !hits++) throw new Error('once')
          return rawGet(k)
        }
        ;(learn.next as (e: unknown) => void)(stepDataset(learn))
        mock.api.getStorageSync = rawGet
        expect(hits).toBe(1)
        expect(learn.data.saveErrorKind).toBe('retryable')

        if (scope === 'crossDay') currentNow = now + 2 * 86_400_000
        const reloadEvt = stepDataset(learn, { mode: 'save' })
        await (learn.retry as (e: unknown) => Promise<void>)(reloadEvt)

        // 盘上已提交会话（含 graded、pending 与 record.retry）必须 100% 完整保留
        expect(loadProgress()).toEqual(committed)
        expect(learn.data.state).toBe('step')
        expect(learn.data.wordId).toBe('record')
        expect(learn.data.answered).toBe(true)
        expect(learn.data.total).toBe(committed.session?.steps.length)

        // 再次派发同一个已消费的 reloadEvt：必须被拦截（不再重载）
        await (learn.retry as (e: unknown) => Promise<void>)(reloadEvt)
        expect(loadProgress()).toEqual(committed)
        ;(learn.onUnload as () => void)()
      }
    }

    // 2) 生词本模式（scopedMode）保存异常后点「重新加载」：刷新磁盘修订号且不覆盖主会话 preservedSession
    {
      const kv: Record<string, unknown> = {
        [BOOKMARKS_KEY]: ['record', 'done'],
        'wordrex:settings': { bookId: bookA.book.id, dailyNew: 8, spell: false, reqOnly: true },
      }
      const mock = makeMockWx(kv, true)
      vi.spyOn(Date, 'now').mockReturnValue(now)
      const base = emptyProgress()
      base.session = {
        id: 'main_session_keep',
        bookId: bookA.book.id,
        started: now,
        steps: [{ id: 'comedy', kind: 'meaning', options: ['comedy', 'record', 'done', 'remain'] }],
        index: 0,
        graded: {},
        newIds: ['comedy'],
        reviewIds: [],
      }
      loadProgressResult()
      expect(saveProgressResult(base).ok).toBe(true)

      const learn = makeLearnShared()
      await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({ scope: 'bookmarks', filter: 'all' })
      while (learn.data.kind === 'intro') {
        ;(learn.next as (e: unknown) => void)(stepDataset(learn))
      }
      const rawGet = mock.api.getStorageSync as (k: string) => unknown
      let hits = 0
      mock.api.getStorageSync = (k: string) => {
        if (k === PROGRESS_KEY && !hits++) throw new Error('once')
        return rawGet(k)
      }
      ;(learn.choose as (e: unknown) => void)(stepDataset(learn, { id: learn.data.wordId }))
      mock.api.getStorageSync = rawGet
      expect(learn.data.saveErrorKind).toBe('retryable')
      await (learn.retry as (e: unknown) => Promise<void>)(stepDataset(learn, { mode: 'save' }))
      expect(learn.data.state).toBe('step')
      expect(loadProgress().session?.id).toBe('main_session_keep')
      ;(learn.onUnload as () => void)()
    }

    // 3) 真正首次加载失败（sessionEstablished=false）：点击错误页「重试」仍可正常恢复；恢复后迟到 retry / stale toggleBookmark / stale goHome 全拦截
    {
      let failBookOnce = true
      const makeLearn = await createLearnFactory(
        { [bookA.book.id]: bookA },
        {
          bookLoader: async (id: string) => {
            if (failBookOnce) {
              failBookOnce = false
              throw new Error('network error')
            }
            return clone(bookA.book)
          },
        },
      )
      const kv: Record<string, unknown> = {
        [BOOKMARKS_KEY]: ['record'],
        'wordrex:settings': { bookId: bookA.book.id, dailyNew: 8, spell: false, reqOnly: true },
      }
      const mock = makeMockWx(kv, true)
      vi.spyOn(Date, 'now').mockReturnValue(now)

      const learn = makeLearn()
      await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({ unit: '0' })
      expect(learn.data.state).toBe('error')
      const errRetryEvt = stepDataset(learn, { mode: 'error' })
      await (learn.retry as (e: unknown) => Promise<void>)(errRetryEvt)
      expect(learn.data.state).toBe('step')
      const firstWord = learn.data.wordId as string
      const staleFavEvt = stepDataset(learn)
      // 推进到下一词
      ;(learn.next as (e: unknown) => void)(stepDataset(learn))
      expect(learn.data.wordId).not.toBe(firstWord)
      // 迟到旧错误页 retry 事件与旧词 toggleBookmark 事件均被拦截
      await (learn.retry as (e: unknown) => Promise<void>)(errRetryEvt)
      expect(learn.data.state).toBe('step')
      const bmBefore = clone(loadBookmarks())
      ;(learn.toggleBookmark as (e: unknown) => void)(staleFavEvt)
      expect(loadBookmarks()).toEqual(bmBefore)

      // 卸载旧页后，旧页迟到 goHome 不得触发导航
      const stalePage = learn
      ;(stalePage.onUnload as () => void)()
      const activePage = makeLearn()
      await (activePage.onLoad as (q: Record<string, string>) => Promise<void>)({})
      ;(stalePage.goHome as () => void)()
      expect(mock.navCalls).toEqual([])
      ;(activePage.onUnload as () => void)()
    }

    // 4) unload5：页面卸载后残留的错误重试（retry / retrySave）在未切书、已切书且新页尚未挂载、已切书且新页已挂载时，均不得沿用旧 query 干扰原会话或新书
    for (const baseMode of ['single', 'sharded'] as const) {
      for (const mode of ['safe', 'reload', 'switch', 'active'] as const) {
        const kv: Record<string, unknown> = {
          [BOOKMARKS_KEY]: ['record', 'done'],
          'wordrex:settings': { bookId: bookA.book.id, dailyNew: 8, spell: false, reqOnly: true },
        }
        const mock = makeMockWx(kv, true)
        vi.spyOn(Date, 'now').mockReturnValue(now)
        const base = baseMode === 'single' ? emptyProgress() : clone(baseSharded9419)
        for (const id of ['record', 'done']) {
          base.cards[id] = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
        }
        loadProgressResult()
        expect(saveProgressResult(base).ok).toBe(true)

        const oldPage = makeLearnShared()
        await (oldPage.onLoad as (q: Record<string, string>) => Promise<void>)({ unit: '0' })
        ;(oldPage.choose as (e: unknown) => void)(stepDataset(oldPage, { id: 'comedy' }))
        const rawGet = mock.api.getStorageSync as (k: string) => unknown
        const targetKey = baseMode === 'single' ? PROGRESS_KEY : PROGRESS_META_KEY
        let hits = 0
        mock.api.getStorageSync = (k: string) => {
          if (k === targetKey && !hits++) throw new Error('once')
          return rawGet(k)
        }
        ;(oldPage.next as (e: unknown) => void)(stepDataset(oldPage))
        mock.api.getStorageSync = rawGet
        expect(hits).toBe(1)
        expect(oldPage.data.saveErrorKind).toBe('retryable')

        const btnEvt = mode === 'safe'
          ? stepDataset(oldPage)
          : stepDataset(oldPage, { mode: 'save' })
        ;(oldPage.onUnload as () => void)()

        let newPage: (Record<string, unknown> & { data: Record<string, unknown> }) | null = null
        if (mode === 'switch' || mode === 'active') {
          updateSettings({ bookId: bookB.book.id })
        }
        if (mode === 'active') {
          newPage = makeLearnShared()
          await (newPage.onLoad as (q: Record<string, string>) => Promise<void>)({ unit: '0' })
        }

        const beforeDisk = clone(loadProgress())
        if (mode === 'safe') {
          ;(oldPage.retrySave as (e: unknown) => void)(btnEvt)
        } else {
          await (oldPage.retry as (e: unknown) => Promise<void>)(btnEvt)
        }
        expect(loadProgress()).toEqual(beforeDisk)
        if (newPage) {
          ;(newPage.onUnload as () => void)()
        }
      }
    }
  }, 15_000)

  it('首次迁移写 meta 生效后抛错叠加复核空读（compound5 / migrate5）：二次核对键表保留 committing 与 16 片，且明确未提交仍正常回滚重试', () => {
    const base = makeCards(4200, now)
    base.cards.record = { ...review(undefined, Rating.Again, now - 5 * 86_400_000), due: 1 }
    const initialKv: Record<string, unknown> = { [PROGRESS_KEY]: clone(base) }

    const shardCount = (kv: Record<string, unknown>) =>
      Object.keys(kv).filter((k) => k.startsWith(PROGRESS_SHARD_PREFIX)).length

    // 1) 明确未提交（neverWrote）：meta 未落盘且键表确无 meta -> 清理 barrier 与 16 片，旧单键健康可重试
    {
      const kv = clone(initialKv)
      const { api } = makeMockWx(kv)
      expect(loadProgressResult().status).toBe('ok')
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_META_KEY) throw new Error('disk full')
        rawSet(k, v)
      }
      const next = clone(base)
      next.cards.record.due = now + 600_000
      const r = saveProgressResult(next)
      api.setStorageSync = rawSet
      expect(r.ok).toBe(false)
      expect(shardCount(kv)).toBe(0)
      expect(kv[PROGRESS_MIGRATED_KEY]).toBeUndefined()
      expect(loadProgressResult().status).toBe('ok')
      expect(saveProgressResult(next).ok).toBe(true)
    }

    // 2) 复合注入（verifyEmpty / verifyEmptyAndLost）：setStorageSync(meta) 生效后抛错，且复核 getStorageSync(meta) 恰返回空串
    //    必须通过 getStorageInfoSync 二次核实，不得删除 committing 与 16 片
    {
      const kv = clone(initialKv)
      const { api } = makeMockWx(kv)
      expect(loadProgressResult().status).toBe('ok')
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      const rawGet = api.getStorageSync as (k: string) => unknown
      let threw = false
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_META_KEY) {
          rawSet(k, v)
          threw = true
          throw new Error('injected loss of ack')
        }
        rawSet(k, v)
      }
      api.getStorageSync = (k: string) => {
        if (threw && k === PROGRESS_META_KEY) return ''
        return rawGet(k)
      }
      const next = clone(base)
      next.cards.record.due = now + 600_000
      const r = saveProgressResult(next)
      api.setStorageSync = rawSet
      api.getStorageSync = rawGet

      expect(r.ok).toBe(false)
      expect(shardCount(kv)).toBe(16)
      expect((kv[PROGRESS_MIGRATED_KEY] as { state: string })?.state).toBe('committing')

      // 正常恢复读取：完整读回 gen 1 已提交数据
      const healthy = loadProgressResult()
      expect(healthy.ok).toBe(true)
      expect(healthy.progress.cards.record.due).toBe(now + 600_000)

      // 即使随后永久删除 meta，由于 committing 屏障完整保留，仍返回 partial 绝不回退旧单键
      delete kv[PROGRESS_META_KEY]
      const lost = loadProgressResult()
      expect(lost.ok).toBe(false)
      expect(lost.status).toBe('partial')
    }

    // 3) 键表枚举不可用/抛错时：无法确认 meta 未落盘，同样保守保留 barrier 与 16 片
    {
      const kv = clone(initialKv)
      const { api } = makeMockWx(kv)
      expect(loadProgressResult().status).toBe('ok')
      const rawSet = api.setStorageSync as (k: string, v: unknown) => void
      const rawGet = api.getStorageSync as (k: string) => unknown
      const rawInfo = api.getStorageInfoSync as () => { keys: string[] }
      let threw = false
      api.setStorageSync = (k: string, v: unknown) => {
        if (k === PROGRESS_META_KEY) {
          rawSet(k, v)
          threw = true
          throw new Error('injected')
        }
        rawSet(k, v)
      }
      api.getStorageSync = (k: string) => (threw && k === PROGRESS_META_KEY ? '' : rawGet(k))
      api.getStorageInfoSync = () => {
        if (threw) throw new Error('info failed')
        return rawInfo()
      }
      const next = clone(base)
      next.cards.record.due = now + 600_000
      expect(saveProgressResult(next).ok).toBe(false)
      api.setStorageSync = rawSet
      api.getStorageSync = rawGet
      api.getStorageInfoSync = rawInfo
      expect(shardCount(kv)).toBe(16)
      expect((kv[PROGRESS_MIGRATED_KEY] as { state: string })?.state).toBe('committing')
    }
  })

  it('learn.wxml 模板契约：听音未开播隐藏选项并提供手动切换文字题，retry/retrySave/toggleBookmark 均携带步骤与错误身份', () => {
    const wxml = readFileSync(resolve(__dirname, '../miniprogram/pages/learn/learn.wxml'), 'utf8')
    expect(wxml).toContain('data-mode="error" data-error-token="{{errorToken}}" bindtap="retry"')
    expect(wxml).toContain('data-mode="save" data-step="{{index}}" data-word-id="{{wordId}}" data-step-token="{{stepToken}}" data-error-token="{{errorToken}}" bindtap="retry"')
    expect(wxml).toContain('data-step="{{index}}" data-word-id="{{wordId}}" data-step-token="{{stepToken}}" data-error-token="{{errorToken}}" bindtap="retrySave"')
    expect(wxml).toContain('data-step="{{index}}" data-word-id="{{wordId}}" data-step-token="{{stepToken}}" bindtap="toggleBookmark"')
    expect(wxml).toContain('catchtap="switchListenToText"')
    expect(wxml).toContain("!(kind === 'listen' && !answered && (!listenHeard || saveError))")
  })
})
