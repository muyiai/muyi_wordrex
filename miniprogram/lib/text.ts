// 页面展示用的纯函数（不碰 wx，可以单测）
import { BookWord, Entry, Example, Sense, StageCode, Unit } from './types'

export const TAG_NAMES: Record<string, string> = {
  zk: '中考', gk: '高考', cet4: '四级', cet6: '六级', ky: '考研', toefl: '托福', ielts: '雅思', gre: 'GRE',
}

export function sensesText(senses: Sense[]): string {
  return senses.map((s) => (s.pos ? `${s.pos} ${s.zh}` : s.zh)).join('；')
}

const TRUNCATED_NOTE_RE = /^[（(][^）)]*$/
const LEADING_ORPHAN_CLOSE_RE = /^[）)]\s*/
// 剥离教材印刷中第二词性音标粘在前一义项末尾的裸 /IPA/（如 sh-pep-b1 graduate 的「毕业；获得学位/ˈgrædʒuət/」），保留括号内形态注与全部后续真义项
const TRAILING_BARE_IPA_RE = /\s*\/[^/\u4e00-\u9fff]{2,35}\/\s*$/

function cleanSenseForDisplay(s: Sense): Sense | null {
  const raw = (s.zh || '').trim()
  if (!raw || TRUNCATED_NOTE_RE.test(raw)) return null
  // 清理旧册遗留孤立前闭括号（如 jh-pep-7a found 的「）找到；发现」）与义项末尾粘连的裸音标，不改动原书数据与 908 指纹
  const zh = raw.replace(LEADING_ORPHAN_CLOSE_RE, '').replace(TRAILING_BARE_IPA_RE, '').trim()
  if (!zh) return null
  return zh === s.zh ? s : { pos: s.pos, zh }
}

/** 详情页展示的课本释义：过滤未闭合残缺形态注并去掉孤立前闭括号。 */
export function textbookMeaning(word: BookWord): string {
  const usable = word.senses.map(cleanSenseForDisplay).filter((s): s is Sense => s !== null)
  return usable.length ? sensesText(usable) : ''
}

/** 词条是否与普通词典语义匹配：
 * 1) 人名（word.kind === 'name'）共享普通词词条（如 Bill/bill、Green/green、Wood/wood）；
 * 2) 全大写缩略词（word.kind === 'abbr' 且 /^[A-Z]{2,}$/，如 sh-hj-b3 FAST 中国天眼、sh-bsd-b2 MR 混合现实）与非全大写普通词条；
 * 3) 带缩略点缩写 No.（number 缩写）与普通词 no；
 * 4) 拓展专名（word.kind === 'proper' 且 !word.req，如 sh-hj-b1 Guy 盖伊）与全小写普通词词条。
 * 以上情形仅保留同音英美读音与音标，严格隔离普通词典义项、例句、例句音频、搭配、词族、近反义词与考试标签，且绝不改变 wordId、hw、sense_id 或同名普通词。 */
export function lexicalEntryFor(word: BookWord, entry?: Entry): Entry | undefined {
  if (!entry) return undefined
  if (word.kind === 'name' && entry.kind !== 'name') return undefined
  const hw = word.hw.trim()
  const ew = (entry.w || '').trim()
  if (word.kind === 'abbr' && /^[A-Z]{2,}$/.test(hw)) {
    if (ew && ew !== hw) return undefined
    if (word.id.endsWith('_abbr') && entry.src === 'atlas') return undefined
  }
  if (word.kind === 'abbr' && hw === 'No.' && ew.toLowerCase() === 'no') return undefined
  // 上午/午前 am 与 下午/午后 pm：教材按时间缩写教，隔离共享的动词 am（是）或 ECDICT 无关义（出纳员）
  const tbZh = textbookMeaning(word)
  if (word.id === 'am' && ((word.ipa && /eɪ\s*ˈ?em/i.test(word.ipa)) || (/[上午午前]/.test(tbZh) && /上午|午前/.test(tbZh)))) {
    return undefined
  }
  if (word.id === 'pm' && /下午|午后/.test(tbZh)) {
    return undefined
  }
  if (word.id === 'used' && entry.lemma === 'use') {
    return undefined
  }
  if (word.kind === 'proper' && !word.req && ew && ew === ew.toLowerCase() && hw !== hw.toLowerCase()) {
    return undefined
  }
  return entry
}

