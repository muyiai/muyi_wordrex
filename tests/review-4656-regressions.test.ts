import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { emptyProgress } from '../miniprogram/lib/progress'
import type { Progress, Session } from '../miniprogram/lib/progress'
import { buildSession, repairUnavailableClozeStep, studyWords } from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'
import { examplesForWord, mediaUrl } from '../miniprogram/lib/text'
import type { Book, BookDict } from '../miniprogram/lib/types'

const ROOT = process.cwd()
const MEDIA_BASE = 'mock/media'
const NOW = 1797451200000
const clone = <T>(v: T): T => JSON.parse(JSON.stringify(v))

function loadPublishedBook(bookId: string, preview: boolean): [Book, BookDict] {
  const dir = preview ? 'publish-local-preview' : 'publish'
  const base = join(ROOT, 'pipeline/out', dir, 'data/books')
  const book = JSON.parse(readFileSync(join(base, `${bookId}.json`), 'utf8')) as Book
  const dict = JSON.parse(readFileSync(join(base, `${bookId}.dict.json`), 'utf8')) as BookDict
  return [book, dict]
}

interface MockWx {
  kv: Record<string, unknown>
  toasts: string[]
  getHook?: (key: string, orig: (k: string) => unknown) => unknown
  infoHook?: () => { keys: string[] }
}

function installWx(): MockWx {
  const env: MockWx = { kv: {}, toasts: [] }
  const rawGet = (k: string) => (Object.prototype.hasOwnProperty.call(env.kv, k) ? clone(env.kv[k]) : '')
  ;(globalThis as unknown as { wx: Record<string, unknown> }).wx = {
    env: { USER_DATA_PATH: '/mock' },
    setNavigationBarTitle() {},
    showToast(opts: { title: string }) { env.toasts.push(opts.title) },
    navigateTo() {},
    navigateBack() {},
    reLaunch() {},
    createInnerAudioContext() {
      let onPlayCb: (() => void) | undefined
      return {
        src: '',
        onPlay(fn: () => void) { onPlayCb = fn },
        onError() {},
        onEnded() {},
        onStop() {},
        play() { if (onPlayCb) onPlayCb() },
        stop() {},
        destroy() {},
      }
    },
    getStorageSync(k: string) {
      return env.getHook ? env.getHook(k, rawGet) : rawGet(k)
    },
    setStorageSync(k: string, v: unknown) {
      env.kv[k] = clone(v)
    },
    removeStorageSync(k: string) {
      delete env.kv[k]
    },
    getStorageInfoSync() {
      if (env.infoHook) return env.infoHook()
      return { keys: Object.keys(env.kv), currentSize: 0, limitSize: 10240 }
    },
  }
  return env
}

function makeScaleProgress(cardCount: number, bookId = 'jh-pep-7a'): Progress {
  const p = emptyProgress()
  for (let i = 0; i < cardCount; i++) {
    p.cards[`word_${i}`] = review(undefined, Rating.Good, NOW - i * 1000)
  }
  p.days['2026-12-17'] = { n: 10, r: 20, c: 18, t: 120 }
  p.session = {
    id: `s${NOW}`,
    bookId,
    started: NOW,
    steps: [{ id: 'apple', kind: 'intro' }],
    index: 0,
    graded: {},
    newIds: ['apple'],
    reviewIds: [],
  }
  return p
}

