import { readFileSync } from 'fs'
import { join } from 'path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createAudioPlayer } from '../miniprogram/lib/audio'
import { Cache, DataSource } from '../miniprogram/lib/data'
import { emptyProgress } from '../miniprogram/lib/progress'
import {
  distractors, quizKind, repairUnavailableListenStep, StudySettings, studyWords,
} from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'
import { phonetics, primaryAudioUrl } from '../miniprogram/lib/text'
import { Book, BookDict, BookWord, Catalog, Entry } from '../miniprogram/lib/types'
import { addBookmark, hasBookmark } from '../miniprogram/lib/vocab'

const ROOT = join(__dirname, '..')
const readPage = (rel: string) => readFileSync(join(ROOT, 'miniprogram', 'pages', rel), 'utf8')

interface MockAudioCtx {
  src: string
  playCount: number
  stopCount: number
  destroyCount: number
  play(): void
  stop(): void
  destroy(): void
  onPlay(cb: () => void): void
  onEnded(cb: () => void): void
  onStop(cb: () => void): void
  onError(cb: (err?: unknown) => void): void
  triggerPlay(): void
  triggerEnded(): void
  triggerError(err?: unknown): void
}

function makeMockAudioFactory() {
  const contexts: MockAudioCtx[] = []
  const factory = () => {
    let playCb: (() => void) | undefined
    let endedCb: (() => void) | undefined
    let stopCb: (() => void) | undefined
    let errorCb: ((err?: unknown) => void) | undefined
    const ctx: MockAudioCtx = {
      src: '',
      playCount: 0,
      stopCount: 0,
      destroyCount: 0,
      play() {
        ctx.playCount += 1
      },
      stop() {
        ctx.stopCount += 1
        stopCb?.()
      },
      destroy() {
        ctx.destroyCount += 1
      },
      onPlay(cb) { playCb = cb },
      onEnded(cb) { endedCb = cb },
      onStop(cb) { stopCb = cb },
      onError(cb) { errorCb = cb },
      triggerPlay() { playCb?.() },
      triggerEnded() { endedCb?.() },
      triggerError(err) { errorCb?.(err) },
    }
    contexts.push(ctx)
    return ctx
  }
  return { contexts, factory }
}

const makeWord = (id: string, hw: string, zh: string, patch: Partial<BookWord> = {}): BookWord => ({
  id,
  hw,
  senses: [{ pos: 'n.', zh }],
  req: true,
  ...patch,
})

const makeEntry = (id: string, patch: Partial<Entry> = {}): Entry => ({
  id,
  w: id,
  kind: 'word',
  uk: '/test/',
  us: '/test/',
  senses: [{ pos: 'n.', zh: '释义' }],
  ex: [{ en: `I use ${id} every day.`, zh: '例句。' }],
  src: 'atlas',
  aid: id,
  m: 2 | 4 | 8,
  ...patch,
})

describe('AudioPlayer 播放控制、重播与防串台', () => {
  let audioMock: ReturnType<typeof makeMockAudioFactory>

  beforeEach(() => {
    audioMock = makeMockAudioFactory()
    ;(globalThis as unknown as { wx: unknown }).wx = {
      createInnerAudioContext: audioMock.factory,
    }
  })

  it('点击即听、重复点按同一音频会停止并销毁旧实例重新播放', () => {
    const states: string[] = []
    const player = createAudioPlayer()
    const url = 'http://localhost:8787/media/audio/uk/ruler.mp3'

    player.play(url, { onState: (s) => states.push(s) })
    expect(audioMock.contexts).toHaveLength(1)
    expect(audioMock.contexts[0].src).toBe(url)
    expect(audioMock.contexts[0].playCount).toBe(1)

    // 重复点按同一个 URL：立刻停掉并销毁旧实例，新建实例重播
    player.play(url, { onState: (s) => states.push(s) })
    expect(audioMock.contexts).toHaveLength(2)
    expect(audioMock.contexts[0].stopCount).toBe(1)
    expect(audioMock.contexts[0].destroyCount).toBe(1)
    expect(audioMock.contexts[1].src).toBe(url)
    expect(audioMock.contexts[1].playCount).toBe(1)
    expect(player.currentSrc()).toBe(url)

    // 旧实例迟到的 onEnded / onError 绝不干扰当前播放
    audioMock.contexts[0].triggerEnded()
    audioMock.contexts[0].triggerError({ errCode: -1 })
    expect(player.currentSrc()).toBe(url)
  })

  it('快速切词与 stop() 立即停止旧音并拦截迟到错误', () => {
    const errors: string[] = []
    const states: string[] = []
    const player = createAudioPlayer()

    player.play('https://a.invalid/1.mp3', {
      onState: (s) => states.push(s),
      onError: (u) => errors.push(u),
    })
    player.play('https://a.invalid/2.mp3', {
      onState: (s) => states.push(s),
      onError: (u) => errors.push(u),
    })
    expect(audioMock.contexts[0].stopCount).toBe(1)
    expect(audioMock.contexts[0].destroyCount).toBe(1)

    // 旧音频 1 迟到报错必须被忽略
    audioMock.contexts[0].triggerError({ errMsg: 'stale' })
    expect(errors).toEqual([])
    expect(player.currentSrc()).toBe('https://a.invalid/2.mp3')

    // 退出/切词 stop() 后，音频 2 的迟到报错同样被忽略
    player.stop()
    expect(audioMock.contexts[1].stopCount).toBe(1)
    expect(audioMock.contexts[1].destroyCount).toBe(1)
    expect(player.currentSrc()).toBe('')
    audioMock.contexts[1].triggerError({ errMsg: 'after-stop' })
    expect(errors).toEqual([])
  })
})

