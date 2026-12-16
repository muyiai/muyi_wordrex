import { beforeEach, describe, expect, it, vi } from 'vitest'
import { chunkOf } from '../miniprogram/lib/hash'
import { bumpDay, emptyProgress, Progress } from '../miniprogram/lib/progress'
import {
  PROGRESS_KEY,
  PROGRESS_META_KEY,
  PROGRESS_SHARD_COUNT,
  PROGRESS_SHARD_PREFIX,
  utf8ByteLength,
} from '../miniprogram/lib/progress-store'
import { answer, buildSession, StudyWord } from '../miniprogram/lib/session'
import { Rating, review } from '../miniprogram/lib/srs'

const WECHAT_SINGLE_KEY_LIMIT = 1024 * 1024 // 1MB
const WECHAT_TOTAL_QUOTA = 10 * 1024 * 1024 // 10MB

function makeStudyWords(n = 25): StudyWord[] {
  return Array.from({ length: n }, (_, i) => ({
    id: `w_${String(i).padStart(4, '0')}`,
    hw: `word${i}`,
    ipa: `/w${i}/`,
    meaning: `释义${i}`,
    quizMeaning: `释义${i}`,
    audio: `https://media.test/audio/uk/w_${i}.mp3`,
    image: '',
    example: { en: `This is word${i}.`, zh: `这是词${i}。` },
    cloze: { before: 'This is ', after: '.' },
    unit: 0,
    pos: 'n.',
    order: i,
    isPhrase: false,
  }))
}

function makeRealScaleProgress(cardCount: number, withPending = true): Progress {
  const now = 1797451200000
  const baseCard = review(undefined, Rating.Good, now)
  const words = makeStudyWords(25)
  const opts = { dailyNew: 10, spell: true, retention: 0.9 }
  let p = emptyProgress()
  p.session = buildSession(words, 'jh-pep-7a', p, opts, now)
  if (withPending && p.session) {
    p.session.index = 5
    p = answer(p, words, p.session.steps[5], false, Rating.Again, 'wrong', now)
  }
  const cards: Progress['cards'] = { ...p.cards }
  for (let i = 0; i < cardCount; i++) {
    const id = `real_id_${String(i).padStart(5, '0')}`
    if (!cards[id]) cards[id] = { ...baseCard, seen: (i % 7) + 1 }
  }
  return { ...p, cards }
}

interface MockStorageEnv {
  kv: Record<string, unknown>
  failReadOnce: string
  failReadAlways: Set<string>
  failWriteKey: string
  failWriteAfter: number
  failRemove: boolean
  writeCount: number
  singleCap: number
  totalQuota: number
  toasts: string[]
  totalBytes: () => number
}

function installMockWx(): MockStorageEnv {
  const env: MockStorageEnv = {
    kv: {},
    failReadOnce: '',
    failReadAlways: new Set(),
    failWriteKey: '',
    failWriteAfter: Infinity,
    failRemove: false,
    writeCount: 0,
    singleCap: WECHAT_SINGLE_KEY_LIMIT,
    totalQuota: WECHAT_TOTAL_QUOTA,
    toasts: [],
    totalBytes: () => utf8ByteLength(JSON.stringify(env.kv)),
  }
  const clone = <T>(v: T): T => JSON.parse(JSON.stringify(v))
  ;(globalThis as unknown as { wx: unknown }).wx = {
    env: { USER_DATA_PATH: '/mock-tx' },
    createInnerAudioContext: () => ({
      src: '', stop() {}, play() {}, onEnded() {}, onError() {}, onPlay() {}, onStop() {}, destroy() {},
    }),
    getStorageSync(key: string) {
      if (env.failReadAlways.has(key)) throw new Error(`read failed: ${key}`)
      if (env.failReadOnce === key) {
        env.failReadOnce = ''
        throw new Error(`read once failed: ${key}`)
      }
      return key in env.kv ? clone(env.kv[key]) : ''
    },
    setStorageSync(key: string, val: unknown) {
      env.writeCount += 1
      if (key === env.failWriteKey || env.writeCount >= env.failWriteAfter) {
        throw new Error(`write failed: ${key}`)
      }
      const raw = JSON.stringify(val)
      if (utf8ByteLength(raw) > env.singleCap) {
        throw new Error(`single key exceeds limit: ${key}`)
      }
      const nextKv = { ...env.kv, [key]: JSON.parse(raw) }
      if (utf8ByteLength(JSON.stringify(nextKv)) > env.totalQuota) {
        throw new Error(`total quota exceeded: ${key}`)
      }
      env.kv[key] = JSON.parse(raw)
    },
    removeStorageSync(key: string) {
      if (env.failRemove) throw new Error(`remove failed: ${key}`)
      delete env.kv[key]
    },
    showToast(opts: { title: string }) {
      env.toasts.push(opts.title)
    },
    setNavigationBarTitle() {},
    navigateBack() {},
    reLaunch() {},
  }
  return env
}

