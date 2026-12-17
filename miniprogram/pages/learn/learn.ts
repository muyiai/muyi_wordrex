import { MEDIA_BASE } from '../../config'
import { createAudioPlayer } from '../../lib/audio'
import { syncProgress } from '../../lib/cloud-sync'
import { inheritProgressRev, Progress, QuizKind, Session, Step } from '../../lib/progress'
import { loadProgressResult, SaveProgressFailureReason, SaveProgressResult, saveProgressResult } from '../../lib/progress-store'
import {
  advance, allStudyWords, answer, buildSession, buildWordSetSession, gradeFor, repairUnavailableClozeStep,
  repairUnavailableListenStep, sessionStats, StudyWord,
} from '../../lib/session'
import { source } from '../../lib/source'
import { getSettings } from '../../lib/store'
import { loadStudyWords, studySettings } from '../../lib/study'
import { ImageSlot, isCurrentImageError } from '../../lib/text'
import { filterVocab, hasBookmark, parseVocabFilter, VocabFilter, vocabSummary } from '../../lib/vocab'
import { loadBookmarks, loadBookmarksResult, toggleSavedWord } from '../../lib/vocab-store'

// 词表和进度放在模块里，不进 data（data 只放当前这一题要显示的）
let words: StudyWord[] = []
let byId = new Map<string, StudyWord>()
let progress: Progress
let scopedMode = false
let preservedSession: Session | null = null
let sessionEstablished = false
let lastQuery: Record<string, string | undefined> = {}
let loadSeq = 0
let activeSeq = 0
let stepStart = 0
const player = createAudioPlayer()
let failedAudio = new Set<string>()

interface PendingSave {
  seq: number
  stepIndex: number
  wordId: string
  stepToken: number
  errorToken: number
  nextProgress: Progress
  action: 'submit' | 'next' | 'degrade'
  correct?: boolean
  value?: string
  notice?: string
}
let pendingSave: PendingSave | null = null

interface LearnInstanceLike {
  __loadSeq?: number
  data: {
    state: 'loading' | 'empty' | 'step' | 'done' | 'error'
    index: number
    wordId: string
    kind: QuizKind | 'intro'
    answered: boolean
    stepToken: number
    errorToken: number
    saveError: string
    saveErrorKind: '' | 'retryable' | 'conflict'
    options: Option[]
  }
}

function pageSeq(inst: unknown): number | undefined {
  return (inst as LearnInstanceLike).__loadSeq
}

function isCurrentInstance(inst: unknown): boolean {
  const seq = pageSeq(inst)
  return seq !== undefined && seq === activeSeq && seq === loadSeq
}

function matchesEventStep(inst: LearnInstanceLike, e?: { currentTarget?: { dataset?: Record<string, unknown> } }): boolean {
  const ds = e?.currentTarget?.dataset
  if (!ds) return true
  if (ds.step !== undefined && ds.step !== '' && Number(ds.step) !== inst.data.index) return false
  if (ds.wordId !== undefined && ds.wordId !== '' && String(ds.wordId) !== inst.data.wordId) return false
  if (ds.stepToken !== undefined && ds.stepToken !== '' && Number(ds.stepToken) !== inst.data.stepToken) return false
  return true
}

function currentActiveStep(inst: LearnInstanceLike): { session: Session; step: Step } | null {
  if (!isCurrentInstance(inst) || inst.data.state !== 'step') return null
  const s = progress?.session as Session | null
  if (!s || s.finished || s.index < 0 || s.index >= s.steps.length) return null
  const step = s.steps[s.index]
  if (s.index !== inst.data.index || step.id !== inst.data.wordId || step.kind !== inst.data.kind) return null
  return { session: s, step }
}

interface Option {
  id: string
  label: string
  state: '' | 'right' | 'wrong'
}

const KIND_TITLES: Record<QuizKind | 'intro', string> = {
  intro: '新词', meaning: '选出意思', cloze: '选词填空', listen: '听音选词', spell: '拼写',
}

const SCOPE_TITLES: Record<VocabFilter, string> = {
  all: '生词本练习',
  due: '复习生词',
  unseen: '学习生词',
  learning: '巩固生词',
  mastered: '自测生词',
}