describe('首选音频、同音词防干扰与斜杠多拼法保护', () => {
  it('primaryAudioUrl 优先英音，缺英音时回退美音', () => {
    expect(primaryAudioUrl('https://cdn.x', makeEntry('a', { m: 2 | 4 }))).toEqual({
      url: 'https://cdn.x/audio/uk/a.mp3',
      accent: 'uk',
    })
    expect(primaryAudioUrl('https://cdn.x', makeEntry('a', { m: 4 }))).toEqual({
      url: 'https://cdn.x/audio/us/a.mp3',
      accent: 'us',
    })
    expect(primaryAudioUrl('https://cdn.x', makeEntry('a', { m: 8 }))).toEqual({ url: '', accent: '' })
  })

  it('听音题干扰项排除同音异形词，斜杠多拼法词条不生成无法通过的拼写或听音题', () => {
    const book: Book = {
      id: 'jh-test', stage: 'jh', edition: 'pep', editionName: '测试', publisher: '', grade: 7, term: 'a', volume: '七上',
      units: [{
        name: 'Unit 1',
        words: [
          makeWord('two', 'two', '二', { ipa: '/tuː/' }),
          makeWord('to', 'to', '向；朝', { ipa: '/tuː; tə/' }),
          makeWord('for', 'for', '为了', { ipa: '/fɔː(r)/' }),
          makeWord('four', 'four', '四', { ipa: '/fɔː(r)/' }),
          makeWord('ten', 'ten', '十', { ipa: '/ten/' }),
          makeWord('bag', 'bag', '包', { ipa: '/bæɡ/' }),
          makeWord('pen', 'pen', '钢笔', { ipa: '/pen/' }),
          makeWord('telephone/phone_number', 'telephone/phone number', '电话号码', { kind: 'phrase' }),
        ],
      }],
    }
    const dict: BookDict = {
      two: makeEntry('two', { uk: '/tuː/' }),
      to: makeEntry('to', { uk: '/tuː/' }),
      for: makeEntry('for', { uk: '/fɔː/' }),
      four: makeEntry('four', { uk: '/fɔː/' }),
      ten: makeEntry('ten', { uk: '/ten/' }),
      bag: makeEntry('bag', { uk: '/bæɡ/' }),
      pen: makeEntry('pen', { uk: '/pen/' }),
      'telephone/phone_number': makeEntry('telephone/phone_number', {
        w: 'telephone/phone number', kind: 'phrase', uk: '', us: '', aid: 'wr-local-phone', m: 2 | 4,
      }),
    }
    const words = studyWords(book, dict, 'https://cdn.x')
    const two = words.find((w) => w.id === 'two')!
    const forW = words.find((w) => w.id === 'for')!
    const slash = words.find((w) => w.id === 'telephone/phone_number')!

    for (let seed = 0; seed < 50; seed++) {
      expect(distractors(words, two, 'listen', seed)).not.toContain('to')
      expect(distractors(words, forW, 'listen', seed)).not.toContain('four')
    }
    // 斜杠多拼法词条仍保留音频供点击朗读，但不会在测验中出 listen 或 spell
    expect(slash.audio).toBe('https://cdn.x/audio/uk/wr-local-phone.mp3')
    const settings: StudySettings = { dailyNew: 10, retention: 0.9, spell: true }
    for (let salt = 0; salt < 100; salt++) {
      const k = quizKind(slash, emptyProgress(), settings, salt)
      expect(k).not.toBe('listen')
      expect(k).not.toBe('spell')
    }
  })

  it('听音题完整覆盖 8 组同音词且不误滤 bed/bread 等正常近形词', () => {
    const pairs: [string, string][] = [
      ['to', 'two'], ['to', 'too'], ['for', 'four'], ['no', 'know'],
      ['bye', 'buy'], ['their', 'there'], ['our', 'hour'], ['pear', 'pair'], ['sight', 'site'],
    ]
    const allWords = [
      'to', 'too', 'two', 'for', 'four', 'no', 'know', 'bye', 'buy',
      'their', 'there', 'our', 'hour', 'pear', 'pair', 'sight', 'site',
      'bed', 'bread', 'pen', 'bag', 'cat',
    ]
    const b: Book = {
      id: 'hom-test', stage: 'jh', edition: 'pep', editionName: '测试', publisher: '', grade: 7, term: 'a', volume: '七上',
      units: [{ name: 'U1', words: allWords.map((w) => makeWord(w, w, w)) }],
    }
    const d: BookDict = Object.fromEntries(allWords.map((w) => [w, makeEntry(w, { uk: '' })]))
    const sw = studyWords(b, d, 'https://cdn.x')
    for (const [a, bWord] of pairs) {
      const target = sw.find((x) => x.id === a)!
      for (let seed = 0; seed < 25; seed++) {
        expect(distractors(sw, target, 'listen', seed)).not.toContain(bWord)
      }
    }
    // bed 与 bread 不应被误过滤
    const bedOnly = sw.filter((x) => ['bed', 'bread', 'pen', 'bag'].includes(x.id))
    expect(distractors(bedOnly, bedOnly[0], 'listen', 1)).toContain('bread')
  })
})

