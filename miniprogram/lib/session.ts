// 每日学习：先复习到期的词，再按课本单元顺序学新词（5 个一组：先认识，再打乱顺序回忆）。
// 流程和评分改编自词光 word-atlas 的 src/store/session.ts（MIT）。纯函数：输入旧进度，返回新进度。
import { Book, BookDict, StageCode } from './types'
import { Grade, isMastered, Rating, review } from './srs'
import { bumpDay, dayKey, inheritProgressRev, Progress, QuizKind, Session, Step } from './progress'
import { displayHeadword, examplesForWord, lexicalEntryFor, phonetics, primaryAudioUrl, quizMeaning, shortMeaning, wordImageUrl } from './text'

/** 一本书里参与学习的词（只取要求掌握的），带出题需要的信息。 */
export interface StudyWord {
  id: string
  hw: string
  ipa: string
  meaning: string
  quizMeaning?: string // 作答前选义选项与拼写题面用，剔除英文别名/展开等防泄题线索
  pos: string
  unit: number
  order: number
  isPhrase: boolean
  example?: { en: string; zh: string }
  cloze?: { before: string; after: string } // 例句挖空，空格处是这个词
  image: string // 插画地址，没有为空串
  audio: string // 发音地址（英音优先，其次美音），没有为空串
}

export interface StudySettings {
  dailyNew: number
  retention: number
  spell: boolean
}

/* ---------- 可复现的随机：同一轮退出再进来，题目和选项不变 ---------- */

export function hashSeed(s: string): number {
  let h = 2166136261
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619)
  return h >>> 0
}