function persistProgressResult(candidate: Progress): SaveProgressResult {
  if (!scopedMode) return saveProgressResult(candidate)
  const toSave = inheritProgressRev(candidate, { ...candidate, session: preservedSession })
  const res = saveProgressResult(toSave)
  if (res.ok) inheritProgressRev(toSave, candidate)
  return res
}

function describeSaveFailure(reason: SaveProgressFailureReason): { kind: 'retryable' | 'conflict'; message: string } {
  if (reason === 'read_error') {
    return { kind: 'retryable', message: '本地进度校验读取异常，本次操作尚未保存，请点击「重试保存」' }
  }
  if (reason === 'write_error') {
    return { kind: 'retryable', message: '存储空间不足或写入失败，本次操作尚未保存，请清理空间后点击「重试保存」' }
  }
  if (reason === 'conflict') {
    return { kind: 'conflict', message: '本地进度已在其他页面更新，为避免覆盖最新记录，请点击「加载最新进度」' }
  }
  return { kind: 'conflict', message: '本地进度存储异常，已保护原记录不被覆盖，请点击「加载最新进度」' }
}

function parseUnitQuery(raw: string | undefined): number | undefined {
  if (raw === undefined || raw === '') return undefined
  const n = Number(raw)
  return Number.isInteger(n) && n >= 0 ? n : undefined
}

