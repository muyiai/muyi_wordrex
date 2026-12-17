import { MEDIA_BASE } from '../../config'
import { createAudioPlayer } from '../../lib/audio'
import { loadProgress } from '../../lib/progress-store'
import { source } from '../../lib/source'
import {
  collocations, displayHeadword, displayTip, examplesForWord, ImageSlot, isCurrentImageError, lexicalEntryFor, mediaUrl, phonetics, tagNames, textbookMeaning, wordImageUrl,
} from '../../lib/text'
import { Example, Sense } from '../../lib/types'
import { hasBookmark, STATUS_LABELS, wordStatus, WordStatus } from '../../lib/vocab'
import { loadBookmarks, toggleSavedWord } from '../../lib/vocab-store'

const player = createAudioPlayer()
let loadSeq = 0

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
    playingAudio: '',
    audioError: '',
    image: '',
    imageToken: 0,
    imageSlots: [] as ImageSlot[],
    imageFailed: false,
    tags: [] as string[],
    textbook: '', // 课本释义
    senses: [] as Sense[], // 词典义项
    examples: [] as Example[],
    otherExamples: [] as Example[], // 词典其他词义例句（与本单元词性/重音不同，清晰区分且不播原例句音）
    cols: [] as { en: string; zh: string }[],
    fam: '', // 词族、近义、反义：一行文字
    syn: '',
    ant: '',
    tip: '',
    lemma: '',
  },

  onLoad(query: Record<string, string | undefined>) {
    player.stop()
    this.setData({ bookId: query.book || '', unitIndex: Number(query.u || 0), index: Number(query.i || 0) })
    this.load()
  },

  onShow() {
    if (this.data.state === 'ready' && this.data.wordId) {
      this.refreshMeta(this.data.wordId)
    }
  },

  onHide() {
    player.stop()
    if (this.data.playingAudio) this.setData({ playingAudio: '' })
  },

  onUnload() {
    player.stop()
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
    player.stop()
    const seq = ++loadSeq
    this.setData({ state: 'loading', imageSlots: [], playingAudio: '', audioError: '' })
    try {
      const [book, dict] = await Promise.all([source.book(this.data.bookId), source.bookDict(this.data.bookId)])
      if (seq !== loadSeq) return
      const unit = book.units[this.data.unitIndex]
      const word = unit.words[this.data.index]
      const entry = dict[word.id]
      const lex = lexicalEntryFor(word, entry)
      const { uk, us } = phonetics(word, entry)
      const image = wordImageUrl(MEDIA_BASE, word)
      const imageToken = this.data.imageToken + 1
      const hw = displayHeadword(word.hw)
      const exSplit = examplesForWord(word, lex, book.stage)
      wx.setNavigationBarTitle({ title: hw })
      this.setData({
        state: 'ready',
        count: unit.words.length,
        wordId: word.id,
        hw,
        uk,
        us,
        ukAudio: mediaUrl(MEDIA_BASE, 'uk', entry, word),
        usAudio: mediaUrl(MEDIA_BASE, 'us', entry, word),
        exAudio: exSplit.matchedExAudio ? mediaUrl(MEDIA_BASE, 'ex', lex, word) : '',
        playingAudio: '',
        audioError: '',
        image,
        imageToken,
        imageSlots: image ? [{ token: imageToken, src: image }] : [],
        imageFailed: false,
        tags: tagNames(lex),
        textbook: textbookMeaning(word),
        senses: lex ? lex.senses : [],
        examples: exSplit.matched,
        otherExamples: exSplit.other,
        cols: lex ? collocations(lex) : [],
        fam: (lex?.fam || []).join('；'),
        syn: (lex?.syn || []).join('；'),
        ant: (lex?.ant || []).join('；'),
        tip: displayTip(lex?.tip),
        lemma: lex?.lemma || '',
      })
      this.refreshMeta(word.id)
    } catch (err) {
      if (seq !== loadSeq) return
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
    const res = toggleSavedWord(this.data.wordId)
    if (res.ok) this.setData({ saved: res.saved })
  },

  play(e: WechatMiniprogram.TouchEvent) {
    const src = (e.currentTarget.dataset.src as string) || ''
    if (!src) return
    if (this.data.audioError) this.setData({ audioError: '' })
    player.play(src, {
      onState: (playingAudio) => this.setData({ playingAudio }),
      onError: () => this.setData({ playingAudio: '', audioError: '发音暂不可用' }),
    })
  },

  go(e: WechatMiniprogram.TouchEvent) {
    const index = this.data.index + (e.currentTarget.dataset.step as number)
    if (index < 0 || index >= this.data.count) return
    player.stop()
    // redirectTo：返回键仍回到单元列表，而不是一个个词退回去
    wx.redirectTo({ url: `/pages/word/word?book=${this.data.bookId}&u=${this.data.unitIndex}&i=${index}` })
  },
})
