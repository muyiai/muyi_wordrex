import { beforeEach, describe, expect, it, vi } from 'vitest'
import { emptyProgress, Progress } from '../miniprogram/lib/progress'
import { buildSession, studyWords } from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'
import { Book, BookDict, BookWord, Catalog } from '../miniprogram/lib/types'

const DAY = 86400000

const bw = (id: string, zh: string, patch: Partial<BookWord> = {}): BookWord => ({
  id, hw: id.replace(/_/g, ' '), senses: [{ pos: 'n.', zh }], req: true, ...patch,
})

const fixtureCatalog: Catalog = {
  version: 'test-v1',
  dictChunks: 1,
  stages: [
    {
      code: 'ps',
      name: '小学',
      editions: [
        {
          code: 'test',
          name: '测试版',
          publisher: '测试社',
          books: [{ id: 'ps-test-3a', title: '三年级上册', grade: 3, units: 2, words: 8, req: 7, qa: true }],
        },
      ],
    },
  ],
}

const fixtureBook: Book = {
  id: 'ps-test-3a',
  stage: 'ps',
  edition: 'test',
  editionName: '测试版',
  publisher: '测试社',
  grade: 3,
  term: 'a',
  volume: '三年级上册',
  units: [
    {
      name: 'Unit 1',
      words: [
        bw('ruler', '尺子'),
        bw('pencil', '铅笔'),
        bw('eraser', '橡皮'),
        bw('crayon', '蜡笔'),
        bw('Gina', '吉娜（女名）', { req: false, kind: 'name' }),
      ],
    },
    {
      name: 'Unit 2',
      words: [
        bw('red', '红色'),
        bw('ruler', '尺子'), // 跨单元重词
        bw('blue', '蓝色'),
      ],
    },
  ],
}

const fixtureDict: BookDict = {
  ruler: {
    id: 'ruler', w: 'ruler', kind: 'word', uk: '/ˈruːlə/', senses: [{ pos: 'n.', zh: '尺子' }], src: 'gen',
    ex: [{ en: 'I have a long ruler.', zh: '我有一把长尺子。' }],
  },
  pencil: { id: 'pencil', w: 'pencil', kind: 'word', uk: '/ˈpensl/', senses: [{ pos: 'n.', zh: '铅笔' }], src: 'gen' },
  eraser: { id: 'eraser', w: 'eraser', kind: 'word', senses: [{ pos: 'n.', zh: '橡皮' }], src: 'gen' },
  crayon: { id: 'crayon', w: 'crayon', kind: 'word', senses: [{ pos: 'n.', zh: '蜡笔' }], src: 'gen' },
  Gina: { id: 'Gina', w: 'Gina', kind: 'name', senses: [{ pos: 'n.', zh: '吉娜（女名）' }], src: 'textbook' },
  red: { id: 'red', w: 'red', kind: 'word', senses: [{ pos: 'n.', zh: '红色' }], src: 'gen' },
  blue: { id: 'blue', w: 'blue', kind: 'word', senses: [{ pos: 'n.', zh: '蓝色' }], src: 'gen' },
}

interface PageDef {
  data: Record<string, unknown>
  [key: string]: unknown
}

type PageInstance = PageDef & {
  setData(patch: Record<string, unknown>): void
}

function createPage(def: PageDef): PageInstance {
  const instance: PageInstance = {
    ...def,
    data: JSON.parse(JSON.stringify(def.data)),
    setData(patch: Record<string, unknown>) {
      for (const [key, val] of Object.entries(patch)) {
        if (key.includes('.')) {
          const [root, sub] = key.split('.')
          const prev = (this.data[root] as Record<string, unknown>) || {}
          this.data[root] = { ...prev, [sub]: val }
        } else {
          this.data[key] = val
        }
      }
    },
  }
  for (const [k, v] of Object.entries(def)) {
    if (typeof v === 'function') instance[k] = (v as (...args: unknown[]) => unknown).bind(instance)
  }
  return instance
}

