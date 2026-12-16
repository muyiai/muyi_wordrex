import { describe, expect, it } from 'vitest'
import { Cache, DataSource } from '../miniprogram/lib/data'
import { emptyProgress, Progress, sanitizeProgress, streak } from '../miniprogram/lib/progress'
import {
  advance, allStudyWords, answer, buildSession, clozeOf, distractors, dueIds, gradeFor, nextNew, quizKind, sessionStats, StudySettings,
  studyWords, todayPlan,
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
    ex: [{ en: 'My pencil boxes are blue.', zh: '我的铅笔盒是蓝色的。' }] },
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
    expect(words.find((w) => w.id === 'pencil_box')!.cloze).toEqual({ before: 'My ', after: ' are blue.' })
  })

  it('没配媒体地址时没有图片和音频', () => {
    expect(studyWords(book, dict, '')[0].audio).toBe('')
  })
})

describe('clozeOf', () => {
  it('允许屈折变化，短语整段出现', () => {
    expect(clozeOf('run', 'She runs every morning.')).toEqual({ before: 'She ', after: ' every morning.' })
    expect(clozeOf('look forward to', 'We are looking forward to it.')).toEqual({ before: 'We are ', after: ' it.' })
    expect(clozeOf('take care of sb', 'Take care of her.')).toBeUndefined() // 带占位词的短语不挖空
    expect(clozeOf('apple', 'I like bananas.')).toBeUndefined()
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
})
