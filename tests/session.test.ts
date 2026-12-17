import { describe, expect, it } from 'vitest'
import { Cache, DataSource } from '../miniprogram/lib/data'
import { emptyProgress, Progress, sanitizeProgress, streak } from '../miniprogram/lib/progress'
import {
  advance, allStudyWords, answer, buildSession, buildWordSetSession, clozeOf, distractors, dueIds, gradeFor, nextNew, quizKind, sessionStats,
  StudySettings, StudyWord, studyWords, todayPlan,
} from '../miniprogram/lib/session'
import { CardState, Grade, Rating, review } from '../miniprogram/lib/srs'
import { Book, BookDict, BookWord } from '../miniprogram/lib/types'

const NOW = Date.UTC(2026, 10, 21, 8)
const S: StudySettings = { dailyNew: 10, retention: 0.9, spell: true }

const bw = (id: string, zh: string, patch: Partial<BookWord> = {}): BookWord => ({
  id, hw: id.replace(/_/g, ' '), senses: [{ pos: 'n.', zh }], req: true, ...patch,
})

const book: Book = {
  id: 'ps-test-3a', stage: 'ps', edition: 'test', editionName: '测试版', publisher: '', grade: 3, term: 'a', volume: '三年级上册',
  units: [
    { name: 'Unit 1', words: [bw('ruler', '尺子'), bw('pencil', '铅笔'), bw('eraser', '橡皮'), bw('crayon', '蜡笔'),
      bw('bag', '包'), bw('pen', '钢笔'), bw('Gina', '吉娜（女名）', { req: false, kind: 'name' })] },
    { name: 'Unit 2', words: [bw('red', '红色'), bw('green', '绿色'), bw('pencil_box', '铅笔盒', { kind: 'phrase' }),
      bw('blue', '蓝色'), bw('ruler', '尺子')] },
  ],
}

const dict: BookDict = {
  ruler: { id: 'ruler', w: 'ruler', kind: 'word', senses: [{ pos: 'n.', zh: '尺子' }], src: 'gen', aid: 'tw-ruler', m: 1 | 2,
    ex: [{ en: 'I have a long ruler.', zh: '我有一把长尺子。' }, { en: 'x', zh: 'y' }] },
  pencil_box: { id: 'pencil_box', w: 'pencil box', kind: 'phrase', senses: [{ pos: 'phr.', zh: '铅笔盒' }], src: 'gen',
    ex: [{ en: 'My pencil box is blue.', zh: '我的铅笔盒是蓝色的。' }] },
}

const words = studyWords(book, dict, 'https://cdn.example/atlas')

describe('studyWords', () => {
  it('按单元顺序、只要要求掌握的词、去重', () => {
    expect(words.map((w) => w.id)).toEqual(['ruler', 'pencil', 'eraser', 'crayon', 'bag', 'pen', 'red', 'green', 'pencil_box', 'blue'])
    expect(words[0].unit).toBe(0)
    expect(words[6].unit).toBe(1)
  })

  it('例句挖空、媒体按位标记判断', () => {
    expect(words[0].cloze).toEqual({ before: 'I have a long ', after: '.' })
    expect(words[0].image).toBe('') // 旧词典图片 ID 不会回退成图片地址
    expect(words[0].audio).toBe('https://cdn.example/atlas/audio/uk/tw-ruler.mp3')
    expect(words[1].image).toBe('')
    expect(words.find((w) => w.id === 'pencil_box')!.cloze).toEqual({ before: 'My ', after: ' is blue.' })
  })

  it('没配媒体地址时没有图片和音频', () => {
    expect(studyWords(book, dict, '')[0].audio).toBe('')
  })
})