export function shuffle<T>(xs: T[], seed: number): T[] {
  const out = [...xs]
  let x = Math.floor(seed) || 1
  for (let i = out.length - 1; i > 0; i--) {
    x = (Math.imul(1664525, x) + 1013904223) >>> 0
    const j = x % (i + 1)
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

/* ---------- 学习用的词 ---------- */

const PLACEHOLDER = /\b(sb|sth|one's|oneself)\b|\.\.\.|…|\//i
const WORD_CHAR_RE = /[A-Za-z0-9'’-]/

function escapeRegex(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/** 在例句里精确匹配整词/整短语并挖空：
 * - 严格按单词边界匹配精确词头（大小写不敏感，保留连字符、撇号与多词空格）；
 * - 杜绝前缀近似误挖（cola 绝不挖 cold、they 绝不挖 The、plate 绝不挖 placed）；
 * - 杜绝形态不符、多候选与题干残留答案（整句必须恰好出现 1 次精确词项，否则返回 undefined 降级到其他可靠题型）。 */
export function clozeOf(hw: string, sentence: string): { before: string; after: string } | undefined {
  const cleanedHw = hw.trim()
  if (!cleanedHw || PLACEHOLDER.test(cleanedHw)) return undefined
  if (!/[A-Za-z0-9]/.test(cleanedHw)) return undefined

  const normHw = cleanedHw.replace(/[’‘]/g, "'")
  const normSent = sentence.replace(/[’‘]/g, "'")
  const tokens = normHw.split(/\s+/).filter(Boolean)
  if (!tokens.length) return undefined

  const pattern = tokens.map(escapeRegex).join('\\s+')
  const re = new RegExp(pattern, 'gi')
  const matches: { index: number; length: number }[] = []
  let m: RegExpExecArray | null
  while ((m = re.exec(normSent)) !== null) {
    const start = m.index
    const end = start + m[0].length
    const prevCh = start > 0 ? normSent[start - 1] : ''
    const nextCh = end < normSent.length ? normSent[end] : ''
    const leftOk = !prevCh || !WORD_CHAR_RE.test(prevCh)
    const rightOk = !nextCh || !WORD_CHAR_RE.test(nextCh)
    if (leftOk && rightOk) {
      matches.push({ index: start, length: m[0].length })
      if (matches.length > 1) return undefined
    }
    if (m[0].length === 0) re.lastIndex += 1
  }
  if (matches.length !== 1) return undefined
  const hit = matches[0]
  return { before: sentence.slice(0, hit.index), after: sentence.slice(hit.index + hit.length) }
}

function makeStudyWord(
  w: Book['units'][number]['words'][number],
  dict: BookDict,
  stage: StageCode,
  unit: number,
  order: number,
  mediaBase: string,
): StudyWord {
  const entry = dict[w.id]
  const lex = lexicalEntryFor(w, entry)
  const exs = examplesForWord(w, lex, stage).matched
  const hw = displayHeadword(w.hw)
  const example = exs.find((ex) => !!clozeOf(hw, ex.en)) || exs[0]
  return {
    id: w.id,
    hw,
    ipa: phonetics(w, entry).uk,
    meaning: shortMeaning(w, entry),
    quizMeaning: quizMeaning(w, entry),
    pos: (w.senses[0] && w.senses[0].pos) || (lex && lex.senses[0] ? lex.senses[0].pos : ''),
    unit,
    order,
    isPhrase: /\s/.test(hw.trim()),
    example,
    cloze: example ? clozeOf(hw, example.en) : undefined,
    image: wordImageUrl(mediaBase, w),
    audio: primaryAudioUrl(mediaBase, entry, w).url,
  }
}

/** 一本书里参与学习的词（只取要求掌握的），按 wordId 去重；若用户明确选择某个单元练习，则该单元里出现的词使用本单元的实际图义、音标与读音，不改学习 ID 与默认跨单元去重规则。 */
export function studyWords(book: Book, dict: BookDict, mediaBase: string, preferredUnit?: number): StudyWord[] {
  const validPreferred = preferredUnit !== undefined
    && Number.isInteger(preferredUnit)
    && preferredUnit >= 0
    && preferredUnit < book.units.length
    ? preferredUnit
    : undefined
  const out: StudyWord[] = []
  const indexById = new Map<string, number>()
  book.units.forEach((unit, u) => {
    for (const w of unit.words) {
      if (!w.req) continue
      const existing = indexById.get(w.id)
      if (existing === undefined) {
        indexById.set(w.id, out.length)
        out.push(makeStudyWord(w, dict, book.stage as StageCode, u, out.length, mediaBase))
      } else if (validPreferred !== undefined && u === validPreferred) {
        out[existing] = makeStudyWord(w, dict, book.stage as StageCode, u, existing, mediaBase)
      }
    }
  })
  return out
}

/** 一本书里的全部词（含拓展/非 req 词），按 wordId 去重，供收藏生词定向练习与干扰项池使用。 */
export function allStudyWords(book: Book, dict: BookDict, mediaBase: string): StudyWord[] {
  const out: StudyWord[] = []
  const indexById = new Map<string, { idx: number; req: boolean }>()
  book.units.forEach((unit, u) => {
    for (const w of unit.words) {
      const existing = indexById.get(w.id)
      if (!existing) {
        indexById.set(w.id, { idx: out.length, req: w.req })
        out.push(makeStudyWord(w, dict, book.stage as StageCode, u, out.length, mediaBase))
      } else if (!existing.req && w.req) {
        existing.req = true
        out[existing.idx] = makeStudyWord(w, dict, book.stage as StageCode, u, existing.idx, mediaBase)
      }
    }
  })
  return out
}

/* ---------- 今日计划 ---------- */

export function dueIds(p: Progress, words: StudyWord[], now: number): string[] {
  return words
    .filter((w) => p.cards[w.id] && p.cards[w.id].due <= now)
    .sort((a, b) => p.cards[a.id].due - p.cards[b.id].due)
    .map((w) => w.id)
}

export const newToday = (p: Progress, day = dayKey()) => (p.days[day] ? p.days[day].n : 0)

/** 按课本顺序取还没学过的词；指定单元时只取这个单元的。 */
export function nextNew(words: StudyWord[], p: Progress, count: number, unit?: number): string[] {
  return words
    .filter((w) => !p.cards[w.id] && (unit === undefined || w.unit === unit))
    .slice(0, count)
    .map((w) => w.id)
}

export function todayPlan(words: StudyWord[], p: Progress, s: StudySettings, now: number) {
  const due = dueIds(p, words, now)
  const fresh = nextNew(words, p, Math.max(0, s.dailyNew - newToday(p, dayKey(new Date(now)))))
  return { due, fresh, minutes: Math.max(1, Math.round(due.length * 0.25 + fresh.length * 0.9)) }
}

/* ---------- 出题 ---------- */

function available(w: StudyWord, s: StudySettings): Record<QuizKind, boolean> {
  return {
    meaning: !!w.meaning,
    cloze: !!w.cloze,
    listen: !!w.audio && !w.hw.includes('/'),
    spell: s.spell && /^[A-Za-z][A-Za-z' -]{0,24}$/.test(w.hw) && !!(w.meaning || w.cloze),
  }
}

function quizPrefs(w: StudyWord, p: Progress, salt: number): QuizKind[] {
  const c = p.cards[w.id]
  const roll = hashSeed(w.id + salt) % 100
  if (!c || c.s < 2) return roll < 45 ? ['cloze', 'meaning', 'listen'] : roll < 85 ? ['meaning', 'cloze', 'listen'] : ['listen', 'meaning', 'cloze']
  if (c.s >= 4 || roll < 35) return roll < 75 ? ['spell', 'cloze', 'listen', 'meaning'] : ['cloze', 'listen', 'meaning', 'spell']
  return roll < 50 ? ['listen', 'cloze', 'meaning'] : ['cloze', 'meaning', 'listen']
}

/** 新词、记得不牢的多出选义和例句填空；记得较牢的多出拼写和听音。没有对应素材的题型自动跳过。 */
export function quizKind(w: StudyWord, p: Progress, s: StudySettings, salt: number): QuizKind {
  const can = available(w, s)
  const prefs = quizPrefs(w, p, salt)
  return prefs.find((k) => can[k]) || (['meaning', 'cloze', 'spell', 'listen'] as QuizKind[]).find((k) => can[k]) || 'meaning'
}

const coreZh = (zh: string) => zh.replace(/^[a-z.& ]+\s*/i, '').split(/[；;，,]/)[0]

// 同音异形词组：听音选词绝不把同音词同时放进干扰项，避免出现无法分辨的题目
const HOMOPHONE_GROUPS: readonly (readonly string[])[] = [
  ['to', 'too', 'two'],
  ['for', 'four'],
  ['no', 'know'],
  ['by', 'buy', 'bye'],
  ['see', 'sea'],
  ['meet', 'meat'],
  ['here', 'hear'],
  ['our', 'hour'],
  ['son', 'sun'],
  ['right', 'write'],
  ['there', 'their', "they're"],
  ['where', 'wear'],
  ['be', 'bee'],
  ['hi', 'high'],
  ['i', 'eye'],
  ['one', 'won'],
  ['new', 'knew'],
  ['pair', 'pear'],
  ['week', 'weak'],
  ['wait', 'weight'],
  ['plain', 'plane'],
  ['weather', 'whether'],
  ['wood', 'would'],
  ['peace', 'piece'],
  ['whole', 'hole'],
  ['flower', 'flour'],
  ['mail', 'male'],
  ['night', 'knight'],
  ['some', 'sum'],
  ['way', 'weigh'],
  ['sale', 'sail'],
  ['sight', 'site'],
  ['tail', 'tale'],
  ['through', 'threw'],
  ['its', "it's"],
  ['your', "you're"],
  ['whose', "who's"],
  ['a.m.', 'a.m'],
  ['p.m.', 'p.m', 'pm'],
  ['color', 'colour'],
  ['mom', 'mum'],
  ['aah', 'ah', 'are'],
]

const HOMOPHONE_INDEX = (() => {
  const map = new Map<string, number>()
  HOMOPHONE_GROUPS.forEach((group, idx) => {
    for (const w of group) map.set(w, idx)
  })
  return map
})()

const normPronKey = (ipa: string) =>
  ipa
    .split(/[,;]/)[0]
    .replace(/\(r\)/gi, '')
    .replace(/[/ˈˌː:\s().-]/g, '')
    .replace(/ɡ/g, 'g')
    .toLowerCase()

const normSpokenHw = (hw: string) => hw.trim().toLowerCase().replace(/[-\s]+/g, ' ')

function soundsIdentical(a: StudyWord, b: StudyWord): boolean {
  if (a.audio && b.audio && a.audio === b.audio) return true
  const ha = a.hw.trim().toLowerCase()
  const hb = b.hw.trim().toLowerCase()
  if (ha && hb && normSpokenHw(ha) === normSpokenHw(hb)) return true
  const ga = HOMOPHONE_INDEX.get(ha)
  if (ga !== undefined && ga === HOMOPHONE_INDEX.get(hb)) return true
  const ia = normPronKey(a.ipa)
  const ib = normPronKey(b.ipa)
  if (ia && ib && ia === ib) return true
  return false
}

/** 干扰项：同一本书里的词。选义题挑词性相同、释义不同的；填空和听音题挑首字母相同、长度相近的，短语优先配短语
 * （书里短语不够时也用单词，免得只剩正确答案一个选项）；听音题排除同音词与同音频项。 */
export function distractors(words: StudyWord[], target: StudyWord, kind: QuizKind, seed: number): string[] {
  const scored: [number, StudyWord][] = []
  const meaningOf = (w: StudyWord) => w.quizMeaning || w.meaning
  const tMeaning = meaningOf(target)
  const tCore = coreZh(tMeaning)
  for (const w of words) {
    if (w.id === target.id || w.hw.toLowerCase() === target.hw.toLowerCase()) continue
    let score = hashSeed(w.id + seed) % 100
    if (kind === 'meaning') {
      const wMeaning = meaningOf(w)
      if (!wMeaning || (tCore && wMeaning.includes(tCore))) continue
      if (w.pos && w.pos === target.pos) score += 60
      if (Math.abs(w.order - target.order) < 60) score += 40
    } else {
      if (kind === 'listen' && soundsIdentical(target, w)) continue
      if (w.isPhrase === target.isPhrase) score += 1000
      if (w.hw[0] && w.hw[0].toLowerCase() === target.hw[0].toLowerCase()) score += 120
      score += Math.max(0, 60 - Math.abs(w.hw.length - target.hw.length) * 20)
    }
    scored.push([score, w])
  }
  scored.sort((a, b) => b[0] - a[0])
  const keys = new Set<string>([kind === 'meaning' ? tMeaning : target.hw.toLowerCase()])
  const picks: string[] = []
  for (const [, w] of scored) {
    const key = kind === 'meaning' ? meaningOf(w) : w.hw.toLowerCase()
    if (keys.has(key)) continue
    keys.add(key)
    picks.push(w.id)
    if (picks.length === 3) break
  }
  return shuffle([target.id, ...picks], seed)
}

function minListenOptions(words: StudyWord[]): number {
  return Math.min(4, Math.max(2, words.length))
}

function makeQuizStep(
  words: StudyWord[],
  w: StudyWord,
  p: Progress,
  s: StudySettings,
  salt: number,
): Step {
  const can = available(w, s)
  const order = [...quizPrefs(w, p, salt), ...(['meaning', 'cloze', 'spell', 'listen'] as QuizKind[])]
  const tried = new Set<QuizKind>()
  for (const kind of order) {
    if (tried.has(kind) || !can[kind]) continue
    tried.add(kind)
    if (kind === 'spell') return { id: w.id, kind, options: undefined }
    const options = distractors(words, w, kind, salt)
    // 听音题必须凑足无歧义干扰项（排除了同音/同音频词后仍不够则安全降级到可靠题型）
    if (kind === 'listen' && words.length >= 2 && options.length < minListenOptions(words)) continue
    return { id: w.id, kind, options }
  }
  return { id: w.id, kind: 'meaning', options: distractors(words, w, 'meaning', salt) }
}

function assembleSteps(
  words: StudyWord[],
  byId: Map<string, StudyWord>,
  reviewIds: string[],
  newIds: string[],
  p: Progress,
  s: StudySettings,
  now: number,
): Step[] {
  const steps: Step[] = []
  const quiz = (id: string, salt: number): Step => makeQuizStep(words, byId.get(id) as StudyWord, p, s, now + salt)
  // 先复习（注意力最好的时候），再学新词：5 个一组，先认识，再打乱顺序回忆
  reviewIds.forEach((id, i) => steps.push(quiz(id, i)))
  for (let g = 0; g < newIds.length; g += 5) {
    const group = newIds.slice(g, g + 5)
    group.forEach((id) => steps.push({ id, kind: 'intro' }))
    shuffle(group, now + g).forEach((id, i) => steps.push(quiz(id, 1000 + g + i)))
  }
  return steps
}

export function buildSession(words: StudyWord[], bookId: string, p: Progress, s: StudySettings, now: number,
  opts: { unit?: number; reviewOnly?: boolean } = {}): Session {
  const byId = new Map(words.map((w) => [w.id, w]))
  const plan = todayPlan(words, p, s, now)
  const reviewIds = plan.due.slice(0, 120)
  const unit = opts.unit !== undefined && Number.isInteger(opts.unit) && opts.unit >= 0 ? opts.unit : undefined
  const newIds = opts.reviewOnly ? [] : unit !== undefined ? nextNew(words, p, Math.max(5, s.dailyNew), unit) : plan.fresh
  const steps = assembleSteps(words, byId, reviewIds, newIds, p, s, now)
  const session: Session = { id: `s${now}`, bookId, started: now, steps, index: 0, graded: {}, newIds, reviewIds }
  if (unit !== undefined && words.some((w) => w.unit === unit)) {
    session.unit = unit
  }
  return session
}

/** 按指定词集合（例如收藏生词或其待复习子集）建一轮定向练习，干扰项仍从整本书词池里取。 */
export function buildWordSetSession(
  pool: StudyWord[],
  targetIds: readonly string[],
  bookId: string,
  p: Progress,
  s: StudySettings,
  now: number,
): Session {
  const byId = new Map(pool.map((w) => [w.id, w]))
  const unique: string[] = []
  const seen = new Set<string>()
  for (const id of targetIds) {
    if (!seen.has(id) && byId.has(id)) {
      seen.add(id)
      unique.push(id)
    }
  }
  const cardOf = (id: string) => (Object.prototype.hasOwnProperty.call(p.cards, id) ? p.cards[id] : undefined)
  const due = unique
    .filter((id) => {
      const c = cardOf(id)
      return !!c && c.due <= now
    })
    .sort((a, b) => cardOf(a)!.due - cardOf(b)!.due)
  const learnedNotDue = unique.filter((id) => {
    const c = cardOf(id)
    return !!c && c.due > now
  })
  const unseen = unique.filter((id) => !cardOf(id))
  const reviewIds = [...due, ...learnedNotDue].slice(0, 120)
  const newIds = unseen.slice(0, 120)
  const steps = assembleSteps(pool, byId, reviewIds, newIds, p, s, now)
  return { id: `s${now}`, bookId, started: now, steps, index: 0, graded: {}, newIds, reviewIds }
}

/* ---------- 作答与评分 ---------- */

/** 答错 Again；用了提示或答得慢 Hard；答对 Good；拼写又快又对 Easy。 */
export function gradeFor(kind: QuizKind, correct: boolean, ms: number, hinted: boolean): Grade {
  if (!correct) return Rating.Again
  if (hinted) return Rating.Hard
  const slow = kind === 'spell' ? 20000 : 9000
  if (ms > slow) return Rating.Hard
  if (kind === 'spell' && ms < 6000) return Rating.Easy
  return Rating.Good
}

/** 记一次作答。每个词一轮里只有第一次作答更新记忆和统计；答错的几题之后换题型重练（最多两次），不再评分。 */
export function answer(p: Progress, words: StudyWord[], step: Step, correct: boolean, grade: Grade, value: string,
  now: number, retention = 0.9): Progress {
  const sess = p.session
  if (!sess || step.kind === 'intro') return p
  let next: Progress = inheritProgressRev(p, { ...p, session: { ...sess, pending: { correct, value } } })
  const first = !Object.prototype.hasOwnProperty.call(sess.graded, step.id) && !step.retry
  if (first) {
    const prevCard = Object.prototype.hasOwnProperty.call(p.cards, step.id) ? p.cards[step.id] : undefined
    next = inheritProgressRev(p, {
      ...next,
      cards: { ...next.cards, [step.id]: review(prevCard, grade, now, retention) },
      session: { ...(next.session as Session), graded: { ...sess.graded, [step.id]: grade } },
      mistakes: correct ? next.mistakes : [step.id, ...next.mistakes.filter((x) => x !== step.id)].slice(0, 300),
    })
    next = bumpDay(next, { r: 1, c: correct ? 1 : 0, n: !prevCard && sess.newIds.includes(step.id) ? 1 : 0 }, dayKey(new Date(now)))
  }
  if (!correct) {
    const steps = [...(next.session as Session).steps]
    const retries = steps.filter((x) => x.id === step.id && x.kind !== 'intro' && x.retry).length
    const w = words.find((x) => x.id === step.id)
    if (retries < 2 && w) {
      let kind: QuizKind = step.kind === 'meaning' ? (w.cloze ? 'cloze' : (w.audio && !w.hw.includes('/')) ? 'listen' : 'meaning') : 'meaning'
      let options = distractors(words, w, kind, now)
      if (kind === 'listen' && words.length >= 2 && options.length < minListenOptions(words)) {
        kind = 'meaning'
        options = distractors(words, w, kind, now)
      }
      const at = Math.min(steps.length, sess.index + 4)
      steps.splice(at, 0, { id: step.id, kind, retry: true, options })
      next = inheritProgressRev(p, { ...next, session: { ...(next.session as Session), steps } })
    }
  }
  return next
}

/** 进入下一步。seconds 是这一步用的时间，封顶 90 秒，免得挂机把统计撑大。 */
export function advance(p: Progress, seconds: number, now: number): Progress {
  const s = p.session
  if (!s) return p
  const index = s.index + 1
  const next = bumpDay(p, { t: Math.max(0, Math.min(90, Math.round(seconds))) }, dayKey(new Date(now)))
  return inheritProgressRev(p, { ...next, session: { ...s, index, pending: undefined, finished: index >= s.steps.length ? now : undefined } })
}

export function sessionStats(s: Session) {
  const graded = Object.values(s.graded)
  const correct = graded.filter((g) => g !== Rating.Again).length
  return { total: graded.length, correct, accuracy: graded.length ? Math.round((correct / graded.length) * 100) : 0 }
}

/** 恢复已持久化会话或运行时音频加载/解码失败时，若当前 listen 步骤不可用，无缝切换为可作答的非听力题型，保留原进度与有音频词流程。 */
export function repairUnavailableListenStep(
  p: Progress,
  words: StudyWord[],
  s: StudySettings,
  forceFallback = false,
): Progress {
  const sess = p.session
  if (!sess || sess.index >= sess.steps.length) return p
  const step = sess.steps[sess.index]
  if (step.kind !== 'listen') return p
  const w = words.find((x) => x.id === step.id)
  if (!w) return p
  if (!forceFallback && w.audio && !w.hw.includes('/')) return p
  const steps = [...sess.steps]
  if (sess.pending) {
    if (forceFallback || !w.cloze) return p
    steps[sess.index] = { ...step, kind: 'cloze' }
    return inheritProgressRev(p, { ...p, session: { ...sess, steps } })
  }
  const can = available(w, s)
  const fallback: QuizKind = can.cloze ? 'cloze' : can.meaning ? 'meaning' : can.spell ? 'spell' : 'meaning'
  steps[sess.index] = {
    ...step,
    kind: fallback,
    options: fallback === 'spell' ? undefined : distractors(words, w, fallback, sess.started + sess.index),
  }
  return inheritProgressRev(p, { ...p, session: { ...sess, steps } })
}

/** 恢复历史持久化会话或例句屏蔽后，若当前未作答 cloze 步骤已失去有效挖空题干，无缝切换为安全可作答的题型（保留索引、统计、pending 与调度）。 */
export function repairUnavailableClozeStep(
  p: Progress,
  words: StudyWord[],
  s: StudySettings,
  audioKnownBroken = false,
): Progress {
  const sess = p.session
  if (!sess || sess.index >= sess.steps.length) return p
  if (sess.pending) return p
  const step = sess.steps[sess.index]
  if (step.kind !== 'cloze') return p
  const w = words.find((x) => x.id === step.id)
  if (!w || w.cloze) return p
  const salt = sess.started + sess.index
  const can = available(w, s)
  let fallback: QuizKind = 'meaning'
  let options: string[] | undefined
  if (can.meaning) {
    fallback = 'meaning'
    options = distractors(words, w, 'meaning', salt)
  } else if (can.listen && !audioKnownBroken) {
    const listenOpts = distractors(words, w, 'listen', salt)
    if (words.length < 2 || listenOpts.length >= minListenOptions(words)) {
      fallback = 'listen'
      options = listenOpts
    } else if (can.spell) {
      fallback = 'spell'
    } else {
      fallback = 'meaning'
      options = distractors(words, w, 'meaning', salt)
    }
  } else if (can.spell) {
    fallback = 'spell'
  } else {
    fallback = 'meaning'
    options = distractors(words, w, 'meaning', salt)
  }
  const steps = [...sess.steps]
  steps[sess.index] = { ...step, kind: fallback, options }
  return inheritProgressRev(p, { ...p, session: { ...sess, steps } })
}

export const masteredCount = (p: Progress, ids?: string[]) =>
  (ids || Object.keys(p.cards)).filter((id) => isMastered(p.cards[id])).length

export const learnedCount = (p: Progress, ids?: string[]) => (ids || Object.keys(p.cards)).filter((id) => p.cards[id]).length