Page({
  data: {
    state: 'loading' as 'loading' | 'empty' | 'step' | 'done' | 'error',
    error: '',
    emptyTitle: '今天没有要学的了 🎉',
    emptySub: '没有到期要复习的词，新词也学够了今天的量',
    index: 0,
    total: 0,
    stepToken: 0,
    errorToken: 0,
    wordId: '',
    saved: false,
    kind: 'intro' as QuizKind | 'intro',
    kindTitle: '',
    retry: false,
    hw: '',
    ipa: '',
    meaning: '',
    promptMeaning: '',
    example: { en: '', zh: '' },
    cloze: { before: '', after: '' },
    image: '',
    imageToken: 0,
    imageSlots: [] as ImageSlot[],
    imageFailed: false,
    hasAudio: false,
    listenHeard: false,
    playingAudio: false,
    audioNotice: '',
    options: [] as Option[],
    typed: '',
    hint: '',
    answered: false,
    correct: false,
    saveError: '',
    saveErrorKind: '' as '' | 'retryable' | 'conflict',
    stats: { total: 0, correct: 0, accuracy: 0 },
  },

  async onLoad(query: Record<string, string | undefined>) {
    const seq = ++loadSeq
    activeSeq = seq
    ;(this as unknown as { __loadSeq?: number }).__loadSeq = seq
    lastQuery = { ...query }
    sessionEstablished = false
    pendingSave = null
    player.stop()
    failedAudio = new Set<string>()
    this.setData({ saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
    const settings = getSettings()
    const targetBookId = settings.bookId
    const isScoped = query.scope === 'bookmarks'
    const isStale = () => seq !== loadSeq || activeSeq !== seq || getSettings().bookId !== targetBookId
    const failLoad = (message: string) => {
      this.setData({ state: 'error', error: message, saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
    }
    if (!targetBookId) {
      scopedMode = isScoped
      preservedSession = null
      this.setData({ state: 'empty', emptyTitle: '还没有选教材', emptySub: '请先回到首页选择教材' })
      return
    }
    if (isScoped) {
      const filter = parseVocabFilter(query.filter) || 'all'
      wx.setNavigationBarTitle({ title: SCOPE_TITLES[filter] })
      try {
        const [book, dict] = await Promise.all([source.book(targetBookId), source.bookDict(targetBookId)])
        if (isStale()) return
        const nextWords = allStudyWords(book, dict, MEDIA_BASE)
        const loaded = loadProgressResult()
        if (!loaded.ok) {
          failLoad('本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回')
          return
        }
        const bmLoaded = loadBookmarksResult()
        if (!bmLoaded.ok) {
          failLoad('本地生词收藏读取失败，已保护原收藏不被覆盖，请重试或返回')
          return
        }
        scopedMode = true
        words = nextWords
        byId = new Map(words.map((w) => [w.id, w]))
        progress = loaded.progress
        preservedSession = progress.session
        const now = Date.now()
        const summary = vocabSummary(book, dict, bmLoaded.bookmarks, progress, now)
        const targetIds = filterVocab(summary.items, filter).map((item) => item.id)
        const session = buildWordSetSession(words, targetIds, targetBookId, progress, studySettings(settings), now)
        progress = inheritProgressRev(progress, { ...progress, session })
      } catch (err) {
        if (isStale()) return
        failLoad((err as Error).message)
        return
      }
      if (!(progress.session as Session).steps.length) {
        this.setData({
          state: 'empty',
          emptyTitle: filter === 'due' ? '收藏生词都复习完了 🎉' : '没有可练习的收藏生词',
          emptySub: filter === 'due' ? '当前教材没有到期的收藏生词' : '先去单元或单词页点「☆」收藏生词吧',
        })
        return
      }
      sessionEstablished = true
      this.show()
      return
    }

    const targetUnit = parseUnitQuery(query.unit)
    const preLoaded = loadProgressResult()
    if (!preLoaded.ok) {
      failLoad('本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回')
      return
    }
    const preSess = preLoaded.progress.session
    const preResumable = !!preSess && !preSess.finished && preSess.bookId === targetBookId && targetUnit === undefined && !query.review
    const requestedUnit = preResumable ? preSess.unit : targetUnit

    let nextWords: StudyWord[]
    try {
      nextWords = await loadStudyWords(targetBookId, requestedUnit)
      if (isStale()) return
    } catch (err) {
      if (isStale()) return
      failLoad((err as Error).message)
      return
    }
    const loaded = loadProgressResult()
    if (!loaded.ok) {
      failLoad('本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回')
      return
    }
    const s = loaded.progress.session
    const resumable = !!s && !s.finished && s.bookId === targetBookId && targetUnit === undefined && !query.review
    if (resumable && s.unit !== requestedUnit) {
      try {
        nextWords = await loadStudyWords(targetBookId, s.unit)
        if (isStale()) return
      } catch (err) {
        if (isStale()) return
        failLoad((err as Error).message)
        return
      }
    }
    scopedMode = false
    preservedSession = null
    words = nextWords
    byId = new Map(words.map((w) => [w.id, w]))
    progress = loaded.progress
    if (resumable && s && s.unit !== undefined && !words.some((w) => w.unit === s.unit)) {
      const cleaned: Session = { ...s }
      delete cleaned.unit
      progress = inheritProgressRev(progress, { ...progress, session: cleaned })
    }
    if (!resumable) {
      const now = Date.now()
      const opts = { unit: targetUnit, reviewOnly: !!query.review }
      const nextProgress = inheritProgressRev(progress, {
        ...progress,
        session: buildSession(words, targetBookId, progress, studySettings(settings), now, opts),
      })
      const saved = persistProgressResult(nextProgress)
      if (!saved.ok) {
        const info = describeSaveFailure(saved.reason)
        failLoad(info.message)
        return
      }
      progress = nextProgress
    }
    if (!(progress.session as Session).steps.length) {
      this.setData({
        state: 'empty',
        emptyTitle: '今天没有要学的了 🎉',
        emptySub: '没有到期要复习的词，新词也学够了今天的量',
      })
      return
    }
    sessionEstablished = true
    this.show()
  },

  /** 会话内保存失败/冲突后的「重新加载」：从盘上最后一次确认提交的有效会话恢复，绝不拿 lastQuery 重建覆盖已落盘的 graded/pending/补练。 */
  async reloadFromDisk() {
    const seq = ++loadSeq
    activeSeq = seq
    ;(this as unknown as { __loadSeq?: number }).__loadSeq = seq
    const wasScoped = scopedMode
    const prevScopedSession = wasScoped && progress?.session ? { ...progress.session } : null
    pendingSave = null
    player.stop()
    failedAudio = new Set<string>()
    this.setData({ state: 'loading', error: '', saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
    const settings = getSettings()
    const targetBookId = settings.bookId
    const isStale = () => seq !== loadSeq || activeSeq !== seq || getSettings().bookId !== targetBookId
    const failReload = (message: string) => {
      this.setData({ state: 'error', error: message, saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
    }
    if (!targetBookId) {
      this.setData({ state: 'empty', emptyTitle: '还没有选教材', emptySub: '请先回到首页选择教材' })
      return
    }
    if (wasScoped) {
      const filter = parseVocabFilter(lastQuery.filter) || 'all'
      try {
        const [book, dict] = await Promise.all([source.book(targetBookId), source.bookDict(targetBookId)])
        if (isStale()) return
        const loaded = loadProgressResult()
        if (!loaded.ok) {
          failReload('本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回')
          return
        }
        const bmLoaded = loadBookmarksResult()
        if (!bmLoaded.ok) {
          failReload('本地生词收藏读取失败，已保护原收藏不被覆盖，请重试或返回')
          return
        }
        const nextWords = allStudyWords(book, dict, MEDIA_BASE)
        scopedMode = true
        words = nextWords
        byId = new Map(words.map((w) => [w.id, w]))
        preservedSession = loaded.progress.session
        const keepScoped = prevScopedSession
          && prevScopedSession.bookId === targetBookId
          && !prevScopedSession.finished
          && prevScopedSession.index < prevScopedSession.steps.length
        const nextSess = keepScoped
          ? prevScopedSession
          : buildWordSetSession(
            words,
            filterVocab(vocabSummary(book, dict, bmLoaded.bookmarks, loaded.progress, Date.now()).items, filter).map((item) => item.id),
            targetBookId,
            loaded.progress,
            studySettings(settings),
            Date.now(),
          )
        progress = inheritProgressRev(loaded.progress, { ...loaded.progress, session: nextSess })
      } catch (err) {
        if (isStale()) return
        failReload((err as Error).message)
        return
      }
      if (!(progress.session as Session).steps.length) {
        this.setData({
          state: 'empty',
          emptyTitle: filter === 'due' ? '收藏生词都复习完了 🎉' : '没有可练习的收藏生词',
          emptySub: filter === 'due' ? '当前教材没有到期的收藏生词' : '先去单元或单词页点「☆」收藏生词吧',
        })
        return
      }
      sessionEstablished = true
      this.show()
      return
    }

    const preLoaded = loadProgressResult()
    if (!preLoaded.ok) {
      failReload('本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回')
      return
    }
    const preSess = preLoaded.progress.session
    if (!preSess || preSess.bookId !== targetBookId) {
      // 盘上已不存在当前教材的已提交会话（例如用户在别处清空了进度），安全走正常建会话流程
      return this.onLoad(lastQuery)
    }
    let nextWords: StudyWord[]
    try {
      nextWords = await loadStudyWords(targetBookId, preSess.unit)
      if (isStale()) return
    } catch (err) {
      if (isStale()) return
      failReload((err as Error).message)
      return
    }
    const loaded = loadProgressResult()
    if (!loaded.ok) {
      failReload('本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回')
      return
    }
    const s = loaded.progress.session
    if (!s || s.bookId !== targetBookId) {
      return this.onLoad(lastQuery)
    }
    if (s.unit !== preSess.unit) {
      try {
        nextWords = await loadStudyWords(targetBookId, s.unit)
        if (isStale()) return
      } catch (err) {
        if (isStale()) return
        failReload((err as Error).message)
        return
      }
    }
    scopedMode = false
    preservedSession = null
    words = nextWords
    byId = new Map(words.map((w) => [w.id, w]))
    progress = loaded.progress
    if (s.finished || s.index >= s.steps.length) {
      this.setData({
        state: 'done',
        playingAudio: false,
        audioNotice: '',
        saveError: '',
        saveErrorKind: '',
        stats: sessionStats(s),
      })
      return
    }
    if (s.unit !== undefined && !words.some((w) => w.unit === s.unit)) {
      const cleaned: Session = { ...s }
      delete cleaned.unit
      progress = inheritProgressRev(progress, { ...progress, session: cleaned })
    }
    sessionEstablished = true
    this.show()
  },

  retry(e?: WechatMiniprogram.TouchEvent) {
    if (!isCurrentInstance(this)) return
    const inLoadError = this.data.state === 'error'
    const inSaveError = this.data.state === 'step' && !!this.data.saveError
    // 仅允许当前仍处于加载错误或保存异常态的活跃实例触发一次，阻断已恢复后的迟到/重复事件
    if (!inLoadError && !inSaveError) return
    const ds = e?.currentTarget?.dataset as Record<string, unknown> | undefined
    if (ds) {
      if (ds.mode === 'error' && !inLoadError) return
      if (ds.mode === 'save' && !inSaveError) return
      if (ds.errorToken !== undefined && ds.errorToken !== '' && Number(ds.errorToken) !== this.data.errorToken) return
      if (inSaveError && !matchesEventStep(this as unknown as LearnInstanceLike, e)) return
    }
    pendingSave = null
    if (inSaveError || sessionEstablished) {
      return this.reloadFromDisk()
    }
    this.setData({ state: 'loading', error: '', saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
    return this.onLoad(lastQuery)
  },

  retrySave(e?: WechatMiniprogram.TouchEvent) {
    if (!isCurrentInstance(this)) return
    if (this.data.state !== 'step' || !this.data.saveError) return
    if (!matchesEventStep(this as unknown as LearnInstanceLike, e)) return
    const ds = e?.currentTarget?.dataset as Record<string, unknown> | undefined
    if (ds && ds.errorToken !== undefined && ds.errorToken !== '' && Number(ds.errorToken) !== this.data.errorToken) return
    if (!pendingSave) return
    const mySeq = pageSeq(this)
    const pending = pendingSave
    if (
      pending.seq !== mySeq
      || pending.stepIndex !== this.data.index
      || pending.wordId !== this.data.wordId
      || pending.stepToken !== this.data.stepToken
      || pending.errorToken !== this.data.errorToken
    ) {
      return
    }
    const res = persistProgressResult(pending.nextProgress)
    if (!res.ok) {
      const info = describeSaveFailure(res.reason)
      const nextErrToken = this.data.errorToken + 1
      if (info.kind !== 'retryable') {
        pendingSave = null
      } else {
        pendingSave = { ...pending, errorToken: nextErrToken }
      }
      this.setData({ saveError: info.message, saveErrorKind: info.kind, errorToken: nextErrToken })
      return
    }
    progress = pending.nextProgress
    pendingSave = null
    this.setData({ saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
    if (pending.action === 'submit') {
      this.reveal(!!pending.correct, pending.value || '')
    } else if (pending.action === 'degrade') {
      this.show(pending.notice || '发音暂不可用，已切换为文字题', true)
    } else {
      this.show()
    }
  },

  onHide() {
    if (!isCurrentInstance(this)) return
    player.stop()
    if (this.data.playingAudio) this.setData({ playingAudio: false })
  },

  onUnload() {
    const mySeq = pageSeq(this)
    if (mySeq !== undefined && activeSeq === mySeq) {
      activeSeq = 0
      pendingSave = null
      player.stop()
    }
  },

  /** 显示当前这一步；作答后没点继续就退出的，回来时直接显示结果。 */
  show(notice = '', skipAutoPlay = false) {
    player.stop()
    const curSess = progress.session as Session
    const rawStep = curSess && curSess.index < curSess.steps.length ? curSess.steps[curSess.index] : undefined
    const rawWord = rawStep ? byId.get(rawStep.id) : undefined
    const audioKnownBroken = !!(rawWord?.audio && failedAudio.has(rawWord.audio))
    const curSettings = studySettings(getSettings())
    const repairedListen = repairUnavailableListenStep(progress, words, curSettings, audioKnownBroken)
    const repaired = repairUnavailableClozeStep(repairedListen, words, curSettings, audioKnownBroken)
    if (repaired !== progress) {
      const saved = persistProgressResult(repaired)
      if (!saved.ok) {
        const info = describeSaveFailure(saved.reason)
        this.setData({ state: 'error', error: info.message, saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
        return
      }
      if (!notice && repairedListen !== progress && audioKnownBroken) notice = '发音暂不可用，已切换为文字题'
      progress = repaired
    }
    const s = progress.session as Session
    if (s.index >= s.steps.length) {
      this.setData({
        state: 'done',
        playingAudio: false,
        audioNotice: '',
        saveError: '',
        saveErrorKind: '',
        stats: sessionStats(s),
      })
      syncProgress() // 学完一轮马上同步
      return
    }
    const step = s.steps[s.index]
    const w = byId.get(step.id)
    if (!w) {
      const skipped = advance(progress, 0, Date.now()) // 书的数据更新后这个词没了：跳过
      const saved = persistProgressResult(skipped)
      if (!saved.ok) {
        const info = describeSaveFailure(saved.reason)
        this.setData({ state: 'error', error: info.message, saveError: '', saveErrorKind: '', errorToken: this.data.errorToken + 1 })
        return
      }
      progress = skipped
      this.show()
      return
    }
    const options = step.kind !== 'intro' && step.options
      ? step.options.map((id) => {
        const o = byId.get(id)
        return { id, label: o ? (step.kind === 'meaning' ? (o.quizMeaning || o.meaning) : o.hw) : id, state: '' as Option['state'] }
      })
      : []
    stepStart = Date.now()
    const stepToken = this.data.stepToken + 1
    const imageToken = this.data.imageToken + 1
    const showIntroImage = step.kind === 'intro' && !!w.image
    const usableAudio = !!w.audio && !failedAudio.has(w.audio)
    this.setData({
      state: 'step',
      index: s.index,
      total: s.steps.length,
      stepToken,
      wordId: w.id,
      saved: hasBookmark(loadBookmarks(), w.id),
      kind: step.kind,
      kindTitle: KIND_TITLES[step.kind],
      retry: step.kind !== 'intro' && !!step.retry,
      hw: w.hw,
      ipa: w.ipa,
      meaning: w.meaning,
      promptMeaning: w.quizMeaning || w.meaning,
      example: w.example || { en: '', zh: '' },
      cloze: w.cloze || { before: '', after: '' },
      image: w.image,
      imageToken,
      imageSlots: showIntroImage ? [{ token: imageToken, src: w.image }] : [],
      imageFailed: false,
      hasAudio: usableAudio,
      listenHeard: false,
      playingAudio: false,
      audioNotice: notice,
      options,
      typed: '',
      hint: '',
      answered: false,
      correct: false,
    })
    if (s.pending) this.reveal(s.pending.correct, s.pending.value)
    else if (!skipAutoPlay && (step.kind === 'listen' || (step.kind === 'meaning' && usableAudio))) this.play()
  },

  onImageError(e?: WechatMiniprogram.CustomEvent) {
    if (!isCurrentInstance(this) || this.data.imageFailed) return
    const slot = this.data.imageSlots[0]
    if (!slot || !isCurrentImageError(slot.src, slot.token, e)) return
    this.setData({ imageFailed: true })
  },

  toggleBookmark(e?: WechatMiniprogram.TouchEvent) {
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active) return
    if (!matchesEventStep(inst, e)) return
    const res = toggleSavedWord(active.step.id)
    if (res.ok) this.setData({ saved: res.saved })
  },

  degradeListenStep(notice = '发音暂不可用，已切换为文字题') {
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active || active.step.kind !== 'listen') return false
    if (this.data.answered || active.session.pending || pendingSave || this.data.saveError || this.data.listenHeard) return false
    const mySeq = pageSeq(this) as number
    player.stop()
    const degraded = repairUnavailableListenStep(progress, words, studySettings(getSettings()), true)
    if (degraded !== progress) {
      const saved = persistProgressResult(degraded)
      if (saved.ok) {
        progress = degraded
        pendingSave = null
        this.setData({ saveError: '', saveErrorKind: '' })
        this.show(notice, true)
        return true
      }
      const info = describeSaveFailure(saved.reason)
      const nextErrToken = this.data.errorToken + 1
      pendingSave = info.kind === 'retryable'
        ? {
          seq: mySeq,
          stepIndex: this.data.index,
          wordId: this.data.wordId,
          stepToken: this.data.stepToken,
          errorToken: nextErrToken,
          nextProgress: degraded,
          action: 'degrade',
          notice,
        }
        : null
      this.setData({
        playingAudio: false,
        hasAudio: false,
        options: [],
        audioNotice: '发音暂不可用，无法切换到文字题',
        saveError: info.message,
        saveErrorKind: info.kind,
        errorToken: nextErrToken,
      })
      return true
    }
    // 即使无法降级为其他题型，未播放过的听音题也不得继续暴露选项供盲选
    this.setData({
      playingAudio: false,
      hasAudio: false,
      options: [],
      audioNotice: '发音暂不可用',
    })
    return true
  },

  switchListenToText(e?: WechatMiniprogram.TouchEvent) {
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active || active.step.kind !== 'listen') return
    if (!matchesEventStep(inst, e)) return
    this.degradeListenStep('已切换为文字题')
  },

  play(e?: WechatMiniprogram.TouchEvent) {
    const active = currentActiveStep(this as unknown as LearnInstanceLike)
    if (!active) return
    if (!matchesEventStep(this as unknown as LearnInstanceLike, e)) return
    const mySeq = pageSeq(this) as number
    const stepIndex = active.session.index
    const step = active.step
    const stepToken = this.data.stepToken
    // 防泄题：填空与拼写题作答前不得播放单词读音
    if ((step.kind === 'cloze' || step.kind === 'spell') && !this.data.answered) return
    // 听音题未播放即音频不可用且等待降级保存时，不重复发起无效播放
    if (step.kind === 'listen' && !this.data.answered && !this.data.hasAudio && !this.data.listenHeard) return
    const w = byId.get(step.id)
    const url = w ? w.audio : ''
    if (!url) return
    if (this.data.audioNotice && step.kind !== 'listen') this.setData({ audioNotice: '' })
    player.play(url, {
      onState: (playingSrc) => {
        if (!isCurrentInstance(this) || pageSeq(this) !== mySeq) return
        const cur = progress.session
        if (!cur || cur.index !== stepIndex || this.data.stepToken !== stepToken) return
        this.setData({ playingAudio: !!playingSrc })
      },
      onStarted: () => {
        if (!isCurrentInstance(this) || pageSeq(this) !== mySeq) return
        const cur = progress.session
        if (!cur || cur.index !== stepIndex || this.data.stepToken !== stepToken) return
        if (!this.data.listenHeard) this.setData({ listenHeard: true })
      },
      onError: () => {
        failedAudio.add(url)
        if (!isCurrentInstance(this) || pageSeq(this) !== mySeq) return
        const cur = progress.session
        if (!cur || cur.index !== stepIndex || this.data.stepToken !== stepToken) return
        const curStep = cur.steps[stepIndex]
        if (curStep.kind === 'listen' && !this.data.answered && !cur.pending && !pendingSave && !this.data.listenHeard) {
          if (this.degradeListenStep('发音暂不可用，已切换为文字题')) return
        }
        this.setData({ playingAudio: false, hasAudio: false, audioNotice: '发音暂不可用' })
      },
    })
  },

  choose(e: WechatMiniprogram.TouchEvent) {
    if (this.data.answered || pendingSave || this.data.saveError) return
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active || active.session.pending) return
    if (!matchesEventStep(inst, e)) return
    const { step } = active
    if (step.kind === 'intro' || step.kind === 'spell') return
    // 听音题必须实际触发过 onPlay（listenHeard=true）后才允许作答，避免加载等待态盲选记错
    if (step.kind === 'listen' && !this.data.listenHeard) return
    const picked = e?.currentTarget?.dataset?.id
    if (typeof picked !== 'string' || !picked) return
    if (!this.data.options.some((o) => o.id === picked)) return
    this.submit(step, picked === step.id, picked, false)
  },

  onType(e: WechatMiniprogram.Input) {
    if (this.data.answered || pendingSave || this.data.saveError) return
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active || active.step.kind !== 'spell' || active.session.pending) return
    if (!matchesEventStep(inst, e as unknown as { currentTarget?: { dataset?: Record<string, unknown> } })) return
    this.setData({ typed: e.detail.value })
  },

  /** 拼写提示：多给一个字母。用了提示最多算 Hard。 */
  giveHint(e?: WechatMiniprogram.TouchEvent) {
    if (this.data.answered || pendingSave || this.data.saveError) return
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active || active.step.kind !== 'spell' || active.session.pending) return
    if (!matchesEventStep(inst, e)) return
    const target = (byId.get(active.step.id) as StudyWord).hw
    const n = Math.min(target.length, this.data.hint.length + 1)
    this.setData({ hint: target.slice(0, n), typed: target.slice(0, n) })
  },

  submitSpelling(e?: WechatMiniprogram.TouchEvent) {
    if (this.data.answered || pendingSave || this.data.saveError) return
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active || active.step.kind !== 'spell' || active.session.pending) return
    if (!matchesEventStep(inst, e)) return
    const { step } = active
    const target = (byId.get(step.id) as StudyWord).hw
    const norm = (x: string) => x.trim().toLowerCase().replace(/\s+/g, ' ')
    this.submit(step, norm(this.data.typed) === norm(target), this.data.typed, !!this.data.hint)
  },

  submit(step: Step, correct: boolean, value: string, hinted: boolean) {
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active || active.session.pending || step.kind === 'intro' || this.data.answered || pendingSave || this.data.saveError) return
    if (active.step.id !== step.id || active.step.kind !== step.kind) return
    const mySeq = pageSeq(this) as number
    const grade = gradeFor(step.kind, correct, Date.now() - stepStart, hinted)
    const candidate = answer(progress, words, step, correct, grade, value, Date.now())
    const saved = persistProgressResult(candidate)
    if (!saved.ok) {
      const info = describeSaveFailure(saved.reason)
      const nextErrToken = this.data.errorToken + 1
      pendingSave = info.kind === 'retryable'
        ? { seq: mySeq, stepIndex: this.data.index, wordId: this.data.wordId, stepToken: this.data.stepToken, errorToken: nextErrToken, nextProgress: candidate, action: 'submit', correct, value }
        : null
      this.setData({ saveError: info.message, saveErrorKind: info.kind, errorToken: nextErrToken })
      return
    }
    progress = candidate
    pendingSave = null
    this.setData({ saveError: '', saveErrorKind: '' })
    this.reveal(correct, value)
  },

  /** 显示对错：选择题标出正确项和选错的项；答错追加重练步时同步刷新总步数，避免首显与续学步数不一致。 */
  reveal(correct: boolean, value: string) {
    if (!isCurrentInstance(this)) return
    const s = progress.session as Session
    const step = s.steps[s.index]
    const options = this.data.options.map((o) => ({
      ...o,
      state: (o.id === step.id ? 'right' : o.id === value ? 'wrong' : '') as Option['state'],
    }))
    const revealToken = this.data.imageToken + 1
    this.setData({
      total: s.steps.length,
      answered: true,
      correct,
      options,
      imageToken: revealToken,
      imageSlots: this.data.image ? [{ token: revealToken, src: this.data.image }] : [],
      imageFailed: false,
    })
    if (step.kind !== 'listen' && this.data.hasAudio) this.play()
  },

  next(e?: WechatMiniprogram.TouchEvent) {
    if (pendingSave || this.data.saveError) return
    const inst = this as unknown as LearnInstanceLike
    const active = currentActiveStep(inst)
    if (!active) return
    if (!matchesEventStep(inst, e)) return
    // 非新词步骤必须已作答并落盘 pending 后才允许继续，杜绝双击「继续」跳过下一道未答题
    if (active.step.kind !== 'intro' && (!this.data.answered || !active.session.pending)) return
    const mySeq = pageSeq(this) as number
    player.stop()
    const candidate = advance(progress, (Date.now() - stepStart) / 1000, Date.now())
    const saved = persistProgressResult(candidate)
    if (!saved.ok) {
      const info = describeSaveFailure(saved.reason)
      const nextErrToken = this.data.errorToken + 1
      pendingSave = info.kind === 'retryable'
        ? { seq: mySeq, stepIndex: this.data.index, wordId: this.data.wordId, stepToken: this.data.stepToken, errorToken: nextErrToken, nextProgress: candidate, action: 'next' }
        : null
      this.setData({ saveError: info.message, saveErrorKind: info.kind, errorToken: nextErrToken })
      return
    }
    progress = candidate
    pendingSave = null
    this.setData({ saveError: '', saveErrorKind: '' })
    this.show()
  },

  goHome() {
    if (!isCurrentInstance(this)) return
    player.stop()
    wx.navigateBack({ fail: () => wx.reLaunch({ url: '/pages/home/home' }) })
  },
})
