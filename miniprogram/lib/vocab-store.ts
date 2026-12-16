// 生词本本地存储：独立 key，不改动原有进度与云同步结构，兼容历史数据。
// 严格区分首次无键、读异常与损坏态，防止把读失败当空数组覆写既有收藏，并在写失败时如实反馈。
import { removeBookmark, sanitizeBookmarks, toggleBookmark } from './vocab'

export const BOOKMARKS_KEY = 'wordrex:bookmarks'

export type BookmarkLoadStatus = 'empty' | 'ok' | 'read_error' | 'corrupt'

export interface BookmarkLoadResult {
  status: BookmarkLoadStatus
  ok: boolean
  bookmarks: string[]
  error?: string
}

type RawRead =
  | { status: 'absent' }
  | { status: 'ok'; value: unknown }
  | { status: 'error'; error: unknown }

function readBookmarksKey(): RawRead {
  try {
    const value = wx.getStorageSync(BOOKMARKS_KEY)
    if (value === '' || value === undefined) return { status: 'absent' }
    return { status: 'ok', value }
  } catch (error) {
    return { status: 'error', error }
  }
}

let lastWarnAt = 0
function notifyBookmarkWarning(title: string): void {
  const now = Date.now()
  if (now - lastWarnAt < 10_000) return
  lastWarnAt = now
  try {
    if (typeof wx.showToast === 'function') wx.showToast({ title, icon: 'none' })
  } catch {
    // 忽略提示失败
  }
}

const taintedArrays = new WeakSet<object>()
let lastBookmarkLoadFailure: Exclude<BookmarkLoadStatus, 'empty' | 'ok'> | null = null

export function loadBookmarksResult(): BookmarkLoadResult {
  const raw = readBookmarksKey()
  if (raw.status === 'absent') {
    lastBookmarkLoadFailure = null
    return { status: 'empty', ok: true, bookmarks: [] }
  }
  if (raw.status === 'error') {
    lastBookmarkLoadFailure = 'read_error'
    const empty: string[] = []
    taintedArrays.add(empty)
    return { status: 'read_error', ok: false, bookmarks: empty, error: '读取生词收藏失败' }
  }
  if (!Array.isArray(raw.value)) {
    lastBookmarkLoadFailure = 'corrupt'
    const empty: string[] = []
    taintedArrays.add(empty)
    return { status: 'corrupt', ok: false, bookmarks: empty, error: '生词收藏数据损坏' }
  }
  lastBookmarkLoadFailure = null
  return { status: 'ok', ok: true, bookmarks: sanitizeBookmarks(raw.value) }
}

export function loadBookmarks(): string[] {
  const res = loadBookmarksResult()
  if (!res.ok) console.warn('生词收藏读取异常，已保护原收藏', res.status, res.error)
  return res.bookmarks
}

export function saveBookmarks(ids: readonly string[]): boolean {
  if (taintedArrays.has(ids as unknown as object)) {
    console.warn('拒绝保存来自读取异常的收藏快照')
    notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
    return false
  }
  const disk = readBookmarksKey()
  if (disk.status === 'error' || (disk.status === 'ok' && !Array.isArray(disk.value))) {
    lastBookmarkLoadFailure = disk.status === 'error' ? 'read_error' : 'corrupt'
    console.warn('保存前校验生词收藏失败，已中止覆盖', disk.status)
    notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
    return false
  }
  if (lastBookmarkLoadFailure !== null) {
    if (disk.status === 'ok') {
      console.warn('存在未恢复的收藏读取异常，拒绝覆盖已有收藏')
      notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
      return false
    }
    lastBookmarkLoadFailure = null
  }
  try {
    wx.setStorageSync(BOOKMARKS_KEY, sanitizeBookmarks(ids))
    return true
  } catch (err) {
    console.warn('生词收藏保存失败', err)
    notifyBookmarkWarning('存储空间不足，收藏未保存')
    return false
  }
}

export function toggleSavedWord(wordId: string): { bookmarks: string[]; saved: boolean; ok: boolean } {
  const loaded = loadBookmarksResult()
  if (!loaded.ok) {
    notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
    return { bookmarks: [], saved: false, ok: false }
  }
  const res = toggleBookmark(loaded.bookmarks, wordId)
  if (!saveBookmarks(res.bookmarks)) {
    return { bookmarks: loaded.bookmarks, saved: !res.saved, ok: false }
  }
  return { ...res, ok: true }
}

export function removeSavedWord(wordId: string): string[] {
  const loaded = loadBookmarksResult()
  if (!loaded.ok) {
    notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
    return []
  }
  const next = removeBookmark(loaded.bookmarks, wordId)
  if (!saveBookmarks(next)) return loaded.bookmarks
  return next
}
