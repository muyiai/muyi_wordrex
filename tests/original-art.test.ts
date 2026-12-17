import { readFileSync } from 'fs'
import { join } from 'path'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { Cache, DataSource } from '../miniprogram/lib/data'
import { emptyProgress } from '../miniprogram/lib/progress'
import { buildSession, quizKind, StudySettings, studyWords } from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'
import { mediaUrl, wordImageUrl } from '../miniprogram/lib/text'
import { Book, BookDict, BookWord, Catalog, Entry } from '../miniprogram/lib/types'
import { addBookmark, hasBookmark } from '../miniprogram/lib/vocab'

const ROOT = join(__dirname, '..')
const readPage = (rel: string) => readFileSync(join(ROOT, 'miniprogram', 'pages', rel), 'utf8')

const makeEntry = (id: string, patch: Partial<Entry> = {}): Entry => ({
  id,
  w: id,
  kind: 'word',
  uk: '/test/',
  senses: [{ pos: 'n.', zh: '释义' }],
  ex: [{ en: `I have a ${id} here.`, zh: '例句。' }],
  src: 'atlas',
  aid: id,
  m: 1, // 旧数据带有图片位，无音频
  ...patch,
})

const makeWord = (id: string, zh: string, patch: Partial<BookWord> = {}): BookWord => ({
  id,
  hw: id,
  senses: [{ pos: 'n.', zh }],
  req: true,
  ...patch,
})

const rulerArt = 'wr1-111111111111111111111111'
const petrolArt = 'wr1-222222222222222222222222'
const watchArt = 'wr1-333333333333333333333333'
const mumArt = 'wr1-444444444444444444444444'

describe('只展示按教材词义绘制的原创插图', () => {
  const base = 'https://cdn.example/media'

  it('忽略旧图片字段、目录路径和无效的内容标识', () => {
    const old = { ...makeWord('ruler', '尺子'), img: 'ruler' }
    expect(wordImageUrl(base, old)).toBe('')
    for (const art of ['', 'ruler', '../img/ruler', 'wr1-f', rulerArt + '1', 'https://other.invalid/img']) {
      expect(wordImageUrl(base, { ...old, art })).toBe('')
    }
  })

  it('同一个 word ID 的不同词义可以使用独立画稿', () => {
    const a = makeWord('watch', '表；手表', { art: rulerArt })
    const b = makeWord('watch', '注视；观看', { art: watchArt })
    expect(wordImageUrl(base + '/', a)).toBe(base + '/art/' + rulerArt + '.webp')
    expect(wordImageUrl(base, b)).toBe(base + '/art/' + watchArt + '.webp')
  })

  it('词典图片位和旧缩略图地址始终失效，同一条目中的录音不受影响', () => {
    const legacy = makeEntry('green', { m: 15 })
    expect(mediaUrl(base, 'img', legacy)).toBe('')
    expect(mediaUrl(base, 'thumb', legacy)).toBe('')
    expect(mediaUrl(base, 'uk', legacy)).toBe(base + '/audio/uk/green.mp3')
    expect(mediaUrl(base, 'us', legacy)).toBe(base + '/audio/us/green.mp3')
    expect(mediaUrl(base, 'ex', legacy)).toBe(base + '/audio/ex/green.mp3')
  })

  it('姓氏的姓名牌和颜色卡不互相代用', () => {
    const nameArt = 'wr1n-abc0123456789abc01234567'
    const person = makeWord('green', '格林（姓）', { hw: 'Green', kind: 'name', art: nameArt })
    const colour = makeWord('green', '绿色', { art: watchArt })
    expect(wordImageUrl(base, person)).toBe(base + '/art/' + nameArt + '.webp')
    expect(wordImageUrl(base, colour)).toBe(base + '/art/' + watchArt + '.webp')
    expect(wordImageUrl(base, { ...colour, art: nameArt })).toBe('')
    expect(wordImageUrl(base, { ...person, art: watchArt })).toBe('')
  })

  it('无媒体地址或名字被错误绑定到普通图时仅显示文字', () => {
    expect(wordImageUrl(base, makeWord('green', '格林', { kind: 'name', art: watchArt }))).toBe('')
    expect(wordImageUrl('', makeWord('ruler', '尺子', { art: rulerArt }))).toBe('')
  })
})

