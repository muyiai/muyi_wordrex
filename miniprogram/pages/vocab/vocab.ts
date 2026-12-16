import { loadProgressResult } from '../../lib/progress-store'
import { source } from '../../lib/source'
import { getSettings } from '../../lib/store'
import { Book, BookDict } from '../../lib/types'
import {
  BookmarkedWordItem, defaultVocabFilter, filterVocab, parseVocabFilter, VocabFilter, vocabSummary,
} from '../../lib/vocab'
import { loadBookmarksResult, removeSavedWord } from '../../lib/vocab-store'

let loadedBook: Book | undefined
let loadedDict: BookDict | undefined
let requestedFilter = ''
let filterChosen = false
let loadSeq = 0
let activePage: unknown = null

interface PracticeAction {
  label: string
  filter: VocabFilter
}

interface FilterTab {
  key: VocabFilter
  label: string
  count: number
}

const FILTER_LABELS: { key: VocabFilter; label: string }[] = [
  { key: 'all', label: '全部' },
  { key: 'due', label: '待复习' },
  { key: 'unseen', label: '未学' },
  { key: 'learning', label: '学习中' },
  { key: 'mastered', label: '记得牢' },
]

function computeActions(
  filter: VocabFilter,
  counts: Record<VocabFilter, number>,
  filteredLen: number,
): { primary: PracticeAction | null; secondary: PracticeAction | null } {
  if (filter === 'due') {
    return { primary: filteredLen ? { label: `开始复习（${filteredLen}）`, filter: 'due' } : null, secondary: null }
  }
  if (filter === 'unseen') {
    return { primary: filteredLen ? { label: `开始学习（${filteredLen}）`, filter: 'unseen' } : null, secondary: null }
  }
  if (filter === 'learning') {
    return { primary: filteredLen ? { label: `巩固练习（${filteredLen}）`, filter: 'learning' } : null, secondary: null }
  }
  if (filter === 'mastered') {
    return { primary: filteredLen ? { label: `自测巩固（${filteredLen}）`, filter: 'mastered' } : null, secondary: null }
  }
  if (counts.due > 0) {
    return {
      primary: { label: `复习到期词（${counts.due}）`, filter: 'due' },
      secondary: counts.due < counts.all ? { label: `练习全部生词（${counts.all}）`, filter: 'all' } : null,
    }
  }
  if (counts.unseen > 0) {
    return {
      primary: { label: `学习未学词（${counts.unseen}）`, filter: 'unseen' },
      secondary: counts.unseen < counts.all ? { label: `练习全部生词（${counts.all}）`, filter: 'all' } : null,
    }
  }
  if (counts.all > 0) {
    return { primary: { label: `巩固全部生词（${counts.all}）`, filter: 'all' }, secondary: null }
  }
  return { primary: null, secondary: null }
}

Page({
  data: {
    state: 'loading' as 'loading' | 'noBook' | 'ready' | 'error',
    error: '',
    bookId: '',
    volume: '',
    filter: 'all' as VocabFilter,
    tabs: [] as FilterTab[],
    words: [] as BookmarkedWordItem[],
    totalSaved: 0,
    otherBookCount: 0,
    primaryAction: null as PracticeAction | null,
    secondaryAction: null as PracticeAction | null,
  },

  onLoad(query: Record<string, string | undefined>) {
    activePage = this
    requestedFilter = query.filter || ''
    filterChosen = false
    const { bookId } = getSettings()
    if (!bookId || loadedBook?.id !== bookId) {
      loadedBook = undefined
      loadedDict = undefined
    }
  },

  onShow() {
    activePage = this
    const { bookId } = getSettings()
    if (!bookId) {
      loadSeq += 1
      loadedBook = undefined
      loadedDict = undefined
      this.setData({ state: 'noBook', bookId: '' })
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
      this.refresh()
    }
  },

  onUnload() {
    loadSeq += 1
    if (activePage === this) activePage = null
  },

  async load(bookId: string) {
    const seq = ++loadSeq
    loadedBook = undefined
    loadedDict = undefined
    this.setData({ state: 'loading', bookId })
    try {
      const [book, dict] = await Promise.all([source.book(bookId), source.bookDict(bookId)])
      if (seq !== loadSeq || activePage !== this || getSettings().bookId !== bookId) return
      loadedBook = book
      loadedDict = dict
      this.setData({ state: 'ready', bookId, volume: `${book.editionName} · ${book.volume}` })
      this.refresh()
    } catch (err) {
      if (seq !== loadSeq || activePage !== this || getSettings().bookId !== bookId) return
      this.setData({ state: 'error', error: (err as Error).message })
    }
  },

  refresh() {
    if (!loadedBook || !loadedDict) return
    if (getSettings().bookId !== loadedBook.id) return
    const bmRes = loadBookmarksResult()
    const progRes = loadProgressResult()
    if (!bmRes.ok || !progRes.ok) {
      this.setData({
        state: 'error',
        error: !bmRes.ok ? '生词本数据读取异常，请重试' : '学习进度读取异常，请重试',
      })
      return
    }
    const summary = vocabSummary(loadedBook, loadedDict, bmRes.bookmarks, progRes.progress, Date.now())
    const filter = filterChosen ? this.data.filter : defaultVocabFilter(summary.counts, requestedFilter)
    filterChosen = true
    const words = filterVocab(summary.items, filter)
    const tabs = FILTER_LABELS.map((t) => ({ key: t.key, label: t.label, count: summary.counts[t.key] }))
    const { primary, secondary } = computeActions(filter, summary.counts, words.length)
    this.setData({
      filter,
      tabs,
      words,
      totalSaved: summary.counts.all,
      otherBookCount: summary.otherBookCount,
      primaryAction: primary,
      secondaryAction: secondary,
    })
  },

  selectFilter(e: WechatMiniprogram.TouchEvent) {
    const next = parseVocabFilter(e.currentTarget.dataset.filter as string)
    if (!next) return
    filterChosen = true
    this.setData({ filter: next })
    this.refresh()
  },

  showAll() {
    filterChosen = true
    this.setData({ filter: 'all' })
    this.refresh()
  },

  removeWord(e: WechatMiniprogram.TouchEvent) {
    const id = e.currentTarget.dataset.id as string
    if (!id) return
    removeSavedWord(id)
    this.refresh()
  },

  openWord(e: WechatMiniprogram.TouchEvent) {
    const unitIndex = e.currentTarget.dataset.unit as number
    const wordIndex = e.currentTarget.dataset.index as number
    wx.navigateTo({ url: `/pages/word/word?book=${this.data.bookId}&u=${unitIndex}&i=${wordIndex}` })
  },

  startPractice(e: WechatMiniprogram.TouchEvent) {
    const filter = parseVocabFilter(e.currentTarget.dataset.filter as string) || 'all'
    const tab = this.data.tabs.find((t) => t.key === filter)
    if (!tab || tab.count <= 0) return
    wx.navigateTo({ url: `/pages/learn/learn?scope=bookmarks&filter=${filter}` })
  },

  chooseBook() {
    wx.navigateTo({ url: '/pages/select/select' })
  },

  goHome() {
    wx.navigateBack({ fail: () => wx.reLaunch({ url: '/pages/home/home' }) })
  },

  retry() {
    const target = getSettings().bookId || this.data.bookId
    if (target) this.load(target)
  },
})
