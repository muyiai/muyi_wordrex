// 页面展示用的纯函数（不碰 wx，可以单测）
import { BookWord, Entry, Example, Sense, StageCode, Unit } from './types'

export const TAG_NAMES: Record<string, string> = {
  zk: '中考', gk: '高考', cet4: '四级', cet6: '六级', ky: '考研', toefl: '托福', ielts: '雅思', gre: 'GRE',
}

export function sensesText(senses: Sense[]): string {
  return senses.map((s) => (s.pos ? `${s.pos} ${s.zh}` : s.zh)).join('；')
}

/** 列表里显示的释义：课本释义优先（更贴近课堂），没有时用词典的。 */
export function shortMeaning(word: BookWord, entry?: Entry): string {
  if (word.senses.length) return sensesText(word.senses)
  return entry ? sensesText(entry.senses.slice(0, 2)) : ''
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

/** 音标：词光（带重音、英美两种）优先，其次课本。 */
export function phonetics(word: BookWord, entry?: Entry): { uk: string; us: string } {
  return { uk: entry?.uk || word.ipa || '', us: entry?.us || '' }
}

export type MediaKind = 'img' | 'thumb' | 'uk' | 'us' | 'ex'
const MEDIA_BIT: Record<MediaKind, number> = { img: 0, thumb: 0, uk: 2, us: 4, ex: 8 }

/** 词典媒体只提供录音。保留旧接口的参数，但不再按词典 ID 拼出插图 URL。 */
export function mediaUrl(base: string, kind: MediaKind, entry?: Entry): string {
  if (!base || !entry?.aid || !((entry.m || 0) & MEDIA_BIT[kind])) return ''
  return `${base.replace(/\/$/, '')}/audio/${kind}/${entry.aid}.mp3`
}

/** 词条首选发音地址：英音优先，其次美音；均不可用时返回空串。 */
export function primaryAudioUrl(base: string, entry?: Entry): { url: string; accent: 'uk' | 'us' | '' } {
  const uk = mediaUrl(base, 'uk', entry)
  if (uk) return { url: uk, accent: 'uk' }
  const us = mediaUrl(base, 'us', entry)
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