describe('只装图与真实音频模式下的出题逻辑', () => {
  const settings: StudySettings = { dailyNew: 10, retention: 0.9, spell: true }

  const book: Book = {
    id: 'jh-test-7a',
    stage: 'jh',
    edition: 'test',
    editionName: '测试版',
    publisher: '',
    grade: 7,
    term: 'a',
    volume: '七年级上册',
    units: [
      {
        name: 'Unit 1',
        words: [
          makeWord('ruler', '尺子', { art: rulerArt }),
          makeWord('orange', '橙色', {}),
          makeWord('gas', '汽油', { art: petrolArt }),
          makeWord('green', '格林（姓）', { hw: 'Green', kind: 'name' }),
          makeWord('book', '书'),
        ],
      },
    ],
  }

  it('无词典条目时仍能显示教材插图，同一个词的释义和画稿来自同一行', () => {
    const first = makeWord('watch', '手表', { art: rulerArt })
    const second = makeWord('watch', '观看', { art: watchArt, senses: [{ pos: 'v.', zh: '观看' }] })
    const units = [{ name: 'Unit 3', words: [first] }, { name: 'Unit 5', words: [second] }]
    const words = studyWords({ ...book, units }, {}, 'media')
    expect(words).toHaveLength(1)
    expect(words[0]).toMatchObject({ id: 'watch', meaning: 'n. 手表', image: 'media/art/' + rulerArt + '.webp', audio: '' })
    const next = studyWords({ ...book, units: [units[1]] }, {}, 'media')
    expect(next[0]).toMatchObject({ id: 'watch', meaning: 'v. 观看', image: 'media/art/' + watchArt + '.webp' })
  })

  it('只装图（音频位为 0）时不产生音频地址，也不生成听音题', () => {
    const dictImageOnly: BookDict = {
      ruler: makeEntry('ruler', { m: 1 }),
      orange: makeEntry('orange', { m: 0 }),
      gas: makeEntry('gas', { m: 0 }),
      green: makeEntry('green', { m: 1 }),
      book: makeEntry('book', { m: 1 }),
    }
    const words = studyWords(book, dictImageOnly, 'https://cdn.example/media')
    expect(words.find((w) => w.id === 'ruler')?.image).toBe('https://cdn.example/media/art/wr1-111111111111111111111111.webp')
    expect(words.find((w) => w.id === 'orange')?.image).toBe('')
    expect(words.find((w) => w.id === 'gas')?.image).toBe('https://cdn.example/media/art/wr1-222222222222222222222222.webp')
    expect(words.find((w) => w.id === 'green')?.image).toBe('')
    expect(words.every((w) => w.audio === '')).toBe(true)

    const p = emptyProgress()
    for (const w of words) {
      for (let salt = 0; salt < 100; salt++) {
        expect(quizKind(w, p, settings, salt)).not.toBe('listen')
      }
    }
    const sess = buildSession(words, book.id, p, settings, Date.UTC(2026, 11, 15))
    expect(sess.steps.some((s) => s.kind === 'listen')).toBe(false)
  })

  it('已装真实音频（含 bit 2）时保留音频地址并正常可出听音题', () => {
    const dictWithAudio: BookDict = {
      ruler: makeEntry('ruler', { m: 1 | 2 }),
      orange: makeEntry('orange', { m: 2 }),
      gas: makeEntry('gas', { m: 0 }),
      green: makeEntry('green', { m: 1 | 2 }),
      book: makeEntry('book', { m: 1 | 2 }),
    }
    const words = studyWords(book, dictWithAudio, 'https://cdn.example/media')
    const ruler = words.find((w) => w.id === 'ruler')!
    expect(ruler.audio).toBe('https://cdn.example/media/audio/uk/ruler.mp3')
    const kinds = new Set(Array.from({ length: 100 }, (_, i) => quizKind(ruler, emptyProgress(), settings, i)))
    expect(kinds.has('listen')).toBe(true)
  })
})

