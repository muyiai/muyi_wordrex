import { MEDIA_BASE } from '../../config'
import { syncProgress } from '../../lib/cloud-sync'
import { streak } from '../../lib/progress'
import { loadProgress } from '../../lib/progress-store'
import { learnedCount, masteredCount, StudyWord, studyWords, todayPlan } from '../../lib/session'
import { source } from '../../lib/source'
import { getSettings } from '../../lib/store'
import { studySettings } from '../../lib/study'
import { unitStats } from '../../lib/text'
import { Book, BookDict } from '../../lib/types'
import { vocabSummary } from '../../lib/vocab'
import { loadBookmarks } from '../../lib/vocab-store'

let loadedBook: Book | undefined
let loadedDict: BookDict | undefined
let words: StudyWord[] = []
let loadSeq = 0
let activePage: unknown = null

interface UnitRow {
  name: string
  total: number
  req: number
}

Page({
  data: {
    state: 'loading' as 'loading' | 'empty' | 'ready' | 'error',
    error: '',
    bookId: '',
    edition: '',
    volume: '',
    total: 0,
    units: [] as UnitRow[],
    today: { due: 0, fresh: 0, minutes: 0, resume: false, learned: 0, mastered: 0, total: 0, streak: 0 },
    vocab: { total: 0, due: 0, unseen: 0, other: 0 },
  },

  onShow() {
    activePage = this
    const { bookId } = getSettings()
    if (!bookId) {
      loadSeq += 1
      loadedBook = undefined
      loadedDict = undefined
      words = []
      this.setData({ state: 'empty', bookId: '' })
      return
    }
    if (
      bookId !== this.data.bookId
      || this.data.state !== 'ready'
      || !loadedBook
      || !loadedDict
      || loadedBook.id !== bookId
    ) {
      this.load(bookId)
    } else {
      this.refreshToday() // 学完一轮或变更收藏回来，数字要更新
    }
    syncProgress(60000).then((changed) => changed && activePage === this && this.data.state === 'ready' && this.refreshToday())
  },

  onUnload() {
    loadSeq += 1
    if (activePage === this) activePage = null
  },

  async load(bookId: string) {
    const seq = ++loadSeq
    loadedBook = undefined
    loadedDict = undefined
    words = []
    this.setData({ state: 'loading', bookId })
    try {
      const [book, dict] = await Promise.all([source.book(bookId), source.bookDict(bookId)])
      if (seq !== loadSeq || activePage !== this || getSettings().bookId !== bookId) return
      loadedBook = book
      loadedDict = dict
      words = studyWords(book, dict, MEDIA_BASE)
      const units = book.units.map((u) => ({ name: u.name, ...unitStats(u) }))
      this.setData({
        state: 'ready',
        bookId,
        edition: book.editionName,
        volume: book.volume,
        total: units.reduce((n, u) => n + u.total, 0),
        units,
      })
      this.refreshToday()
    } catch (err) {
      if (seq !== loadSeq || activePage !== this || getSettings().bookId !== bookId) return
      this.setData({ state: 'error', error: (err as Error).message })
    }
  },

  /** 今日学习与生词本概览：到期复习、今天还能学的新词、这本书的进度、收藏生词待复习数。 */
  refreshToday() {
    const settings = getSettings()
    const p = loadProgress()
    const now = Date.now()
    const ids = words.map((w) => w.id)
    const plan = todayPlan(words, p, studySettings(settings), now)
    const resume = !!p.session && !p.session.finished && p.session.bookId === settings.bookId &&
      p.session.index < p.session.steps.length
    const summary = loadedBook && loadedDict
      ? vocabSummary(loadedBook, loadedDict, loadBookmarks(), p, now)
      : { counts: { all: 0, due: 0, unseen: 0, learning: 0, mastered: 0 }, otherBookCount: 0 }
    this.setData({
      today: {
        due: plan.due.length, fresh: plan.fresh.length, minutes: plan.minutes, resume,
        learned: learnedCount(p, ids), mastered: masteredCount(p, ids), total: ids.length, streak: streak(p),
      },
      vocab: {
        total: summary.counts.all,
        due: summary.counts.due,
        unseen: summary.counts.unseen,
        other: summary.otherBookCount,
      },
    })
  },

  startLearning() {
    wx.navigateTo({ url: '/pages/learn/learn' })
  },

  openVocab() {
    wx.navigateTo({ url: '/pages/vocab/vocab' })
  },

  reviewVocab() {
    wx.navigateTo({ url: '/pages/learn/learn?scope=bookmarks&filter=due' })
  },

  openSettings() {
    wx.navigateTo({ url: '/pages/settings/settings' })
  },

  retry() {
    this.load(this.data.bookId)
  },

  chooseBook() {
    wx.navigateTo({ url: '/pages/select/select' })
  },

  openUnit(e: WechatMiniprogram.TouchEvent) {
    const index = e.currentTarget.dataset.index as number
    wx.navigateTo({ url: `/pages/unit/unit?book=${this.data.bookId}&u=${index}` })
  },

  openAbout() {
    wx.navigateTo({ url: '/pages/about/about' })
  },
})
