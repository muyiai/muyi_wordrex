// 学习进度本地存储：兼容历史单键 wordrex:progress 与 v1 分片；
// 采用按分片双缓冲写时复制（CoW）+ 分片计数/摘要校验 + 原子提交 meta + 严格读状态与写前修订号守卫，
// 确保读异常/静默空读/缺 meta 留片/坏卡/损坏/缺片/陈旧快照绝不被当成新用户覆盖，写失败/断电时旧提交态始终完整可读且磁盘不膨胀。
import { chunkOf } from './hash'
import {
  emptyProgress, Progress, readProgressRev, sanitizeProgress, stampProgressRev,
  validCard, validDayStat, validSession,
} from './progress'
import { CardState } from './srs'

export const PROGRESS_KEY = 'wordrex:progress'
export const PROGRESS_META_KEY = 'wordrex:progress:meta'
export const PROGRESS_MIGRATED_KEY = 'wordrex:progress:migrated'
export const PROGRESS_SHARD_PREFIX = 'wordrex:progress:cards:'
export const PROGRESS_SHARD_ALT_SUFFIX = ':b'
export const PROGRESS_SHARD_COUNT = 16
// 微信单键上限为 1MB（1,048,576 字节），超过 512KB 即自动切入分片模式以留足安全余量
export const SINGLE_KEY_LIMIT_BYTES = 512 * 1024

export type ProgressLoadStatus = 'empty' | 'ok' | 'read_error' | 'corrupt' | 'partial'

export interface ProgressLoadResult {
  status: ProgressLoadStatus
  ok: boolean
  progress: Progress
  error?: string
  missingShards?: number[]
}

export interface SaveProgressOptions {
  /** 显式用户重置或明确强制覆写时置 true，跳过写前修订号与空卡防覆盖保护 */
  forceReset?: boolean
}

export type SaveProgressFailureReason =
  | 'tainted'
  | 'read_error'
  | 'corrupt'
  | 'partial'
  | 'conflict'
  | 'write_error'

export type SaveProgressResult =
  | { ok: true }
  | { ok: false; reason: SaveProgressFailureReason; error: string }

interface ShardedMeta {
  version: 1
  sharded: true
  shardCount: number
  gen?: number
  slots?: (0 | 1)[]
  counts?: number[]
  digests?: string[]
  days: Progress['days']
  mistakes: Progress['mistakes']
  session: Progress['session']
}

type StorageReadResult =
  | { status: 'absent' }
  | { status: 'ok'; value: unknown }
  | { status: 'error'; error: unknown }

interface ShardedDiskState {
  kind: 'sharded'
  shardCount: number
  gen: number
  slots: (0 | 1)[]
  buckets: Record<string, CardState>[]
  meta: ShardedMeta
  hadLegacyKey: boolean
}

type DiskProbe =
  | { status: 'empty'; rev: string }
  | { status: 'legacy'; progress: Progress; rev: string }
  | { status: 'sharded'; state: ShardedDiskState; progress: Progress; rev: string }
  | { status: 'read_error' | 'corrupt' | 'partial'; progress: Progress; error: string; missingShards?: number[] }

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return !!v && typeof v === 'object' && !Array.isArray(v)
}

function fnv1aHex(text: string): string {
  let h1 = 0x811c9dc5
  let h2 = 0x9e3779b1
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i)
    h1 ^= c
    h1 = Math.imul(h1, 0x01000193)
    h2 ^= c + (i & 255)
    h2 = Math.imul(h2, 0x85ebca6b)
  }
  return `${(h1 >>> 0).toString(16).padStart(8, '0')}${(h2 >>> 0).toString(16).padStart(8, '0')}`
}

function shardDigest(bucket: Record<string, CardState>): string {
  const keys = Object.keys(bucket).sort()
  const parts: string[] = [String(keys.length)]
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i]
    const c = bucket[k]
    parts.push(`${k}:${c.due},${c.s},${c.d},${c.el},${c.sd},${c.ls},${c.reps},${c.lapses},${c.st},${c.last ?? ''},${c.seen}`)
  }
  return fnv1aHex(parts.join('|'))
}