describe('页面音频交互：听音题损坏降级不困人、防泄题、切词停音、短语无音标可点听', () => {
  interface PageDef {
    data: Record<string, unknown>
    [key: string]: unknown
  }
  type PageInstance = PageDef & { setData(patch: Record<string, unknown>): void }

  function createPage(def: PageDef): PageInstance {
    const inst: PageInstance = {
      ...def,
      data: JSON.parse(JSON.stringify(def.data)),
      setData(patch: Record<string, unknown>) {
        Object.assign(this.data, patch)
      },
    }
    for (const [k, v] of Object.entries(def)) {
      if (typeof v === 'function') inst[k] = (v as (...args: unknown[]) => unknown).bind(inst)
    }
    return inst
  }

  let captured: PageDef | undefined
  let audioMock: ReturnType<typeof makeMockAudioFactory>
  let storage: Record<string, unknown>
  const flush = () => new Promise((r) => setTimeout(r, 0))

  const catalog: Catalog = {
    version: 'audio-v1',
    dictChunks: 1,
    stages: [{
      code: 'jh', name: '初中', editions: [{
        code: 'pep', name: '人教', publisher: '', books: [
          { id: 'jh-pep-7a', title: '七上', grade: 7, units: 1, words: 4, req: 4, qa: true },
        ],
      }],
    }],
  }
  const book: Book = {
    id: 'jh-pep-7a', stage: 'jh', edition: 'pep', editionName: '人教', publisher: '', grade: 7, term: 'a', volume: '七上',
    units: [{
      name: 'Unit 1',
      words: [
        makeWord('ruler', 'ruler', '尺子'),
        makeWord('pencil_box', 'pencil box', '铅笔盒', { kind: 'phrase' }),
        makeWord('excuse', 'excuse', '原谅；宽恕', { ipa: '/ɪkskjuːz/' }),
        makeWord('bag', 'bag', '书包'),
      ],
    }],
  }
  const dict: BookDict = {
    ruler: makeEntry('ruler', { m: 2 | 4 | 8 }),
    pencil_box: {
      id: 'pencil_box', w: 'pencil box', kind: 'phrase', senses: [{ pos: '', zh: '铅笔盒' }],
      src: 'ecdict', aid: 'wr-local-pencil-box', m: 2 | 4, // 无音标但有英美音
    },
    excuse: makeEntry('excuse', { m: 8 }), // 排除名词词音，仅保留例句音
    bag: makeEntry('bag', { m: 2 | 4 | 8 }),
  }

  beforeEach(() => {
    vi.resetModules()
    audioMock = makeMockAudioFactory()
    storage = {
      'wordrex:settings': { bookId: 'jh-pep-7a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true },
    }
    const fsFiles = new Map<string, string>()
    const fakeWx = {
      env: { USER_DATA_PATH: '/mock' },
      getStorageSync: (k: string) => (k in storage ? JSON.parse(JSON.stringify(storage[k])) : ''),
      setStorageSync: (k: string, v: unknown) => { storage[k] = JSON.parse(JSON.stringify(v)) },
      setNavigationBarTitle: () => {},
      navigateBack: () => {},
      navigateTo: () => {},
      reLaunch: () => {},
      redirectTo: () => {},
      createInnerAudioContext: audioMock.factory,
      getFileSystemManager: () => ({
        accessSync: () => {},
        mkdirSync: () => {},
        readFileSync: (p: string) => {
          const hit = fsFiles.get(p)
          if (hit === undefined) throw new Error('ENOENT')
          return hit
        },
        writeFileSync: (p: string, d: string) => { fsFiles.set(p, d) },
      }),
      request: ({ url, success, fail }: { url: string; success?: (r: unknown) => void; fail?: (e: unknown) => void }) => {
        if (url.endsWith('/catalog.json')) success?.({ statusCode: 200, data: catalog })
        else if (url.endsWith('/books/jh-pep-7a.json')) success?.({ statusCode: 200, data: book })
        else if (url.endsWith('/books/jh-pep-7a.dict.json')) success?.({ statusCode: 200, data: dict })
        else fail?.({ errMsg: `404 ${url}` })
      },
    }
    ;(globalThis as unknown as { wx: unknown; Page: (d: PageDef) => void }).wx = fakeWx
    ;(globalThis as unknown as { Page: (d: PageDef) => void }).Page = (d: PageDef) => { captured = d }
  })

  async function loadPageModule(path: string): Promise<PageInstance> {
    captured = undefined
    await import(path)
    return createPage(captured!)
  }

  it('单词详情页：无音标短语暴露英美音、切词与隐藏立即停旧音、坏音给出非阻塞提示', async () => {
    const page = await loadPageModule('../miniprogram/pages/word/word')
    // 加载无音标但有英美音的短语 pencil_box
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-pep-7a', u: '0', i: '1' })
    await flush()
    expect(page.data.uk).toBe('')
    expect(page.data.us).toBe('')
    expect(String(page.data.ukAudio)).toMatch(/\/audio\/uk\/wr-local-pencil-box\.mp3$/)
    expect(String(page.data.usAudio)).toMatch(/\/audio\/us\/wr-local-pencil-box\.mp3$/)

    // 点击英音，再立刻点美音，旧英音立即停止销毁
    ;(page.play as (e: unknown) => void)({ currentTarget: { dataset: { src: page.data.ukAudio } } })
    ;(page.play as (e: unknown) => void)({ currentTarget: { dataset: { src: page.data.usAudio } } })
    expect(audioMock.contexts).toHaveLength(2)
    expect(audioMock.contexts[0].stopCount).toBe(1)
    expect(audioMock.contexts[0].destroyCount).toBe(1)

    // 坏音报错给出温和提示，不阻断切词
    audioMock.contexts[1].triggerError({ errMsg: 'decode fail' })
    expect(page.data.audioError).toBe('发音暂不可用')

    // 切到下一个词 excuse（仅保留例句音频，词音为空）：停旧音并清空错误提示
    ;(page.go as (e: unknown) => void)({ currentTarget: { dataset: { step: 1 } } })
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-pep-7a', u: '0', i: '2' })
    await flush()
    expect(page.data.ukAudio).toBe('')
    expect(page.data.usAudio).toBe('')
    expect(String(page.data.exAudio)).toMatch(/\/audio\/ex\/excuse\.mp3$/)
    expect(page.data.audioError).toBe('')

    // onHide 停止正在播放的例句音
    ;(page.play as (e: unknown) => void)({ currentTarget: { dataset: { src: page.data.exAudio } } })
    ;(page.onHide as () => void)()
    expect(audioMock.contexts.at(-1)!.stopCount).toBe(1)
    expect(page.data.playingAudio).toBe('')
  })

  it('单元页：有音频词支持点击即听，跳转详情或隐藏页面立即停音', async () => {
    const page = await loadPageModule('../miniprogram/pages/unit/unit')
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-pep-7a', u: '0' })
    await flush()
    const rows = page.data.words as { id: string; audio: string }[]
    expect(rows.find((r) => r.id === 'ruler')?.audio).toMatch(/\/audio\/uk\/ruler\.mp3$/)
    expect(rows.find((r) => r.id === 'excuse')?.audio).toBe('')

    const rulerAudio = rows.find((r) => r.id === 'ruler')!.audio
    ;(page.playAudio as (e: unknown) => void)({ currentTarget: { dataset: { src: rulerAudio } } })
    expect(audioMock.contexts).toHaveLength(1)
    expect(page.data.playingAudio).toBe(rulerAudio)

    ;(page.openWord as (e: unknown) => void)({ currentTarget: { dataset: { index: 0 } } })
    expect(audioMock.contexts[0].stopCount).toBe(1)
    expect(page.data.playingAudio).toBe('')
  })

  it('学习页：听音题运行时损坏自动降级文字题不困住用户且保进度；填空/拼写题作答前防泄题禁播音；切题立即停旧音', async () => {
    const now = Date.UTC(2026, 11, 15, 11)
    storage['wordrex:progress'] = {
      ...emptyProgress(),
      cards: { bag: review(undefined, Rating.Good, now - 86_400_000) },
      session: {
        id: 's-audio-guard',
        bookId: 'jh-pep-7a',
        started: now,
        index: 0,
        graded: { bag: Rating.Good },
        newIds: ['ruler', 'pencil_box'],
        reviewIds: [],
        steps: [
          { id: 'ruler', kind: 'listen', options: ['ruler', 'pencil_box', 'excuse', 'bag'] },
          { id: 'bag', kind: 'cloze', options: ['bag', 'ruler', 'excuse', 'pencil_box'] },
          { id: 'bag', kind: 'spell' },
        ],
      },
    }
    const page = await loadPageModule('../miniprogram/pages/learn/learn')
    await (page.onLoad as (q: Record<string, string>) => Promise<void>)({})

    // 第 1 题 listen 自动播放 ruler 音频
    expect(page.data.kind).toBe('listen')
    expect(page.data.wordId).toBe('ruler')
    expect(audioMock.contexts).toHaveLength(1)

    // 模拟音频损坏/加载失败 -> 自动降级为可作答文字题（cloze 或 meaning），绝不困住用户
    audioMock.contexts[0].triggerError({ errMsg: 'errCode -1' })
    expect(page.data.kind).not.toBe('listen')
    expect(page.data.answered).toBe(false)
    expect(page.data.audioNotice).toBe('发音暂不可用，已切换为文字题')
    const opts = page.data.options as { id: string }[]
    expect(opts.some((o) => o.id === 'ruler')).toBe(true)

    // 正常作答并进入第 2 题 cloze（bag）
    ;(page.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
    expect(page.data.answered).toBe(true)
    expect(page.data.correct).toBe(true)

    ;(page.next as () => void)()
    expect(page.data.kind).toBe('cloze')
    expect(page.data.wordId).toBe('bag')
    expect(page.data.answered).toBe(false)
    const countBeforeClozePlay = audioMock.contexts.length

    // 防泄题：填空题作答前绝不播放单词音
    ;(page.play as () => void)()
    expect(audioMock.contexts).toHaveLength(countBeforeClozePlay)

    // 作答揭晓后自动播放 bag 音
    ;(page.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'bag' } } })
    expect(page.data.answered).toBe(true)
    expect(audioMock.contexts).toHaveLength(countBeforeClozePlay + 1)
    const revealCtx = audioMock.contexts.at(-1)!

    // 切到第 3 题 spell：立刻停止上一题揭晓音频，且拼写题作答前禁止播音
    ;(page.next as () => void)()
    expect(revealCtx.stopCount).toBe(1)
    expect(page.data.kind).toBe('spell')
    const countBeforeSpellPlay = audioMock.contexts.length
    ;(page.play as () => void)()
    expect(audioMock.contexts).toHaveLength(countBeforeSpellPlay)

    // 已有卡片与进度完整保留
    const saved = storage['wordrex:progress'] as { cards: Record<string, unknown> }
    expect(Object.keys(saved.cards).sort()).toEqual(['bag', 'ruler'])
  })

  it('repairUnavailableListenStep 强制降级保留已完成步骤且不破坏已作答 pending', () => {
    const words = studyWords(book, dict, 'https://cdn.x')
    const p = {
      ...emptyProgress(),
      session: {
        id: 's1', bookId: 'jh-pep-7a', started: 1000, index: 0, graded: {}, newIds: ['ruler'], reviewIds: [],
        steps: [{ id: 'ruler', kind: 'listen' as const, options: ['ruler', 'bag'] }],
      },
    }
    const settings: StudySettings = { dailyNew: 5, retention: 0.9, spell: true }
    // 音频正常且未强制降级时保持 listen
    expect(repairUnavailableListenStep(p, words, settings, false)).toBe(p)
    // 运行时损坏强制降级
    const degraded = repairUnavailableListenStep(p, words, settings, true)
    expect(degraded.session!.steps[0].kind).toBe('cloze')
  })

  it('WXML 模板契约：无音标词条可展示发音按钮、防剧透与单元列表点击即听', () => {
    const wordWxml = readPage('word/word.wxml')
    expect(wordWxml).toContain('wx:if="{{uk || ukAudio}}"')
    expect(wordWxml).toContain('wx:if="{{us || usAudio}}"')
    expect(wordWxml).toContain('audioError')

    const learnWxml = readPage('learn/learn.wxml')
    expect(learnWxml).toContain('wx:if="{{ipa || hasAudio}}"')
    expect(learnWxml).toContain('audioNotice')
    // 填空题与拼写题题面块内绝不出现 bindtap="play"
    const clozeBlock = learnWxml.split("kind === 'cloze'")[1].split("kind === 'listen'")[0]
    const spellBlock = learnWxml.split("kind === 'spell'")[1].split('options.length')[0]
    expect(clozeBlock).not.toContain('bindtap="play"')
    expect(spellBlock).not.toContain('bindtap="play"')

    const unitWxml = readPage('unit/unit.wxml')
    expect(unitWxml).toContain('catchtap="playAudio"')
  })
})

