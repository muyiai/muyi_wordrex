import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Progress, Session } from '../miniprogram/lib/progress'
import { emptyProgress, sanitizeProgress } from '../miniprogram/lib/progress'
import { answer, advance, buildSession, studyWords } from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'
import type { Book, BookDict } from '../miniprogram/lib/types'

const ROOT = process.cwd()
const MEDIA_BASE = 'mock/media'
const NOW = 1797451200000

const clone = <T>(v: T): T => JSON.parse(JSON.stringify(v))

const HETERONYM_CASES = [
  { bookId: 'jh-yl-9a', unitIndex: 5, unitName: 'Unit 6', wordId: 'record' },
  { bookId: 'jh-hj-9a', unitIndex: 6, unitName: 'Unit 7', wordId: 'survey' },
  { bookId: 'jh-yl-9b', unitIndex: 3, unitName: 'Unit 4', wordId: 'increase' },
  { bookId: 'jh-pep-7a', unitIndex: 7, unitName: 'Unit 5', wordId: 'watch' },
] as const

function loadPublishedBook(bookId: string, preview: boolean): [Book, BookDict] {
  const dir = preview ? 'publish-local-preview' : 'publish'
  const base = join(ROOT, 'pipeline/out', dir, 'data/books')
  const book = JSON.parse(readFileSync(join(base, `${bookId}.json`), 'utf8')) as Book
  const dict = JSON.parse(readFileSync(join(base, `${bookId}.dict.json`), 'utf8')) as BookDict
  return [book, dict]
}

interface MockEnv {
  kv: Record<string, unknown>
  plays: string[]
  lastNav: string
}

function installWxMock(): MockEnv {
  const env: MockEnv = { kv: {}, plays: [], lastNav: '' }
  ;(globalThis as unknown as { wx: Record<string, unknown> }).wx = {
    env: { USER_DATA_PATH: '/mock' },
    setNavigationBarTitle() {},
    showToast() {},
    navigateTo(opts: { url: string }) {
      env.lastNav = opts.url
    },
    navigateBack() {},
    reLaunch() {},
    createInnerAudioContext() {
      const ctx: Record<string, unknown> = {
        src: '',
        onPlay(fn: () => void) { this._onPlay = fn },
        onError(fn: () => void) { this._onError = fn },
        onEnded() {},
        onStop() {},
        play() {
          env.plays.push(String(this.src || ''))
          if (typeof this._onPlay === 'function') (this._onPlay as () => void)()
        },
        stop() {},
        destroy() {},
      }
      return ctx
    },
    getStorageSync(key: string) {
      return Object.prototype.hasOwnProperty.call(env.kv, key) ? clone(env.kv[key]) : ''
    },
    setStorageSync(key: string, val: unknown) {
      env.kv[key] = clone(val)
    },
    removeStorageSync(key: string) {
      delete env.kv[key]
    },
  }
  return env
}