function progressContentRev(kind: 'legacy' | 'sharded', p: Progress, gen = 0, slots: (0 | 1)[] = []): string {
  const keys = Object.keys(p.cards).sort()
  const cardParts: string[] = [String(keys.length)]
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i]
    const c = p.cards[k]
    cardParts.push(`${k}:${c.due},${c.reps},${c.lapses},${c.st},${c.seen}`)
  }
  const tail = JSON.stringify({ days: p.days, mistakes: p.mistakes, session: p.session })
  const sig = fnv1aHex(`${cardParts.join('|')}#${tail}`)
  return kind === 'sharded' ? `sharded:${gen}:${slots.join('')}:${sig}` : `legacy:${sig}`
}

function isValidDaysObject(v: unknown): boolean {
  if (!isPlainObject(v)) return false
  for (const [k, d] of Object.entries(v)) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(k) || !validDayStat(d)) return false
  }
  return true
}

function isValidMistakesArray(v: unknown): boolean {
  return Array.isArray(v) && v.every((x) => typeof x === 'string')
}

function isValidStoredSession(v: unknown): boolean {
  return v === undefined || v === null || validSession(v)
}

function isShardedMeta(v: unknown): v is ShardedMeta {
  if (!isPlainObject(v)) return false
  if (
    v.version !== 1
    || v.sharded !== true
    || typeof v.shardCount !== 'number'
    || !Number.isInteger(v.shardCount)
    || v.shardCount <= 0
    || v.shardCount > 64
  ) {
    return false
  }
  if (v.gen !== undefined && (typeof v.gen !== 'number' || !Number.isInteger(v.gen) || v.gen < 0)) {
    return false
  }
  if (v.slots !== undefined) {
    if (!Array.isArray(v.slots) || v.slots.length !== v.shardCount) return false
    if (!v.slots.every((s) => s === 0 || s === 1)) return false
  }
  if (v.counts !== undefined) {
    if (!Array.isArray(v.counts) || v.counts.length !== v.shardCount) return false
    if (!v.counts.every((n) => typeof n === 'number' && Number.isInteger(n) && n >= 0)) return false
  }
  if (v.digests !== undefined) {
    if (!Array.isArray(v.digests) || v.digests.length !== v.shardCount) return false
    if (!v.digests.every((s) => typeof s === 'string' && s.length > 0)) return false
  }
  if (v.days !== undefined && !isValidDaysObject(v.days)) return false
  if (v.mistakes !== undefined && !isValidMistakesArray(v.mistakes)) return false
  if (!isValidStoredSession(v.session)) return false
  return true
}