describe('clozeOf', () => {
  it('严格按精确词项与单词边界挖空，杜绝前缀误挖、形态不符与题干残留答案', () => {
    // 正例：大小写、连字符、撇号、多词、缩写均精确命中
    expect(clozeOf('cola', 'He poured cold cola into a glass with ice.')).toEqual({ before: 'He poured cold ', after: ' into a glass with ice.' })
    expect(clozeOf('they', 'The children waved as they boarded the bus.')).toEqual({ before: 'The children waved as ', after: ' boarded the bus.' })
    expect(clozeOf('plate', 'She placed a warm pancake on my plate.')).toEqual({ before: 'She placed a warm pancake on my ', after: '.' })
    expect(clozeOf('look forward to', 'We look forward to seeing you.')).toEqual({ before: 'We ', after: ' seeing you.' })
    expect(clozeOf('ice-cream', 'We bought an ice-cream after school.')).toEqual({ before: 'We bought an ', after: ' after school.' })
    expect(clozeOf("don't", "Please don't run here.")).toEqual({ before: 'Please ', after: ' run here.' })
    expect(clozeOf('a.m.', 'My alarm rings at seven a.m. every weekday.')).toEqual({ before: 'My alarm rings at seven ', after: ' every weekday.' })

    // 反例：形态不符、前缀近似词、多次出现（残留答案）、带占位符或斜杠均降级返回 undefined
    expect(clozeOf('run', 'She runs every morning.')).toBeUndefined()
    expect(clozeOf('look forward to', 'We are looking forward to it.')).toBeUndefined()
    expect(clozeOf('plate', 'She placed a bowl on the table.')).toBeUndefined()
    expect(clozeOf('cola', 'He drank cold water.')).toBeUndefined()
    expect(clozeOf('cat', 'The cat saw another cat.')).toBeUndefined()
    expect(clozeOf('in', 'The cat is inside the box.')).toBeUndefined()
    expect(clozeOf('take care of sb', 'Take care of her.')).toBeUndefined()
    expect(clozeOf('apple', 'I like bananas.')).toBeUndefined()
  })

  it('听音题排除同音异形（aah/ah/are、pull up/pull-up）及无可用干扰项时安全降级', () => {
    const mk = (id: string, hw: string, ipa: string, audio: string) => ({
      id, hw, ipa, meaning: `${hw}义`, quizMeaning: `${hw}义`, pos: 'n.', unit: 0, order: 0, isPhrase: /\s/.test(hw), image: '', audio,
    })
    const pool = [
      mk('aah', 'aah', '/ɑː/', 'u/aah.mp3'),
      mk('ah', 'ah', '/ɑ/', 'u/ah.mp3'),
      mk('are', 'are', '/ɑː(r); ə(r)/', 'u/are.mp3'),
      mk('pull_up', 'pull up', '', 'u/pull-up-1.mp3'),
      mk('pull-up', 'pull-up', '/ˈpʊl ʌp/', 'u/pull-up-2.mp3'),
      mk('cat', 'cat', '/kæt/', 'u/cat.mp3'),
      mk('dog', 'dog', '/dɒɡ/', 'u/dog.mp3'),
      mk('pen', 'pen', '/pen/', 'u/pen.mp3'),
    ]
    for (let seed = 0; seed < 30; seed++) {
      const optsAah = distractors(pool, pool[0], 'listen', 1797451200000 + seed)
      expect(optsAah).not.toContain('are')
      expect(optsAah).not.toContain('ah')
      const optsPull = distractors(pool, pool[3], 'listen', 1797451200000 + seed)
      expect(optsPull).not.toContain('pull-up')
    }
    // 仅有同音词对的极小词池：听音题无可用无歧义干扰项时自动降级到 meaning，绝不把 are 和 aah 混进同题
    const tiny = [pool[0], pool[2]]
    const sess = buildSession(tiny, 'ps-tiny', emptyProgress(), { dailyNew: 10, retention: 0.9, spell: false }, 1797451200054)
    const quizSteps = sess.steps.filter((st) => st.kind !== 'intro')
    expect(quizSteps.every((st) => st.kind !== 'listen')).toBe(true)
  })
})