async function loadPages(
  bookLoader: (bookId: string) => Promise<[Book, BookDict]>,
) {
  vi.resetModules()
  vi.doMock('../miniprogram/config', () => ({
    DATA_BASE: 'mock/data',
    MEDIA_BASE,
    CLOUD_ENV: '',
  }))

  const { source } = await import('../miniprogram/lib/source')
  source.book = async (id: string) => (await bookLoader(id))[0]
  source.bookDict = async (id: string) => (await bookLoader(id))[1]

  const progressStore = await import('../miniprogram/lib/progress-store')
  const store = await import('../miniprogram/lib/store')
  const vocabStore = await import('../miniprogram/lib/vocab-store')

  let def: Record<string, any> | undefined
  ;(globalThis as unknown as { Page: (d: Record<string, any>) => void }).Page = (d) => { def = d }

  const makePage = async (relPath: string): Promise<() => Record<string, any>> => {
    def = undefined
    await import(relPath)
    if (!def) throw new Error(`Page not registered: ${relPath}`)
    const pageDef: Record<string, any> = def
    return () => ({
      ...pageDef,
      data: clone(pageDef.data),
      setData(patch: Record<string, unknown>) {
        Object.assign(this.data, patch)
      },
    })
  }

  const createHome = await makePage('../miniprogram/pages/home/home')
  const createLearn = await makePage('../miniprogram/pages/learn/learn')
  return { createHome, createLearn, progressStore, store, vocabStore }
}

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('会话续学单元上下文持久化与边界回归', () => {
  it('双模式真数据：进入单元练习后回首页继续学习，4 册异读/异义词保持原单元词义、音标、插图、音频与会话一致', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    for (const preview of [true, false]) {
      const env = installWxMock()
      const cache = new Map<string, [Book, BookDict]>()
      const getBook = async (id: string) => {
        let hit = cache.get(id)
        if (!hit) {
          hit = loadPublishedBook(id, preview)
          cache.set(id, hit)
        }
        return hit
      }
      const { createHome, createLearn, progressStore, store } = await loadPages(getBook)

      for (const tc of HETERONYM_CASES) {
        env.kv = {}
        env.plays = []
        env.lastNav = ''
        store.updateSettings({ bookId: tc.bookId })
        const [book, dict] = await getBook(tc.bookId)
        const unitWords = studyWords(book, dict, MEDIA_BASE, tc.unitIndex)
        const expected = unitWords.find((w) => w.id === tc.wordId)!
        const unitObj = book.units[tc.unitIndex]
        expect(unitObj.name).toBe(tc.unitName)

        const learn1 = createLearn()
        await learn1.onLoad({ unit: String(tc.unitIndex) })
        const sess = progressStore.loadProgress().session!
        expect(sess.unit).toBe(tc.unitIndex)
        const targetIdx = sess.steps.findIndex((s) => s.id === tc.wordId)
        expect(targetIdx).toBeGreaterThanOrEqual(0)
        for (let j = 0; j < targetIdx; j++) {
          expect(learn1.data.kind).toBe('intro')
          learn1.next()
        }

        const before = {
          wordId: learn1.data.wordId,
          kind: learn1.data.kind,
          meaning: learn1.data.meaning,
          ipa: learn1.data.ipa,
          image: learn1.data.image,
          hasAudio: learn1.data.hasAudio,
          answered: learn1.data.answered,
        }
        expect(before.wordId).toBe(tc.wordId)
        expect(before.meaning).toBe(expected.meaning)
        expect(before.ipa).toBe(expected.ipa)
        expect(before.image).toBe(expected.image)
        expect(before.hasAudio).toBe(Boolean(expected.audio))
        const progressBefore = progressStore.loadProgress()
        learn1.onUnload()

        // 回首页点击继续学习（不改首页 query，仍跳 /pages/learn/learn）
        const home = createHome()
        home.onShow()
        await home.load(tc.bookId)
        expect(home.data.today.resume).toBe(true)
        home.startLearning()
        expect(env.lastNav).toBe('/pages/learn/learn')

        // 模拟冷重启重新加载页面模块并续学
        const fresh = await loadPages(getBook)
        const learn2 = fresh.createLearn()
        await learn2.onLoad({})
        const after = {
          wordId: learn2.data.wordId,
          kind: learn2.data.kind,
          meaning: learn2.data.meaning,
          ipa: learn2.data.ipa,
          image: learn2.data.image,
          hasAudio: learn2.data.hasAudio,
          answered: learn2.data.answered,
        }
        const progressAfter = fresh.progressStore.loadProgress()
        expect(after).toEqual(before)
        expect(progressAfter.session!.id).toBe(progressBefore.session!.id)
        expect(progressAfter.session!.index).toBe(targetIdx)
        expect(progressAfter.session!.unit).toBe(tc.unitIndex)
        expect(JSON.stringify(progressAfter)).toBe(JSON.stringify(progressBefore))

        // 验证播放音频路径与模式一致（dist 静音项不得播名词音，local 播该单元音频）
        env.plays = []
        learn2.play()
        if (expected.audio) {
          expect(env.plays).toEqual([expected.audio])
        } else {
          expect(env.plays).toEqual([])
        }
        learn2.onUnload()
      }
    }
  })

  it('双模式真数据：作答前/作答后 pending 恢复、下一题、答错重练回队与复习模式均保持原单元上下文', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    for (const preview of [true, false]) {
      const env = installWxMock()
      const [book, dict] = loadPublishedBook('jh-yl-9a', preview)
      const getBook = async () => [book, dict] as [Book, BookDict]
      const expectedRecord = studyWords(book, dict, MEDIA_BASE, 5).find((w) => w.id === 'record')!
      const defaultRecord = studyWords(book, dict, MEDIA_BASE).find((w) => w.id === 'record')!
      expect(expectedRecord.meaning).not.toBe(defaultRecord.meaning)
      expect(expectedRecord.image).not.toBe(defaultRecord.image)

      const { createLearn, store } = await loadPages(getBook)
      store.updateSettings({ bookId: 'jh-yl-9a' })

      // 1) 进入 Unit 6，跳过 intro 到 record 的第一道测试题
      const learn1 = createLearn()
      await learn1.onLoad({ unit: '5' })
      while (!(learn1.data.wordId === 'record' && learn1.data.kind !== 'intro')) {
        if (learn1.data.kind === 'intro') {
          learn1.next()
        } else if (learn1.data.kind === 'spell') {
          learn1.onType({ detail: { value: learn1.data.hw } })
          learn1.submitSpelling()
          learn1.next()
        } else {
          learn1.choose({ currentTarget: { dataset: { id: learn1.data.wordId } } })
          learn1.next()
        }
      }
      const quizKindBefore = learn1.data.kind
      if (!preview) {
        // 常规包 Unit 6 record 无音频，绝不可出 listen 题
        expect(quizKindBefore).not.toBe('listen')
      }
      if (quizKindBefore === 'meaning') {
        const rightOpt = learn1.data.options.find((o: { id: string }) => o.id === 'record')
        expect(rightOpt.label).toBe(expectedRecord.quizMeaning || expectedRecord.meaning)
        expect(rightOpt.label).not.toBe(defaultRecord.quizMeaning || defaultRecord.meaning)
      }
      learn1.onUnload()

      // 2) 答前退出再续学：题型、选项、义项、图片、音频全保持 Unit 6
      const re1 = await loadPages(getBook)
      const learn2 = re1.createLearn()
      await learn2.onLoad({})
      expect(learn2.data.wordId).toBe('record')
      expect(learn2.data.kind).toBe(quizKindBefore)
      expect(learn2.data.meaning).toBe(expectedRecord.meaning)
      expect(learn2.data.ipa).toBe(expectedRecord.ipa)
      expect(learn2.data.image).toBe(expectedRecord.image)
      expect(learn2.data.hasAudio).toBe(Boolean(expectedRecord.audio))
      expect(learn2.data.answered).toBe(false)

      // 3) 故意答错，产生 pending + 重练回队，未点继续就退出再冷重启续学
      if (learn2.data.kind === 'spell') {
        learn2.onType({ detail: { value: 'wrong-answer' } })
        learn2.submitSpelling()
      } else {
        const wrongOpt = learn2.data.options.find((o: { id: string }) => o.id !== 'record')
        learn2.choose({ currentTarget: { dataset: { id: wrongOpt.id } } })
      }
      expect(learn2.data.answered).toBe(true)
      expect(learn2.data.correct).toBe(false)
      expect(re1.progressStore.loadProgress().session!.unit).toBe(5)
      learn2.onUnload()

      const re2 = await loadPages(getBook)
      const learn3 = re2.createLearn()
      await learn3.onLoad({})
      expect(learn3.data.wordId).toBe('record')
      expect(learn3.data.answered).toBe(true)
      expect(learn3.data.correct).toBe(false)
      expect(learn3.data.meaning).toBe(expectedRecord.meaning)
      expect(learn3.data.ipa).toBe(expectedRecord.ipa)
      expect(learn3.data.image).toBe(expectedRecord.image)
      expect(learn3.data.hasAudio).toBe(Boolean(expectedRecord.audio))

      // 4) 点继续进入下一题，并推进至重练回队步骤，中途再退出续学仍保持 Unit 6
      learn3.next()
      expect(re2.progressStore.loadProgress().session!.unit).toBe(5)
      while (!(learn3.data.wordId === 'record' && learn3.data.retry)) {
        if (learn3.data.kind === 'intro') {
          learn3.next()
        } else if (learn3.data.kind === 'spell') {
          learn3.onType({ detail: { value: learn3.data.hw } })
          learn3.submitSpelling()
          learn3.next()
        } else {
          learn3.choose({ currentTarget: { dataset: { id: learn3.data.wordId } } })
          learn3.next()
        }
      }
      learn3.onUnload()

      const re3 = await loadPages(getBook)
      const learn4 = re3.createLearn()
      await learn4.onLoad({})
      expect(learn4.data.wordId).toBe('record')
      expect(learn4.data.retry).toBe(true)
      expect(learn4.data.meaning).toBe(expectedRecord.meaning)
      expect(learn4.data.ipa).toBe(expectedRecord.ipa)
      expect(learn4.data.image).toBe(expectedRecord.image)
      expect(learn4.data.hasAudio).toBe(Boolean(expectedRecord.audio))
      if (!preview) expect(learn4.data.kind).not.toBe('listen')
      learn4.onUnload()

      // 5) 复习路径（reviewOnly + 单元上下文）：到期词 record 退出续学仍保持 Unit 6
      env.kv = {}
      const re4 = await loadPages(getBook)
      re4.store.updateSettings({ bookId: 'jh-yl-9a' })
      const pDue = emptyProgress()
      pDue.cards.record = { ...review(undefined, Rating.Good, NOW - 86400_000 * 3), due: NOW - 1000 }
      re4.progressStore.saveProgress(pDue)
      const learnRev1 = re4.createLearn()
      await learnRev1.onLoad({ unit: '5', review: '1' })
      expect(learnRev1.data.wordId).toBe('record')
      expect(learnRev1.data.meaning).toBe(expectedRecord.meaning)
      expect(learnRev1.data.image).toBe(expectedRecord.image)
      expect(re4.progressStore.loadProgress().session!.unit).toBe(5)
      learnRev1.onUnload()

      const re5 = await loadPages(getBook)
      const learnRev2 = re5.createLearn()
      await learnRev2.onLoad({})
      expect(learnRev2.data.wordId).toBe('record')
      expect(learnRev2.data.meaning).toBe(expectedRecord.meaning)
      expect(learnRev2.data.ipa).toBe(expectedRecord.ipa)
      expect(learnRev2.data.image).toBe(expectedRecord.image)
      expect(learnRev2.data.hasAudio).toBe(Boolean(expectedRecord.audio))
      learnRev2.onUnload()
    }
  })

  it('清洗/分片持久化/云同步保留合法 unit，剔除非法或越界 unit，兼容无字段旧会话、全册路径与收藏练习', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    const env = installWxMock()
    const [book, dict] = loadPublishedBook('jh-yl-9a', true)
    const getBook = async () => [book, dict] as [Book, BookDict]
    const defaultRecord = studyWords(book, dict, MEDIA_BASE).find((w) => w.id === 'record')!
    const unit6Record = studyWords(book, dict, MEDIA_BASE, 5).find((w) => w.id === 'record')!

    // 1) sanitizeProgress：保留合法非负整数 unit，清洗非法值且不丢会话，兼容无 unit 旧会话
    const baseSess: Session = {
      id: 's1', bookId: 'jh-yl-9a', started: NOW, steps: [{ id: 'record', kind: 'intro' }],
      index: 0, graded: {}, newIds: ['record'], reviewIds: [],
    }
    const kept = sanitizeProgress({ version: 1, cards: {}, days: {}, mistakes: [], session: { ...baseSess, unit: 5 } })
    expect(kept.session?.unit).toBe(5)

    const legacy = sanitizeProgress({ version: 1, cards: {}, days: {}, mistakes: [], session: baseSess })
    expect(legacy.session).not.toBeNull()
    expect('unit' in (legacy.session as object)).toBe(false)

    for (const badUnit of [-1, 1.5, '5', null, Number.NaN, Number.POSITIVE_INFINITY]) {
      const cleaned = sanitizeProgress({
        version: 1, cards: {}, days: {}, mistakes: [],
        session: { ...baseSess, unit: badUnit },
      })
      expect(cleaned.session).not.toBeNull()
      expect(cleaned.session!.id).toBe('s1')
      expect(cleaned.session!.unit).toBeUndefined()
    }

    // 2) 分片存储（>512KB）持久化和恢复 session.unit
    const { progressStore, store, vocabStore, createLearn } = await loadPages(getBook)
    const bigProgress = emptyProgress()
    for (let i = 0; i < 4200; i++) {
      bigProgress.cards[`card_${i}`] = review(undefined, Rating.Good, NOW - i * 1000)
    }
    bigProgress.session = { ...baseSess, unit: 5 }
    expect(progressStore.saveProgress(bigProgress)).toBe(true)
    expect(env.kv['wordrex:progress:meta']).toBeDefined()
    const reloadedBig = progressStore.loadProgressResult()
    expect(reloadedBig.ok).toBe(true)
    expect(reloadedBig.progress.session?.unit).toBe(5)

    // 3) 越界 unit（如书本更新导致 unit=999 越界）：安全降级回全册默认释义，不崩溃
    env.kv = {}
    store.updateSettings({ bookId: 'jh-yl-9a' })
    progressStore.saveProgress({ ...emptyProgress(), session: { ...baseSess, unit: 999 } })
    const learnOob = createLearn()
    await learnOob.onLoad({})
    expect(learnOob.data.state).toBe('step')
    expect(learnOob.data.wordId).toBe('record')
    expect(learnOob.data.meaning).toBe(defaultRecord.meaning)
    expect(learnOob.data.image).toBe(defaultRecord.image)
    learnOob.onUnload()

    // 4) 无 unit 字段旧会话：按默认全册口径正常续学
    env.kv = {}
    store.updateSettings({ bookId: 'jh-yl-9a' })
    progressStore.saveProgress({ ...emptyProgress(), session: baseSess })
    const learnLegacy = createLearn()
    await learnLegacy.onLoad({})
    expect(learnLegacy.data.wordId).toBe('record')
    expect(learnLegacy.data.meaning).toBe(defaultRecord.meaning)
    learnLegacy.onUnload()

    // 5) 收藏定向练习不破坏原进行中的 Unit 6 会话及 unit 字段
    env.kv = {}
    store.updateSettings({ bookId: 'jh-yl-9a' })
    vocabStore.saveBookmarks(['record'])
    const learnUnit = createLearn()
    await learnUnit.onLoad({ unit: '5' })
    expect(progressStore.loadProgress().session!.unit).toBe(5)
    learnUnit.onUnload()

    const learnBm = createLearn()
    await learnBm.onLoad({ scope: 'bookmarks', filter: 'all' })
    expect(learnBm.data.state).toBe('step')
    expect(progressStore.loadProgress().session!.unit).toBe(5)
    learnBm.onUnload()

    const learnResume = createLearn()
    await learnResume.onLoad({})
    expect(progressStore.loadProgress().session!.unit).toBe(5)
    expect(learnResume.data.wordId).toBe('record')
    expect(learnResume.data.meaning).toBe(unit6Record.meaning)
    expect(learnResume.data.image).toBe(unit6Record.image)
    learnResume.onUnload()
  })

  it('迟到异步响应不串扰单元上下文（离开慢请求页后切入新会话不被旧请求覆写）', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(NOW)
    installWxMock()
    const [book9a, dict9a] = loadPublishedBook('jh-yl-9a', true)
    const unit6Record = studyWords(book9a, dict9a, MEDIA_BASE, 5).find((w) => w.id === 'record')!

    let releaseSlow!: () => void
    const slowGate = new Promise<void>((res) => { releaseSlow = res })
    let calls = 0
    const getBook = async () => {
      calls += 1
      if (calls === 1) await slowGate
      return [book9a, dict9a] as [Book, BookDict]
    }

    const { createLearn, progressStore, store } = await loadPages(getBook)
    store.updateSettings({ bookId: 'jh-yl-9a' })

    // 第一次普通全册加载很慢，未完成就退出，马上进入 Unit 6
    const slowPage = createLearn()
    const slowP = slowPage.onLoad({})
    slowPage.onUnload()

    const unitPage = createLearn()
    await unitPage.onLoad({ unit: '5' })
    expect(progressStore.loadProgress().session!.unit).toBe(5)
    expect(unitPage.data.wordId).toBe('record')
    expect(unitPage.data.meaning).toBe(unit6Record.meaning)

    // 释放第一次慢加载，绝不能把 session.unit 或页面状态覆写回全册
    releaseSlow()
    await slowP
    expect(progressStore.loadProgress().session!.unit).toBe(5)
    expect(unitPage.data.meaning).toBe(unit6Record.meaning)
    expect(unitPage.data.image).toBe(unit6Record.image)
    unitPage.onUnload()
  })

  it('纯函数 buildSession / answer / advance 对 unit 字段的精确保持与越界防护', () => {
    const [book, dict] = loadPublishedBook('jh-yl-9a', true)
    const u6Words = studyWords(book, dict, MEDIA_BASE, 5)
    const p = emptyProgress()
    const s = buildSession(u6Words, 'jh-yl-9a', p, { dailyNew: 5, retention: 0.9, spell: true }, NOW, { unit: 5 })
    expect(s.unit).toBe(5)

    // 推进到第一道 quiz 并作答、再 advance，unit 始终保留
    let cur: Progress = { ...p, session: s }
    while (cur.session && cur.session.steps[cur.session.index].kind === 'intro') {
      cur = advance(cur, 1, NOW + 1000)
      expect(cur.session!.unit).toBe(5)
    }
    const quizStep = cur.session!.steps[cur.session!.index]
    cur = answer(cur, u6Words, quizStep, false, Rating.Again, 'wrong', NOW + 2000)
    expect(cur.session!.unit).toBe(5)
    cur = advance(cur, 2, NOW + 3000)
    expect(cur.session!.unit).toBe(5)

    // 普通全册不写 unit；越界 unit=999 不写非法 unit
    const full = buildSession(u6Words, 'jh-yl-9a', p, { dailyNew: 5, retention: 0.9, spell: true }, NOW)
    expect('unit' in full).toBe(false)
    const oob = buildSession(u6Words, 'jh-yl-9a', p, { dailyNew: 5, retention: 0.9, spell: true }, NOW, { unit: 999 })
    expect(oob.newIds).toEqual([])
    expect('unit' in oob).toBe(false)
  })
})
