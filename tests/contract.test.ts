// 管线产物（pipeline/out/build）与小程序约定的格式一致：没生成数据时跳过
import { existsSync, readFileSync, readdirSync } from 'fs'
import { join } from 'path'
import { describe, expect, it } from 'vitest'
import { chunkOf } from '../miniprogram/lib/hash'
import { Book, BookDict, Catalog } from '../miniprogram/lib/types'

const BUILD = join(__dirname, '..', 'pipeline', 'out', 'build')
const read = <T>(path: string): T => JSON.parse(readFileSync(join(BUILD, path), 'utf8')) as T

describe.skipIf(!existsSync(join(BUILD, 'catalog.json')))('build 产物', () => {
  const catalog = read<Catalog>('catalog.json')
  const bookIds = catalog.stages.flatMap((s) => s.editions.flatMap((e) => e.books.map((b) => b.id)))

  it('目录里的每本书都有书文件和词典文件，词数对得上', () => {
    for (const s of catalog.stages) {
      for (const e of s.editions) {
        for (const meta of e.books) {
          const book = read<Book>(`books/${meta.id}.json`)
          expect(book.stage).toBe(s.code)
          expect(book.units.reduce((n, u) => n + u.words.length, 0)).toBe(meta.words)
          expect(existsSync(join(BUILD, `books/${meta.id}.dict.json`))).toBe(true)
        }
      }
    }
  })

  it('书里的词在这本书的词典文件里都有词条', () => {
    for (const id of bookIds) {
      const book = read<Book>(`books/${id}.json`)
      const dict = read<BookDict>(`books/${id}.dict.json`)
      const missing = book.units.flatMap((u) => u.words).filter((w) => !dict[w.id])
      expect(missing.map((w) => w.id)).toEqual([])
    }
  })

  it('TypeScript 的哈希能在 Python 写的分块里找到每个词', () => {
    const files = readdirSync(join(BUILD, 'dict'))
    expect(files).toHaveLength(catalog.dictChunks)
    for (const file of files) {
      const chunk = read<BookDict>(`dict/${file}`)
      const n = Number(file.replace('.json', ''))
      for (const id of Object.keys(chunk)) expect(chunkOf(id, catalog.dictChunks)).toBe(n)
    }
  })
})