function isValidRawLegacyProgress(v: unknown): boolean {
  if (!isPlainObject(v) || v.version !== 1) return false
  if (v.cards !== undefined) {
    if (!isPlainObject(v.cards)) return false
    for (const card of Object.values(v.cards)) {
      if (!validCard(card)) return false
    }
  }
  if (v.days !== undefined && !isValidDaysObject(v.days)) return false
  if (v.mistakes !== undefined && !isValidMistakesArray(v.mistakes)) return false
  if (!isValidStoredSession(v.session)) return false
  return true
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

export function shardSlotKey(index: number, slot: 0 | 1 = 0): string {
  return slot === 1 ? `${PROGRESS_SHARD_PREFIX}${index}${PROGRESS_SHARD_ALT_SUFFIX}` : `${PROGRESS_SHARD_PREFIX}${index}`
}

function readStorageKey(key: string): StorageReadResult {
  try {
    const value = wx.getStorageSync(key)
    if (value === '' || value === undefined) return { status: 'absent' }
    return { status: 'ok', value }
  } catch (error) {
    return { status: 'error', error }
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

function listStorageKeys(): { status: 'unavailable' } | { status: 'ok'; keys: string[] } | { status: 'error'; error: unknown } {
  if (typeof wx.getStorageInfoSync !== 'function') return { status: 'unavailable' }
  try {
    const info = wx.getStorageInfoSync()
    if (!info || !Array.isArray(info.keys)) return { status: 'error', error: new Error('invalid storage info') }
    return { status: 'ok', keys: info.keys }
  } catch (error) {
    return { status: 'error', error }
  }
}

// 标记来自失败读取或冲突写回的进度快照及其子对象引用，阻止任何后续陈旧写回（即便之后某次重读已恢复）
const taintedRefs = new WeakSet<object>()
let lastLoadFailure: { status: Exclude<ProgressLoadStatus, 'ok' | 'empty'>; error: string } | null = null

function markTainted(p: Progress): void {
  taintedRefs.add(p)
  taintedRefs.add(p.cards)
  taintedRefs.add(p.days)
  taintedRefs.add(p.mistakes)
  if (p.session && typeof p.session === 'object') taintedRefs.add(p.session)
}

function isTainted(p: Progress): boolean {
  if (taintedRefs.has(p)) return true
  if (p.cards && typeof p.cards === 'object' && taintedRefs.has(p.cards)) return true
  if (p.days && typeof p.days === 'object' && taintedRefs.has(p.days)) return true
  if (p.mistakes && typeof p.mistakes === 'object' && taintedRefs.has(p.mistakes)) return true
  if (p.session && typeof p.session === 'object' && taintedRefs.has(p.session)) return true
  return false
}

function probeDiskState(): DiskProbe {
  const metaRes = readStorageKey(PROGRESS_META_KEY)
  if (metaRes.status === 'error') {
    return { status: 'read_error', progress: emptyProgress(), error: '读取进度元数据失败' }
  }
  if (metaRes.status === 'ok') {
    if (!isShardedMeta(metaRes.value)) {
      return { status: 'corrupt', progress: emptyProgress(), error: '进度元数据格式异常' }
    }
    const meta = metaRes.value
    const slots: (0 | 1)[] = meta.slots ? [...meta.slots] : Array.from({ length: meta.shardCount }, () => 0)
    const buckets: Record<string, CardState>[] = []
    const cards: Record<string, CardState> = {}
    const missingShards: number[] = []
    let sawReadError = false
    let sawCorrupt = false

    for (let i = 0; i < meta.shardCount; i++) {
      const res = readStorageKey(shardSlotKey(i, slots[i]))
      if (res.status === 'error') {
        sawReadError = true
        missingShards.push(i)
        buckets.push({})
      } else if (res.status === 'absent') {
        missingShards.push(i)
        buckets.push({})
      } else if (!isPlainObject(res.value)) {
        sawCorrupt = true
        missingShards.push(i)
        buckets.push({})
      } else {
        const rawBucket = res.value as Record<string, unknown>
        const validBucket: Record<string, CardState> = {}
        let bucketCorrupt = false
        for (const [wid, card] of Object.entries(rawBucket)) {
          if (!wid || !validCard(card) || chunkOf(wid, meta.shardCount) !== i) {
            bucketCorrupt = true
            break
          }
          validBucket[wid] = card
        }
        if (!bucketCorrupt && meta.counts && Object.keys(validBucket).length !== meta.counts[i]) {
          bucketCorrupt = true
        }
        if (!bucketCorrupt && meta.digests && shardDigest(validBucket) !== meta.digests[i]) {
          bucketCorrupt = true
        }
        if (bucketCorrupt) {
          sawCorrupt = true
          missingShards.push(i)
          buckets.push({})
        } else {
          buckets.push(validBucket)
          Object.assign(cards, validBucket)
        }
      }
    }

    const progress = sanitizeProgress({
      version: 1,
      cards,
      days: meta.days,
      mistakes: meta.mistakes,
      session: meta.session,
    })

    if (missingShards.length > 0) {
      const status = sawReadError ? 'read_error' : sawCorrupt ? 'corrupt' : 'partial'
      const error = sawReadError
        ? '读取学习进度分片失败'
        : sawCorrupt
          ? '学习进度分片数据损坏或与元数据不一致'
          : '学习进度分片缺失'
      return { status, progress, error, missingShards }
    }

    const legacyProbe = readStorageKey(PROGRESS_KEY)
    const gen = meta.gen ?? 0
    return {
      status: 'sharded',
      progress,
      rev: progressContentRev('sharded', progress, gen, slots),
      state: {
        kind: 'sharded',
        shardCount: meta.shardCount,
        gen,
        slots,
        buckets,
        meta,
        hadLegacyKey: legacyProbe.status === 'ok',
      },
    }
  }

  // meta 返回空：严禁在未核验键列表、迁移提交标记与双缓冲分片前直接回退到历史单键
  const listed = listStorageKeys()
  if (listed.status === 'error') {
    return { status: 'read_error', progress: emptyProgress(), error: '校验存储键列表失败' }
  }
  if (listed.status === 'ok' && listed.keys.includes(PROGRESS_META_KEY)) {
    return { status: 'read_error', progress: emptyProgress(), error: '进度元数据键存在但读取返回空值' }
  }

  const migratedRes = readStorageKey(PROGRESS_MIGRATED_KEY)
  if (migratedRes.status === 'error') {
    return { status: 'read_error', progress: emptyProgress(), error: '读取分片迁移标记失败' }
  }
  if (migratedRes.status === 'ok') {
    const mState = isPlainObject(migratedRes.value) ? migratedRes.value.state : undefined
    const errMsg = mState === 'committing'
      ? '进度迁移提交状态未确认（元数据缺失），已保留原数据并阻止写入'
      : '进度元数据缺失，已阻止回退至过期的旧版单键记录'
    return { status: 'partial', progress: emptyProgress(), error: errMsg }
  }
  if (listed.status === 'ok' && listed.keys.includes(PROGRESS_MIGRATED_KEY)) {
    return { status: 'read_error', progress: emptyProgress(), error: '分片迁移标记键存在但读取返回空值' }
  }

  // 若检测到任意 :b 双缓冲槽位分片，说明至少已提交过 gen>=2 分片态，绝不可回退至旧单键
  if (listed.status === 'ok' && listed.keys.some((k) => k.startsWith(PROGRESS_SHARD_PREFIX) && k.endsWith(PROGRESS_SHARD_ALT_SUFFIX))) {
    return { status: 'partial', progress: emptyProgress(), error: '进度元数据缺失但检测到双缓冲分片数据' }
  }

  // 读取历史单键（仅在确认无 meta、无已提交迁移标记、无双缓冲槽位分片时才作为合法旧单键或首次迁移未提交中断态）
  const singleRes = readStorageKey(PROGRESS_KEY)
  if (singleRes.status === 'error') {
    return { status: 'read_error', progress: emptyProgress(), error: '读取学习进度失败' }
  }
  if (singleRes.status === 'ok') {
    if (listed.status === 'unavailable') {
      for (let i = 0; i < PROGRESS_SHARD_COUNT; i++) {
        const altRes = readStorageKey(shardSlotKey(i, 1))
        if (altRes.status === 'error') {
          return { status: 'read_error', progress: emptyProgress(), error: '检测进度分片失败' }
        }
        if (altRes.status === 'ok') {
          return { status: 'partial', progress: emptyProgress(), error: '进度元数据缺失但检测到双缓冲分片数据' }
        }
      }
    }
    if (!isValidRawLegacyProgress(singleRes.value)) {
      return { status: 'corrupt', progress: emptyProgress(), error: '学习进度数据损坏' }
    }
    const progress = sanitizeProgress(singleRes.value)
    return { status: 'legacy', progress, rev: progressContentRev('legacy', progress) }
  }

  // meta 与单键均返回空：严禁直接当成初次新用户，核验键列表与遗留分片以捕获缺 meta 留片或静默空返回
  if (listed.status === 'ok') {
    if (listed.keys.includes(PROGRESS_KEY)) {
      return { status: 'read_error', progress: emptyProgress(), error: '存储键存在但读取返回空值' }
    }
    if (listed.keys.some((k) => k.startsWith(PROGRESS_SHARD_PREFIX))) {
      return { status: 'partial', progress: emptyProgress(), error: '进度元数据缺失但检测到遗留分片数据' }
    }
  }

  // 即使未提供 getStorageInfoSync，也显式探测全部分片槽位，确保缺 meta 留片绝不误判为新用户
  const orphanShards: number[] = []
  for (let i = 0; i < PROGRESS_SHARD_COUNT; i++) {
    for (const slot of [0, 1] as const) {
      const sRes = readStorageKey(shardSlotKey(i, slot))
      if (sRes.status === 'error') {
        return { status: 'read_error', progress: emptyProgress(), error: '检测进度分片失败' }
      }
      if (sRes.status === 'ok') {
        orphanShards.push(i)
        break
      }
    }
  }
  if (orphanShards.length > 0) {
    return {
      status: 'partial',
      progress: emptyProgress(),
      error: '进度元数据缺失但检测到遗留分片数据',
      missingShards: orphanShards,
    }
  }

  return { status: 'empty', rev: 'empty' }
}

let lastSaveWarnAt = 0

function notifyWarning(title: string): void {
  const now = Date.now()
  if (now - lastSaveWarnAt < 10_000) return
  lastSaveWarnAt = now
  try {
    if (typeof wx.showToast === 'function') {
      wx.showToast({ title, icon: 'none' })
    }
  } catch {
    // 忽略提示失败
  }
}

export function loadProgressResult(): ProgressLoadResult {
  const probe = probeDiskState()
  if (probe.status === 'empty') {
    lastLoadFailure = null
    const fresh = emptyProgress()
    stampProgressRev(fresh, probe.rev)
    return { status: 'empty', ok: true, progress: fresh }
  }
  if (probe.status === 'legacy' || probe.status === 'sharded') {
    lastLoadFailure = null
    stampProgressRev(probe.progress, probe.rev)
    return { status: 'ok', ok: true, progress: probe.progress }
  }
  lastLoadFailure = { status: probe.status, error: probe.error }
  markTainted(probe.progress)
  return {
    status: probe.status,
    ok: false,
    progress: probe.progress,
    error: probe.error,
    missingShards: probe.missingShards,
  }
}

export function loadProgress(): Progress {
  const res = loadProgressResult()
  if (!res.ok) {
    console.warn('学习进度读取异常，已保护原进度不被覆盖', res.status, res.error)
  }
  return res.progress
}

function writeShardedCoW(
  p: Progress,
  existing: ShardedDiskState | null,
  hadLegacyKey: boolean,
  shardCount = PROGRESS_SHARD_COUNT,
): { gen: number; slots: (0 | 1)[] } {
  const count = existing ? existing.shardCount : shardCount
  const nextBuckets: Record<string, CardState>[] = Array.from({ length: count }, () => ({}))
  for (const [wid, card] of Object.entries(p.cards)) {
    nextBuckets[chunkOf(wid, count)][wid] = card
  }

  const nextSlots: (0 | 1)[] = existing ? [...existing.slots] : Array.from({ length: count }, () => 0)
  const nextGen = existing ? existing.gen + 1 : 1
  const nextCounts: number[] = nextBuckets.map((b) => Object.keys(b).length)
  const nextDigests: string[] = nextBuckets.map((b) => shardDigest(b))
  const toWrite: { index: number; key: string; data: Record<string, CardState> }[] = []

  for (let i = 0; i < count; i++) {
    if (existing && JSON.stringify(existing.buckets[i]) === JSON.stringify(nextBuckets[i])) {
      continue
    }
    const targetSlot: 0 | 1 = existing ? (existing.slots[i] === 0 ? 1 : 0) : 0
    nextSlots[i] = targetSlot
    toWrite.push({ index: i, key: shardSlotKey(i, targetSlot), data: nextBuckets[i] })
  }

  // 仅向未被引用的非活跃槽位写入新分片，绝不原地覆盖当前已提交分片；
  // 涉及旧单键迁移（或旧单键仍残留）时，必须在提交 meta 之前先持久落盘 write-ahead 迁移意图标记（committing）：
  // - 写分片或写意图标记失败 -> meta 从未尝试提交，清理暂存分片后旧单键 100% 健康可恢复；
  // - 意图标记落盘后至 meta 提交窗口崩溃且随后 meta 丢失 -> 识别为不明/已提交状态（partial），保留全部原数据、阻止覆盖与回退旧题；
  // - meta 同步写入明确抛错且复核 meta 确实未落盘 -> 仅在能安全移除意图标记时回滚至未提交态，否则保留意图标记按歧义保护。
  const needsMigrationBarrier = hadLegacyKey || (existing !== null && existing.hadLegacyKey)
  const stagedKeys: string[] = []
  let wroteBarrierHere = false
  let metaAttempted = false
  try {
    for (const item of toWrite) {
      wx.setStorageSync(item.key, item.data)
      stagedKeys.push(item.key)
    }
    if (needsMigrationBarrier) {
      const existingMarker = readStorageKey(PROGRESS_MIGRATED_KEY)
      if (existingMarker.status === 'error') {
        throw existingMarker.error
      }
      if (existingMarker.status === 'absent') {
        wx.setStorageSync(PROGRESS_MIGRATED_KEY, { version: 1, state: 'committing', gen: nextGen })
        wroteBarrierHere = true
      }
    }
    const meta: ShardedMeta = {
      version: 1,
      sharded: true,
      shardCount: count,
      gen: nextGen,
      slots: nextSlots,
      counts: nextCounts,
      digests: nextDigests,
      days: p.days,
      mistakes: p.mistakes,
      session: p.session,
    }
    metaAttempted = true
    wx.setStorageSync(PROGRESS_META_KEY, meta)
  } catch (err) {
    let safeToRollbackStaged = !metaAttempted
    if (metaAttempted) {
      // 仅当明确复核 meta 未发生变化（新迁移时 meta 读取为空且键表二次核实确不存在；已分片时 meta.gen 仍为旧代）才可清理本次暂存；
      // 若写入 meta 生效后抛错且复核恰返回空串，或键表无法枚举，均保守保留 barrier 与分片，严禁主动删数据。
      const verifyMeta = readStorageKey(PROGRESS_META_KEY)
      if (!existing) {
        if (verifyMeta.status === 'absent') {
          const keyInfo = listStorageKeys()
          safeToRollbackStaged = keyInfo.status === 'ok' && !keyInfo.keys.includes(PROGRESS_META_KEY)
        } else {
          safeToRollbackStaged = false
        }
      } else {
        safeToRollbackStaged = verifyMeta.status === 'ok'
          && isShardedMeta(verifyMeta.value)
          && (verifyMeta.value.gen ?? 0) === existing.gen
      }
    }
    if (safeToRollbackStaged) {
      let barrierCleared = !wroteBarrierHere
      if (wroteBarrierHere && typeof wx.removeStorageSync === 'function') {
        try {
          wx.removeStorageSync(PROGRESS_MIGRATED_KEY)
          barrierCleared = true
        } catch {
          // 无法移除意图标记时保留歧义态与暂存片，严禁静默当成未提交
          barrierCleared = false
        }
      }
      if (barrierCleared) {
        for (let i = stagedKeys.length - 1; i >= 0; i--) {
          safeRemoveStorage(stagedKeys[i])
        }
      }
    }
    throw err
  }

  // meta 原子切换成功后再清理已证实废弃且不再引用的非活跃槽位（含历史异常中断遗留孤儿片）
  const hasRemove = typeof wx.removeStorageSync === 'function'
  for (let i = 0; i < count; i++) {
    const inactiveSlot: 0 | 1 = nextSlots[i] === 0 ? 1 : 0
    const inactiveKey = shardSlotKey(i, inactiveSlot)
    if (hasRemove || (existing && existing.slots[i] !== nextSlots[i])) {
      safeRemoveStorage(inactiveKey)
    }
  }

  // meta 已原子提交：尽力将意图标记升级为 committed 并清理旧单键（即使此处崩溃或失败，提交前落盘的 barrier 已确保绝不回退旧单键）
  if (needsMigrationBarrier) {
    try {
      wx.setStorageSync(PROGRESS_MIGRATED_KEY, { version: 1, state: 'committed', gen: nextGen })
    } catch {
      // 配额已紧时不回滚已提交的 meta，原有 committing 标记已足够阻止回退至旧单键
    }
    safeRemoveStorage(PROGRESS_KEY)
  }
  return { gen: nextGen, slots: nextSlots }
}

export function saveProgressResult(p: Progress, opts: SaveProgressOptions = {}): SaveProgressResult {
  // 1) 拦截来自失败读取快照（或其展开/派生对象）的陈旧写回，即使之后某次重读已恢复
  if (!opts.forceReset && isTainted(p)) {
    console.warn('拒绝保存来自读取异常快照的进度，原进度已受保护')
    notifyWarning('进度读取异常，未覆盖原记录')
    return { ok: false, reason: 'tainted', error: '进度读取异常，未覆盖原记录' }
  }

  // 2) 写入前严格探测磁盘已提交态，区分首次无键、合法旧态、读异常、损坏、缺 meta 留片与缺失分片；
  //    注意：写前单次读异常不应永久毒化后续正常保存，只需阻断本次写入并如实返回 read_error 供上层重试
  const probe = probeDiskState()
  if (probe.status !== 'empty' && probe.status !== 'legacy' && probe.status !== 'sharded') {
    console.warn('保存前校验磁盘进度失败，已中止写入保护原数据', probe.status, probe.error)
    notifyWarning('进度读取异常，未覆盖原记录')
    return { ok: false, reason: probe.status, error: probe.error }
  }

  const baseRev = readProgressRev(p)

  // 3) 若此前 loadProgressResult 发生过未解除的读取失败且磁盘非空：
  //    仅当 p 持有与当前实盘完全一致的已校验修订号（证明并非源自失败读取）时才自动解除，否则拒绝未标记覆盖
  if (!opts.forceReset && lastLoadFailure !== null) {
    if (probe.status !== 'empty') {
      if (baseRev !== undefined && baseRev === probe.rev) {
        lastLoadFailure = null
      } else {
        console.warn('存在未恢复的进度读取异常，拒绝覆盖已有进度', lastLoadFailure.status)
        notifyWarning('进度读取异常，未覆盖原记录')
        return { ok: false, reason: lastLoadFailure.status, error: lastLoadFailure.error }
      }
    } else {
      lastLoadFailure = null
    }
  }

  // 4) 写前完整修订号校验：拦截静默空读后覆写（origin='empty' vs 实盘非空）、同键二次写旧状态与多页面延迟写
  if (!opts.forceReset) {
    if (baseRev !== undefined && baseRev !== probe.rev) {
      markTainted(p)
      console.warn('进度修订号已变更，拒绝以旧快照覆盖磁盘进度', baseRev, '!=', probe.rev)
      notifyWarning('进度已更新，已保护最新记录不被覆盖')
      return { ok: false, reason: 'conflict', error: '进度已在其他页面更新，请重新加载最新进度' }
    }
    if (
      baseRev === undefined
      && probe.status !== 'empty'
      && Object.keys(p.cards).length === 0
      && Object.keys(probe.progress.cards).length > 0
    ) {
      console.warn('拒绝用未标记的空卡片进度覆盖已有记录')
      notifyWarning('进度校验异常，未覆盖原记录')
      return { ok: false, reason: 'conflict', error: '进度校验异常，未覆盖原记录' }
    }
  }

  try {
    if (probe.status === 'sharded') {
      const committed = writeShardedCoW(p, probe.state, probe.state.hadLegacyKey, probe.state.shardCount)
      if (baseRev !== undefined) {
        stampProgressRev(p, progressContentRev('sharded', p, committed.gen, committed.slots))
      }
      return { ok: true }
    }

    const hadLegacyKey = probe.status === 'legacy'
    const serialized = JSON.stringify(p)
    if (utf8ByteLength(serialized) > SINGLE_KEY_LIMIT_BYTES) {
      const committed = writeShardedCoW(p, null, hadLegacyKey, PROGRESS_SHARD_COUNT)
      if (baseRev !== undefined) {
        stampProgressRev(p, progressContentRev('sharded', p, committed.gen, committed.slots))
      }
      return { ok: true }
    }

    try {
      wx.setStorageSync(PROGRESS_KEY, p)
      if (baseRev !== undefined) {
        stampProgressRev(p, progressContentRev('legacy', p))
      }
      return { ok: true }
    } catch {
      // 单键配额更紧时降级到 CoW 分片存储；旧单键只在 meta 原子提交成功后才清理
      const committed = writeShardedCoW(p, null, hadLegacyKey, PROGRESS_SHARD_COUNT)
      if (baseRev !== undefined) {
        stampProgressRev(p, progressContentRev('sharded', p, committed.gen, committed.slots))
      }
      return { ok: true }
    }
  } catch (err) {
    console.warn('学习进度保存失败', err)
    notifyWarning('存储空间不足，进度未保存')
    return { ok: false, reason: 'write_error', error: '存储空间不足或写入失败，进度尚未保存' }
  }
}

export function saveProgress(p: Progress, opts: SaveProgressOptions = {}): boolean {
  return saveProgressResult(p, opts).ok
}

/** 显式用户主动重置本地进度（仅在用户确认清空时调用）。 */
export function resetProgress(): boolean {
  return saveProgress(emptyProgress(), { forceReset: true })
}
