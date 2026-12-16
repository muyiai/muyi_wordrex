// 生词本本地存储：独立 key，不改动原有进度与云同步结构，兼容历史数据。
// 严格区分首次无键、静默空读、读异常与损坏态，加写前修订号校验防止覆盖既有收藏，并在写失败时如实反馈。
import { removeBookmark, sanitizeBookmarks, toggleBookmark } from './vocab'

export const BOOKMARKS_KEY = 'wordrex:bookmarks'

export type BookmarkLoadStatus = 'empty' | 'ok' | 'read_error' | 'corrupt'

export interface BookmarkLoadResult {
  status: BookmarkLoadStatus
  ok: boolean
  bookmarks: string[]
  error?: string
}

export interface SaveBookmarksOptions {
  forceReset?: boolean
}

type RawRead =
  | { status: 'absent'; rev: string }
  | { status: 'ok'; value: string[]; rev: string }
  | { status: 'error' | 'corrupt'; error: string }

function bookmarkRevOf(ids: readonly string[]): string {
  return `ok:${JSON.stringify(ids)}`
}

function probeBookmarksDisk(): RawRead {
  try {
    const value = wx.getStorageSync(BOOKMARKS_KEY)
    if (value === '' || value === undefined) {
      if (typeof wx.getStorageInfoSync === 'function') {
        try {
          const info = wx.getStorageInfoSync()
          if (!info || !Array.isArray(info.keys)) {
            return { status: 'error', error: '校验收藏存储键列表失败' }
          }
          if (info.keys.includes(BOOKMARKS_KEY)) {
            return { status: 'error', error: '收藏键存在但读取返回空值' }
          }
        } catch {
          return { status: 'error', error: '校验收藏存储键列表失败' }
        }
      }
      return { status: 'absent', rev: 'empty' }
    }
    if (!Array.isArray(value) || !value.every((x) => typeof x === 'string')) {
      return { status: 'corrupt', error: '生词收藏数据损坏' }
    }
    const clean = sanitizeBookmarks(value)
    return { status: 'ok', value: clean, rev: bookmarkRevOf(clean) }
  } catch {
    return { status: 'error', error: '读取生词收藏失败' }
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
const bookmarkRevMap = new WeakMap<object, string>()
let lastBookmarkLoadFailure: Exclude<BookmarkLoadStatus, 'empty' | 'ok'> | null = null

export function loadBookmarksResult(): BookmarkLoadResult {
  const raw = probeBookmarksDisk()
  if (raw.status === 'absent') {
    lastBookmarkLoadFailure = null
    const arr: string[] = []
    bookmarkRevMap.set(arr, raw.rev)
    return { status: 'empty', ok: true, bookmarks: arr }
  }
  if (raw.status !== 'ok') {
    const status = raw.status === 'error' ? 'read_error' : 'corrupt'
    lastBookmarkLoadFailure = status
    const empty: string[] = []
    taintedArrays.add(empty)
    return { status, ok: false, bookmarks: empty, error: raw.error }
  }
  lastBookmarkLoadFailure = null
  const arr = [...raw.value]
  bookmarkRevMap.set(arr, raw.rev)
  return { status: 'ok', ok: true, bookmarks: arr }
}

export function loadBookmarks(): string[] {
  const res = loadBookmarksResult()
  if (!res.ok) console.warn('生词收藏读取异常，已保护原收藏', res.status, res.error)
  return res.bookmarks
}

export function saveBookmarks(ids: readonly string[], opts: SaveBookmarksOptions = {}): boolean {
  if (!opts.forceReset && taintedArrays.has(ids as unknown as object)) {
    console.warn('拒绝保存来自读取异常的收藏快照')
    notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
    return false
  }
  const disk = probeBookmarksDisk()
  if (disk.status !== 'absent' && disk.status !== 'ok') {
    lastBookmarkLoadFailure = disk.status === 'error' ? 'read_error' : 'corrupt'
    console.warn('保存前校验生词收藏失败，已中止覆盖', disk.status)
    notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
    return false
  }
  if (!opts.forceReset && lastBookmarkLoadFailure !== null) {
    if (disk.status === 'ok') {
      console.warn('存在未恢复的收藏读取异常，拒绝覆盖已有收藏')
      notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
      return false
    }
    lastBookmarkLoadFailure = null
  }
  const baseRev = bookmarkRevMap.get(ids as unknown as object)
  if (!opts.forceReset) {
    if (baseRev !== undefined && baseRev !== disk.rev) {
      taintedArrays.add(ids as unknown as object)
      console.warn('生词收藏修订号已变更，拒绝用旧快照覆盖最新收藏')
      notifyBookmarkWarning('收藏已更新，未覆盖最新记录')
      return false
    }
    if (baseRev === undefined && disk.status === 'ok' && disk.value.length > 0 && ids.length === 0) {
      console.warn('拒绝用未标记的空数组清空既有生词收藏')
      notifyBookmarkWarning('收藏校验异常，未覆盖原收藏')
      return false
    }
  }
  try {
    const clean = sanitizeBookmarks(ids)
    wx.setStorageSync(BOOKMARKS_KEY, clean)
    if (baseRev !== undefined) {
      bookmarkRevMap.set(ids as unknown as object, bookmarkRevOf(clean))
    }
    return true
  } catch (err) {
    console.warn('生词收藏保存失败', err)
    notifyBookmarkWarning('存储空间不足，收藏未保存')
    return false
  }
}

export function resetBookmarks(): boolean {
  return saveBookmarks([], { forceReset: true })
}

export function toggleSavedWord(wordId: string): { bookmarks: string[]; saved: boolean; ok: boolean } {
  const loaded = loadBookmarksResult()
  if (!loaded.ok) {
    notifyBookmarkWarning('收藏读取异常，未覆盖原收藏')
    return { bookmarks: [], saved: false, ok: false }
  }
  const res = toggleBookmark(loaded.bookmarks, wordId)
  const baseRev = bookmarkRevMap.get(loaded.bookmarks)
  if (baseRev !== undefined) bookmarkRevMap.set(res.bookmarks, baseRev)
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
  const baseRev = bookmarkRevMap.get(loaded.bookmarks)
  if (baseRev !== undefined) bookmarkRevMap.set(next, baseRev)
  if (!saveBookmarks(next)) return loaded.bookmarks
  return next
}
