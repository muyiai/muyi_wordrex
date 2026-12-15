// 生词本本地存储：独立 key，不改动原有进度与云同步结构，兼容历史数据。
import { removeBookmark, sanitizeBookmarks, toggleBookmark } from './vocab'

const KEY = 'wordrex:bookmarks'

export function loadBookmarks(): string[] {
  return sanitizeBookmarks(wx.getStorageSync(KEY))
}

export function saveBookmarks(ids: readonly string[]): void {
  try {
    wx.setStorageSync(KEY, sanitizeBookmarks(ids))
  } catch (err) {
    console.warn('生词收藏保存失败', err)
  }
}

export function toggleSavedWord(wordId: string): { bookmarks: string[]; saved: boolean } {
  const res = toggleBookmark(loadBookmarks(), wordId)
  saveBookmarks(res.bookmarks)
  return res
}

export function removeSavedWord(wordId: string): string[] {
  const next = removeBookmark(loadBookmarks(), wordId)
  saveBookmarks(next)
  return next
}
