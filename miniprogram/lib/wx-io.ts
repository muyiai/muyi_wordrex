// data.ts 的小程序实现：wx.request 拉 JSON，缓存写到用户文件目录（storage 只有 10MB，词典放不下）。
// 全年级 146 册场景下主动清理过期版本缓存并按容量淘汰最旧非目录文件，空间不足时自动淘汰重试。
import { Cache, Fetcher } from './data'

export const wxFetcher: Fetcher = {
  getJSON<T>(url: string): Promise<T> {
    return new Promise((resolve, reject) => {
      wx.request({
        url,
        dataType: 'json',
        success: (res) => {
          if (res.statusCode === 200) resolve(res.data as T)
          else reject(new Error(`HTTP ${res.statusCode}: ${url}`))
        },
        fail: (err) => reject(new Error(err.errMsg)),
      })
    })
  },
}

const CACHE_DIR = `${wx.env.USER_DATA_PATH}/cache`
const CATALOG_FILE = 'catalog.json'
// 最多保留 48 个书/词典缓存文件（约 24 册、~10MB），远低于微信 200MB USER_DATA_PATH 上限
export const MAX_CACHE_FILES = 48

function fileNameOf(key: string): string {
  return `${key.replace(/[^\w.@-]/g, '_')}.json`
}

function fileOf(key: string): string {
  return `${CACHE_DIR}/${fileNameOf(key)}`
}

function pruneStaleVersions(fs: WechatMiniprogram.FileSystemManager, key: string, keepName: string): void {
  const at = key.lastIndexOf('@')
  if (at <= 0 || typeof fs.readdirSync !== 'function' || typeof fs.unlinkSync !== 'function') return
  const prefix = `${key.slice(0, at).replace(/[^\w.@-]/g, '_')}@`
  try {
    for (const name of fs.readdirSync(CACHE_DIR)) {
      if (name !== keepName && name.startsWith(prefix) && name.endsWith('.json')) {
        try {
          fs.unlinkSync(`${CACHE_DIR}/${name}`)
        } catch {
          // 忽略单个旧文件清理失败
        }
      }
    }
  } catch {
    // 某些精简单测 mock 不提供 readdirSync
  }
}

function evictOldest(
  fs: WechatMiniprogram.FileSystemManager,
  keepNames: Set<string>,
  targetCount: number,
): number {
  if (typeof fs.readdirSync !== 'function' || typeof fs.unlinkSync !== 'function') return 0
  let names: string[]
  try {
    names = fs.readdirSync(CACHE_DIR).filter((n) => n.endsWith('.json') && !keepNames.has(n))
  } catch {
    return 0
  }
  if (names.length <= targetCount) return 0
  const ranked = names.map((name, idx) => {
    let mtime = idx
    if (typeof fs.statSync === 'function') {
      try {
        const st = fs.statSync(`${CACHE_DIR}/${name}`) as { lastModifiedTime?: number }
        if (typeof st?.lastModifiedTime === 'number') mtime = st.lastModifiedTime
      } catch {
        // 无 stat 信息时退回目录顺序
      }
    }
    return { name, mtime }
  })
  ranked.sort((a, b) => a.mtime - b.mtime)
  const dropCount = ranked.length - targetCount
  let removed = 0
  for (let i = 0; i < dropCount; i++) {
    try {
      fs.unlinkSync(`${CACHE_DIR}/${ranked[i].name}`)
      removed += 1
    } catch {
      // 忽略删除失败
    }
  }
  return removed
}

export const fileCache: Cache = {
  read<T>(key: string): T | undefined {
    try {
      const text = wx.getFileSystemManager().readFileSync(fileOf(key), 'utf8') as string
      return JSON.parse(text) as T
    } catch {
      return undefined // 没缓存过或已被淘汰
    }
  },
  write(key: string, value: unknown): void {
    const fs = wx.getFileSystemManager()
    const name = fileNameOf(key)
    const full = `${CACHE_DIR}/${name}`
    const payload = JSON.stringify(value)
    try {
      fs.accessSync(CACHE_DIR)
    } catch {
      fs.mkdirSync(CACHE_DIR, true)
    }
    pruneStaleVersions(fs, key, name)
    const keep = new Set([CATALOG_FILE, name])
    evictOldest(fs, keep, Math.max(0, MAX_CACHE_FILES - 1))
    try {
      fs.writeFileSync(full, payload, 'utf8')
    } catch (err) {
      // 空间不足时淘汰一半旧缓存后重试一次；仍失败则忽略，下次直接走网络重取
      const freed = evictOldest(fs, keep, 0)
      if (freed > 0) {
        try {
          fs.writeFileSync(full, payload, 'utf8')
          return
        } catch (retryErr) {
          console.warn('缓存淘汰后仍写入失败', key, retryErr)
          return
        }
      }
      console.warn('缓存写入失败', key, err)
    }
  },
}