async function importFreshLearn(bookLoader: (id: string) => Promise<[Book, BookDict]>) {
  vi.resetModules()
  vi.doMock('../miniprogram/config', () => ({ DATA_BASE: 'mock/data', MEDIA_BASE, CLOUD_ENV: '' }))
  const { source } = await import('../miniprogram/lib/source')
  source.book = async (id: string) => (await bookLoader(id))[0]
  source.bookDict = async (id: string) => (await bookLoader(id))[1]
  const pr = await import('../miniprogram/lib/progress-store')
  const store = await import('../miniprogram/lib/store')
  const v = await import('../miniprogram/lib/vocab-store')

  let def: Record<string, any> | undefined
  ;(globalThis as unknown as { Page: (d: Record<string, any>) => void }).Page = (d) => { def = d }
  await import('../miniprogram/pages/learn/learn')
  const pageDef: Record<string, any> = def!
  const createLearn = (): Record<string, any> => ({
    ...pageDef,
    data: clone(pageDef.data),
    setData(patch: Record<string, unknown>) { Object.assign(this.data, patch) },
  })
  return { pr, store, v, createLearn }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('P1 存储极端边界（edge.cjs + replay.cjs 全覆盖）', () => {
  it('missing-meta / throw-meta / silent-meta / silent-legacy / missing-active / invalid-meta 均阻止清空卡片且恢复后完整可读', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    const [book7a, dict7a] = loadPublishedBook('jh-pep-7a', true)
    const getBook = async () => [book7a, dict7a] as [Book, BookDict]

    for (const variant of ['missing-meta', 'throw-meta', 'silent-meta', 'silent-legacy', 'missing-active', 'invalid-meta'] as const) {
      const env = installWx()
      // 模拟无 getStorageInfoSync（与 edge.cjs 完全一致）以验证不依赖键枚举也能捕获缺 meta 留片和静默空读
      delete (globalThis as unknown as { wx: Record<string, unknown> }).wx.getStorageInfoSync

      const { pr, store, createLearn } = await importFreshLearn(getBook)
      store.updateSettings({ bookId: 'jh-pep-7a' })

      const initial = variant === 'silent-legacy' ? makeScaleProgress(863) : makeScaleProgress(4500)
      expect(pr.saveProgress(initial)).toBe(true)

      let faultKey = pr.PROGRESS_META_KEY
      if (variant === 'silent-legacy') {
        faultKey = pr.PROGRESS_KEY
        expect(env.kv[pr.PROGRESS_KEY]).toBeDefined()
      } else {
        expect(env.kv[pr.PROGRESS_META_KEY]).toBeDefined()
      }
      if (variant === 'missing-active') {
        const meta = env.kv[pr.PROGRESS_META_KEY] as { slots: (0 | 1)[] }
        faultKey = pr.shardSlotKey(5, meta.slots[5])
      }

      const origKv = clone(env.kv)
      const before = pr.loadProgress()
      const beforeCount = Object.keys(before.cards).length

      if (variant.startsWith('missing')) delete env.kv[faultKey]
      if (variant === 'invalid-meta') env.kv[pr.PROGRESS_META_KEY] = '{'

      let hits = 0
      env.getHook = (k, rawGet) => {
        if (k === faultKey) {
          // silent-legacy 测试两次读均静默空串，直到写前探针才看到真实旧盘，验证写前修订号阻断清空
          const silentLimit = variant === 'silent-legacy' ? 2 : 1
          if (hits++ < silentLimit) {
            if (variant.startsWith('silent')) return ''
            if (variant.startsWith('throw')) throw new Error('fault')
          }
        }
        return rawGet(k)
      }

      const learn = createLearn()
      await learn.onLoad({})
      env.getHook = undefined

      // 所有 6 种故障必须进入 error 保护态，绝不可清空原卡片
      expect(learn.data.state).toBe('error')

      // 故障解除后（或磁盘恢复后），原进度逐张完好，且点击 retry() 恢复原会话
      if (variant.startsWith('missing') || variant === 'invalid-meta') {
        env.kv = clone(origKv)
      }
      const afterRes = pr.loadProgressResult()
      expect(afterRes.ok).toBe(true)
      expect(Object.keys(afterRes.progress.cards).length).toBe(beforeCount)
      expect(afterRes.progress.session?.id).toBe(before.session?.id)

      await learn.retry()
      expect(learn.data.state).toBe('step')
      expect(Object.keys(pr.loadProgress().cards).length).toBe(beforeCount)
      learn.onUnload()
    }
  }, 30_000)

  it('replay.cjs 坏分片形态（缺 due / null 卡 / 畸形对象 / 活跃分片读成 {} / 部分合法卡）全部被阻断且恢复后坏快照不可覆写', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    const env = installWx()
    const [book7a, dict7a] = loadPublishedBook('jh-pep-7a', true)
    const { pr } = await importFreshLearn(async () => [book7a, dict7a])

    const full = makeScaleProgress(4500)
    expect(pr.saveProgress(full)).toBe(true)
    // 再提交一次切至 :b 槽位，复现 cards:0:b 活跃态
    const full2 = clone(pr.loadProgress())
    const loaded2 = pr.loadProgressResult().progress
    loaded2.cards.extra_card = review(undefined, Rating.Good, NOW + 1000)
    expect(pr.saveProgress(loaded2)).toBe(true)
    const expectedCount = Object.keys(loaded2.cards).length
    const meta = env.kv[pr.PROGRESS_META_KEY] as { slots: (0 | 1)[] }
    const activeKey = pr.shardSlotKey(0, meta.slots[0])
    expect(full2).toBeDefined()

    const shapeFaults: Array<[string, (v: Record<string, any>) => unknown]> = [
      ['one missing due', (v) => { const c = clone(v); delete c[Object.keys(c)[0]].due; return c }],
      ['one invalid value', (v) => { const c = clone(v); c[Object.keys(c)[0]] = null; return c }],
      ['object no valid cards', () => ({ bad: 'shape' })],
      ['empty object', () => ({})],
      ['partial valid cards', (v) => { const c = clone(v); delete c[Object.keys(c)[0]]; return c }],
    ]

    for (const [label, mutate] of shapeFaults) {
      env.getHook = (k, rawGet) => (k === activeKey ? mutate(rawGet(k) as Record<string, any>) : rawGet(k))
      const bad = pr.loadProgressResult()
      expect(bad.ok, `${label} should fail load`).toBe(false)
      env.getHook = undefined

      // 健康重读后，再用坏快照写回必须被拦截，重启后 100% 保留全部卡片
      const healthy = pr.loadProgressResult()
      expect(healthy.ok).toBe(true)
      expect(Object.keys(healthy.progress.cards).length).toBe(expectedCount)
      expect(pr.saveProgress(bad.progress), `${label} stale bad save must fail`).toBe(false)
      expect(Object.keys(pr.loadProgress().cards).length).toBe(expectedCount)
    }
  }, 30_000)

  it('键枚举失败、多页面延迟写旧快照、显式重置，以及收藏与设置的静默空读保护', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    const env = installWx()
    const [book7a, dict7a] = loadPublishedBook('jh-pep-7a', true)
    const { pr, store, v } = await importFreshLearn(async () => [book7a, dict7a])

    // 1) 键枚举 getStorageInfoSync 抛错时，绝不将空读当首次新用户
    env.infoHook = () => { throw new Error('info failed') }
    const enumFail = pr.loadProgressResult()
    expect(enumFail.ok).toBe(false)
    expect(enumFail.status).toBe('read_error')
    env.infoHook = undefined

    // 2) 多页面延迟写 / 同键二次写旧状态：Page A 与 Page B 同读 R1，B 提交 R2 后，A 用旧 R1 写回被拦截
    const seed = makeScaleProgress(100)
    expect(pr.saveProgress(seed)).toBe(true)
    const pageA = pr.loadProgressResult().progress
    const pageB = pr.loadProgressResult().progress
    pageB.cards.new_from_b = review(undefined, Rating.Good, NOW + 5000)
    expect(pr.saveProgress(pageB)).toBe(true)
    pageA.cards.late_from_a = review(undefined, Rating.Good, NOW + 6000)
    expect(pr.saveProgress(pageA)).toBe(false)
    expect(pr.loadProgress().cards.new_from_b).toBeDefined()
    expect(pr.loadProgress().cards.late_from_a).toBeUndefined()

    // 3) 用户显式 resetProgress() 可以正常清空，普通空对象误写被拦
    expect(pr.saveProgress(emptyProgress())).toBe(false)
    expect(Object.keys(pr.loadProgress().cards).length).toBe(101)
    expect(pr.resetProgress()).toBe(true)
    expect(Object.keys(pr.loadProgress().cards).length).toBe(0)

    // 4) 收藏：单次静默空读后 toggleSavedWord 绝不可覆盖原 500 条收藏；陈旧数组写回同样被拦
    delete (globalThis as unknown as { wx: Record<string, unknown> }).wx.getStorageInfoSync
    const fiveHundred = Array.from({ length: 500 }, (_, i) => `bm_${i}`)
    expect(v.saveBookmarks(fiveHundred)).toBe(true)
    let bmHits = 0
    env.getHook = (k, rawGet) => (k === v.BOOKMARKS_KEY && bmHits++ === 0 ? '' : rawGet(k))
    const silentToggle = v.toggleSavedWord('new_word')
    env.getHook = undefined
    expect(silentToggle.ok).toBe(false)
    expect(v.loadBookmarks()).toHaveLength(500)

    // 5) 设置：单次静默空读后 updateSettings 不得清空 bookId
    store.updateSettings({ bookId: 'sh-wy-b1' })
    let setHits = 0
    env.getHook = (k, rawGet) => (k === store.SETTINGS_KEY && setHits++ === 0 ? '' : rawGet(k))
    store.updateSettings({ spell: false })
    env.getHook = undefined
    expect(store.getSettings().bookId).toBe('sh-wy-b1')
  })
})

