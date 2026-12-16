// 学习进度本地存储：兼容历史单键 wordrex:progress；当全年级卡片增大接近微信单键 1MB 上限时，
// 自动按 wordId 哈希分片写入多个 key，写失败时回滚已改分片，绝不损坏或丢失旧进度。
import { chunkOf } from './hash'
import { Progress, sanitizeProgress } from './progress'
import { CardState } from './srs'

export const PROGRESS_KEY = 'wordrex:progress'
export const PROGRESS_META_KEY = 'wordrex:progress:meta'
export const PROGRESS_SHARD_PREFIX = 'wordrex:progress:cards:'
export const PROGRESS_SHARD_COUNT = 16
// 微信单键上限为 1MB（1,048,576 字节），超过 512KB 即自动切入分片模式以留足安全余量
export const SINGLE_KEY_LIMIT_BYTES = 512 * 1024

interface ShardedMeta {
  version: 1
  sharded: true
  shardCount: number
  days: Progress['days']
  mistakes: Progress['mistakes']
  session: Progress['session']
}

function isShardedMeta(v: unknown): v is ShardedMeta {
  if (!v || typeof v !== 'object' || Array.isArray(v)) return false
  const m = v as Record<string, unknown>
  return (
    m.version === 1
    && m.sharded === true
    && typeof m.shardCount === 'number'
    && Number.isInteger(m.shardCount)
    && m.shardCount > 0
    && m.shardCount <= 64
  )
}

export function utf8ByteLength(text: string): number {
  let bytes = 0
  for (const ch of text) {
    const code = ch.codePointAt(0) as number
    if (code < 0x80) bytes += 1
    else if (code < 0x800) bytes += 2
    else if (code < 0x10000) bytes += 3
    else bytes += 4
  }
  return bytes
}

function shardKey(index: number): string {
  return `${PROGRESS_SHARD_PREFIX}${index}`
}

function safeGetStorage(key: string): unknown {
  try {
    return wx.getStorageSync(key)
  } catch {
    return ''
  }
}

function safeRemoveStorage(key: string): void {
  try {
    if (typeof wx.removeStorageSync === 'function') {
      wx.removeStorageSync(key)
    } else {
      wx.setStorageSync(key, '')
    }
  } catch {
    // 清理旧键失败不影响已提交的分片元数据
  }
}

export function loadProgress(): Progress {
  const meta = safeGetStorage(PROGRESS_META_KEY)
  if (isShardedMeta(meta)) {
    const cards: Record<string, CardState> = {}
    for (let i = 0; i < meta.shardCount; i++) {
      const shard = safeGetStorage(shardKey(i))
      if (shard && typeof shard === 'object' && !Array.isArray(shard)) {
        Object.assign(cards, shard as Record<string, CardState>)
      }
    }
    return sanitizeProgress({
      version: 1,
      cards,
      days: meta.days,
      mistakes: meta.mistakes,
      session: meta.session,
    })
  }
  return sanitizeProgress(safeGetStorage(PROGRESS_KEY))
}

function writeSharded(p: Progress, shardCount = PROGRESS_SHARD_COUNT): void {
  const buckets: Record<string, CardState>[] = Array.from({ length: shardCount }, () => ({}))
  for (const [wid, card] of Object.entries(p.cards)) {
    buckets[chunkOf(wid, shardCount)][wid] = card
  }

  const rollback: { key: string; existed: boolean; prev: unknown }[] = []
  try {
    for (let i = 0; i < shardCount; i++) {
      const k = shardKey(i)
      const prev = safeGetStorage(k)
      const next = buckets[i]
      if (JSON.stringify(prev) === JSON.stringify(next)) continue
      rollback.push({ key: k, existed: prev !== '' && prev !== undefined, prev })
      wx.setStorageSync(k, next)
    }
    const meta: ShardedMeta = {
      version: 1,
      sharded: true,
      shardCount,
      days: p.days,
      mistakes: p.mistakes,
      session: p.session,
    }
    wx.setStorageSync(PROGRESS_META_KEY, meta)
  } catch (err) {
    // 任意分片或元数据写入失败：回滚本次已改动的分片，保持旧版提交态（旧 meta 或旧单键）完好无损
    for (let i = rollback.length - 1; i >= 0; i--) {
      const item = rollback[i]
      try {
        if (item.existed) wx.setStorageSync(item.key, item.prev)
        else safeRemoveStorage(item.key)
      } catch {
        // 尽力恢复，避免二次异常覆盖原始日志
      }
    }
    throw err
  }

  // 分片元数据提交成功后再移除旧单键，释放配额并避免回退到过期快照
  if (safeGetStorage(PROGRESS_KEY)) {
    safeRemoveStorage(PROGRESS_KEY)
  }
}

let lastSaveWarnAt = 0

function notifySaveFailure(): void {
  const now = Date.now()
  if (now - lastSaveWarnAt < 10_000) return
  lastSaveWarnAt = now
  try {
    if (typeof wx.showToast === 'function') {
      wx.showToast({ title: '存储空间不足，进度未保存', icon: 'none' })
    }
  } catch {
    // 忽略提示失败
  }
}

export function saveProgress(p: Progress): boolean {
  const existingMeta = safeGetStorage(PROGRESS_META_KEY)
  const alreadySharded = isShardedMeta(existingMeta)

  try {
    if (alreadySharded) {
      writeSharded(p, existingMeta.shardCount)
      return true
    }
    const serialized = JSON.stringify(p)
    if (utf8ByteLength(serialized) > SINGLE_KEY_LIMIT_BYTES) {
      writeSharded(p, PROGRESS_SHARD_COUNT)
      return true
    }
    try {
      wx.setStorageSync(PROGRESS_KEY, p)
      return true
    } catch {
      // 某些运行环境单键配额更紧：降级尝试分片存储，保护旧进度不丢
      writeSharded(p, PROGRESS_SHARD_COUNT)
      return true
    }
  } catch (err) {
    console.warn('学习进度保存失败', err) // 存储满了：回滚并保留旧进度，不影响继续学
    notifySaveFailure()
    return false
  }
}
