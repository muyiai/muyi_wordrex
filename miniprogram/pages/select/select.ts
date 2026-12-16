import {
  FilteredEdition, filterStageCatalog, StageFilterOption,
} from '../../lib/catalog-filter'
import { source } from '../../lib/source'
import { getSettings, updateSettings } from '../../lib/store'
import { Stage } from '../../lib/types'

let loadSeq = 0

Page({
  data: {
    state: 'loading' as 'loading' | 'ready' | 'error',
    error: '',
    stages: [] as Stage[],
    stageIndex: 0,
    filterKey: 'all',
    filterOptions: [] as StageFilterOption[],
    editions: [] as FilteredEdition[],
    filteredBooks: 0,
    totalBooks: 0,
    bookId: '',
  },

  onLoad() {
    this.load()
  },

  onUnload() {
    loadSeq += 1
  },

  applyView(stages: Stage[], stageIndex: number, filterKey: string) {
    const res = filterStageCatalog(stages[stageIndex], filterKey)
    this.setData({
      stageIndex,
      filterKey: res.activeKey,
      filterOptions: res.options,
      editions: res.editions,
      filteredBooks: res.filteredBooks,
      totalBooks: res.totalBooks,
    })
  },

  async load() {
    const seq = ++loadSeq
    this.setData({ state: 'loading' })
    try {
      const catalog = await source.catalog()
      if (seq !== loadSeq) return
      const { bookId } = getSettings()
      // 默认停在当前这本书所在的学段（bookId 形如 jh-pep-7a），筛选默认全部
      const current = catalog.stages.findIndex((s) => bookId.startsWith(`${s.code}-`))
      const stageIndex = Math.max(0, current)
      const res = filterStageCatalog(catalog.stages[stageIndex], 'all')
      this.setData({
        state: 'ready',
        stages: catalog.stages,
        stageIndex,
        filterKey: res.activeKey,
        filterOptions: res.options,
        editions: res.editions,
        filteredBooks: res.filteredBooks,
        totalBooks: res.totalBooks,
        bookId,
      })
    } catch (err) {
      if (seq !== loadSeq) return
      this.setData({ state: 'error', error: (err as Error).message })
    }
  },

  switchStage(e: WechatMiniprogram.TouchEvent) {
    const nextIndex = Number(e.currentTarget.dataset.index)
    if (Number.isNaN(nextIndex) || nextIndex < 0 || nextIndex >= this.data.stages.length) return
    this.applyView(this.data.stages, nextIndex, 'all')
  },

  switchFilter(e: WechatMiniprogram.TouchEvent) {
    const nextKey = String(e.currentTarget.dataset.key || 'all')
    this.applyView(this.data.stages, this.data.stageIndex, nextKey)
  },

  pick(e: WechatMiniprogram.TouchEvent) {
    const bookId = e.currentTarget.dataset.id as string
    updateSettings({ bookId })
    if (getCurrentPages().length > 1) wx.navigateBack()
    else wx.reLaunch({ url: '/pages/home/home' })
  },
})