describe.skipIf(!existsSync(join(BUILD, 'catalog.json')))('用真实课本组一轮题', () => {
  const books = ['ps-pep-3a', 'jh-pep-7a', 'sh-wy-b1']
  for (const id of books) {
    it(id, async () => {
      const { studyWords, buildSession } = await import('../miniprogram/lib/session')
      const { emptyProgress } = await import('../miniprogram/lib/progress')
      const words = studyWords(read<Book>(`books/${id}.json`), read<BookDict>(`books/${id}.dict.json`), 'https://cdn.example')
      expect(words.length).toBeGreaterThan(30)
      const s = buildSession(words, id, emptyProgress(), { dailyNew: 30, retention: 0.9, spell: true }, Date.UTC(2026, 10, 21))
      expect(s.newIds).toHaveLength(30)
      const kinds: Record<string, number> = {}
      for (const step of s.steps) {
        kinds[step.kind] = (kinds[step.kind] || 0) + 1
        if (step.kind === 'intro') continue
        if (step.kind === 'spell') {
          expect(words.find((w) => w.id === step.id)!.hw).toMatch(/^[A-Za-z][A-Za-z' -]*$/)
          continue
        }
        expect(step.options).toContain(step.id)
        expect(new Set(step.options).size).toBe(step.options!.length)
        expect(step.options!.length).toBeGreaterThanOrEqual(2)
      }
      expect(kinds.intro).toBe(30)
      expect((kinds.meaning || 0) + (kinds.cloze || 0)).toBeGreaterThan(15) // 新词主要出选义和填空
      // 例句挖空成功的比例（有例句的词里）
      const withEx = words.filter((w) => w.example)
      expect(withEx.filter((w) => w.cloze).length / withEx.length).toBeGreaterThan(0.8)
    })
  }

  it('全量教材每一册都可生成有效学习队列，且缺图缺音时安全降级不崩溃', async () => {
    const { studyWords, buildSession } = await import('../miniprogram/lib/session')
    const { emptyProgress } = await import('../miniprogram/lib/progress')
    const catalog = read<Catalog>('catalog.json')
    const allBookIds = catalog.stages.flatMap((s) => s.editions.flatMap((e) => e.books.map((b) => b.id)))
    expect(allBookIds.length).toBeGreaterThanOrEqual(3)

    for (const id of allBookIds) {
      const book = read<Book>(`books/${id}.json`)
      const dict = read<BookDict>(`books/${id}.dict.json`)
      expect(book.units.length).toBeGreaterThan(0)
      const words = studyWords(book, dict, 'https://cdn.example')
      expect(words.length, `${id} 无可学词`).toBeGreaterThan(0)
      const s = buildSession(words, id, emptyProgress(), { dailyNew: 10, retention: 0.9, spell: true }, Date.UTC(2026, 10, 21))
      expect(s.steps.length, `${id} 无法组题`).toBeGreaterThan(0)
    }

    // 断网缺图缺音降级验证：无 audio/art 仍可正常构建 StudyWord 与出题会话
    const sampleBook = read<Book>('books/ps-pep-3a.json')
    const sampleDict = read<BookDict>('books/ps-pep-3a.dict.json')
    const strippedBook: Book = {
      ...sampleBook,
      units: sampleBook.units.map((u) => ({
        ...u,
        words: u.words.map((w) => {
          const copy = { ...w }
          delete copy.art
          return copy
        }),
      })),
    }
    const strippedDict: BookDict = Object.fromEntries(
      Object.entries(sampleDict).map(([k, v]) => [k, { ...v, m: 0, aid: undefined }]),
    )
    const offlineWords = studyWords(strippedBook, strippedDict, 'https://cdn.example')
    expect(offlineWords.length).toBeGreaterThan(30)
    expect(offlineWords.every((w) => !w.audio && !w.image)).toBe(true)
    const offlineSession = buildSession(offlineWords, 'ps-pep-3a', emptyProgress(), { dailyNew: 10, retention: 0.9, spell: false }, Date.UTC(2026, 10, 21))
    expect(offlineSession.newIds).toHaveLength(10)
    expect(offlineSession.steps.length).toBeGreaterThan(10)
  })
})

const PUB = join(__dirname, '..', 'pipeline', 'out', 'publish')
const PUB_LOCAL = join(__dirname, '..', 'pipeline', 'out', 'publish-local-preview')

describe.skipIf(!existsSync(join(PUB_LOCAL, 'data', 'catalog.json')))('发布包同册双音、跨单元异读与隔离实测', () => {
  const readPubLocal = <T>(p: string): T => JSON.parse(readFileSync(join(PUB_LOCAL, 'data', p), 'utf8')) as T
  const readPub = <T>(p: string): T => JSON.parse(readFileSync(join(PUB, 'data', p), 'utf8')) as T

  it('jh-wy-7a 的 it/IT、ps-yl-5a 的 us/US 在真实 book+dict+mediaUrl+studyWords 解析为不同且存在的 UK/US MP3', async () => {
    const { studyWords } = await import('../miniprogram/lib/session')
    const { mediaUrl, primaryAudioUrl } = await import('../miniprogram/lib/text')
    const base = 'http://127.0.0.1:8787/media'

    for (const [bid, idA, hwA, idB, hwB] of [
      ['jh-wy-7a', 'it', 'it', 'it_abbr', 'IT'],
      ['ps-yl-5a', 'us', 'us', 'us_abbr', 'US'],
    ] as const) {
      const book = readPubLocal<Book>(`books/${bid}.json`)
      const dict = readPubLocal<BookDict>(`books/${bid}.dict.json`)
      const words = studyWords(book, dict, base)
      const wA = book.units.flatMap((u) => u.words).find((w) => w.id === idA)!
      const wB = book.units.flatMap((u) => u.words).find((w) => w.id === idB)!
      expect(wA.hw).toBe(hwA)
      expect(wB.hw).toBe(hwB)
      const ukA = mediaUrl(base, 'uk', dict[idA], wA)
      const usA = mediaUrl(base, 'us', dict[idA], wA)
      const ukB = mediaUrl(base, 'uk', dict[idB], wB)
      const usB = mediaUrl(base, 'us', dict[idB], wB)
      expect(ukA).toBeTruthy()
      expect(usA).toBeTruthy()
      expect(ukB).toBeTruthy()
      expect(usB).toBeTruthy()
      expect(ukA).not.toBe(ukB)
      expect(usA).not.toBe(usB)
      expect(primaryAudioUrl(base, dict[idA], wA).url).toBe(ukA)
      expect(primaryAudioUrl(base, dict[idB], wB).url).toBe(ukB)
      const swA = words.find((w) => w.id === idA)
      const swB = words.find((w) => w.id === idB)
      if (swA) expect(swA.audio).toBe(ukA)
      if (swB) expect(swB.audio).toBe(ukB)
      for (const url of [ukA, usA, ukB, usB]) {
        const rel = url.replace('http://127.0.0.1:8787/', '')
        expect(existsSync(join(PUB_LOCAL, rel)), `missing ${rel}`).toBe(true)
      }
    }
  })

  it('同册跨单元异读词（jh-yl-9a record、jh-hj-9a survey、jh-yl-9b increase）按单元解析到两套不同音频，常规包隔离本地音', async () => {
    const { mediaUrl } = await import('../miniprogram/lib/text')
    const base = 'http://127.0.0.1:8787/media'

    for (const [bid, wid, unitAtlas, unitLocal] of [
      ['jh-yl-9a', 'record', 'Unit 4', 'Unit 6'],
      ['jh-hj-9a', 'survey', 'Unit 5', 'Unit 7'],
      ['jh-yl-9b', 'increase', 'Unit 4', 'Unit 2'],
    ] as const) {
      const book = readPubLocal<Book>(`books/${bid}.json`)
      const dict = readPubLocal<BookDict>(`books/${bid}.dict.json`)
      const wAtlas = book.units.find((u) => u.name === unitAtlas)!.words.find((w) => w.id === wid)!
      const wLocal = book.units.find((u) => u.name === unitLocal)!.words.find((w) => w.id === wid)!
      const uk1 = mediaUrl(base, 'uk', dict[wid], wAtlas)
      const us1 = mediaUrl(base, 'us', dict[wid], wAtlas)
      const uk2 = mediaUrl(base, 'uk', dict[wid], wLocal)
      const us2 = mediaUrl(base, 'us', dict[wid], wLocal)
      expect(uk1).toBeTruthy()
      expect(us1).toBeTruthy()
      expect(uk2).toBeTruthy()
      expect(us2).toBeTruthy()
      expect(uk1).not.toBe(uk2)
      expect(us1).not.toBe(us2)
      for (const url of [uk1, us1, uk2, us2]) {
        const rel = url.replace('http://127.0.0.1:8787/', '')
        expect(existsSync(join(PUB_LOCAL, rel)), `missing ${rel}`).toBe(true)
      }

      if (existsSync(join(PUB, 'data', `books/${bid}.json`))) {
        const dBook = readPub<Book>(`books/${bid}.json`)
        const dDict = readPub<BookDict>(`books/${bid}.dict.json`)
        const dwAtlas = dBook.units.find((u) => u.name === unitAtlas)!.words.find((w) => w.id === wid)!
        const dwLocal = dBook.units.find((u) => u.name === unitLocal)!.words.find((w) => w.id === wid)!
        expect(mediaUrl(base, 'uk', dDict[wid], dwAtlas)).toContain(`/audio/uk/${wid}.mp3`)
        // 常规可分发包里冲突单元安全降级为空，绝不播错重音也不引用 wr-local-*
        expect(mediaUrl(base, 'uk', dDict[wid], dwLocal)).toBe('')
        expect(mediaUrl(base, 'us', dDict[wid], dwLocal)).toBe('')
      }
    }
  })

  it('常规可分发 publish 目录彻底隔离 wr-local-* 与 LOCAL_PREVIEW_ONLY.txt', () => {
    if (!existsSync(join(PUB, 'data', 'catalog.json'))) return
    expect(existsSync(join(PUB, 'LOCAL_PREVIEW_ONLY.txt'))).toBe(false)
    for (const sub of ['uk', 'us', 'ex']) {
      const dir = join(PUB, 'media', 'audio', sub)
      if (!existsSync(dir)) continue
      const bad = readdirSync(dir).filter((f) => f.startsWith('wr-local-'))
      expect(bad).toEqual([])
    }
  })

  it('全量 146 册发布包所有词次均绑定存在且合规的原创插画，且选义题无空释义与重名选项', async () => {
    if (!existsSync(join(PUB, 'data', 'catalog.json'))) return
    const { distractors, studyWords } = await import('../miniprogram/lib/session')
    const { quizMeaning, wordImageUrl } = await import('../miniprogram/lib/text')
    const cat = readPub<Catalog>('catalog.json')
    const bids = cat.stages.flatMap((s) => s.editions.flatMap((e) => e.books.map((b) => b.id)))
    const artDir = join(PUB, 'media', 'art')
    const artFiles = new Set(readdirSync(artDir))
    const artsByWord = new Map<string, Set<string>>()
    let occ = 0
    for (const bid of bids) {
      const book = readPub<Book>(`books/${bid}.json`)
      const dict = readPub<BookDict>(`books/${bid}.dict.json`)
      for (const u of book.units) {
        for (const w of u.words) {
          occ++
          const url = wordImageUrl('https://cdn.example', w)
          expect(url, `${bid} ${u.name} ${w.id} 缺少有效原创插画`).toBeTruthy()
          expect(artFiles.has(`${w.art}.webp`), `missing ${w.art}.webp`).toBe(true)
          expect(quizMeaning(w, dict[w.id]).trim(), `${bid} ${u.name} ${w.id} 空 quizMeaning`).toBeTruthy()
          if (!artsByWord.has(w.id)) artsByWord.set(w.id, new Set())
          artsByWord.get(w.id)!.add(w.art!)
        }
      }
      const reqW = studyWords(book, dict, 'https://cdn.example')
      const byId = new Map(reqW.map((x) => [x.id, x]))
      for (let i = 0; i < reqW.length; i += Math.max(1, Math.floor(reqW.length / 10))) {
        const opts = distractors(reqW, reqW[i], 'meaning', 20261217 + i)
        const labels = opts.map((id) => byId.get(id)!.quizMeaning || byId.get(id)!.meaning)
        expect(new Set(labels).size, `${bid} ${reqW[i].id} 选义选项重复`).toBe(labels.length)
      }
    }
    expect(bids.length).toBe(146)
    expect(occ).toBe(31851)
    expect(artFiles.size).toBe(7115)
    const multiArtIds = [...artsByWord.values()].filter((s) => s.size > 1).length
    expect(multiArtIds).toBeGreaterThanOrEqual(580)
  })
})
