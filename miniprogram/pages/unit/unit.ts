import { MEDIA_BASE } from '../../config'
import { createAudioPlayer } from '../../lib/audio'
import { source } from '../../lib/source'
import { getSettings, updateSettings } from '../../lib/store'
import { displayHeadword, phonetics, primaryAudioUrl, shortMeaning } from '../../lib/text'
import { loadBookmarks, toggleSavedWord } from '../../lib/vocab-store'

const player = createAudioPlayer()
let loadSeq = 0

interface WordRow {
  id: string
  index: number // 在单元里的位置（详情页上一个/下一个用）
  hw: string
  ipa: string
  audio: string
  meaning: string
  req: boolean
  core: boolean
  isNew: boolean
  saved: boolean
}

Page({
  data: {
    state: 'loading' as 'loading' | 'ready' | 'error',
    error: '',
    bookId: '',
    unitIndex: 0,
    unitName: '',
    all: [] as WordRow[],
    words: [] as WordRow[],
    playingAudio: '',
    hideMeaning: false,
    reqOnly: false,
    revealed: {} as Record<number, boolean>,
  },

  onLoad(query: Record<string, string | undefined>) {
    player.stop()
    const { hideMeaning, reqOnly } = getSettings()
    this.setData({
      bookId: query.book || '',
      unitIndex: Number(query.u || 0),
      hideMeaning,
      reqOnly,
    })
    this.load()
  },

  onShow() {
    if (this.data.state === 'ready') {
      this.syncSaved(loadBookmarks())
    }
  },

  onHide() {
    player.stop()
    if (this.data.playingAudio) this.setData({ playingAudio: '' })
  },

  onUnload() {
    loadSeq += 1
    player.stop()
  },

  async load() {
    const seq = ++loadSeq
    player.stop()
    this.setData({ state: 'loading', playingAudio: '' })
    try {
      const [book, dict] = await Promise.all([source.book(this.data.bookId), source.bookDict(this.data.bookId)])
      if (seq !== loadSeq) return
      const unit = book.units[this.data.unitIndex]
      const savedSet = new Set(loadBookmarks())
      wx.setNavigationBarTitle({ title: unit.name })
      const all = unit.words.map((w, index) => ({
        id: w.id,
        index,
        hw: displayHeadword(w.hw),
        ipa: phonetics(w, dict[w.id]).uk,
        audio: primaryAudioUrl(MEDIA_BASE, dict[w.id], w).url,
        meaning: shortMeaning(w, dict[w.id]),
        req: w.req,
        core: !!w.core,
        isNew: !!w.new,
        saved: savedSet.has(w.id),
      }))
      this.setData({ state: 'ready', unitName: unit.name, all })
      this.applyFilter()
    } catch (err) {
      if (seq !== loadSeq) return
      this.setData({ state: 'error', error: (err as Error).message })
    }
  },

  syncSaved(bookmarks: readonly string[]) {
    const savedSet = new Set(bookmarks)
    const all = this.data.all.map((w) => ({ ...w, saved: savedSet.has(w.id) }))
    this.setData({ all })
    this.applyFilter()
  },

  applyFilter() {
    const words = this.data.reqOnly ? this.data.all.filter((w) => w.req) : this.data.all
    this.setData({ words })
  },

  toggleHide() {
    const hideMeaning = !this.data.hideMeaning
    updateSettings({ hideMeaning })
    this.setData({ hideMeaning, revealed: {} })
  },

  toggleReq() {
    const reqOnly = !this.data.reqOnly
    updateSettings({ reqOnly })
    this.setData({ reqOnly })
    this.applyFilter()
  },

  toggleBookmark(e: WechatMiniprogram.TouchEvent) {
    const id = e.currentTarget.dataset.id as string
    if (!id) return
    const res = toggleSavedWord(id)
    if (res.ok) this.syncSaved(res.bookmarks)
  },

  playAudio(e: WechatMiniprogram.TouchEvent) {
    const src = (e.currentTarget.dataset.src as string) || ''
    if (!src) return
    player.play(src, {
      onState: (playingAudio) => this.setData({ playingAudio }),
      onError: () => this.setData({ playingAudio: '' }),
    })
  },

  reveal(e: WechatMiniprogram.TouchEvent) {
    const index = e.currentTarget.dataset.index as number
    this.setData({ [`revealed.${index}`]: true })
  },

  studyUnit() {
    player.stop()
    wx.navigateTo({ url: `/pages/learn/learn?unit=${this.data.unitIndex}` })
  },

  openWord(e: WechatMiniprogram.TouchEvent) {
    player.stop()
    const index = e.currentTarget.dataset.index as number
    wx.navigateTo({ url: `/pages/word/word?book=${this.data.bookId}&u=${this.data.unitIndex}&i=${index}` })
  },
})