describe('今日计划与组题', () => {
  it('新词按课本顺序，每天上限扣掉今天已学的', () => {
    let p = emptyProgress()
    expect(todayPlan(words, p, S, NOW).fresh).toEqual(words.map((w) => w.id).slice(0, 10))
    p = { ...p, days: { '2026-11-21': { n: 7, r: 7, c: 7, t: 0 } } }
    expect(todayPlan(words, p, { ...S, dailyNew: 10 }, NOW).fresh).toHaveLength(3)
  })

  it('先复习到期的，再 5 个一组：先认识，再回忆', () => {
    const p: Progress = { ...emptyProgress(), cards: { ruler: review(undefined, Rating.Good, NOW - 86400000 * 30) } }
    const s = buildSession(words, book.id, p, { ...S, dailyNew: 5 }, NOW)
    expect(s.reviewIds).toEqual(['ruler'])
    expect(s.steps[0]).toMatchObject({ id: 'ruler' })
    expect(s.steps.slice(1, 6).every((x) => x.kind === 'intro')).toBe(true)
    expect(s.steps.slice(6).every((x) => x.kind !== 'intro')).toBe(true)
    expect(new Set(s.steps.slice(6).map((x) => x.id))).toEqual(new Set(s.newIds))
  })

  it('指定单元时只学这个单元的新词', () => {
    const s = buildSession(words, book.id, emptyProgress(), S, NOW, { unit: 1 })
    expect(s.newIds).toEqual(['red', 'green', 'pencil_box', 'blue'])
  })

  it('没有素材的题型自动跳过：没音频不出听音，没例句不出填空', () => {
    const p = emptyProgress()
    for (let salt = 0; salt < 50; salt++) {
      const pencil = words.find((w) => w.id === 'pencil')!
      expect(['meaning', 'spell']).toContain(quizKind(pencil, p, S, salt))
    }
  })

  it('干扰项来自同一本书，不重复，含正确答案', () => {
    const ruler = words[0]
    for (const kind of ['meaning', 'cloze'] as const) {
      const opts = distractors(words, ruler, kind, 42)
      expect(opts).toContain('ruler')
      expect(new Set(opts).size).toBe(opts.length)
      expect(opts.length).toBe(4)
    }
    // 书里只有一个短语时，干扰项用单词补足，不能只剩正确答案
    expect(distractors(words, words.find((w) => w.id === 'pencil_box')!, 'cloze', 1)).toHaveLength(4)
  })

  it('选义干扰项按去泄题后的 quizMeaning 去重，避免如 am/is/are 同时显示为相同中文选项', () => {
    const beBook: Book = {
      id: 'jh-wy-7a', stage: 'jh', edition: 'wy', editionName: '外研版', publisher: '外研社', grade: 7, term: 'a', volume: '七年级上册',
      units: [{
        name: 'Starter',
        words: [
          { id: 'am', hw: 'am', senses: [{ pos: 'v.', zh: '是（动词 be 的第一人称单数现在式）' }], req: true },
          { id: 'is', hw: 'is', senses: [{ pos: 'v.', zh: '是（动词 be 的第三人称单数现在式）' }], req: true },
          { id: 'are', hw: 'are', senses: [{ pos: 'v.', zh: '是（动词 be 的复数和第二人称单数现在式）' }], req: true },
          { id: 'draw', hw: 'draw', senses: [{ pos: 'v.', zh: '绘画，画' }], req: true },
          { id: 'stand', hw: 'stand', senses: [{ pos: 'v.', zh: '站立' }], req: true },
          { id: 'go', hw: 'go', senses: [{ pos: 'v.', zh: '走；去' }], req: true },
        ],
      }],
    }
    const list = studyWords(beBook, {}, '')
    const byId = new Map(list.map((w) => [w.id, w]))
    for (const w of list) {
      const opts = distractors(list, w, 'meaning', 12345)
      const labels = opts.map((id) => byId.get(id)!.quizMeaning || byId.get(id)!.meaning)
      expect(new Set(labels).size).toBe(labels.length)
    }
  })
})

