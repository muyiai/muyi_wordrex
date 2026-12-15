import { readFileSync } from 'fs'
import { join } from 'path'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createAudioPlayer } from '../miniprogram/lib/audio'
import { emptyProgress } from '../miniprogram/lib/progress'
import {
  distractors, quizKind, repairUnavailableListenStep, StudySettings, studyWords,
} from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'
import { primaryAudioUrl } from '../miniprogram/lib/text'
import { Book, BookDict, BookWord, Catalog, Entry } from '../miniprogram/lib/types'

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