/** 列表里显示的释义：课本释义优先（更贴近课堂）；若课本释义仅剩未闭合括号形态注（如 jh-pep-7a do/find）或为空，则回退词典主释义，避免破坏旧册 908 指纹。 */
export function shortMeaning(word: BookWord, entry?: Entry): string {
  const usable = word.senses.map(cleanSenseForDisplay).filter((s): s is Sense => s !== null)
  if (usable.length) return sensesText(usable)
  if (word.hw.trim().toLowerCase() === 'am/is') {
    return 'v. 是（be 的第一、第三人称单数现在式）'
  }
  const lex = lexicalEntryFor(word, entry)
  if (lex && lex.senses.length) return sensesText(lex.senses.slice(0, 2))
  return word.senses.length ? sensesText(word.senses) : ''
}

// 答题前（选义选项 / 拼写题面）剥离可能泄露答案或拼写线索的英文别名/展开/不规则词形/形态注，仅保留中文主释义；新词卡片、答后反馈与详情页仍展示完整释义
const QUIZ_LEAD_ALIAS_RE = /^(?:=\s*[A-Za-z][A-Za-z0-9 '’.,/\-]*[；;，,\s]*|also\s+[A-Za-z][A-Za-z'’\-]*\s*|[a-z][a-z'’\-]*,\s*[a-z][a-z'’\-]*(?:,\s*[a-z][a-z'’\-]*)*\s+)(?=[（(《]?[\u4e00-\u9fff])/
const QUIZ_TRAIL_ALIAS_RE = /\s*=\s*[A-Za-z][A-Za-z0-9 '’.,/\-]*$/
const QUIZ_LATIN_PAREN_RE = /[（(][^()（）]*[A-Za-z][^()（）]*[）)]\s*/g
// be/have/do 屈折形式在作答前保留中文动词义与中文形态说明，但隐去英文原形 be/have/do，避免泄题或与其他人称选项雷同
const MORPH_LEMMA_GLOSS: Record<string, string> = {
  be: '是',
  have: '有',
  do: '做，干',
}
const MORPH_PAREN_RE = /[（(]\s*(?:动词\s*)?(be|have|do)\s*的\s*([^()（）]*[\u4e00-\u9fff][^()（）]*)[）)]/gi
const MORPH_BARE_RE = /^(?:动词\s*)?(be|have|do)\s*的\s*([\u4e00-\u9fff][^；;，,]*)$/i

function sanitizeMorphologyForQuiz(zh: string): string {
  // 1) 裸形态说明（如 "do的过去式" / "have的第三人称单数现在式"）-> "做，干（过去式）" / "有（第三人称单数现在式）"
  const bare = zh.match(MORPH_BARE_RE)
  if (bare) {
    const gloss = MORPH_LEMMA_GLOSS[bare[1].toLowerCase()]
    return `${gloss}（${bare[2].trim()}）`
  }
  // 2) 括号形态说明（如 "（have 的第三人称单数现在式）" 或 "是（动词be 的第一人称单数现在式）"）：
  //    隐去英文词干，保留中文形态；若括号外无实质中文主词义，补回对应中文主词义
  let out = zh
  let sawLemma = ''
  out = out.replace(MORPH_PAREN_RE, (_m, lemma: string, desc: string) => {
    sawLemma = lemma.toLowerCase()
    return `（${desc.trim()}）`
  })
  if (sawLemma) {
    const outside = out.replace(/[（(][^()（）]*[）)]/g, '').replace(/[；;，,\s]+/g, '').trim()
    if (!outside) {
      out = `${MORPH_LEMMA_GLOSS[sawLemma]}${out.trim()}`
    }
  }
  return out
}

function stripAcronymSpoiler(zh: string, word: BookWord): string {
  if (word.kind !== 'abbr' && !/^[A-Z]{2,}$/.test(word.hw.trim()) && word.id !== 'the_world_wide_web') {
    return zh
  }
  const tokens: string[] = []
  const hw = word.hw.trim()
  if (/^[A-Z]{2,}$/.test(hw)) tokens.push(hw)
  if (word.id === 'the_world_wide_web') tokens.push('WWW')
  let cur = zh
  for (const tok of tokens) {
    const escaped = tok.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    // 剥离如「，DVD光盘」末尾重复缩写分句或「WWW万维网」前缀缩写（前提是剩余仍有中文释义）
    const noClause = cur.replace(new RegExp(`[，,；;]\\s*${escaped}[^，,；;]*$`), '').trim()
    if (noClause && /[\u4e00-\u9fff]/.test(noClause)) cur = noClause
    const noLead = cur.replace(new RegExp(`^${escaped}\\s*(?=[\u4e00-\u9fff])`), '').trim()
    if (noLead && /[\u4e00-\u9fff]/.test(noLead)) cur = noLead
  }
  return cur
}

function stripQuizSpoilers(s: Sense, word: BookWord): Sense | null {
  const cleaned = cleanSenseForDisplay(s)
  if (!cleaned) return null
  let zh = sanitizeMorphologyForQuiz(cleaned.zh)
  // 多轮剥离支持嵌套括号（如「米（美式英语：meter /ˈmiːtə(r)/）」）
  for (let i = 0; i < 3; i++) {
    const next = zh.replace(QUIZ_LATIN_PAREN_RE, '')
    if (next === zh) break
    zh = next
  }
  zh = zh.replace(QUIZ_LEAD_ALIAS_RE, '').replace(QUIZ_TRAIL_ALIAS_RE, '').trim()
  zh = stripAcronymSpoiler(zh, word)
  zh = zh.replace(/^[；;，,\s]+|[；;，,\s]+$/g, '').trim()
  if (!zh || !/[\u4e00-\u9fff]/.test(zh)) return null
  return { pos: cleaned.pos, zh }
}

/** 作答前题面/选义选项用的防泄题中文主释义：剥离 `= alias`、`（= ...）`、`（NAmE/BrE ...）`、`（read /.../ 的过去式）` 等含英文提示的说明；剥离为空时安全回退 shortMeaning。 */
export function quizMeaning(word: BookWord, entry?: Entry): string {
  const safe = word.senses.map((s) => stripQuizSpoilers(s, word)).filter((s): s is Sense => s !== null)
  if (safe.length) return sensesText(safe)
  if (word.hw.trim().toLowerCase() === 'am/is') {
    return 'v. 是（第一、第三人称单数现在式）'
  }
  const lex = lexicalEntryFor(word, entry)
  if (lex && lex.senses.length) {
    const safeDict = lex.senses.slice(0, 2).map((s) => stripQuizSpoilers(s, word)).filter((s): s is Sense => s !== null)
    if (safeDict.length) return sensesText(safeDict)
  }
  return shortMeaning(word, entry)
}

/** 词光每个词有两条例句：ex[0] 日常短句，ex[1] 雅思语境长句。小学、初中只给短句。 */
export function examplesFor(entry: Entry, stage: StageCode): Example[] {
  const ex = entry.ex || []
  return stage === 'sh' ? ex : ex.slice(0, 1)
}

export function collocations(entry: Entry): { en: string; zh: string }[] {
  return (entry.col || []).map((c) => {
    const [en, zh = ''] = c.split('｜')
    return { en, zh }
  })
}

export function unitStats(unit: Unit): { total: number; req: number } {
  return { total: unit.words.length, req: unit.words.filter((w) => w.req).length }
}

const IPA_VOWEL_RUN = /[aeiouɑɒæɔəɜɛɪʊʌɚ]+/g

function firstIpa(raw: string): string {
  return raw.split(/[,;]/)[0].trim()
}

function stripIpaDecor(ipa: string): string {
  return ipa
    .replace(/[/ˈˌː:\s.()-]/g, '')
    .replace(/ɡ/g, 'g')
    .toLowerCase()
}

function stressedSyllableIndex(ipa: string): number {
  const idx = ipa.indexOf('ˈ')
  if (idx < 0) return -1
  const before = stripIpaDecor(ipa.slice(0, idx))
  return (before.match(IPA_VOWEL_RUN) || []).length
}

function endsWeakAte(core: string): boolean {
  return core.endsWith('ət') || (core.endsWith('ɪt') && !core.endsWith('eɪt'))
}

/** 仅当课本音标与词典英音存在明确同形异音冲突（重音落点位移、-s/-z、-eɪt/-ət 或上午义 am /ˌeɪˈem/ vs /æm/）时优先展示课本音标。
 * 若课本首义为动词（如 sh-pep-x1 U5 estimate vt.）但原书仅印了弱读名词音标 /ˈestɪmət/，而词典本身就是正确动词音标 /ˈestɪmeɪt/，则不判作冲突，保留动词读音展示。 */
function conflictsWithTextbookIpa(textbookIpa: string, dictUk: string, firstPos = ''): boolean {
  const tb = firstIpa(textbookIpa)
  const du = firstIpa(dictUk)
  if (!tb || !du) return false
  const tbCore = stripIpaDecor(tb)
  const duCore = stripIpaDecor(du)
  if (!tbCore || !duCore) return false

  // 1) 双方均标有主重音且重音落点音节不同（如 update n. /ˈʌpdeɪt/ vs v. /ˌʌpˈdeɪt/，content /kənˈtent/ vs /ˈkɒntent/）
  const tbStress = stressedSyllableIndex(tb)
  const duStress = stressedSyllableIndex(du)
  if (tbStress >= 0 && duStress >= 0 && tbStress !== duStress) {
    return true
  }

  if (tbCore === duCore) return false

  // 2) 末尾清浊对立（如 excuse v. /ɪkskjuːz/ vs n. /ɪkˈskjuːs/）
  if (
    tbCore.length > 2
    && tbCore.slice(0, -1) === duCore.slice(0, -1)
    && ((tbCore.endsWith('z') && duCore.endsWith('s')) || (tbCore.endsWith('s') && duCore.endsWith('z')))
  ) {
    return true
  }

  // 3) -ate 动名/形异读（如 graduate v. /ˈɡrædʒueɪt/ vs n. /ˈɡrædʒuət/；排除 -eɪt 本身含 ɪt 后缀的误判；
  //    当课本首义明确为动词且词典已是动词 -eɪt 时，如 sh-pep-x1 estimate vt. 纸面仅印 /ˈestɪmət/，仍优先展示动词音标）
  if (tbCore.endsWith('eɪt') && endsWeakAte(duCore)) {
    return true
  }
  if (endsWeakAte(tbCore) && duCore.endsWith('eɪt')) {
    if (/^v[ti]?\./i.test(firstPos.trim())) return false
    return true
  }

  // 4) 上午义 am（如 sh-wy-b2 /ˌeɪˈem/）与动词 am（/æm/）的明确异读
  if (tbCore === 'eɪem' && duCore === 'æm') {
    return true
  }

  // 5) 典型元音/缩写异读同形词（lead /led/ vs /liːd/、read /red/ vs /riːd/、wind /waɪnd/ vs /wɪnd/、
  //    tear /tɪə(r)/ vs /teə(r)/、bow /baʊ/ vs /bəʊ/、live /laɪv/ vs /lɪv/、Polish /ˈpəʊlɪʃ/ vs polish /ˈpɒlɪʃ/、
  //    buffet /ˈbʌfɪt/ vs /ˈbʊfeɪ/、IT /ˌaɪ ˈtiː/ vs it /ɪt/、ID /ˌaɪ ˈdiː/ vs id /id/、MR /ˌem ˈɑː(r)/ vs Mr /mɪstə(r)/、No. /ˈnʌmbə(r)/ vs no /nəʊ/）
  const tbNoR = tbCore.replace(/r$/, '')
  const duNoR = duCore.replace(/r$/, '')
  const VOWEL_HETERONYM_PAIRS: readonly [string, string][] = [
    ['led', 'lid'],
    ['red', 'rid'],
    ['waɪnd', 'wɪnd'],
    ['tɪə', 'teə'],
    ['baʊ', 'bəʊ'],
    ['laɪv', 'lɪv'],
    ['pəʊlɪʃ', 'pɒlɪʃ'],
    ['pəʊlɪʃ', 'pɑlɪʃ'],
    ['bʌfɪt', 'bʊfeɪ'],
    ['bʌfɪt', 'bəfeɪ'],
    ['aɪti', 'ɪt'],
    ['jues', 'ʌs'],
    ['aɪdi', 'ɪd'],
    ['aɪdi', 'id'],
    ['emɑ', 'mɪstə'],
    ['nʌmbə', 'nəʊ'],
  ]
  if (VOWEL_HETERONYM_PAIRS.some(([a, b]) => (tbNoR === a && duNoR === b) || (tbNoR === b && duNoR === a))) {
    return true
  }

  return false
}

/** 展示用词头：仅在显示层清理原书跨行粘到尾部的中文省略号（如 jh-pep-7a How old ...?……），不改原始字段与指纹。 */
export function displayHeadword(hw: string): string {
  return hw.replace(/……+$/, '').trim()
}

const PHRASE_FUNC_WORDS = new Set([
  'a', 'an', 'the', 'of', 'in', 'on', 'at', 'to', 'for', 'or', 'and', 'da', 'de', 'van', 'von',
])

/** 判断音标是否仅为多词短语/专名中某一个（或部分）单词的局部音标（如 come on /kʌm/、of course /kɔː(r)s/、
 * air conditioner /kənˈdɪʃənə(r)/、Pacific Ocean /ˈəʊʃn/、John Adams /ˈædəms/、Big Ben /ben/、
 * National Stadium /ˈsteɪdiəm/、Caribbean Sea /ˌkærəˈbiːən/、Great Barrier Reef /ˈbæriə//riːf/）。
 * 完整短语音标（如 post office /ˈpəʊst ˌɒfɪs/、have/has /hæv; hæz/、am/is /æm; ɪz/、
 * fairy tale /feəri/,/feri//teɪl/、Walt Disney /wɔːlt//dɪzni/、Cape Town /ˈkeɪptaʊn/）照常保留。 */
export function isPartialPhraseIpa(hw: string, ipa: string): boolean {
  const stripped = hw
    .replace(/\([^)]*\)|（[^）]*）/g, ' ')
    .replace(/\s*=\s*.*$/, '')
    .replace(/\.{2,}|…+/g, ' ')
    .trim()
  const tokens = stripped.split(/\s+/).filter((t) => /[A-Za-z]/.test(t))
  if (tokens.length < 2) return false
  const trimmed = ipa.trim()
  if (!trimmed) return false
  const content = tokens.filter((t) => !PHRASE_FUNC_WORDS.has(t.replace(/[^A-Za-z]/g, '').toLowerCase()))
  const effTokens = content.length >= 2 ? content : tokens

  // 多段斜杠音标（如 /wɔːlt//dɪzni/、/feəri/,/feri//teɪl/ 或 /ˈwɒdzwɜːθ/ /ˈlɒŋˌfeləʊ/）：
  // 先按双斜杠或带空格斜杠分段，避免把单段内的逗号读音变体拆断
  if (trimmed.includes('//') || /\/\s+\//.test(trimmed)) {
    const segs = trimmed.split(/\/\/|\/\s+\//).map((s) => s.split(/[;,]/)[0].replace(/^\/|\/$/g, '').trim()).filter(Boolean)
    if (segs.length >= effTokens.length) return false
    const totalContent = effTokens.reduce((sum, t) => sum + t.replace(/[^A-Za-z]/g, '').length, 0)
    const phonemes = segs.join('').replace(/\(r\)/gi, '').replace(/[/ˈˌː:.'\-\s]/g, '')
    return phonemes.length < Math.ceil(totalContent * 0.65)
  }

  const primary = trimmed.split(/[;,]/)[0].trim()
  if (!primary) return false
  const inner = primary.replace(/^\/|\/$/g, '').trim()
  if (/\s/.test(inner)) return false

  // 无空格单段音标：仅当音素总长覆盖整条短语/复合专名时保留，不再因单个多音节词自带 ˈ+ˌ 就放行
  const totalLetters = effTokens.reduce((sum, t) => sum + t.replace(/[^A-Za-z]/g, '').length, 0)
  const maxTokenLetters = Math.max(...effTokens.map((t) => t.replace(/[^A-Za-z]/g, '').length))
  const phonemes = inner.replace(/\(r\)/gi, '').replace(/[ˈˌː:.'-]/g, '')
  if (
    (inner.match(/ˈ/g) || []).length >= 2
    && effTokens.length === 2
    && phonemes.length >= Math.ceil(totalLetters * 0.70)
  ) {
    return false
  }
  if (phonemes.length >= Math.max(maxTokenLetters + 3, Math.ceil(totalLetters * 0.72))) {
    return false
  }
  return true
}

/** 音标：词光（带重音、英美两种）优先，其次课本；若课本标注明确异读（如 excuse v. / graduate v. / buffet v. / IT / MR / No. / 上午 am）或并列双词形（am/is、have/has），按教材语境修正；多词短语若仅有局部单词音标则不当作整条短语全音标展示。 */
export function phonetics(word: BookWord, entry?: Entry): { uk: string; us: string } {
  const safeIpa = (ipa?: string): string => (ipa && !isPartialPhraseIpa(word.hw, ipa) ? ipa : '')
  const wordIpa = safeIpa(word.ipa)
  const entryUk = safeIpa(entry?.uk)
  const entryUs = safeIpa(entry?.us)
  if (wordIpa && word.hw.includes('/') && wordIpa.includes(';')) {
    return { uk: wordIpa, us: '' }
  }
  if (wordIpa && word.kind === 'abbr' && !lexicalEntryFor(word, entry)) {
    return { uk: wordIpa, us: '' }
  }
  if (wordIpa && entryUk && conflictsWithTextbookIpa(wordIpa, entryUk, word.senses[0]?.pos || '')) {
    return { uk: wordIpa, us: '' }
  }
  return { uk: entryUk || wordIpa || '', us: entryUk ? entryUs : '' }
}

export type MediaKind = 'img' | 'thumb' | 'uk' | 'us' | 'ex'
const MEDIA_BIT: Record<MediaKind, number> = { img: 0, thumb: 0, uk: 2, us: 4, ex: 8 }

/** 词典媒体只提供录音。支持同册跨单元异读词（如 record n./v.）由 word.aid/word.m 按单元覆盖英美音；不再按词典 ID 拼出插图 URL。 */
export function mediaUrl(base: string, kind: MediaKind, entry?: Entry, word?: BookWord): string {
  if (!base) return ''
  if (kind === 'ex' && word && !lexicalEntryFor(word, entry)) return ''
  if ((kind === 'uk' || kind === 'us') && word && typeof word.m === 'number') {
    if (!(word.m & MEDIA_BIT[kind]) || !word.aid) return ''
    return `${base.replace(/\/$/, '')}/audio/${kind}/${word.aid}.mp3`
  }
  if (!entry?.aid || !((entry.m || 0) & MEDIA_BIT[kind])) return ''
  return `${base.replace(/\/$/, '')}/audio/${kind}/${entry.aid}.mp3`
}

/** 词条首选发音地址：英音优先，其次美音；均不可用时返回空串。 */
export function primaryAudioUrl(base: string, entry?: Entry, word?: BookWord): { url: string; accent: 'uk' | 'us' | '' } {
  const uk = mediaUrl(base, 'uk', entry, word)
  if (uk) return { url: uk, accent: 'uk' }
  const us = mediaUrl(base, 'us', entry, word)
  if (us) return { url: us, accent: 'us' }
  return { url: '', accent: '' }
}

/** 只接受当前教材词义绑定的原创画稿。未升级的缓存没有 art 字段，会显示纯文字。 */
export function wordImageUrl(base: string, word: BookWord): string {
  const pattern = word.kind === 'name' ? /^wr1n-[0-9a-f]{24}$/ : /^wr1-[0-9a-f]{24}$/
  if (!base || typeof word.art !== 'string' || !pattern.test(word.art)) return ''
  return `${base.replace(/\/$/, '')}/art/${word.art}.webp`
}

export interface ImageSlot {
  token: number
  src: string
}

export interface ImageErrorLike {
  currentTarget?: { dataset?: { token?: number | string; src?: string } }
  detail?: { errMsg?: string }
}

/** 核验图片加载失败事件属于当前展示中的这次请求：核对不可变节点 token/src，并在 detail 含具体 URL 时额外拦截串台旧请求。 */
export function isCurrentImageError(currentSrc: string, currentToken: number, e?: ImageErrorLike): boolean {
  if (!currentSrc) return false
  const ds = e?.currentTarget?.dataset
  if (!ds || Number(ds.token) !== currentToken || ds.src !== currentSrc) return false
  const errMsg = e?.detail?.errMsg || ''
  const urlMatch = errMsg.match(/https?:\/\/[^\s'"]+/)
  if (urlMatch && urlMatch[0] !== currentSrc) return false
  return true
}

export function tagNames(entry?: Entry): string[] {
  return (entry?.tags || []).filter((t) => Object.prototype.hasOwnProperty.call(TAG_NAMES, t)).map((t) => TAG_NAMES[t])
}