describe('作答', () => {
  const start = (): Progress => {
    const p = emptyProgress()
    return { ...p, session: buildSession(words, book.id, p, { ...S, dailyNew: 5 }, NOW) }
  }

  it('只有第一次作答计分；答错换题型重练，重练不计分', () => {
    let p = start()
    const step = p.session!.steps.find((x) => x.kind !== 'intro')!
    p = answer(p, words, step, false, Rating.Again, 'x', NOW)
    expect(p.cards[step.id].lapses + p.cards[step.id].reps).toBeGreaterThan(0)
    expect(p.mistakes[0]).toBe(step.id)
    expect(p.days['2026-11-21']).toMatchObject({ r: 1, c: 0, n: 1 })
    const retry = p.session!.steps.find((x) => x.id === step.id && x.kind !== 'intro' && x.retry)
    expect(retry).toBeTruthy()
    const before = p.cards[step.id]
    p = answer(p, words, retry!, true, Rating.Good, 'ok', NOW + 1000)
    expect(p.cards[step.id]).toEqual(before)
    expect(p.days['2026-11-21'].r).toBe(1)
  })

  it('会话 newIds 中的词若已存在卡片（如经其他会话先学过），不再重复计入今日新学 n', () => {
    let p = start()
    const quizzes = p.session!.steps.filter((x) => x.kind !== 'intro')
    const [firstQuiz, secondQuiz] = quizzes
    // 模拟 firstQuiz.id 在恢复本会话前已经建立卡片并计入今日 n=1
    p = {
      ...p,
      cards: { [firstQuiz.id]: review(undefined, Rating.Good, NOW - 1000) },
      days: { '2026-11-21': { n: 1, r: 1, c: 1, t: 10 } },
    }
    p = answer(p, words, firstQuiz, true, Rating.Good, firstQuiz.id, NOW)
    expect(p.days['2026-11-21']).toMatchObject({ n: 1, r: 2, c: 2 })
    expect(p.cards[firstQuiz.id].reps).toBe(2)

    p = answer(p, words, secondQuiz, true, Rating.Good, secondQuiz.id, NOW + 1000)
    expect(p.days['2026-11-21']).toMatchObject({ n: 2, r: 3, c: 3 })
  })

  it('advance 走到最后一步标记完成，学习时间封顶 90 秒', () => {
    let p = start()
    const total = p.session!.steps.length
    for (let i = 0; i < total; i++) p = advance(p, 500, NOW)
    expect(p.session!.finished).toBe(NOW)
    expect(p.days['2026-11-21'].t).toBe(90 * total)
  })

  it('评分：答错 Again、提示 Hard、慢 Hard、拼写快 Easy', () => {
    expect(gradeFor('meaning', false, 1000, false)).toBe(Rating.Again)
    expect(gradeFor('spell', true, 3000, true)).toBe(Rating.Hard)
    expect(gradeFor('meaning', true, 12000, false)).toBe(Rating.Hard)
    expect(gradeFor('spell', true, 3000, false)).toBe(Rating.Easy)
    expect(gradeFor('cloze', true, 3000, false)).toBe(Rating.Good)
  })

  it('统计正确率', () => {
    const graded: Record<string, Grade> = { a: Rating.Good, b: Rating.Again, c: Rating.Hard }
    const s = { ...start().session!, graded }
    expect(sessionStats(s)).toEqual({ total: 3, correct: 2, accuracy: 67 })
  })
})