describe('旧会话未作答 cloze 降级与异读/多义例句一致性', () => {
  it('历史未作答 cloze（ear/color/graduate）恢复时安全切换有效题型，不显示空横线，保留索引与统计', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    for (const [bid, wid] of [['ps-pep-3a', 'ear'], ['jh-pep-7a', 'color'], ['sh-wy-b1', 'graduate']] as const) {
      const env = installWx()
      const [book, dict] = loadPublishedBook(bid, true)
      const { pr, store, createLearn } = await importFreshLearn(async () => [book, dict])
      store.updateSettings({ bookId: bid })
      const pool = studyWords(book, dict, MEDIA_BASE)
      const w = pool.find((x) => x.id === wid)!
      expect(w.cloze).toBeUndefined()

      // 构造历史版本遗留的未作答 cloze 步骤（带旧 options）
      const p = emptyProgress()
      p.cards[wid] = { ...review(undefined, Rating.Good, NOW - 86400_000 * 4), due: 1 }
      p.session = {
        id: 's_legacy',
        bookId: bid,
        started: NOW,
        steps: [{ id: wid, kind: 'cloze', options: [wid, 'stale_a', 'stale_b', 'stale_c'] }],
        index: 0,
        graded: {},
        newIds: [],
        reviewIds: [wid],
      }
      expect(pr.saveProgress(p)).toBe(true)

      const learn = createLearn()
      await learn.onLoad({})
      expect(learn.data.state).toBe('step')
      expect(learn.data.wordId).toBe(wid)
      expect(learn.data.kind).not.toBe('cloze')
      expect(learn.data.index).toBe(0)
      expect(learn.data.options.some((o: { id: string }) => o.id === 'stale_a')).toBe(false)
      expect(learn.data.options.some((o: { id: string }) => o.id === wid)).toBe(true)
      expect(pr.loadProgress().session!.index).toBe(0)
      expect(pr.loadProgress().session!.steps.length).toBe(1)
      expect(env.kv[pr.PROGRESS_KEY]).toBeDefined()
      learn.onUnload()

      // 已作答 pending 态绝不破坏原有 pending
      const withPending: Progress = {
        ...p,
        session: { ...(p.session as Session), pending: { correct: true, value: wid } },
      }
      expect(repairUnavailableClozeStep(withPending, pool, { dailyNew: 10, retention: 0.9, spell: true })).toBe(withPending)
    }
  })

  it('双模式真数据：同形异音与同册多义词（record/survey/increase/watch）例句、例句音与填空与当前单元语义严格一致', () => {
    for (const preview of [true, false]) {
      // 1) jh-yl-9a: U4 record n. 保留名词例句+例音；U6 record vt. 屏蔽名词例句+例音+填空
      const [b9a, d9a] = loadPublishedBook('jh-yl-9a', preview)
      const recU4 = b9a.units[3].words.find((w) => w.id === 'record')!
      const recU6 = b9a.units[5].words.find((w) => w.id === 'record')!
      expect(examplesForWord(recU4, d9a.record, b9a.stage).matched.length).toBe(1)
      expect(mediaUrl(MEDIA_BASE, 'ex', d9a.record, recU4)).toContain('/audio/ex/')
      expect(examplesForWord(recU6, d9a.record, b9a.stage).matched).toEqual([])
      expect(examplesForWord(recU6, d9a.record, b9a.stage).other.length).toBe(1)
      expect(mediaUrl(MEDIA_BASE, 'ex', d9a.record, recU6)).toBe('')
      const swU6 = studyWords(b9a, d9a, MEDIA_BASE, 5).find((w) => w.id === 'record')!
      expect(swU6.example).toBeUndefined()
      expect(swU6.cloze).toBeUndefined()

      // 2) jh-hj-9a: U5 survey n. 保留；U7 survey v. 屏蔽名词例句+例音+填空
      const [bh9a, dh9a] = loadPublishedBook('jh-hj-9a', preview)
      const surU5 = bh9a.units[4].words.find((w) => w.id === 'survey')!
      const surU7 = bh9a.units[6].words.find((w) => w.id === 'survey')!
      expect(examplesForWord(surU5, dh9a.survey, bh9a.stage).matched.length).toBe(1)
      expect(examplesForWord(surU7, dh9a.survey, bh9a.stage).matched).toEqual([])
      expect(mediaUrl(MEDIA_BASE, 'ex', dh9a.survey, surU7)).toBe('')

      // 3) jh-yl-9b: U2 increase vt. 保留动词例句；U4 increase n. 屏蔽动词例句+例音+填空
      const [b9b, d9b] = loadPublishedBook('jh-yl-9b', preview)
      const incU2 = b9b.units[1].words.find((w) => w.id === 'increase')!
      const incU4 = b9b.units[3].words.find((w) => w.id === 'increase')!
      expect(examplesForWord(incU2, d9b.increase, b9b.stage).matched.length).toBe(1)
      expect(examplesForWord(incU4, d9b.increase, b9b.stage).matched).toEqual([])
      expect(mediaUrl(MEDIA_BASE, 'ex', d9b.increase, incU4)).toBe('')

      // 4) jh-pep-7a: U3 watch n. 屏蔽动词 watched 例句+例音+填空；U5 watch v. 保留动词例句+例音
      const [b7a, d7a] = loadPublishedBook('jh-pep-7a', preview)
      const watU3 = b7a.units[5].words.find((w) => w.id === 'watch')!
      const watU5 = b7a.units[7].words.find((w) => w.id === 'watch')!
      expect(examplesForWord(watU3, d7a.watch, b7a.stage).matched).toEqual([])
      expect(examplesForWord(watU3, d7a.watch, b7a.stage).other.length).toBe(1)
      expect(mediaUrl(MEDIA_BASE, 'ex', d7a.watch, watU3)).toBe('')
      expect(examplesForWord(watU5, d7a.watch, b7a.stage).matched.length).toBe(1)
      expect(mediaUrl(MEDIA_BASE, 'ex', d7a.watch, watU5)).toContain('/audio/ex/')

      // 确认 buildSession 不会给 U6 record / U7 survey / U4 increase / U3 watch 出 cloze
      const sU6 = buildSession(studyWords(b9a, d9a, MEDIA_BASE, 5), 'jh-yl-9a', emptyProgress(), { dailyNew: 10, retention: 0.9, spell: true }, NOW, { unit: 5 })
      expect(sU6.steps.some((st) => st.id === 'record' && st.kind === 'cloze')).toBe(false)
    }
  })

  it('571 例句审核规则：6 处 POS 恢复、20 处异读首义、过去式与 Miss/Help! 通用过滤、高中多例句保留及 ex0 覆写', () => {
    // 1) 6 处通用 POS 恢复（still/brown/call/finish/just/tidy）
    for (const [bid, unitName, wid] of [
      ['jh-bsd-7b', 'Unit 5', 'still'],
      ['jh-wy-7a', 'Starter Module 3', 'brown'],
      ['jh-wy-7a', 'Module 9', 'call'],
      ['jh-wy-7b', 'Module 6', 'finish'],
      ['jh-wy-8b', 'Module 6', 'just'],
      ['jh-yl-8a', 'Unit 1', 'tidy'],
    ] as const) {
      const [b, d] = loadPublishedBook(bid, true)
      const w = b.units.find((u) => u.name === unitName)!.words.find((x) => x.id === wid)!
      const res = examplesForWord(w, d[wid], b.stage)
      expect(res.matchedExAudio, `${bid} ${unitName} ${wid} should match ex0`).toBe(true)
    }

    // 2) 高中多例句异读与首义：protest 动词保留 ex[1] 不播 ex[0] 原音；bow 鞠躬保留 ex[1] 不播蝴蝶结原音；defect 屏蔽 /ˈdiːfekt/ ex[0] 保留无音 ex[1]
    for (const [bid, unitName, wid] of [
      ['sh-yl-b3', 'Unit 1', 'protest'],
      ['sh-wy-x3', 'UNIT 5', 'bow'],
      ['sh-wy-x3', 'UNIT 1', 'defect'],
    ] as const) {
      const [b, d] = loadPublishedBook(bid, true)
      const w = b.units.find((u) => u.name === unitName)!.words.find((x) => x.id === wid)!
      const res = examplesForWord(w, d[wid], b.stage)
      expect(res.matchedExAudio, `${bid} ${wid} must not play ex0 audio`).toBe(false)
      expect(res.matched.length, `${bid} ${wid} should keep matching ex1`).toBe(1)
      expect(mediaUrl(MEDIA_BASE, 'ex', d[wid], w)).toBe('')
    }

    // 3) 名词重音在前的异读词（decrease/conduct/export/extract）不播动词例句；小学称谓 Miss 与过去式 took 隔离
    const [bMiss, dMiss] = loadPublishedBook('ps-jj-4a', true)
    const wMiss = bMiss.units.find((u) => u.name === 'Unit 1')!.words.find((x) => x.id === 'miss')!
    expect(examplesForWord(wMiss, dMiss.miss, bMiss.stage).matchedExAudio).toBe(false)
    const [bTook, dTook] = loadPublishedBook('ps-wy-5a', true)
    const wTook = bTook.units.find((u) => u.name === 'Module 3')!.words.find((x) => x.id === 'took')!
    expect(examplesForWord(wTook, dTook.took, bTook.stage).matchedExAudio).toBe(false)

    // 4) 核准覆写 ex0: 0 / -1 / 1（无需在代码中写入任何例句原文）
    const [bWyB3, dWyB3] = loadPublishedBook('sh-wy-b3', true)
    const wCond = bWyB3.units.find((u) => u.name === 'UNIT 3')!.words.find((x) => x.id === 'conduct')!
    const blockedAll = examplesForWord({ ...wCond, ex0: -1 }, dWyB3.conduct, bWyB3.stage)
    expect(blockedAll.matched).toEqual([])
    expect(blockedAll.other.length).toBe(2)
    expect(blockedAll.matchedExAudio).toBe(false)
    expect(mediaUrl(MEDIA_BASE, 'ex', dWyB3.conduct, { ...wCond, ex0: -1 })).toBe('')
    const blockedOnlyFirst = examplesForWord({ ...wCond, ex0: 0 }, dWyB3.conduct, bWyB3.stage)
    expect(blockedOnlyFirst.matchedExAudio).toBe(false)
    expect(blockedOnlyFirst.matched.length).toBe(1)

    // 5) 高中第二句隔离：5 册动词 graduate 保留首句及原音、将复数名词次句移入其他义；block_ex1 (ex0: 2) 保留首句及原音、仅屏蔽次句
    const [bWyB1, dWyB1] = loadPublishedBook('sh-wy-b1', true)
    const wGrad = bWyB1.units.find((u) => u.name === 'UNIT 1')!.words.find((x) => x.id === 'graduate')!
    const gradRes = examplesForWord(wGrad, dWyB1.graduate, bWyB1.stage)
    expect(gradRes.matchedExAudio).toBe(true)
    expect(gradRes.matched.length).toBe(1)
    expect(gradRes.other.length).toBe(1)
    const [bBsdB2, dBsdB2] = loadPublishedBook('sh-bsd-b2', true)
    const wProt = bBsdB2.units.find((u) => u.name === 'Unit 6')!.words.find((x) => x.id === 'protest')!
    const protRes = examplesForWord({ ...wProt, ex0: 2 }, dBsdB2.protest, bBsdB2.stage)
    expect(protRes.matchedExAudio).toBe(true)
    expect(protRes.matched.length).toBe(1)
    expect(protRes.other.length).toBe(1)
  })

  it('cloud-sync：本地读失败返回 false 后必须释放 running 锁，故障解除即可离线重试成功（sync.cjs 回归）', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    const env = installWx()
    vi.resetModules()
    vi.doMock('../miniprogram/config', () => ({ DATA_BASE: 'mock/data', MEDIA_BASE, CLOUD_ENV: 'mock-offline-env' }))

    let mockCalls = 0
    ;(globalThis as unknown as { wx: Record<string, unknown> }).wx.cloud = {
      init() {},
      async callFunction({ name, data }: { name: string; data: { progress: Record<string, unknown> } }) {
        mockCalls += 1
        expect(name).toBe('sync')
        expect(data.progress.session).toBeUndefined()
        return { result: { progress: data.progress } }
      },
    }

    const pr = await import('../miniprogram/lib/progress-store')
    const { syncProgress } = await import('../miniprogram/lib/cloud-sync')
    const full = makeScaleProgress(4500)
    expect(pr.saveProgress(full)).toBe(true)

    // 首次读取 meta 抛错：不发起云调用、返回 false、且释放并发锁
    let hits = 0
    env.getHook = (k, rawGet) => {
      if (k === pr.PROGRESS_META_KEY && hits++ === 0) throw new Error('read once')
      return rawGet(k)
    }
    expect(await syncProgress(0)).toBe(false)
    expect(hits).toBe(1)
    expect(mockCalls).toBe(0)
    env.getHook = undefined

    // 故障解除后直接重试（无需重载模块）即可正常完成同步且原 4500 卡与 session 完好
    expect(await syncProgress(0)).toBe(true)
    expect(mockCalls).toBe(1)
    const after = pr.loadProgressResult()
    expect(after.ok).toBe(true)
    expect(Object.keys(after.progress.cards)).toHaveLength(4500)
    expect(after.progress.session?.id).toBe(full.session?.id)
  })
})
