import { beforeEach, describe, expect, it, vi } from 'vitest'
import { DataSource, MAX_MEMO } from '../miniprogram/lib/data'
import { Progress } from '../miniprogram/lib/progress'
import {
  loadProgress,
  PROGRESS_KEY,
  PROGRESS_META_KEY,
  PROGRESS_SHARD_COUNT,
  PROGRESS_SHARD_PREFIX,
  saveProgress,
  utf8ByteLength,
} from '../miniprogram/lib/progress-store'
import { Rating, review } from '../miniprogram/lib/srs'
import { Catalog } from '../miniprogram/lib/types'
import { addBookmark } from '../miniprogram/lib/vocab'
import { loadBookmarks, saveBookmarks, toggleSavedWord } from '../miniprogram/lib/vocab-store'

const WECHAT_SINGLE_KEY_LIMIT = 1024 * 1024 // 1MB

function makeLargeProgress(cardCount: number): Progress {
  const now = Date.UTC(2026, 11, 16, 12)
  const cards: Progress['cards'] = {}
  const baseCard = review(undefined, Rating.Good, now - 86_400_000)
  for (let i = 0; i < cardCount; i++) {
    cards[`word_grade_scale_${String(i).padStart(5, '0')}`] = {
      ...baseCard,
      due: baseCard.due + i * 1000,
      seen: i + 1,
    }
  }
  return {
    version: 1,
    cards,
    days: { '2026-12-16': { n: 20, r: 40, c: 38, t: 600 } },
    mistakes: ['word_grade_scale_00001', 'word_grade_scale_00002'],
    session: null,
  }
}