const flush = () => new Promise((r) => setTimeout(r, 0))

describe('页面事件、状态刷新与导航闭环', () => {
  let storage: Record<string, unknown>
  let navCalls: string[]
  let backCalls: number
  let navTitles: string[]
  let capturedDef: PageDef | undefined

  async function loadPageModule(path: string): Promise<PageInstance> {
    capturedDef = undefined
    await import(path)
    if (!capturedDef) throw new Error(`Page not registered: ${path}`)
    return createPage(capturedDef)
  }

  beforeEach(() => {
    vi.resetModules()
    storage = {}
    navCalls = []
    backCalls = 0
    navTitles = []

    const fsFiles = new Map<string, string>()
    const fakeWx = {
      env: { USER_DATA_PATH: '/mock-user-data' },
      getStorageSync: (key: string) => (key in storage ? JSON.parse(JSON.stringify(storage[key])) : ''),
      setStorageSync: (key: string, value: unknown) => {
        storage[key] = JSON.parse(JSON.stringify(value))
      },
      navigateTo: ({ url }: { url: string }) => {
        navCalls.push(url)
      },
      redirectTo: ({ url }: { url: string }) => {
        navCalls.push(`redirect:${url}`)
      },
      reLaunch: ({ url }: { url: string }) => {
        navCalls.push(`reLaunch:${url}`)
      },
      navigateBack: () => {
        backCalls += 1
      },
      setNavigationBarTitle: ({ title }: { title: string }) => {
        navTitles.push(title)
      },
      createInnerAudioContext: () => ({ stop: () => {}, play: () => {}, src: '' }),
      getFileSystemManager: () => ({
        accessSync: () => {},
        mkdirSync: () => {},
        readFileSync: (path: string) => {
          const hit = fsFiles.get(path)
          if (hit === undefined) throw new Error('ENOENT')
          return hit
        },
        writeFileSync: (path: string, data: string) => {
          fsFiles.set(path, data)
        },
      }),
      request: ({ url, success, fail }: { url: string; success?: (r: unknown) => void; fail?: (e: unknown) => void }) => {
        if (url.endsWith('/catalog.json')) success?.({ statusCode: 200, data: fixtureCatalog })
        else if (url.endsWith('/books/ps-test-3a.json')) success?.({ statusCode: 200, data: fixtureBook })
        else if (url.endsWith('/books/ps-test-3a.dict.json')) success?.({ statusCode: 200, data: fixtureDict })
        else fail?.({ errMsg: `404 ${url}` })
      },
    }

    ;(globalThis as unknown as { wx: unknown; Page: (d: PageDef) => void }).wx = fakeWx
    ;(globalThis as unknown as { Page: (d: PageDef) => void }).Page = (def: PageDef) => {
      capturedDef = def
    }
  })

  it('收藏生词 → 首页/生词本筛选待复习 → 定向复习不破坏今日会话 → 返回即时刷新', async () => {
    const now = Date.now()
    const baseWords = studyWords(fixtureBook, fixtureDict, '')
    const baseProgress: Progress = {
      ...emptyProgress(),
      cards: {
        ruler: { ...review(undefined, Rating.Good, now - 10 * DAY), due: now - 2 * DAY }, // 到期
        crayon: { ...review(undefined, Rating.Good, now - 10 * DAY), due: now - 5 * DAY }, // 到期但未收藏
      },
    }
    const dailySession = buildSession(baseWords, fixtureBook.id, baseProgress, { dailyNew: 5, retention: 0.9, spell: true }, now - 60000)
    storage['wordrex:settings'] = { bookId: 'ps-test-3a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true }
    storage['wordrex:progress'] = { ...baseProgress, session: dailySession }

    const home = await loadPageModule('../miniprogram/pages/home/home')
    const unit = await loadPageModule('../miniprogram/pages/unit/unit')
    const word = await loadPageModule('../miniprogram/pages/word/word')
    const vocab = await loadPageModule('../miniprogram/pages/vocab/vocab')
    const learn = await loadPageModule('../miniprogram/pages/learn/learn')

    // 1. 首页初始状态：保留未完成今日会话，生词本为空
    ;(home.onShow as () => void)()
    await flush()
    expect((home.data.today as { resume: boolean }).resume).toBe(true)
    expect(home.data.vocab).toEqual({ total: 0, due: 0, unseen: 0, other: 0 })

    // 2. 单元页收藏 ruler（到期）与 Gina（非 req 未学）
    ;(unit.onLoad as (q: Record<string, string>) => void)({ book: 'ps-test-3a', u: '0' })
    await flush()
    ;(unit.toggleBookmark as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
    ;(unit.toggleBookmark as (e: unknown) => void)({ currentTarget: { dataset: { id: 'Gina' } } })
    const unitWords = unit.data.words as { id: string; saved: boolean }[]
    expect(unitWords.find((w) => w.id === 'ruler')?.saved).toBe(true)
    expect(unitWords.find((w) => w.id === 'Gina')?.saved).toBe(true)
    expect(unitWords.find((w) => w.id === 'pencil')?.saved).toBe(false)

    // 3. 单词详情页展示收藏状态与待复习状态，取消再重新收藏幂等
    ;(word.onLoad as (q: Record<string, string>) => void)({ book: 'ps-test-3a', u: '0', i: '0' })
    await flush()
    expect(word.data.saved).toBe(true)
    expect(word.data.statusLabel).toBe('待复习')
    ;(word.toggleBookmark as () => void)()
    expect(word.data.saved).toBe(false)
    ;(word.toggleBookmark as () => void)()
    expect(word.data.saved).toBe(true)

    // 4. 回到首页：生词本统计立即更新（待复习 1，未学 1），点击打开生词本
    ;(home.onShow as () => void)()
    expect(home.data.vocab).toEqual({ total: 2, due: 1, unseen: 1, other: 0 })
    ;(home.openVocab as () => void)()
    expect(navCalls.at(-1)).toBe('/pages/vocab/vocab')

    // 5. 进入生词本：默认定位「待复习」，只展示 ruler，点击开始复习
    ;(vocab.onLoad as (q: Record<string, string>) => void)({})
    ;(vocab.onShow as () => void)()
    await flush()
    expect(vocab.data.filter).toBe('due')
    expect((vocab.data.words as { id: string }[]).map((x) => x.id)).toEqual(['ruler'])
    expect(vocab.data.primaryAction).toEqual({ label: '开始复习（1）', filter: 'due' })
    ;(vocab.startPractice as (e: unknown) => void)({ currentTarget: { dataset: { filter: 'due' } } })
    expect(navCalls.at(-1)).toBe('/pages/learn/learn?scope=bookmarks&filter=due')

    // 6. 定向复习待复习生词：仅 1 题（ruler），不混入未收藏到期词 crayon，答对完成且保留原今日会话
    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({ scope: 'bookmarks', filter: 'due' })
    expect(navTitles.at(-1)).toBe('复习生词')
    expect(learn.data.state).toBe('step')
    expect(learn.data.total).toBe(1)
    expect(learn.data.wordId).toBe('ruler')
    expect(learn.data.saved).toBe(true)

    if (learn.data.kind === 'spell') {
      ;(learn.onType as (e: unknown) => void)({ detail: { value: 'ruler' } })
      ;(learn.submitSpelling as () => void)()
    } else {
      ;(learn.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
    }
    expect(learn.data.answered).toBe(true)
    expect(learn.data.correct).toBe(true)
    ;(learn.next as () => void)()
    expect(learn.data.state).toBe('done')
    expect(learn.data.stats).toEqual({ total: 1, correct: 1, accuracy: 100 })

    // 验证今日学习的未完成会话未被覆盖
    const persisted = storage['wordrex:progress'] as Progress
    expect(persisted.session?.id).toBe(dailySession.id)
    expect(persisted.cards.ruler.due).toBeGreaterThan(now)

    // 7. 返回生词本：待复习已清空，切换到未学可练习非 req 词 Gina，并在练习中取消收藏
    ;(learn.goHome as () => void)()
    expect(backCalls).toBe(1)
    ;(vocab.onShow as () => void)()
    expect((vocab.data.words as unknown[]).length).toBe(0)
    expect(vocab.data.primaryAction).toBeNull()

    ;(vocab.selectFilter as (e: unknown) => void)({ currentTarget: { dataset: { filter: 'unseen' } } })
    expect((vocab.data.words as { id: string }[]).map((x) => x.id)).toEqual(['Gina'])

    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({ scope: 'bookmarks', filter: 'unseen' })
    expect(learn.data.state).toBe('step')
    expect(learn.data.kind).toBe('intro')
    expect(learn.data.wordId).toBe('Gina')
    ;(learn.toggleBookmark as () => void)()
    expect(learn.data.saved).toBe(false)

    // 8. 返回生词本与首页：Gina 已移除；原有今日学习与单元学习入口仍正常
    ;(vocab.onShow as () => void)()
    expect(vocab.data.totalSaved).toBe(1)
    ;(home.onShow as () => void)()
    expect(home.data.vocab).toEqual({ total: 1, due: 0, unseen: 0, other: 0 })
    expect((home.data.today as { resume: boolean }).resume).toBe(true)

    ;(home.startLearning as () => void)()
    expect(navCalls.at(-1)).toBe('/pages/learn/learn')
    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
    expect(learn.data.state).toBe('step')

    ;(unit.studyUnit as () => void)()
    expect(navCalls.at(-1)).toBe('/pages/learn/learn?unit=0')

    // 9. 空待复习集合进入定向复习：友好空状态而非报错
    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({ scope: 'bookmarks', filter: 'due' })
    expect(learn.data.state).toBe('empty')
    expect(learn.data.emptyTitle).toBe('收藏生词都复习完了 🎉')

    // 10. 指定 query.filter 打开生词本时精确落到指定分组（按 ruler 复习后的真实 FSRS 状态）
    const { wordStatus } = await import('../miniprogram/lib/vocab')
    const afterStatus = wordStatus((storage['wordrex:progress'] as Progress).cards.ruler, Date.now())
    expect(['learning', 'mastered']).toContain(afterStatus)
    ;(vocab.onLoad as (q: Record<string, string>) => void)({ filter: afterStatus })
    ;(vocab.onShow as () => void)()
    expect(vocab.data.filter).toBe(afterStatus)
    expect((vocab.data.words as { id: string }[]).map((x) => x.id)).toEqual(['ruler'])
    expect(vocab.data.primaryAction).toEqual({
      label: afterStatus === 'mastered' ? '自测巩固（1）' : '巩固练习（1）',
      filter: afterStatus,
    })

    // 11. 空分组不误练：即使直接触发 startPractice 也不跳转
    const navCountBefore = navCalls.length
    ;(vocab.selectFilter as (e: unknown) => void)({ currentTarget: { dataset: { filter: 'due' } } })
    expect(vocab.data.primaryAction).toBeNull()
    ;(vocab.startPractice as (e: unknown) => void)({ currentTarget: { dataset: { filter: 'due' } } })
    expect(navCalls.length).toBe(navCountBefore)
  })

  it('生词本先学重叠新词后继续未完成今日会话：不重复计入今日新学 n，后续真正新词正常递增且保留 pending 与重试语义', async () => {
    const { dayKey } = await import('../miniprogram/lib/progress')
    const now = Date.now()
    const today = dayKey(new Date(now))
    const baseWords = studyWords(fixtureBook, fixtureDict, '')

    // 初始今日已学 1 个词（blue，未到期），今日新词配额 dailyNew=5，剩余待学新词含 ruler、pencil、eraser、crayon
    const initialProgress: Progress = {
      ...emptyProgress(),
      cards: {
        blue: { ...review(undefined, Rating.Good, now - 3600000), due: now + DAY },
      },
      days: {
        [today]: { n: 1, r: 1, c: 1, t: 20 },
      },
    }
    // 选一个使 ruler 排在回忆阶段第一题的确定性 seed，精确复现“先答重叠词 ruler，再答另一真正新词”
    let dailySession = buildSession(baseWords, fixtureBook.id, initialProgress, { dailyNew: 5, retention: 0.9, spell: true }, now - 60000)
    for (let offset = 1; offset <= 50; offset++) {
      const candidate = buildSession(baseWords, fixtureBook.id, initialProgress, { dailyNew: 5, retention: 0.9, spell: true }, now - offset)
      const firstQuiz = candidate.steps.find((s) => s.kind !== 'intro')
      if (firstQuiz && firstQuiz.id === 'ruler') {
        dailySession = candidate
        break
      }
    }
    expect(dailySession.newIds).toContain('ruler')
    expect(dailySession.newIds).toContain('pencil')
    expect(dailySession.steps.find((s) => s.kind !== 'intro')?.id).toBe('ruler')

    storage['wordrex:settings'] = { bookId: 'ps-test-3a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true }
    storage['wordrex:progress'] = { ...initialProgress, session: dailySession }

    const home = await loadPageModule('../miniprogram/pages/home/home')
    const unit = await loadPageModule('../miniprogram/pages/unit/unit')
    const vocab = await loadPageModule('../miniprogram/pages/vocab/vocab')
    const learn = await loadPageModule('../miniprogram/pages/learn/learn')

    const answerCurrent = (correct: boolean) => {
      const wordId = learn.data.wordId as string
      const hw = learn.data.hw as string
      if (learn.data.kind === 'spell') {
        ;(learn.onType as (e: unknown) => void)({ detail: { value: correct ? hw : 'wrongword' } })
        ;(learn.submitSpelling as () => void)()
      } else {
        const opts = learn.data.options as { id: string }[]
        const pick = correct ? wordId : (opts.find((o) => o.id !== wordId)?.id || 'wrong')
        ;(learn.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: pick } } })
      }
    }

    // 1. 收藏 ruler，经真实入口 home -> vocab -> unseen -> learn 完成 ruler 新学
    ;(unit.onLoad as (q: Record<string, string>) => void)({ book: 'ps-test-3a', u: '0' })
    await flush()
    ;(unit.toggleBookmark as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })

    ;(home.onShow as () => void)()
    await flush()
    expect((home.data.today as { resume: boolean }).resume).toBe(true)
    ;(home.openVocab as () => void)()
    expect(navCalls.at(-1)).toBe('/pages/vocab/vocab')

    ;(vocab.onLoad as (q: Record<string, string>) => void)({})
    ;(vocab.onShow as () => void)()
    await flush()
    expect(vocab.data.filter).toBe('all')
    expect(vocab.data.primaryAction).toEqual({ label: '学习未学词（1）', filter: 'unseen' })
    expect(vocab.data.secondaryAction).toBeNull()
    ;(vocab.selectFilter as (e: unknown) => void)({ currentTarget: { dataset: { filter: 'unseen' } } })
    expect(vocab.data.primaryAction).toEqual({ label: '开始学习（1）', filter: 'unseen' })
    ;(vocab.startPractice as (e: unknown) => void)({ currentTarget: { dataset: { filter: 'unseen' } } })
    expect(navCalls.at(-1)).toBe('/pages/learn/learn?scope=bookmarks&filter=unseen')

    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({ scope: 'bookmarks', filter: 'unseen' })
    expect(learn.data.kind).toBe('intro')
    expect(learn.data.wordId).toBe('ruler')
    ;(learn.next as () => void)()
    expect(learn.data.kind).not.toBe('intro')
    answerCurrent(true)
    ;(learn.next as () => void)()
    expect(learn.data.state).toBe('done')

    // 生词本学完 ruler 后：n 从 1 增至 2，ruler.reps = 1，原未完成今日会话仍完整保留
    let saved = storage['wordrex:progress'] as Progress
    expect(saved.days[today].n).toBe(2)
    expect(saved.cards.ruler.reps).toBe(1)
    expect(saved.session?.id).toBe(dailySession.id)

    // 2. 退出回到首页，继续原未完成今日会话
    ;(learn.goHome as () => void)()
    ;(home.onShow as () => void)()
    expect((home.data.today as { resume: boolean }).resume).toBe(true)
    ;(home.startLearning as () => void)()
    expect(navCalls.at(-1)).toBe('/pages/learn/learn')

    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
    // 跳过 intro 步骤，进入第一道回忆题（正是重叠词 ruler）
    while (learn.data.state === 'step' && learn.data.kind === 'intro') {
      ;(learn.next as () => void)()
    }
    expect(learn.data.wordId).toBe('ruler')
    answerCurrent(true)
    ;(learn.next as () => void)()

    // 关键回归断言：重复遇到已建立卡片的 ruler 时，n 必须仍为 2，不得虚增到 3
    saved = storage['wordrex:progress'] as Progress
    expect(saved.days[today].n).toBe(2)
    expect(saved.cards.ruler.reps).toBe(2)
    expect(Object.keys(saved.cards).sort()).toEqual(['blue', 'ruler'])

    // 3. 继续答下一道真正的新词（无历史卡片）：故意先答错，验证 n 正常增至 3、pending 重进不重复计分、重试不重复计分
    const trueNewId = learn.data.wordId as string
    expect(trueNewId).not.toBe('ruler')
    expect(saved.cards[trueNewId]).toBeUndefined()

    answerCurrent(false)
    saved = storage['wordrex:progress'] as Progress
    expect(saved.days[today].n).toBe(3)
    expect(saved.days[today].r).toBe(4)
    expect(saved.cards[trueNewId]).toBeDefined()
    expect(saved.session?.pending?.correct).toBe(false)

    // 未点「继续」直接退出并重新进入恢复会话：pending 保留且拦截重复作答
    await (learn.onLoad as (q: Record<string, string>) => Promise<void>)({})
    expect(learn.data.wordId).toBe(trueNewId)
    expect(learn.data.answered).toBe(true)
    answerCurrent(true) // 已被 answered 拦截
    saved = storage['wordrex:progress'] as Progress
    expect(saved.days[today].n).toBe(3)
    expect(saved.days[today].r).toBe(4)

    // 点「继续」并走到该词的 retry 步骤再答对：不重复更新 n/r 或卡片
    const cardBeforeRetry = JSON.parse(JSON.stringify(saved.cards[trueNewId]))
    ;(learn.next as () => void)()
    let guard = 0
    while (learn.data.state === 'step' && !(learn.data.wordId === trueNewId && learn.data.retry) && guard < 20) {
      guard += 1
      if (learn.data.kind === 'intro') {
        ;(learn.next as () => void)()
      } else {
        answerCurrent(true)
        ;(learn.next as () => void)()
      }
    }
    expect(learn.data.wordId).toBe(trueNewId)
    expect(learn.data.retry).toBe(true)
    const nBeforeRetry = (storage['wordrex:progress'] as Progress).days[today].n
    const rBeforeRetry = (storage['wordrex:progress'] as Progress).days[today].r
    answerCurrent(true)
    saved = storage['wordrex:progress'] as Progress
    expect(saved.days[today].n).toBe(nBeforeRetry)
    expect(saved.days[today].r).toBe(rBeforeRetry)
    expect(saved.cards[trueNewId]).toEqual(cardBeforeRetry)
  })
})