describe('progress', () => {
  it('校验：丢掉坏数据，保留好的', () => {
    const good = review(undefined, Rating.Good, NOW)
    const p = sanitizeProgress({ version: 1, cards: { ok: good, bad: { due: 'x' } }, days: { '2026-11-21': { n: 1, r: 2, c: 1, t: 30 }, oops: {} },
      mistakes: ['ok', 3], session: { id: 1 } })
    expect(Object.keys(p.cards)).toEqual(['ok'])
    expect(Object.keys(p.days)).toEqual(['2026-11-21'])
    expect(p.mistakes).toEqual(['ok'])
    expect(p.session).toBeNull()
    expect(sanitizeProgress('garbage')).toEqual(emptyProgress())
  })

  it('连续天数：今天没学从昨天数起', () => {
    const days = { '2026-11-19': { n: 1, r: 1, c: 1, t: 1 }, '2026-11-20': { n: 1, r: 1, c: 1, t: 1 } }
    expect(streak({ ...emptyProgress(), days }, new Date(2026, 10, 21))).toBe(2)
    expect(streak({ ...emptyProgress(), days: { ...days, '2026-11-21': { n: 0, r: 3, c: 3, t: 1 } } }, new Date(2026, 10, 21))).toBe(3)
    expect(streak(emptyProgress(), new Date(2026, 10, 21))).toBe(0)
  })

  it('并列词形更新展示词头后沿用旧词 ID，已有复习进度、出题与显示均正常衔接', async () => {
    const oldCard: CardState = {
      due: NOW - 1000, s: 30, d: 4, el: 10, sd: 30, ls: 0, reps: 8, lapses: 0, st: 2,
      last: NOW - 86_400_000, seen: NOW - 864_000_000,
    }
    const p = sanitizeProgress({ ...emptyProgress(), cards: { am: { ...oldCard }, have: { ...oldCard } } })
    const makeBook = (amHw: string, haveHw: string): Book => ({
      id: 'ps-bsd-6a', stage: 'ps', edition: 'bsd', editionName: '北师大版', publisher: '北师大',
      grade: 6, term: 'a', volume: '六年级上册',
      units: [{
        name: 'Unit 1',
        words: [
          { id: 'have', hw: haveHw, senses: [], req: true },
          { id: 'am', hw: amHw, senses: [], req: true },
          { id: 'moon', hw: 'moon', senses: [{ pos: '', zh: '月亮' }], req: true },
        ],
      }],
    })
    const dict: BookDict = {
      have: { id: 'have', w: 'have', kind: 'word', senses: [{ pos: 'vt.', zh: '有' }], src: 'ecdict' },
      am: { id: 'am', w: 'am', kind: 'word', senses: [{ pos: '', zh: 'be的单数第一人称' }], src: 'ecdict' },
      moon: { id: 'moon', w: 'moon', kind: 'word', senses: [{ pos: 'n.', zh: '月亮' }], src: 'ecdict' },
    }
    const oldBook = makeBook('am', 'have')
    const newBook = makeBook('am/is', 'have/has')
    const store = new Map<string, unknown>([['books/ps-bsd-6a.json@v1', oldBook]])
    const cache: Cache = { read: <T>(k: string) => store.get(k) as T | undefined, write: (k, v) => { store.set(k, v) } }
    const ds = new DataSource('https://local.invalid/data', {
      getJSON: async <T>(url: string) => (url.endsWith('catalog.json') ? { version: 'v2', dictChunks: 1, stages: [] } : newBook) as T,
    }, cache)

    const fresh = studyWords(await ds.book('ps-bsd-6a'), dict, '')
    expect(dueIds(p, fresh, NOW)).toEqual(['have', 'am'])
    expect(nextNew(fresh, p, 10)).toEqual(['moon'])
    expect(fresh.find((w) => w.id === 'am')).toMatchObject({ hw: 'am/is', meaning: 'v. 是（be 的第一、第三人称单数现在式）', quizMeaning: 'v. 是（第一、第三人称单数现在式）' })
    expect(fresh.find((w) => w.id === 'have')).toMatchObject({ hw: 'have/has', meaning: 'vt. 有' })

    const sess = buildSession(fresh, 'ps-bsd-6a', p, { dailyNew: 5, retention: 0.9, spell: true }, NOW)
    expect(sess.reviewIds).toEqual(['have', 'am'])
    expect(sess.newIds).toEqual(['moon'])
    // 含斜杠的并列展示词头不触发拼写题，正常出选义题且答案在选项中
    const reviewSteps = sess.steps.filter((st) => st.id === 'have' || st.id === 'am')
    expect(reviewSteps.every((st) => st.kind === 'meaning' && st.options?.includes(st.id))).toBe(true)
  })

  it('req 与 core 保持独立语义：白体要求词进每日学习，选学/只要求理解词不进每日学习但保留于全词池', () => {
    const book: Book = {
      id: 'ps-pep-5b', stage: 'ps', edition: 'pep', editionName: '人教版', publisher: '人教',
      grade: 5, term: 'b', volume: '五年级下册',
      units: [{
        name: 'Unit 1',
        words: [
          { id: 'go_for_a_walk', hw: 'go for a walk', senses: [{ pos: '', zh: '散步' }], req: true, core: true },
          { id: 'shop', hw: 'shop', senses: [{ pos: '', zh: '去买东西；购物' }], req: true },
          { id: 'table_tennis', hw: 'table tennis', senses: [{ pos: 'n.', zh: '乒乓球' }], req: false },
          { id: 'london', hw: 'London', senses: [{ pos: '', zh: '伦敦' }], req: false },
        ],
      }],
    }
    const dict: BookDict = {
      go_for_a_walk: { id: 'go_for_a_walk', w: 'go for a walk', kind: 'phrase', senses: [{ pos: '', zh: '散步' }], src: 'textbook' },
      shop: { id: 'shop', w: 'shop', kind: 'word', senses: [{ pos: 'v.', zh: '购物' }], src: 'atlas' },
      table_tennis: { id: 'table_tennis', w: 'table tennis', kind: 'phrase', senses: [{ pos: 'n.', zh: '乒乓球' }], src: 'textbook' },
      london: { id: 'london', w: 'London', kind: 'proper', senses: [{ pos: '', zh: '伦敦' }], src: 'textbook' },
    }
    const reqList = studyWords(book, dict, '')
    expect(reqList.map((w) => w.id)).toEqual(['go_for_a_walk', 'shop'])
    const allList = allStudyWords(book, dict, '')
    expect(allList.map((w) => w.id)).toEqual(['go_for_a_walk', 'shop', 'table_tennis', 'london'])
  })

  it('人名（kind=name）共享普通词词条（如 Wood/Bill）时不带入普通词例句、例句填空题与词性，同名普通词不受影响', () => {
    const mixedBook: Book = {
      id: 'ps-jj1-4a', stage: 'ps', edition: 'jj1', editionName: '冀教版(一年级起点)', publisher: '冀教',
      grade: 4, term: 'a', volume: '四年级上册',
      units: [{
        name: 'Unit 1',
        words: [
          { id: 'wood', hw: 'Wood', kind: 'name', senses: [{ pos: '', zh: '伍德（姓氏）' }], req: true },
          { id: 'bill', hw: 'Bill', kind: 'name', senses: [{ pos: '', zh: '比尔（男名）' }], req: false },
          { id: 'desk', hw: 'desk', senses: [{ pos: 'n.', zh: '书桌' }], req: true },
        ],
      }],
    }
    const commonBook: Book = {
      ...mixedBook,
      id: 'jh-test-7a',
      units: [{
        name: 'Unit 1',
        words: [
          { id: 'wood', hw: 'wood', senses: [{ pos: 'n.', zh: '木材' }], req: true },
          { id: 'bill', hw: 'bill', senses: [{ pos: 'n.', zh: '账单' }], req: true },
        ],
      }],
    }
    const sharedDict: BookDict = {
      wood: {
        id: 'wood', w: 'wood', kind: 'word', uk: '/wʊd/', us: '/wʊd/', aid: 'wood', m: 2 | 4 | 8, src: 'atlas',
        senses: [{ pos: 'n.', zh: '木材；树林' }],
        ex: [{ en: 'The table is made of wood.', zh: '这张桌子是木头做的。' }],
      },
      bill: {
        id: 'bill', w: 'bill', kind: 'word', uk: '/bɪl/', us: '/bɪl/', aid: 'bill', m: 2 | 4 | 8, src: 'atlas',
        senses: [{ pos: 'n.', zh: '账单' }],
        ex: [{ en: 'Could we have the bill, please?', zh: '请问能结账吗？' }],
      },
      desk: { id: 'desk', w: 'desk', kind: 'word', senses: [{ pos: 'n.', zh: '书桌' }], src: 'atlas' },
    }
    const nameWords = allStudyWords(mixedBook, sharedDict, 'https://cdn.example')
    const woodName = nameWords.find((w) => w.id === 'wood')!
    const billName = nameWords.find((w) => w.id === 'bill')!
    expect(woodName.example).toBeUndefined()
    expect(woodName.cloze).toBeUndefined()
    expect(woodName.pos).toBe('')
    expect(woodName.audio).toBe('https://cdn.example/audio/uk/wood.mp3')
    expect(billName.example).toBeUndefined()
    expect(billName.cloze).toBeUndefined()
    expect(billName.audio).toBe('https://cdn.example/audio/uk/bill.mp3')
    for (let salt = 0; salt < 50; salt++) {
      expect(quizKind(woodName, emptyProgress(), S, salt)).not.toBe('cloze')
      expect(quizKind(billName, emptyProgress(), S, salt)).not.toBe('cloze')
    }

    const commonWords = studyWords(commonBook, sharedDict, 'https://cdn.example')
    expect(commonWords.find((w) => w.id === 'wood')!.cloze).toEqual({ before: 'The table is made of ', after: '.' })
    expect(commonWords.find((w) => w.id === 'bill')!.cloze).toEqual({ before: 'Could we have the ', after: ', please?' })
  })

  it('14 组全库同音字节对（to/two、aah/ah/are、Jun./June、Jul./July、pull up/pull-up）在常规与收藏听音题中互不作干扰项', () => {
    const sw = (id: string, hw: string, ipa: string, audio: string, meaning: string): StudyWord => ({
      id, hw, ipa, meaning, quizMeaning: meaning, pos: '', unit: 0, order: 0, isPhrase: hw.includes(' '), image: '', audio,
    })
    const pairs: [StudyWord, StudyWord][] = [
      [sw('to', 'to', '/tuː/', 'https://m/to.mp3', '向；朝'), sw('two', 'two', '/tuː/', 'https://m/two.mp3', '二')],
      [sw('aah', 'aah', '/ɑː/', 'https://m/aah.mp3', '啊'), sw('are', 'are', '/ɑː(r)/', 'https://m/are.mp3', '是')],
      [sw('ah', 'ah', '/ɑː/', 'https://m/ah.mp3', '啊'), sw('are', 'are', '/ɑː(r)/', 'https://m/are.mp3', '是')],
      [sw('jun', 'Jun.', '/dʒuːn/', 'https://m/jun.mp3', '六月'), sw('june', 'June', '/dʒuːn/', 'https://m/june.mp3', '六月')],
      [sw('jul', 'Jul.', '/dʒuˈlaɪ/', 'https://m/jul.mp3', '七月'), sw('july', 'July', '/dʒuˈlaɪ/', 'https://m/july.mp3', '七月')],
      [sw('pull_up', 'pull up', '/pʊl ʌp/', 'https://m/pull_up.mp3', '停下'), sw('pull-up', 'pull-up', '/pʊl ʌp/', 'https://m/pull_up.mp3', '引体向上')],
    ]
    const fillers = ['apple', 'river', 'school', 'planet', 'window'].map((id) =>
      sw(id, id, `/${id}/`, `https://m/${id}.mp3`, `释义_${id}`),
    )
    for (const [a, b] of pairs) {
      const pool = [a, b, ...fillers]
      const savedSession = buildWordSetSession(pool, [a.id, b.id, 'apple', 'river'], 'test-book', emptyProgress(), { dailyNew: 5, retention: 0.9, spell: false }, 1700000000000)
      for (const st of savedSession.steps) {
        if (st.kind === 'listen') {
          if (st.id === a.id) expect(st.options).not.toContain(b.id)
          if (st.id === b.id) expect(st.options).not.toContain(a.id)
        }
      }
      for (let salt = 0; salt < 40; salt++) {
        expect(distractors(pool, a, 'listen', salt)).not.toContain(b.id)
        expect(distractors(pool, b, 'listen', salt)).not.toContain(a.id)
      }
    }
  })

  it('同册跨单元多义词：默认按首单元去重不变，明确选择后一单元练习时取该单元实际图义、音标与读音', () => {
    const multiBook: Book = {
      id: 'jh-yl-9a', stage: 'jh', edition: 'yl', editionName: '译林版', publisher: '译林',
      grade: 9, term: 'a', volume: '九年级上册',
      units: [
        {
          name: 'Unit 4',
          words: [
            {
              id: 'record', hw: 'record', ipa: '/ˈrekɔːd/', req: true,
              senses: [{ pos: 'n.', zh: '记录' }],
              art: 'wr1-111111111111111111111111',
            },
            { id: 'hero', hw: 'hero', req: true, senses: [{ pos: 'n.', zh: '英雄' }] },
          ],
        },
        {
          name: 'Unit 6',
          words: [
            {
              id: 'record', hw: 'record', ipa: '/rɪˈkɔːd/', req: true,
              senses: [{ pos: 'vt.', zh: '录（音），录（像）' }],
              art: 'wr1-222222222222222222222222',
              aid: 'wr-local-record-534350c159', m: 6,
            },
            { id: 'direct', hw: 'direct', req: true, senses: [{ pos: 'vt.', zh: '导演' }] },
          ],
        },
      ],
    }
    const dict: BookDict = {
      record: { id: 'record', w: 'record', kind: 'word', uk: '/ˈrekɔːd/', us: '/ˈrekərd/', aid: 'record', m: 14, senses: [{ pos: 'n.', zh: '记录' }], src: 'atlas' },
      hero: { id: 'hero', w: 'hero', kind: 'word', senses: [{ pos: 'n.', zh: '英雄' }], src: 'atlas' },
      direct: { id: 'direct', w: 'direct', kind: 'word', senses: [{ pos: 'vt.', zh: '导演' }], src: 'atlas' },
    }
    // 默认整册队列仍按首单元去重（不改变全书默认学习队列）
    const defaultList = studyWords(multiBook, dict, 'https://m.test')
    const defRec = defaultList.find((x) => x.id === 'record')!
    expect(defRec.unit).toBe(0)
    expect(defRec.meaning).toBe('n. 记录')
    expect(defRec.image).toBe('https://m.test/art/wr1-111111111111111111111111.webp')
    expect(defRec.audio).toBe('https://m.test/audio/uk/record.mp3')

    // 明确选 Unit 6（索引 1）练习时，record 归属 Unit 6 且使用 U6 动词图义、音标与读音
    const u6List = studyWords(multiBook, dict, 'https://m.test', 1)
    const u6Rec = u6List.find((x) => x.id === 'record')!
    expect(u6Rec.unit).toBe(1)
    expect(u6Rec.meaning).toBe('vt. 录（音），录（像）')
    expect(u6Rec.ipa).toBe('/rɪˈkɔːd/')
    expect(u6Rec.image).toBe('https://m.test/art/wr1-222222222222222222222222.webp')
    expect(u6Rec.audio).toBe('https://m.test/audio/uk/wr-local-record-534350c159.mp3')
    const sess = buildSession(u6List, 'jh-yl-9a', emptyProgress(), { dailyNew: 10, retention: 0.9, spell: false }, 1700000000000, { unit: 1 })
    expect(sess.steps.some((st) => st.id === 'record')).toBe(true)
  })
})