describe('全年级规模本地存储分片、回滚保护与缓存淘汰', () => {
  let kv: Record<string, unknown>
  let enforce1MB: boolean
  let failKey: string | null
  let toasts: string[]

  beforeEach(() => {
    vi.resetModules()
    kv = {}
    enforce1MB = true
    failKey = null
    toasts = []
    ;(globalThis as unknown as { wx: unknown }).wx = {
      env: { USER_DATA_PATH: '/mock-scale' },
      getStorageSync: (k: string) => (k in kv ? JSON.parse(JSON.stringify(kv[k])) : ''),
      setStorageSync: (k: string, v: unknown) => {
        if (failKey && k === failKey) throw new Error(`quota exceeded on ${k}`)
        const raw = JSON.stringify(v)
        if (enforce1MB && utf8ByteLength(raw) > WECHAT_SINGLE_KEY_LIMIT) {
          throw new Error(`setStorageSync:fail single key exceeds 1MB (${utf8ByteLength(raw)} bytes)`)
        }
        kv[k] = JSON.parse(raw)
      },
      removeStorageSync: (k: string) => {
        delete kv[k]
      },
      showToast: (opts: { title: string }) => {
        toasts.push(opts.title)
      },
    }
  })

  it('10,000 张卡片（单键约 1.4MB > 1MB）自动安全分片保存，每键远小于 1MB 且完整无损读回', () => {
    const big = makeLargeProgress(10_000)
    const singleBytes = utf8ByteLength(JSON.stringify(big))
    expect(singleBytes).toBeGreaterThan(WECHAT_SINGLE_KEY_LIMIT)

    expect(saveProgress(big)).toBe(true)
    expect(kv[PROGRESS_KEY]).toBeUndefined()
    expect(kv[PROGRESS_META_KEY]).toBeDefined()

    for (let i = 0; i < PROGRESS_SHARD_COUNT; i++) {
      const shard = kv[`${PROGRESS_SHARD_PREFIX}${i}`]
      expect(shard).toBeDefined()
      expect(utf8ByteLength(JSON.stringify(shard))).toBeLessThan(200 * 1024)
    }

    const loaded = loadProgress()
    expect(Object.keys(loaded.cards)).toHaveLength(10_000)
    expect(loaded.cards.word_grade_scale_00000).toEqual(big.cards.word_grade_scale_00000)
    expect(loaded.cards.word_grade_scale_09999).toEqual(big.cards.word_grade_scale_09999)
    expect(loaded.days).toEqual(big.days)
    expect(loaded.mistakes).toEqual(big.mistakes)
  })

  it('兼容旧版单键进度升级；分片或元数据写入失败时回滚已改分片，绝不丢旧进度', () => {
    // 1) 写入旧版单键进度
    const legacy = makeLargeProgress(10)
    kv[PROGRESS_KEY] = legacy
    expect(Object.keys(loadProgress().cards)).toHaveLength(10)

    // 2) 模拟大进度迁移到分片时在第 5 个分片发生配额失败
    const big = makeLargeProgress(10_000)
    failKey = `${PROGRESS_SHARD_PREFIX}5`
    expect(saveProgress(big)).toBe(false)
    expect(toasts.length).toBeGreaterThanOrEqual(1)

    // 旧版单键进度与元数据必须完好，前面写进去的分片 0..4 已回滚清理
    expect(kv[PROGRESS_META_KEY]).toBeUndefined()
    for (let i = 0; i < 5; i++) {
      expect(kv[`${PROGRESS_SHARD_PREFIX}${i}`]).toBeUndefined()
    }
    const recovered = loadProgress()
    expect(Object.keys(recovered.cards)).toHaveLength(10)
    expect(recovered.days).toEqual(legacy.days)

    // 3) 恢复配额后成功写入 10,000 卡，再模拟后续增量更新在 meta 写入失败 -> 仍保留 10,000 卡旧进度
    failKey = null
    expect(saveProgress(big)).toBe(true)
    const updated: Progress = {
      ...big,
      cards: { ...big.cards, brand_new_word: review(undefined, Rating.Easy, Date.UTC(2026, 11, 16, 15)) },
      days: { ...big.days, '2026-12-17': { n: 1, r: 1, c: 1, t: 5 } },
    }
    failKey = PROGRESS_META_KEY
    expect(saveProgress(updated)).toBe(false)

    const stillOld = loadProgress()
    expect(Object.keys(stillOld.cards)).toHaveLength(10_000)
    expect(stillOld.cards.brand_new_word).toBeUndefined()
    expect(stillOld.days['2026-12-17']).toBeUndefined()
  })

  it('换书不影响旧收藏与学习卡片（含分片进度共存）', () => {
    const big = makeLargeProgress(5_000)
    expect(saveProgress(big)).toBe(true)
    toggleSavedWord('ruler')
    toggleSavedWord('café')
    kv['wordrex:settings'] = { bookId: 'sh-wy-b2', hideMeaning: false, reqOnly: false, dailyNew: 10, spell: true }
    expect(loadBookmarks()).toEqual(['café', 'ruler'])
    expect(Object.keys(loadProgress().cards)).toHaveLength(5_000)
  })

  it('fileCache 主动清理旧版本文件、超限淘汰最旧非目录缓存，空间满时淘汰重试且可重取', async () => {
    const files = new Map<string, { data: string; mtime: number }>()
    let tick = 100
    let maxBytes = 10_000_000
    const totalBytes = () => Array.from(files.values()).reduce((s, f) => s + f.data.length, 0)

    ;(globalThis as unknown as { wx: unknown }).wx = {
      env: { USER_DATA_PATH: '/mock-io' },
      getFileSystemManager: () => ({
        accessSync: () => {},
        mkdirSync: () => {},
        readdirSync: (dir: string) => {
          const prefix = `${dir}/`
          return Array.from(files.keys())
            .filter((k) => k.startsWith(prefix))
            .map((k) => k.slice(prefix.length))
        },
        statSync: (p: string) => {
          const hit = files.get(p)
          if (!hit) throw new Error('ENOENT')
          return { lastModifiedTime: hit.mtime }
        },
        unlinkSync: (p: string) => {
          files.delete(p)
        },
        readFileSync: (p: string) => {
          const hit = files.get(p)
          if (!hit) throw new Error('ENOENT')
          return hit.data
        },
        writeFileSync: (p: string, data: string) => {
          const prev = files.get(p)?.data.length || 0
          if (totalBytes() - prev + data.length > maxBytes) {
            throw new Error('writeFileSync:fail the maximum size of the file storage limit is exceeded')
          }
          files.set(p, { data, mtime: ++tick })
        },
      }),
    }

    const { fileCache, MAX_CACHE_FILES } = await import('../miniprogram/lib/wx-io')

    // 1) 目录写入后，写入旧版本书缓存，再写新版本书缓存 -> 旧版本自动清理
    fileCache.write('catalog', { version: 'v1', dictChunks: 1, stages: [] })
    fileCache.write('books/ps-pep-3a.json@v1', { id: 'ps-pep-3a', units: [] })
    fileCache.write('books/ps-pep-3a.json@v2', { id: 'ps-pep-3a', units: [{ name: 'Unit 1', words: [] }] })
    expect(fileCache.read('books/ps-pep-3a.json@v1')).toBeUndefined()
    expect(fileCache.read('books/ps-pep-3a.json@v2')).toBeDefined()
    expect(fileCache.read('catalog')).toBeDefined()

    // 2) 连续写入超过 MAX_CACHE_FILES 本书 -> 自动淘汰最旧非 catalog 文件，始终保留 catalog
    for (let i = 0; i < MAX_CACHE_FILES + 12; i++) {
      fileCache.write(`books/book-${i}.json@v2`, { id: `book-${i}`, pad: 'x'.repeat(50) })
    }
    expect(fileCache.read('catalog')).toBeDefined()
    expect(files.size).toBeLessThanOrEqual(MAX_CACHE_FILES + 1)
    expect(fileCache.read('books/book-0.json@v2')).toBeUndefined()
    expect(fileCache.read(`books/book-${MAX_CACHE_FILES + 11}.json@v2`)).toBeDefined()

    // 3) 模拟空间受限：写入大文件触发淘汰并重试成功，已淘汰的书可经 DataSource 重新从网络拉取
    maxBytes = 3500
    fileCache.write('books/big-book.json@v2', { id: 'big-book', pad: 'y'.repeat(1500) })
    expect(fileCache.read('books/big-book.json@v2')).toBeDefined()
    expect(fileCache.read('catalog')).toBeDefined()

    let fetchCount = 0
    const cat: Catalog = { version: 'v2', dictChunks: 1, stages: [] }
    const ds = new DataSource(
      'https://local.invalid/data',
      {
        getJSON: async <T>(url: string) => {
          fetchCount += 1
          if (url.endsWith('/catalog.json')) return cat as unknown as T
          return { id: 'book-0', units: [] } as unknown as T
        },
      },
      fileCache,
    )
    const refetched = await ds.book('book-0')
    expect(refetched.id).toBe('book-0')
    expect(fetchCount).toBe(2) // catalog + refetched book-0
  })

  it('超过 2000 条生词收藏不静默裁掉旧收藏，DataSource 内存 memo 随多册切换有界不膨胀', async () => {
    const initial = Array.from({ length: 2500 }, (_, i) => `bm_word_${i}`)
    saveBookmarks(initial)
    const afterAdd = addBookmark(loadBookmarks(), 'brand_new_bm')
    saveBookmarks(afterAdd)
    const reloaded = loadBookmarks()
    expect(reloaded).toHaveLength(2501)
    expect(reloaded[0]).toBe('brand_new_bm')
    expect(reloaded[reloaded.length - 1]).toBe('bm_word_2499')

    const cacheMap = new Map<string, unknown>()
    const cat: Catalog = { version: 'v-lru', dictChunks: 1, stages: [] }
    let networkBookHits = 0
    const ds = new DataSource(
      'https://local.invalid/data',
      {
        getJSON: async <T>(url: string) => {
          if (url.endsWith('/catalog.json')) return cat as unknown as T
          networkBookHits += 1
          return { id: url, units: [] } as unknown as T
        },
      },
      {
        read: <T>(k: string) => cacheMap.get(k) as T | undefined,
        write: (k: string, v: unknown) => { cacheMap.set(k, v) },
      },
    )
    for (let i = 0; i < 40; i++) {
      await Promise.all([ds.book(`b-${i}`), ds.bookDict(`b-${i}`)])
      expect(ds.memoSize()).toBeLessThanOrEqual(MAX_MEMO)
    }
    expect(networkBookHits).toBe(80)
    // 回到已被 memo LRU 淘汰的 b-0：命中本地缓存，不再发网络请求
    await ds.book('b-0')
    expect(networkBookHits).toBe(80)
    expect(ds.memoSize()).toBeLessThanOrEqual(MAX_MEMO)
  })
})
