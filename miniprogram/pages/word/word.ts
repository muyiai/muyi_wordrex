import { MEDIA_BASE } from '../../config'
import { loadProgress } from '../../lib/progress-store'
import { source } from '../../lib/source'
import {
  collocations, examplesFor, ImageSlot, isCurrentImageError, mediaUrl, phonetics, sensesText, tagNames, wordImageUrl,
} from '../../lib/text'
import { Example, Sense } from '../../lib/types'
import { hasBookmark, STATUS_LABELS, wordStatus, WordStatus } from '../../lib/vocab'
import { loadBookmarks, toggleSavedWord } from '../../lib/vocab-store'

let audio: WechatMiniprogram.InnerAudioContext | undefined

Page({
  data: {
    state: 'loading' as 'loading' | 'ready' | 'error',
    error: '',
    bookId: '',
    unitIndex: 0,
    index: 0,
    count: 0,
    wordId: '',
    saved: false,
    status: '' as WordStatus | '',
    statusLabel: '',
    hw: '',
    uk: '',
    us: '',
    ukAudio: '',
    usAudio: '',
    exAudio: '',
    image: '',
    imageToken: 0,
    imageSlots: [] as ImageSlot[],
    imageFailed: false,
    tags: [] as string[],
    textbook: '', // 课本释义
    senses: [] as Sense[], // 词典义项
    examples: [] as Example[],
    cols: [] as { en: string; zh: string }[],
    fam: '', // 词族、近义、反义：一行文字
    syn: '',
    ant: '',
    tip: '',
    lemma: '',
  },

  onLoad(query: Record<string, string | undefined>) {
    this.setData({ bookId: query.book || '', unitIndex: Number(query.u || 0), index: Number(query.i || 0) })
    this.load()
  },

  onShow() {
    if (this.data.state === 'ready' && this.data.wordId) {
      this.refreshMeta(this.data.wordId)
    }
  },

  onUnload() {
    audio?.stop()
  },

  refreshMeta(wordId: string) {
    const saved = hasBookmark(loadBookmarks(), wordId)
    const cards = loadProgress().cards
    const card = Object.prototype.hasOwnProperty.call(cards, wordId) ? cards[wordId] : undefined
    const status = card ? wordStatus(card, Date.now()) : ''
    this.setData({
      saved,
      status,
      statusLabel: status ? STATUS_LABELS[status] : '',
    })
  },

  async load() {
    this.setData({ state: 'loading', imageSlots: [] })
    try {
      const [book, dict] = await Promise.all([source.book(this.data.bookId), source.bookDict(this.data.bookId)])
      const unit = book.units[this.data.unitIndex]
      const word = unit.words[this.data.index]
      const entry = dict[word.id]
      const { uk, us } = phonetics(word, entry)
      const image = wordImageUrl(MEDIA_BASE, word, entry)
      const imageToken = this.data.imageToken + 1
      wx.setNavigationBarTitle({ title: word.hw })
      this.setData({
        state: 'ready',
        count: unit.words.length,
        wordId: word.id,
        hw: word.hw,
        uk,
        us,
        ukAudio: mediaUrl(MEDIA_BASE, 'uk', entry),
        usAudio: mediaUrl(MEDIA_BASE, 'us', entry),
        exAudio: mediaUrl(MEDIA_BASE, 'ex', entry),
        image,
        imageToken,
        imageSlots: image ? [{ token: imageToken, src: image }] : [],
        imageFailed: false,
        tags: tagNames(entry),
        textbook: sensesText(word.senses),
        senses: entry ? entry.senses : [],
        examples: entry ? examplesFor(entry, book.stage) : [],
        cols: entry ? collocations(entry) : [],
        fam: (entry?.fam || []).join('；'),
        syn: (entry?.syn || []).join('；'),
        ant: (entry?.ant || []).join('；'),
        tip: entry?.tip || '',
        lemma: entry?.lemma || '',
      })
      this.refreshMeta(word.id)
    } catch (err) {
      this.setData({ state: 'error', error: (err as Error).message })
    }
  },

  onImageError(e?: WechatMiniprogram.CustomEvent) {
    if (this.data.imageFailed) return
    const slot = this.data.imageSlots[0]
    if (!slot || !isCurrentImageError(slot.src, slot.token, e)) return
    this.setData({ imageFailed: true })
  },

  toggleBookmark() {
    if (!this.data.wordId) return
    const { saved } = toggleSavedWord(this.data.wordId)
    this.setData({ saved })
  },

  play(e: WechatMiniprogram.TouchEvent) {
    const src = e.currentTarget.dataset.src as string
    if (!src) return
    audio = audio || wx.createInnerAudioContext()
    audio.stop()
    audio.src = src
    audio.play()
  },

  go(e: WechatMiniprogram.TouchEvent) {
    const index = this.data.index + (e.currentTarget.dataset.step as number)
    if (index < 0 || index >= this.data.count) return
    // redirectTo：返回键仍回到单元列表，而不是一个个词退回去
    wx.redirectTo({ url: `/pages/word/word?book=${this.data.bookId}&u=${this.data.unitIndex}&i=${index}` })
  },
})