function activeShardKey(kv: Record<string, unknown>, shardIndex: number): string {
  const meta = kv[PROGRESS_META_KEY] as { slots?: number[] } | undefined
  const slot = meta?.slots?.[shardIndex] === 1 ? 1 : 0
  return slot === 1 ? `${PROGRESS_SHARD_PREFIX}${shardIndex}:b` : `${PROGRESS_SHARD_PREFIX}${shardIndex}`
}

describe('存储事务完整性：读失败防覆盖、CoW 双缓冲、异常恢复与全量兼容', () => {
  let env: MockStorageEnv

  beforeEach(() => {
    vi.resetModules()
    env = installMockWx()
    vi.spyOn(console, 'warn').mockImplementation(() => {})
  })

  it('单键 4200 卡与分片 9419 卡读异常一次：拒绝把不完整内存写回磁盘，恢复后可正常保存且拦截陈旧写回', async () => {
    const store = await import('../miniprogram/lib/progress-store')
    const words = makeStudyWords(25)
    const opts = { dailyNew: 10, spell: true, retention: 0.9 }
    const t = 1797451200000

    // 1) 旧单键 4200 卡 + pending
    const legacy = makeRealScaleProgress(4200, true)
    env.kv[PROGRESS_KEY] = JSON.parse(JSON.stringify(legacy))
    const legacyExpectedCount = Object.keys(legacy.cards).length

    env.failReadOnce = PROGRESS_KEY
    const staleLegacy = store.loadProgress()
    expect(Object.keys(staleLegacy.cards)).toHaveLength(0)

    // 各种普通写入路径（原地改 session、对象展开、bumpDay、answer）均不得覆盖旧单键
    staleLegacy.session = buildSession(words, 'jh-pep-7a', staleLegacy, opts, t + 1)
    expect(store.saveProgress(staleLegacy)).toBe(false)
    const spreadLegacy = { ...staleLegacy, session: buildSession(words, 'jh-pep-7a', staleLegacy, opts, t + 2) }
    expect(store.saveProgress(spreadLegacy)).toBe(false)
    const bumpedLegacy = bumpDay(spreadLegacy, { n: 1, r: 1, c: 1, t: 5 }, '2026-12-17')
    expect(store.saveProgress(bumpedLegacy)).toBe(false)
    const answeredWrong = answer(spreadLegacy, words, spreadLegacy.session!.steps[5], false, Rating.Again, 'bad', t + 3)
    expect(store.saveProgress(answeredWrong)).toBe(false)

    // 再次读取成功：4200 卡与原 pending 完好无损，且恢复后可继续正常写入（不永久锁死）
    const recoveredLegacy = store.loadProgress()
    expect(Object.keys(recoveredLegacy.cards)).toHaveLength(legacyExpectedCount)
    expect(recoveredLegacy.session?.pending).toEqual({ correct: false, value: 'wrong' })

    const nextLegacy = bumpDay(recoveredLegacy, { t: 12 }, '2026-12-17')
    expect(store.saveProgress(nextLegacy)).toBe(true)
    expect(store.loadProgress().days['2026-12-17']?.t).toBe(12)

    // 恢复成功后，先前失败读得到的陈旧快照依然不可覆盖新进度
    expect(store.saveProgress(staleLegacy)).toBe(false)
    expect(store.saveProgress(spreadLegacy)).toBe(false)
    expect(Object.keys(store.loadProgress().cards)).toHaveLength(legacyExpectedCount)

    // 2) 分片 9419 卡：分别注入 meta、slot 0 分片 5、slot 1 分片 5 读失败一次
    const full = makeRealScaleProgress(9419, true)
    const fullExpectedCount = Object.keys(full.cards).length
    expect(store.saveProgress(full)).toBe(true)

    // 触发一轮局部提交，验证两轮后 slot 0 与 slot 1 均可被保护
    const metaKey = PROGRESS_META_KEY
    const shard5KeyGenA = activeShardKey(env.kv, 5)
    for (const failKey of [metaKey, shard5KeyGenA]) {
      env.failReadOnce = failKey
      const bad = store.loadProgress()
      bad.session = buildSession(words, 'jh-pep-7a', bad, opts, t + 10)
      expect(store.saveProgress(bad)).toBe(false)

      const after = store.loadProgress()
      expect(Object.keys(after.cards)).toHaveLength(fullExpectedCount)
      expect(after.session?.pending).toEqual({ correct: false, value: 'wrong' })
    }

    // 修改分片 5 中的一张卡，提交后切到另一槽位，再测另一槽位读失败一次
    const idInShard5 = Object.keys(full.cards).find((id) => chunkOf(id, PROGRESS_SHARD_COUNT) === 5)!
    const round2 = store.loadProgress()
    round2.cards[idInShard5] = { ...round2.cards[idInShard5], seen: round2.cards[idInShard5].seen + 1 }
    expect(store.saveProgress(round2)).toBe(true)
    const shard5KeyGenB = activeShardKey(env.kv, 5)
    expect(shard5KeyGenB).not.toBe(shard5KeyGenA)

    env.failReadOnce = shard5KeyGenB
    const badB = store.loadProgress()
    expect(store.saveProgress({ ...badB, days: {} })).toBe(false)
    const afterB = store.loadProgress()
    expect(Object.keys(afterB.cards)).toHaveLength(fullExpectedCount)
    expect(afterB.cards[idInShard5].seen).toBe(round2.cards[idInShard5].seen)
  })

  it('区分首次空存储、坏 JSON、畸形 meta 与缺失分片，损坏态绝不静默当新用户覆盖', async () => {
    const store = await import('../miniprogram/lib/progress-store')

    // 首次无键：ok=true, status='empty'，可正常首次保存
    const initial = store.loadProgressResult()
    expect(initial.ok).toBe(true)
    expect(initial.status).toBe('empty')
    expect(store.saveProgress(makeRealScaleProgress(10, false))).toBe(true)

    // 坏 JSON 字符串在单键
    env.kv[PROGRESS_KEY] = '{corrupt'
    const corruptSingle = store.loadProgressResult()
    expect(corruptSingle.ok).toBe(false)
    expect(corruptSingle.status).toBe('corrupt')
    expect(store.saveProgress(emptyProgress())).toBe(false)
    expect(env.kv[PROGRESS_KEY]).toBe('{corrupt')

    // 合法分片后：畸形 meta 不得回退到空单键并清空分片
    env.kv = {}
    const full = makeRealScaleProgress(5000, true)
    expect(store.saveProgress(full)).toBe(true)
    const backupMeta = env.kv[PROGRESS_META_KEY]
    env.kv[PROGRESS_META_KEY] = '{broken-meta'
    const corruptMeta = store.loadProgressResult()
    expect(corruptMeta.ok).toBe(false)
    expect(corruptMeta.status).toBe('corrupt')
    expect(store.saveProgress(emptyProgress())).toBe(false)
    expect(env.kv[PROGRESS_META_KEY]).toBe('{broken-meta')

    // 恢复 meta，删掉活跃分片 5 -> partial；损坏活跃分片 5 -> corrupt
    env.kv[PROGRESS_META_KEY] = backupMeta
    const s5Key = activeShardKey(env.kv, 5)
    const savedS5 = env.kv[s5Key]
    delete env.kv[s5Key]
    const partialRes = store.loadProgressResult()
    expect(partialRes.ok).toBe(false)
    expect(partialRes.status).toBe('partial')
    expect(partialRes.missingShards).toEqual([5])
    expect(store.saveProgress(partialRes.progress)).toBe(false)

    env.kv[s5Key] = 'not-an-object'
    const corruptShardRes = store.loadProgressResult()
    expect(corruptShardRes.ok).toBe(false)
    expect(corruptShardRes.status).toBe('corrupt')
    expect(corruptShardRes.missingShards).toEqual([5])
    expect(store.saveProgress(corruptShardRes.progress)).toBe(false)

    // 恢复分片后立刻恢复可读可写
    env.kv[s5Key] = savedS5
    const okRes = store.loadProgressResult()
    expect(okRes.ok).toBe(true)
    expect(okRes.status).toBe('ok')
    expect(Object.keys(okRes.progress.cards)).toHaveLength(Object.keys(full.cards).length)
  })

  it('CoW 双缓冲：预读分片失败+meta失败、写到一半持续写失败、断电留孤儿片重启，旧提交态始终完整可读且重复写入不膨胀', async () => {
    const store = await import('../miniprogram/lib/progress-store')
    const full = makeRealScaleProgress(9419, true)
    const totalCards = Object.keys(full.cards).length
    expect(store.saveProgress(full)).toBe(true)
    const intact = JSON.parse(JSON.stringify(env.kv))
    const steadyBytes = env.totalBytes()

    // 1) 保存时预读活跃分片 5 失败 + meta 写失败 -> 直接中止，绝不删旧分片
    const s5Key = activeShardKey(env.kv, 5)
    env.failReadOnce = s5Key
    env.failWriteKey = PROGRESS_META_KEY
    expect(store.saveProgress({ ...full, days: {} })).toBe(false)
    env.failWriteKey = ''
    expect(env.kv[s5Key]).toBeDefined()
    expect(env.kv).toEqual(intact)
    expect(Object.keys(store.loadProgress().cards)).toHaveLength(totalCards)

    // 2) 写完第 0 片后持续写失败且连删除也失败（模拟彻底掉电/I/O中断）-> 旧活跃分片与 meta 逐字节未动
    const id0 = Object.keys(full.cards).find((id) => chunkOf(id, PROGRESS_SHARD_COUNT) === 0)!
    const id1 = Object.keys(full.cards).find((id) => chunkOf(id, PROGRESS_SHARD_COUNT) === 1)!
    const s0Active = activeShardKey(env.kv, 0)
    const s0OldBytes = JSON.stringify(env.kv[s0Active])
    const updated: Progress = JSON.parse(JSON.stringify(full))
    updated.cards[id0].seen += 10
    updated.cards[id1].seen += 10
    updated.days = {}

    env.writeCount = 0
    env.failWriteAfter = 2 // 第 1 次（写新槽位 0）成功，第 2 次及之后全部失败
    env.failRemove = true  // 连回滚清理也失败（断电）
    expect(store.saveProgress(updated)).toBe(false)
    env.failWriteAfter = Infinity
    env.failRemove = false

    // 活跃分片 0 字节完全未动；模拟进程重启重新 import 后读回完全等于旧版 full
    expect(JSON.stringify(env.kv[s0Active])).toBe(s0OldBytes)
    vi.resetModules()
    const restarted = await import('../miniprogram/lib/progress-store')
    const afterCrash = restarted.loadProgress()
    expect(afterCrash).toEqual(full)

    // 3) 恢复后连续多轮提交：清理断电孤儿片 + 磁盘总占用稳定不增长
    for (let round = 1; round <= 4; round++) {
      const cur = restarted.loadProgress()
      cur.cards[id0].seen += 1
      expect(restarted.saveProgress(cur)).toBe(true)
      const shardKeys = Object.keys(env.kv).filter((k) => k.startsWith(PROGRESS_SHARD_PREFIX))
      expect(shardKeys).toHaveLength(PROGRESS_SHARD_COUNT) // 始终只保留 16 个活跃片，无孤儿积累
      expect(env.totalBytes()).toBeLessThanOrEqual(steadyBytes + 4096)
    }
    expect(restarted.loadProgress().cards[id0].seen).toBe(full.cards[id0].seen + 4)

    // 4) 兼容历史 v1 无 slots 字段的分片 meta
    const v1Kv: Record<string, unknown> = {}
    for (let i = 0; i < PROGRESS_SHARD_COUNT; i++) {
      const k = activeShardKey(env.kv, i)
      v1Kv[`${PROGRESS_SHARD_PREFIX}${i}`] = env.kv[k]
    }
    const curMeta = env.kv[PROGRESS_META_KEY] as Record<string, unknown>
    v1Kv[PROGRESS_META_KEY] = {
      version: 1,
      sharded: true,
      shardCount: PROGRESS_SHARD_COUNT,
      days: curMeta.days,
      mistakes: curMeta.mistakes,
      session: curMeta.session,
    }
    env.kv = v1Kv
    const fromV1 = restarted.loadProgress()
    expect(Object.keys(fromV1.cards)).toHaveLength(totalCards)
    fromV1.cards[id1].seen += 3
    expect(restarted.saveProgress(fromV1)).toBe(true)
    expect(restarted.loadProgress().cards[id1].seen).toBe(full.cards[id1].seen + 3)
  })

  it('learn 页面与 cloud-sync 在读取失败时不覆盖旧进度，且页面支持安全重试恢复', async () => {
    const store = await import('../miniprogram/lib/progress-store')
    const legacy = makeRealScaleProgress(4200, true)
    const expectedCount = Object.keys(legacy.cards).length
    env.kv[PROGRESS_KEY] = JSON.parse(JSON.stringify(legacy))
    env.kv['wordrex:settings'] = { bookId: 'jh-pep-7a', hideMeaning: false, reqOnly: false, dailyNew: 10, spell: true }

    // 1) cloud-sync 遇到读失败：直接中止，不上传空进度、不覆盖本地
    vi.doMock('../miniprogram/config', () => ({ CLOUD_ENV: 'cloud-test', MEDIA_BASE: 'https://media.test', DATA_BASE: 'https://data.test' }))
    let cloudCalled = 0
    ;(globalThis as unknown as { wx: Record<string, unknown> }).wx.cloud = {
      init() {},
      async callFunction() {
        cloudCalled += 1
        return { result: { progress: emptyProgress() } }
      },
    }
    const { syncProgress } = await import('../miniprogram/lib/cloud-sync')
    env.failReadOnce = PROGRESS_KEY
    expect(await syncProgress(0)).toBe(false)
    expect(cloudCalled).toBe(0)
    expect(Object.keys(store.loadProgress().cards)).toHaveLength(expectedCount)

    // 2) learn 页面 onLoad 遇到读失败：进入 error 状态且不建新会话/不落盘；retry() 后正常恢复旧会话与 pending
    const words = makeStudyWords(25)
    vi.doMock('../miniprogram/lib/study', () => ({
      loadStudyWords: async () => words,
      studySettings: (s: { dailyNew: number; spell: boolean }) => ({ dailyNew: s.dailyNew, spell: s.spell, retention: 0.9 }),
    }))
    let pageDef: Record<string, any> | undefined
    ;(globalThis as unknown as { Page: (def: Record<string, any>) => void }).Page = (def) => { pageDef = def }
    await import('../miniprogram/pages/learn/learn')
    expect(pageDef).toBeDefined()
    const page: Record<string, any> = {
      ...pageDef,
      data: JSON.parse(JSON.stringify(pageDef!.data)),
      setData(patch: Record<string, unknown>) {
        Object.assign(this.data, patch)
      },
    }

    env.failReadOnce = PROGRESS_KEY
    await page.onLoad({})
    expect(page.data.state).toBe('error')
    expect(Object.keys((env.kv[PROGRESS_KEY] as Progress).cards)).toHaveLength(expectedCount)

    // 点击重试：读成功，恢复原会话第 5 步及 pending，绝不丢旧卡
    await page.retry()
    expect(page.data.state).toBe('step')
    expect(page.data.index).toBe(5)
    expect(page.data.answered).toBe(true)
    expect(Object.keys(store.loadProgress().cards)).toHaveLength(expectedCount)
  })

  it('收藏与设置存储：读异常/损坏不覆盖既有数据，写失败如实回滚且不误报已收藏', async () => {
    const vocabStore = await import('../miniprogram/lib/vocab-store')
    const settingsStore = await import('../miniprogram/lib/store')

    // 1) 收藏：先存 500 个词，注入读失败一次 -> toggleSavedWord 不覆盖旧收藏且返回 ok=false
    const savedIds = Array.from({ length: 500 }, (_, i) => `bm_${i}`)
    expect(vocabStore.saveBookmarks(savedIds)).toBe(true)

    env.failReadOnce = 'wordrex:bookmarks'
    const failedToggle = vocabStore.toggleSavedWord('brand_new')
    expect(failedToggle.ok).toBe(false)
    expect(failedToggle.saved).toBe(false)
    expect(vocabStore.loadBookmarks()).toHaveLength(500)

    // 收藏写配额失败：不误报 saved=true，原 500 条收藏完好
    env.failWriteKey = 'wordrex:bookmarks'
    const quotaToggle = vocabStore.toggleSavedWord('brand_new')
    expect(quotaToggle.ok).toBe(false)
    expect(quotaToggle.saved).toBe(false)
    env.failWriteKey = ''
    expect(vocabStore.loadBookmarks()).toHaveLength(500)

    // 收藏数据损坏（非数组）：不得覆盖为单条
    env.kv['wordrex:bookmarks'] = '{corrupt'
    expect(vocabStore.loadBookmarksResult().ok).toBe(false)
    expect(vocabStore.toggleSavedWord('brand_new').ok).toBe(false)
    expect(env.kv['wordrex:bookmarks']).toBe('{corrupt')

    // 2) 设置：先存 bookId，读失败或损坏时 updateSettings 不得把 bookId 覆写成空串
    env.kv['wordrex:settings'] = { bookId: 'sh-wy-b1', hideMeaning: false, reqOnly: false, dailyNew: 15, spell: true }
    env.failReadOnce = 'wordrex:settings'
    settingsStore.updateSettings({ spell: false })
    expect((env.kv['wordrex:settings'] as { bookId: string; spell: boolean }).bookId).toBe('sh-wy-b1')
    expect((env.kv['wordrex:settings'] as { bookId: string; spell: boolean }).spell).toBe(true)

    env.kv['wordrex:settings'] = 'corrupt-string'
    expect(settingsStore.loadSettingsResult().ok).toBe(false)
    settingsStore.updateSettings({ spell: false })
    expect(env.kv['wordrex:settings']).toBe('corrupt-string')
  })

  it('离开旧学习页/切换教材后，迟到的异步加载不得覆盖新会话或生词本页面状态', async () => {
    const store = await import('../miniprogram/lib/progress-store')
    const wordsOld = makeStudyWords(6).map((w, i) => ({ ...w, id: `pencil_${i}`, hw: `pencil${i}` }))
    const wordsNew = makeStudyWords(6).map((w, i) => ({ ...w, id: `creative_${i}`, hw: `creative${i}` }))

    let resolveOld!: (w: StudyWord[]) => void
    const oldPromise = new Promise<StudyWord[]>((res) => { resolveOld = res })

    vi.doMock('../miniprogram/lib/study', () => ({
      loadStudyWords: (bookId: string) => (bookId === 'ps-pep-3a' ? oldPromise : Promise.resolve(wordsNew)),
      studySettings: (s: { dailyNew: number; spell: boolean }) => ({ dailyNew: s.dailyNew, spell: s.spell, retention: 0.9 }),
    }))
    let pageDef: Record<string, any> | undefined
    ;(globalThis as unknown as { Page: (def: Record<string, any>) => void }).Page = (def) => { pageDef = def }
    await import('../miniprogram/pages/learn/learn')

    const makePage = (): Record<string, any> => ({
      ...pageDef,
      data: JSON.parse(JSON.stringify(pageDef!.data)),
      setData(patch: Record<string, unknown>) { Object.assign(this.data, patch) },
    })

    // 1) 打开旧页 ps-pep-3a，尚未加载完就退出（onUnload）并切书到 jh-yl-9a 打开新页
    env.kv['wordrex:settings'] = { bookId: 'ps-pep-3a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true }
    const pageOld = makePage()
    const oldLoad = pageOld.onLoad({})
    pageOld.onUnload()

    env.kv['wordrex:settings'] = { bookId: 'jh-yl-9a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true }
    const pageNew = makePage()
    await pageNew.onLoad({})
    expect(pageNew.data.state).toBe('step')
    expect(pageNew.data.wordId).toBe('creative_0')
    expect(store.loadProgress().session?.bookId).toBe('jh-yl-9a')

    // 2) 旧页 ps-pep-3a 的异步请求此时迟到返回：绝不能改写持久化 session 或把新页切回 pencil
    resolveOld(wordsOld)
    await oldLoad
    expect(store.loadProgress().session?.bookId).toBe('jh-yl-9a')
    pageNew.next()
    expect(pageNew.data.wordId).toBe('creative_1')
    expect(store.loadProgress().session?.bookId).toBe('jh-yl-9a')

    // 3) vocab 页同样防御切书后的迟到响应
    vi.resetModules()
    let resolveVocabOld!: (b: unknown) => void
    const vocabOldBook = new Promise((res) => { resolveVocabOld = res })
    const makeBook = (id: string, editionName: string, volume: string) => ({ id, stage: 'jh', edition: 't', editionName, publisher: '', grade: 9, term: 'a', volume, units: [] })
    vi.doMock('../miniprogram/lib/source', () => ({
      source: {
        book: (id: string) => (id === 'ps-pep-3a' ? vocabOldBook : Promise.resolve(makeBook('jh-yl-9a', '译林版', '九年级上册'))),
        bookDict: async () => ({}),
      },
    }))
    let vocabDef: Record<string, any> | undefined
    ;(globalThis as unknown as { Page: (def: Record<string, any>) => void }).Page = (def) => { vocabDef = def }
    await import('../miniprogram/pages/vocab/vocab')
    const vPageOld: Record<string, any> = {
      ...vocabDef,
      data: JSON.parse(JSON.stringify(vocabDef!.data)),
      setData(patch: Record<string, unknown>) { Object.assign(this.data, patch) },
    }
    const vPageNew: Record<string, any> = {
      ...vocabDef,
      data: JSON.parse(JSON.stringify(vocabDef!.data)),
      setData(patch: Record<string, unknown>) { Object.assign(this.data, patch) },
    }
    env.kv['wordrex:settings'] = { bookId: 'ps-pep-3a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true }
    vPageOld.onLoad({})
    const vOldLoad = vPageOld.load('ps-pep-3a')
    vPageOld.onUnload()
    env.kv['wordrex:settings'] = { bookId: 'jh-yl-9a', hideMeaning: false, reqOnly: false, dailyNew: 5, spell: true }
    vPageNew.onLoad({})
    await vPageNew.load('jh-yl-9a')
    expect(vPageNew.data.volume).toBe('译林版 · 九年级上册')
    expect(vPageNew.data.bookId).toBe('jh-yl-9a')
    resolveVocabOld(makeBook('ps-pep-3a', '人教版（PEP）', '三年级上册'))
    await vOldLoad
    expect(vPageNew.data.volume).toBe('译林版 · 九年级上册')
    expect(vPageNew.data.bookId).toBe('jh-yl-9a')
    expect(vPageOld.data.state).toBe('loading')
  })
})