describe('教材异读音标按语境修正、播放超时保护与更新缓存刷新', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('excuse/graduate/update/content 按教材语境修正音标，同时保留通用词典原对象与正常英美音标差异', () => {
    const excuseEntry = makeEntry('excuse', { uk: '/ɪkˈskjuːs/', us: '/ɪkˈskjuːs/' })
    const gradEntry = makeEntry('graduate', { uk: '/ˈɡrædʒuət/', us: '/ˈɡrædʒuət/' })
    const updateEntry = makeEntry('update', { uk: '/ˌʌpˈdeɪt/', us: '/ˌʌpˈdeɪt/' })
    const contentEntry = makeEntry('content', { uk: '/ˈkɒntent/; /kənˈtent/', us: '/ˈkɑːntent/; /kənˈtent/' })
    const desertEntry = makeEntry('desert', { uk: '/ˈdezət/', us: '/ˈdezɚt/' })
    const colorEntry = makeEntry('color', { uk: '/ˈkʌlə/', us: '/ˈkʌlər/' })
    const correspondEntry = makeEntry('correspond', { uk: '/ˌkɒrəˈspɒnd/', us: '/ˌkɔːrəˈspɑːnd/' })
    const amVerbEntry = makeEntry('am', { uk: '/æm/', us: '' })
    const amAbbrEntry = makeEntry('a.m', { uk: '/ˌeɪ ˈem/', us: '/ˌeɪ ˈem/' })
    const classmateEntry = makeEntry('classmate', { uk: '/ˈklɑːsmeɪt/', us: '/ˈklæsmeɪt/' })
    const concentrateEntry = makeEntry('concentrate', { uk: '/ˈkɒnsntreɪt/', us: '/ˈkɑːnsntreɪt/' })
    const lawyerEntry = makeEntry('lawyer', { uk: '/ˈlɔɪə/', us: '/ˈlɔɪər/' })
    const presentationEntry = makeEntry('presentation', { uk: '/ˌprezənˈteɪʃən/', us: '/ˌprezənˈteɪʃən/' })

    expect(phonetics(makeWord('excuse', 'excuse', '原谅', { ipa: '/ɪkskjuːz/' }), excuseEntry)).toEqual({
      uk: '/ɪkskjuːz/',
      us: '',
    })
    expect(phonetics(makeWord('graduate', 'graduate', '毕业', { ipa: '/ˈɡrædʒueɪt/' }), gradEntry)).toEqual({
      uk: '/ˈɡrædʒueɪt/',
      us: '',
    })
    expect(phonetics(makeWord('update', 'update', '最新消息', { ipa: '/ˈʌpdeɪt/' }), updateEntry)).toEqual({
      uk: '/ˈʌpdeɪt/',
      us: '',
    })
    expect(phonetics(makeWord('content', 'content', '满意', { ipa: '/kənˈtent/' }), contentEntry)).toEqual({
      uk: '/kənˈtent/',
      us: '',
    })
    // sh-wy-b2 上午义 am（/ˌeɪˈem/）与动词词典条目（/æm/）必须按教材语境修正
    expect(phonetics(makeWord('am', 'am', '午前，上午', { ipa: '/ˌeɪˈem/' }), amVerbEntry)).toEqual({
      uk: '/ˌeɪˈem/',
      us: '',
    })
    // jh-pep-7a 动词 am 与 A.M. 缩写各自保持准确
    expect(phonetics(makeWord('am', 'am', '是', { ipa: '/æm/' }), amVerbEntry)).toEqual({
      uk: '/æm/',
      us: '',
    })
    expect(phonetics(makeWord('a.m', 'A.M.', '上午', { kind: 'abbr', ipa: '/eɪem/' }), amAbbrEntry)).toEqual({
      uk: '/ˌeɪ ˈem/',
      us: '/ˌeɪ ˈem/',
    })

    // 通用词典条目本身未被篡改
    expect(excuseEntry.uk).toBe('/ɪkˈskjuːs/')
    expect(gradEntry.uk).toBe('/ˈɡrædʒuət/')
    expect(updateEntry.uk).toBe('/ˌʌpˈdeɪt/')
    expect(amVerbEntry.uk).toBe('/æm/')

    // 正常英美音标差异（含 -eɪt 结尾词、lawyer、带括号可选音节的 presentation）绝不误伤
    expect(phonetics(makeWord('desert', 'desert', '沙漠', { ipa: '/ˈdezət/' }), desertEntry)).toEqual({
      uk: '/ˈdezət/',
      us: '/ˈdezɚt/',
    })
    expect(phonetics(makeWord('color', 'color', '颜色', { ipa: '/kʌlə(r)/' }), colorEntry)).toEqual({
      uk: '/ˈkʌlə/',
      us: '/ˈkʌlər/',
    })
    expect(phonetics(makeWord('correspond', 'correspond', '通信', { ipa: '/ˌkɒrɪˈspɒnd/' }), correspondEntry)).toEqual({
      uk: '/ˌkɒrəˈspɒnd/',
      us: '/ˌkɔːrəˈspɑːnd/',
    })
    expect(phonetics(makeWord('classmate', 'classmate', '同班同学', { ipa: '/klɑːsmeɪt/, /klæsmeɪt/' }), classmateEntry)).toEqual({
      uk: '/ˈklɑːsmeɪt/',
      us: '/ˈklæsmeɪt/',
    })
    expect(phonetics(makeWord('concentrate', 'concentrate', '集中', { ipa: '/ˈkɒns(ə)ntreɪt/' }), concentrateEntry)).toEqual({
      uk: '/ˈkɒnsntreɪt/',
      us: '/ˈkɑːnsntreɪt/',
    })
    expect(phonetics(makeWord('lawyer', 'lawyer', '律师', { ipa: '/ˈlɔːjə/' }), lawyerEntry)).toEqual({
      uk: '/ˈlɔɪə/',
      us: '/ˈlɔɪər/',
    })
    expect(phonetics(makeWord('presentation', 'presentation', '报告', { ipa: '/ˌprez(ə)nˈteɪʃ(ə)n/' }), presentationEntry)).toEqual({
      uk: '/ˌprezənˈteɪʃən/',
      us: '/ˌprezənˈteɪʃən/',
    })
  })

  it('AudioPlayer 长时间无 onPlay/onError 触发最小化超时保护，销毁挂起实例并拦截过期事件；正常 onPlay 则取消超时', () => {
    vi.useFakeTimers()
    const audioMock = makeMockAudioFactory()
    const player = createAudioPlayer(audioMock.factory)
    const states: string[] = []
    const errors: string[] = []

    // 场景 1：挂起请求，永不触发 onPlay/onError -> 超时释放并报错
    player.play('https://hang.invalid/a.mp3', {
      onState: (s) => states.push(s),
      onError: (u) => errors.push(u),
    })
    expect(audioMock.contexts).toHaveLength(1)
    vi.advanceTimersByTime(8000)
    expect(errors).toEqual(['https://hang.invalid/a.mp3'])
    expect(audioMock.contexts[0].stopCount).toBe(1)
    expect(audioMock.contexts[0].destroyCount).toBe(1)
    expect(player.currentSrc()).toBe('')

    // 超时后过期 onPlay / onError / onEnded 均不得污染状态或重复报错
    audioMock.contexts[0].triggerPlay()
    audioMock.contexts[0].triggerError({ errMsg: 'late-err' })
    audioMock.contexts[0].triggerEnded()
    expect(errors).toEqual(['https://hang.invalid/a.mp3'])
    expect(player.currentSrc()).toBe('')

    // 场景 2：正常触发 onPlay 后，即使播放超过 8 秒也不会被误杀
    player.play('https://ok.invalid/long.mp3', {
      onState: (s) => states.push(s),
      onError: (u) => errors.push(u),
    })
    audioMock.contexts[1].triggerPlay()
    vi.advanceTimersByTime(15000)
    expect(errors).toEqual(['https://hang.invalid/a.mp3'])
    expect(audioMock.contexts[1].stopCount).toBe(0)
    expect(player.currentSrc()).toBe('https://ok.invalid/long.mp3')
    player.stop()
  })

  it('学习页听音题网络挂起无回调时，超时自动降级为文字题且迟到回调不串台', async () => {
    vi.useFakeTimers()
    vi.resetModules()
    const audioMock = makeMockAudioFactory()
    const storage: Record<string, unknown> = {
      'wordrex:settings': { bookId: 'jh-pep-7a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true },
      'wordrex:progress': {
        ...emptyProgress(),
        session: {
          id: 's-hang-listen',
          bookId: 'jh-pep-7a',
          started: 1000,
          index: 0,
          graded: {},
          newIds: ['ruler'],
          reviewIds: [],
          steps: [{ id: 'ruler', kind: 'listen', options: ['ruler', 'bag'] }],
        },
      },
    }
    const catalog: Catalog = {
      version: 'hang-v1', dictChunks: 1, stages: [],
    }
    const book: Book = {
      id: 'jh-pep-7a', stage: 'jh', edition: 'pep', editionName: '人教', publisher: '', grade: 7, term: 'a', volume: '七上',
      units: [{ name: 'Unit 1', words: [makeWord('ruler', 'ruler', '尺子'), makeWord('bag', 'bag', '书包')] }],
    }
    const dict: BookDict = {
      ruler: makeEntry('ruler', { m: 2 | 4 }),
      bag: makeEntry('bag', { m: 2 | 4 }),
    }
    let captured: { data: Record<string, unknown>; [k: string]: unknown } | undefined
    const fsFiles = new Map<string, string>()
    ;(globalThis as unknown as { wx: unknown; Page: (d: unknown) => void }).wx = {
      env: { USER_DATA_PATH: '/mock' },
      getStorageSync: (k: string) => (k in storage ? JSON.parse(JSON.stringify(storage[k])) : ''),
      setStorageSync: (k: string, v: unknown) => { storage[k] = JSON.parse(JSON.stringify(v)) },
      setNavigationBarTitle: () => {},
      navigateBack: () => {},
      reLaunch: () => {},
      createInnerAudioContext: audioMock.factory,
      getFileSystemManager: () => ({
        accessSync: () => {},
        mkdirSync: () => {},
        readFileSync: (p: string) => {
          const hit = fsFiles.get(p)
          if (hit === undefined) throw new Error('ENOENT')
          return hit
        },
        writeFileSync: (p: string, d: string) => { fsFiles.set(p, d) },
      }),
      request: ({ url, success, fail }: { url: string; success?: (r: unknown) => void; fail?: (e: unknown) => void }) => {
        if (url.endsWith('/catalog.json')) success?.({ statusCode: 200, data: catalog })
        else if (url.endsWith('/books/jh-pep-7a.json')) success?.({ statusCode: 200, data: book })
        else if (url.endsWith('/books/jh-pep-7a.dict.json')) success?.({ statusCode: 200, data: dict })
        else fail?.({ errMsg: `404 ${url}` })
      },
    }
    ;(globalThis as unknown as { Page: (d: typeof captured) => void }).Page = (d) => { captured = d }

    const learnPath = '../miniprogram/pages/learn/learn'
    await import(learnPath)
    const def = captured!
    const page: Record<string, unknown> & { data: Record<string, unknown>; setData(p: Record<string, unknown>): void } = {
      ...def,
      data: JSON.parse(JSON.stringify(def.data)),
      setData(patch: Record<string, unknown>) { Object.assign(this.data, patch) },
    }
    for (const [k, v] of Object.entries(def)) {
      if (typeof v === 'function') page[k] = (v as (...args: unknown[]) => unknown).bind(page)
    }

    await (page.onLoad as (q: Record<string, string>) => Promise<void>)({})
    expect(page.data.kind).toBe('listen')
    expect(audioMock.contexts).toHaveLength(1)

    // 音频一直无回调 -> 到达超时阈值自动降级为可作答文字题
    vi.advanceTimersByTime(8000)
    expect(page.data.kind).not.toBe('listen')
    expect(page.data.audioNotice).toBe('发音暂不可用，已切换为文字题')
    // 迟到的旧上下文 onPlay/onError 不得再把页面切回 playingAudio=true
    audioMock.contexts[0].triggerPlay()
    expect(page.data.playingAudio).toBe(false)
  })

  it('音频提示词更新后 aid 与 catalog.version 同步变化，DataSource 刷新缓存拿到新音频且保留旧收藏与学习进度', async () => {
    const store = new Map<string, unknown>()
    const cache: Cache = {
      read: <T>(k: string) => store.get(k) as T | undefined,
      write: (k: string, v: unknown) => { store.set(k, JSON.parse(JSON.stringify(v))) },
    }
    const bookmarks = addBookmark([], 'nba')
    const prog = { ...emptyProgress(), cards: { nba: review(undefined, Rating.Good, Date.UTC(2026, 11, 15)) } }

    let currentCatalog: Catalog = { version: '20261215-11111111', dictChunks: 1, stages: [] }
    const currentBook: Book = {
      id: 'jh-pep-7a', stage: 'jh', edition: 'pep', editionName: '人教', publisher: '', grade: 7, term: 'a', volume: '七上',
      units: [{ name: 'Starter Unit 2', words: [makeWord('nba', 'NBA', '全美篮球协会', { kind: 'abbr', req: true })] }],
    }
    let currentDict: BookDict = {
      nba: makeEntry('nba', { w: 'NBA', aid: 'wr-local-nba-old1111111', m: 6 }),
    }
    const fetcher = {
      getJSON: async <T>(url: string): Promise<T> => {
        if (url.endsWith('/catalog.json')) return JSON.parse(JSON.stringify(currentCatalog)) as T
        if (url.endsWith('/books/jh-pep-7a.json')) return JSON.parse(JSON.stringify(currentBook)) as T
        if (url.endsWith('/books/jh-pep-7a.dict.json')) return JSON.parse(JSON.stringify(currentDict)) as T
        throw new Error(`404 ${url}`)
      },
    }

    const ds1 = new DataSource('https://local.invalid/data', fetcher, cache)
    const [b1, d1] = await Promise.all([ds1.book('jh-pep-7a'), ds1.bookDict('jh-pep-7a')])
    expect(studyWords(b1, d1, 'https://local.invalid/media')[0].audio).toBe(
      'https://local.invalid/media/audio/uk/wr-local-nba-old1111111.mp3',
    )

    // 更新 NBA 提示词 -> 新 aid 与新 catalog.version
    currentCatalog = { version: '20261215-22222222', dictChunks: 1, stages: [] }
    currentDict = {
      nba: makeEntry('nba', { w: 'NBA', aid: 'wr-local-nba-new2222222', m: 6 }),
    }
    const ds2 = new DataSource('https://local.invalid/data', fetcher, cache)
    const [b2, d2] = await Promise.all([ds2.book('jh-pep-7a'), ds2.bookDict('jh-pep-7a')])
    expect(studyWords(b2, d2, 'https://local.invalid/media')[0].audio).toBe(
      'https://local.invalid/media/audio/uk/wr-local-nba-new2222222.mp3',
    )
    expect(hasBookmark(bookmarks, 'nba')).toBe(true)
    expect(prog.cards.nba.reps).toBe(1)
  })

  it('phonetics 能识别元音异读同形词（lead/read/wind/tear/bow/live/Polish）并优先展示课本音标', () => {
    const cases: [string, string, string, string][] = [
      ['lead', '/led/', '/liːd/', '/liːd/'],
      ['read', '/red/', '/riːd/', '/riːd/'],
      ['wind', '/waɪnd/', '/wɪnd/', '/wɪnd/'],
      ['tear', '/tɪə(r)/', '/teə/', '/ter/'],
      ['bow', '/baʊ/', '/bəʊ/', '/boʊ/'],
      ['live', '/laɪv/', '/lɪv/', '/lɪv/'],
      ['Polish', '/ˈpəʊlɪʃ/', '/ˈpɒlɪʃ/', '/ˈpɑːlɪʃ/'],
    ]
    for (const [hw, tbIpa, dictUk, dictUs] of cases) {
      const w = makeWord(hw.toLowerCase(), hw, '释义', { ipa: tbIpa })
      const e = makeEntry(hw.toLowerCase(), { uk: dictUk, us: dictUs })
      expect(phonetics(w, e), hw).toEqual({ uk: tbIpa, us: '' })
    }
    // 同读音不误判
    const normal = makeWord('lead', 'lead', '带领', { ipa: '/liːd/' })
    const normalEntry = makeEntry('lead', { uk: '/liːd/', us: '/liːd/' })
    expect(phonetics(normal, normalEntry)).toEqual({ uk: '/liːd/', us: '/liːd/' })
  })
})