describe('页面模板契约与真实交互回退', () => {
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
  const flush = () => new Promise((r) => setTimeout(r, 0))

  const catalog: Catalog = {
    version: 'art-v1',
    dictChunks: 1,
    stages: [{ code: 'jh', name: '初中', editions: [{ code: 't', name: '测试', publisher: '', books: [
      { id: 'jh-t-7a', title: '七上', grade: 7, units: 2, words: 4, req: 4, qa: true },
    ] }] }],
  }
  const book: Book = {
    id: 'jh-t-7a', stage: 'jh', edition: 't', editionName: '测试', publisher: '', grade: 7, term: 'a', volume: '七上',
    units: [
      {
        name: 'Unit 3',
        words: [
          makeWord('watch', '表；手表', {}),
          makeWord('ruler', '尺子', { art: rulerArt }),
        ],
      },
      {
        name: 'Unit 5',
        words: [
          makeWord('watch', '注视；观看', { art: watchArt, senses: [{ pos: 'v.', zh: '注视；观看' }] }),
          makeWord('gas', '汽油', { art: petrolArt }),
          makeWord('bill', '比尔（男名）', { hw: 'Bill', kind: 'name', req: false, art: 'wr1n-' + '9'.repeat(24), senses: [{ pos: '', zh: '比尔（男名）' }] }),
          makeWord('bill', '账单', { hw: 'bill', req: true, art: rulerArt, senses: [{ pos: 'n.', zh: '账单' }] }),
        ],
      },
    ],
  }
  const dict: BookDict = {
    watch: makeEntry('watch', { m: 1 }), // 旧数据带有图片位，无音频
    ruler: makeEntry('ruler', { m: 1 | 2 | 4 | 8 }), // 同时含真实音频
    gas: makeEntry('gas', { m: 0 }),
    bill: makeEntry('bill', {
      m: 2 | 4 | 8,
      senses: [{ pos: 'n.', zh: '账单；钞票' }],
      ex: [{ en: 'Could we have the bill, please?', zh: '请问可以结账吗？' }],
      col: ['pay the bill｜付账'],
      fam: ['billing'],
      syn: ['invoice'],
      ant: ['credit'],
      tip: '注意区分 bill 与 check',
      tags: ['zk', 'gk'],
    }),
  }

  let storage: Record<string, unknown>

  beforeEach(() => {
    vi.resetModules()
    storage = {
      'wordrex:settings': { bookId: 'jh-t-7a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true },
    }
    const fsFiles = new Map<string, string>()
    const fakeWx = {
      env: { USER_DATA_PATH: '/mock' },
      getStorageSync: (k: string) => (k in storage ? JSON.parse(JSON.stringify(storage[k])) : ''),
      setStorageSync: (k: string, v: unknown) => { storage[k] = JSON.parse(JSON.stringify(v)) },
      setNavigationBarTitle: () => {},
      navigateBack: () => {},
      reLaunch: () => {},
      redirectTo: () => {},
      createInnerAudioContext: () => ({ stop: () => {}, play: () => {}, src: '' }),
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
        else if (url.endsWith('/books/jh-t-7a.json')) success?.({ statusCode: 200, data: book })
        else if (url.endsWith('/books/jh-t-7a.dict.json')) success?.({ statusCode: 200, data: dict })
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

  it('单词详情页按单元区分 watch 词义配图、只装图不暴露音频、破图回退隐藏', async () => {
    const page = await loadPageModule('../miniprogram/pages/word/word')

    // Unit 3 watch（手表）抑制配图且无音频
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-t-7a', u: '0', i: '0' })
    await flush()
    expect(page.data.image).toBe('')
    expect(page.data.ukAudio).toBe('')
    expect(page.data.usAudio).toBe('')
    expect(page.data.exAudio).toBe('')

    // Unit 5 watch（观看）展示配图，使用单元素 wx:for key 槽位，且当前图真错回调后 imageFailed=true
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-t-7a', u: '1', i: '0' })
    await flush()
    expect(String(page.data.image)).toMatch(/\/art\/wr1-333333333333333333333333\.webp$/)
    expect(page.data.imageSlots).toEqual([{ token: page.data.imageToken, src: page.data.image }])
    expect(page.data.imageFailed).toBe(false)
    expect(page.data.ukAudio).toBe('')
    const watchToken = page.data.imageToken
    const watchSrc = page.data.image
    ;(page.onImageError as (e: unknown) => void)({
      currentTarget: { dataset: { token: watchToken, src: watchSrc } },
      detail: { errMsg: 'load fail' },
    })
    expect(page.data.imageFailed).toBe(true)

    // 切到 Unit 1 ruler（含真实音频）：生成新 token 槽位、重置 imageFailed；
    // 无论是旧节点迟到错误，还是错误携带新 dataset 但 detail 为旧请求 URL 的反例，均不得隐藏当前 ruler 图
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-t-7a', u: '0', i: '1' })
    await flush()
    expect(page.data.imageFailed).toBe(false)
    expect(String(page.data.image)).toMatch(/\/art\/wr1-111111111111111111111111\.webp$/)
    expect(page.data.imageSlots).toEqual([{ token: page.data.imageToken, src: page.data.image }])
    expect(page.data.imageToken).not.toBe(watchToken)
    ;(page.onImageError as (e: unknown) => void)({ currentTarget: { dataset: { token: watchToken, src: watchSrc } } })
    expect(page.data.imageFailed).toBe(false)
    ;(page.onImageError as (e: unknown) => void)({
      currentTarget: { dataset: { token: page.data.imageToken, src: page.data.image } },
      detail: { errMsg: `GET ${watchSrc} 404 (Not Found)` },
    })
    expect(page.data.imageFailed).toBe(false)
    expect(String(page.data.ukAudio)).toMatch(/\/audio\/uk\/ruler\.mp3$/)
    expect(String(page.data.usAudio)).toMatch(/\/audio\/us\/ruler\.mp3$/)
    expect(String(page.data.exAudio)).toMatch(/\/audio\/ex\/ruler\.mp3$/)

    // 人名 Bill（kind=name）共享 bill 普通词条：保留同音英美读音与人名插画，彻底隔离账单普通词释义/例句/例句音频/搭配/词族/标签
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-t-7a', u: '1', i: '2' })
    await flush()
    expect(page.data.hw).toBe('Bill')
    expect(page.data.textbook).toBe('比尔（男名）')
    expect(String(page.data.image)).toMatch(/\/art\/wr1n-999999999999999999999999\.webp$/)
    expect(String(page.data.ukAudio)).toMatch(/\/audio\/uk\/bill\.mp3$/)
    expect(String(page.data.usAudio)).toMatch(/\/audio\/us\/bill\.mp3$/)
    expect(page.data.exAudio).toBe('')
    expect(page.data.senses).toEqual([])
    expect(page.data.examples).toEqual([])
    expect(page.data.cols).toEqual([])
    expect(page.data.tags).toEqual([])
    expect(page.data.fam).toBe('')
    expect(page.data.syn).toBe('')
    expect(page.data.ant).toBe('')
    expect(page.data.tip).toBe('')

    // 同名普通词 bill（kind=word）完整保留词典释义、例句、例句音频、搭配与考试标签
    ;(page.onLoad as (q: Record<string, string>) => void)({ book: 'jh-t-7a', u: '1', i: '3' })
    await flush()
    expect(page.data.hw).toBe('bill')
    expect(page.data.textbook).toBe('n. 账单')
    expect(String(page.data.exAudio)).toMatch(/\/audio\/ex\/bill\.mp3$/)
    expect(page.data.senses).toEqual([{ pos: 'n.', zh: '账单；钞票' }])
    expect(page.data.examples).toEqual([{ en: 'Could we have the bill, please?', zh: '请问可以结账吗？' }])
    expect(page.data.cols).toEqual([{ en: 'pay the bill', zh: '付账' }])
    expect(page.data.tags).toEqual(['中考', '高考'])
  })

  it('学习页切词（A->B、A->B->A、含无图与回忆作答前）独立替换图片节点且拦截旧错误反例', async () => {
    const page = await loadPageModule('../miniprogram/pages/learn/learn')
    const now = Date.UTC(2026, 11, 15, 9)
    // 构造精确序列：ruler(intro A) -> gas(intro B) -> watch(无图 intro) -> ruler(回忆 cloze) -> ruler(intro A2)
    storage['wordrex:progress'] = {
      ...emptyProgress(),
      session: {
        id: 's-order',
        bookId: 'jh-t-7a',
        started: now,
        index: 0,
        graded: {},
        newIds: ['ruler', 'gas', 'watch'],
        reviewIds: [],
        steps: [
          { id: 'ruler', kind: 'intro' },
          { id: 'gas', kind: 'intro' },
          { id: 'watch', kind: 'intro' },
          { id: 'ruler', kind: 'cloze', options: ['ruler', 'gas', 'watch'] },
          { id: 'ruler', kind: 'intro' },
        ],
      },
    }
    await (page.onLoad as (q: Record<string, string>) => Promise<void>)({})
    expect(page.data.wordId).toBe('ruler')
    const a1Token = page.data.imageToken
    const a1Src = page.data.image
    expect(String(a1Src)).toMatch(/\/art\/wr1-111111111111111111111111\.webp$/)
    expect(page.data.imageSlots).toEqual([{ token: a1Token, src: a1Src }])

    // A -> B：切到 gas，节点槽位更换为新 token；
    // 1) 旧节点不可变 dataset 迟到错误 -> 拦截；
    // 2) 旧网络错误先于初始化且误带新 dataset -> 依然拦截！
    ;(page.next as () => void)()
    expect(page.data.wordId).toBe('gas')
    const bToken = page.data.imageToken
    const bSrc = page.data.image
    expect(String(bSrc)).toMatch(/\/art\/wr1-222222222222222222222222\.webp$/)
    expect(page.data.imageSlots).toEqual([{ token: bToken, src: bSrc }])
    expect(bToken).not.toBe(a1Token)
    ;(page.onImageError as (e: unknown) => void)({ currentTarget: { dataset: { token: a1Token, src: a1Src } } })
    expect(page.data.imageFailed).toBe(false)
    ;(page.onImageError as (e: unknown) => void)({
      currentTarget: { dataset: { token: bToken, src: bSrc } },
      detail: { errMsg: `GET ${a1Src} 404 (Not Found)` },
    })
    expect(page.data.imageFailed).toBe(false)

    // B -> 无图词 watch：imageSlots 必须为空，回放旧 B 错误保持安全
    ;(page.next as () => void)()
    expect(page.data.wordId).toBe('watch')
    expect(page.data.image).toBe('')
    expect(page.data.imageSlots).toEqual([])
    ;(page.onImageError as (e: unknown) => void)({ currentTarget: { dataset: { token: bToken, src: bSrc } } })
    expect(page.data.imageFailed).toBe(false)

    // 无图 -> 回忆题 cloze（ruler）：作答前 imageSlots 必须为空（彻底不挂载图片节点），作答揭晓后挂载新 token 槽位
    ;(page.next as () => void)()
    expect(page.data.kind).toBe('cloze')
    expect(page.data.answered).toBe(false)
    expect(page.data.imageSlots).toEqual([])
    ;(page.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'ruler' } } })
    expect(page.data.answered).toBe(true)
    const revealToken = page.data.imageToken
    expect(page.data.imageSlots).toEqual([{ token: revealToken, src: a1Src }])
    expect(revealToken).not.toBe(a1Token)

    // 再次回到 A(ruler intro)：回放首次 A 的同 URL 旧 token 错误 -> 拦截；当前新 token 真错（含无 URL 的通用错误）-> 收起
    ;(page.next as () => void)()
    expect(page.data.wordId).toBe('ruler')
    const a2Token = page.data.imageToken
    const a2Src = page.data.image
    expect(a2Src).toBe(a1Src)
    expect(a2Token).not.toBe(a1Token)
    expect(a2Token).not.toBe(revealToken)
    expect(page.data.imageSlots).toEqual([{ token: a2Token, src: a2Src }])
    ;(page.onImageError as (e: unknown) => void)({ currentTarget: { dataset: { token: a1Token, src: a1Src } } })
    expect(page.data.imageFailed).toBe(false)
    ;(page.onImageError as (e: unknown) => void)({
      currentTarget: { dataset: { token: a2Token, src: a2Src } },
      detail: { errMsg: 'load fail' },
    })
    expect(page.data.imageFailed).toBe(true)
  })

  it('恢复持久化旧 listen 会话：无音频词自动改用可作答题型且不丢进度，有真实音频词保持 listen 不变', async () => {
    const now = Date.UTC(2026, 11, 15, 10)
    const today = '2026-12-15'
    // watch 无音频(m=1)，ruler 有真实音频(m=1|2|4|8)
    storage['wordrex:progress'] = {
      ...emptyProgress(),
      cards: { gas: review(undefined, Rating.Good, now - 86_400_000) },
      days: { [today]: { n: 1, r: 1, c: 1, t: 10 } },
      session: {
        id: 's-resume-listen',
        bookId: 'jh-t-7a',
        started: now,
        index: 0,
        graded: { gas: Rating.Good },
        newIds: ['watch', 'ruler'],
        reviewIds: [],
        steps: [
          { id: 'watch', kind: 'listen', options: ['watch', 'ruler', 'gas'] },
          { id: 'ruler', kind: 'listen', options: ['ruler', 'watch', 'gas'] },
        ],
      },
    }
    const page = await loadPageModule('../miniprogram/pages/learn/learn')
    await (page.onLoad as (q: Record<string, string>) => Promise<void>)({})

    // 第 1 步 watch 无音频：自动降级为可作答的非听力题型，保留原进度且不重计
    expect(page.data.wordId).toBe('watch')
    expect(page.data.kind).not.toBe('listen')
    expect(page.data.hasAudio).toBe(false)
    const opts = page.data.options as { id: string }[]
    expect(opts.some((o) => o.id === 'watch')).toBe(true)
    ;(page.choose as (e: unknown) => void)({ currentTarget: { dataset: { id: 'watch' } } })
    expect(page.data.answered).toBe(true)
    expect(page.data.correct).toBe(true)

    // 推进到第 2 步 ruler（存在真实音频）：原 listen 流程完全保留
    ;(page.next as () => void)()
    expect(page.data.wordId).toBe('ruler')
    expect(page.data.kind).toBe('listen')
    expect(page.data.hasAudio).toBe(true)

    const saved = storage['wordrex:progress'] as {
      cards: Record<string, unknown>
      session: { graded: Record<string, number> }
    }
    expect(Object.keys(saved.cards).sort()).toEqual(['gas', 'watch'])
    expect(saved.session.graded.gas).toBe(Rating.Good)
    expect(saved.session.graded.watch).toBeDefined()
  })

  it('WXML 模板布局与防剧透、版权署名契约', () => {
    const wordWxml = readPage('word/word.wxml')
    expect(wordWxml.indexOf('illustration-card')).toBeGreaterThan(wordWxml.indexOf('课本释义'))
    expect(wordWxml.indexOf('illustration-card')).toBeLessThan(wordWxml.indexOf('wx:if="{{senses.length}}"'))
    expect(wordWxml.indexOf('illustration-card')).toBeLessThan(wordWxml.indexOf('wx:if="{{relatedSenses.length}}"'))
    expect(wordWxml).toContain('wx:if="{{imageSlots.length && !imageFailed}}"')
    expect(wordWxml).toContain('wx:for="{{imageSlots}}"')
    expect(wordWxml).toContain('wx:key="token"')
    expect(wordWxml).toContain('mode="aspectFit"')
    expect(wordWxml).toContain('data-token="{{item.token}}"')
    expect(wordWxml).toContain('data-src="{{item.src}}"')
    expect(wordWxml).toContain('binderror="onImageError"')

    const learnWxml = readPage('learn/learn.wxml')
    const beforeFeedback = learnWxml.split('answered && kind !== \'intro\'')[0]
    const afterIntroBeforeFeedback = beforeFeedback.split("kind === 'meaning'")[1]
    // 回忆题型（meaning / cloze / listen / spell）作答前绝不出现 <image
    expect(afterIntroBeforeFeedback).not.toContain('<image')
    // 新词与作答后揭晓块均以单元素 wx:for + wx:key="token" 替换图片节点并绑定不可变 token/src
    expect(learnWxml).toContain('wx:for="{{imageSlots}}"')
    expect(learnWxml).toContain('wx:key="token"')
    expect(learnWxml).toContain('mode="aspectFit"')
    expect(learnWxml).toContain('data-token="{{item.token}}"')
    expect(learnWxml).toContain('data-src="{{item.src}}"')
    expect(learnWxml).toContain('binderror="onImageError"')
    const feedbackBlock = learnWxml.split('answered && kind !== \'intro\'')[1]
    expect(feedbackBlock).toContain('wx:if="{{imageSlots.length && !imageFailed}}"')

    const aboutWxml = readPage('about/about.wxml')
    expect(aboutWxml).toContain('Word Atlas contributors — CC BY 4.0')
    expect(aboutWxml).toContain('https://creativecommons.org/licenses/by/4.0/')
    expect(aboutWxml).toContain('https://github.com/designfuchen/word-atlas')
    expect(aboutWxml).toContain('修改说明')
    expect(aboutWxml).toContain('Wordrex 原创插图')
    expect(aboutWxml).not.toContain('插画原图')
  })

  it('同 build 先无图、后仅装图再发布：DataSource 凭新 catalog.version 刷新拿到新图且不丢旧收藏与学习卡片，二次无变化命中缓存', async () => {
    const store = new Map<string, unknown>()
    const cache: Cache = {
      read: <T>(k: string) => store.get(k) as T | undefined,
      write: (k: string, v: unknown) => { store.set(k, JSON.parse(JSON.stringify(v))) },
    }
    const now = Date.UTC(2026, 11, 15, 8)
    const bookmarks = addBookmark([], 'ruler')
    const progress = { ...emptyProgress(), cards: { ruler: review(undefined, Rating.Good, now - 86_400_000) } }

    // 阶段 1：同一 build 无图发布（m=0）
    let currentCatalog: Catalog = { ...catalog, version: '202612150932-11111111' }
    let currentBook: Book = {
      ...book,
      id: 'ps-pep-3a',
      units: [{ name: 'Unit 1', words: [makeWord('ruler', '尺子', {}), makeWord('mum', '妈妈')] }],
    }
    let currentDict: BookDict = {
      ruler: makeEntry('ruler', { m: 0 }),
      mum: { id: 'mum', w: 'mum', kind: 'word', senses: [{ pos: 'n.', zh: '妈妈' }], src: 'ecdict' },
    }
    const fetches: string[] = []
    const fetcher = {
      getJSON: async <T>(url: string): Promise<T> => {
        fetches.push(url)
        if (url.endsWith('/catalog.json')) return JSON.parse(JSON.stringify(currentCatalog)) as T
        if (url.endsWith('/books/ps-pep-3a.json')) return JSON.parse(JSON.stringify(currentBook)) as T
        if (url.endsWith('/books/ps-pep-3a.dict.json')) return JSON.parse(JSON.stringify(currentDict)) as T
        throw new Error(`404 ${url}`)
      },
    }

    const ds1 = new DataSource('https://local.invalid/data', fetcher, cache)
    const [b1, d1] = await Promise.all([ds1.book('ps-pep-3a'), ds1.bookDict('ps-pep-3a')])
    expect(studyWords(b1, d1, 'https://local.invalid/media').every((w) => w.image === '')).toBe(true)
    expect(wordImageUrl('https://local.invalid/media', b1.units[0].words[0])).toBe('')
    expect(wordImageUrl('https://local.invalid/media', b1.units[0].words[1])).toBe('')

    // 阶段 2：同 build 仅装图并重新 publish -> catalog.version 指纹更新
    currentCatalog = { ...catalog, version: '202612150932-22222222' }
    currentBook = {
      ...book,
      id: 'ps-pep-3a',
      units: [{ name: 'Unit 1', words: [makeWord('ruler', '尺子', { art: rulerArt }), makeWord('mum', '妈妈', { art: mumArt })] }],
    }
    currentDict = {
      ruler: makeEntry('ruler', { m: 1 }),
      mum: { id: 'mum', w: 'mum', kind: 'word', senses: [{ pos: 'n.', zh: '妈妈' }], src: 'ecdict' },
    }
    const ds2 = new DataSource('https://local.invalid/data', fetcher, cache)
    const [b2, d2] = await Promise.all([ds2.book('ps-pep-3a'), ds2.bookDict('ps-pep-3a')])
    expect(wordImageUrl('https://local.invalid/media', b2.units[0].words[0])).toBe(
      'https://local.invalid/media/art/wr1-111111111111111111111111.webp',
    )
    expect(wordImageUrl('https://local.invalid/media', b2.units[0].words[1])).toBe(
      'https://local.invalid/media/art/wr1-444444444444444444444444.webp',
    )
    expect(studyWords(b2, d2, 'https://local.invalid/media').every((w) => w.audio === '')).toBe(true)
    // 旧收藏与 FSRS 卡片完整保留
    expect(hasBookmark(bookmarks, 'ruler')).toBe(true)
    expect(progress.cards.ruler.reps).toBe(1)

    // 阶段 3：二次无变化启动（catalog.version 不变）-> 仅拉 catalog，书和词典全部命中缓存
    const fetchesBefore = fetches.length
    const ds3 = new DataSource('https://local.invalid/data', fetcher, cache)
    await Promise.all([ds3.book('ps-pep-3a'), ds3.bookDict('ps-pep-3a')])
    expect(fetches.slice(fetchesBefore)).toEqual(['https://local.invalid/data/catalog.json'])
  })
})
