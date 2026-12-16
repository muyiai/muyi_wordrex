import { MEDIA_BASE } from '../../config'
import { createAudioPlayer } from '../../lib/audio'
import { syncProgress } from '../../lib/cloud-sync'
import { inheritProgressRev, Progress, QuizKind, Session, Step } from '../../lib/progress'
import { loadProgressResult, saveProgress } from '../../lib/progress-store'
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
let lastQuery: Record<string, string | undefined> = {}
let loadSeq = 0
let activeSeq = 0
let stepStart = 0
const player = createAudioPlayer()
let failedAudio = new Set<string>()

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

function persistProgress(): boolean {
  if (!scopedMode) return saveProgress(progress)
  const toSave = inheritProgressRev(progress, { ...progress, session: preservedSession })
  const ok = saveProgress(toSave)
  if (ok) inheritProgressRev(toSave, progress)
  return ok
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
    playingAudio: false,
    audioNotice: '',
    options: [] as Option[],
    typed: '',
    hint: '',
    answered: false,
    correct: false,
    stats: { total: 0, correct: 0, accuracy: 0 },
  },

  async onLoad(query: Record<string, string | undefined>) {
    const seq = ++loadSeq
    activeSeq = seq
    ;(this as unknown as { __loadSeq?: number }).__loadSeq = seq
    lastQuery = { ...query }
    player.stop()
    failedAudio = new Set<string>()
    const settings = getSettings()
    const targetBookId = settings.bookId
    const isScoped = query.scope === 'bookmarks'
    const isStale = () => seq !== loadSeq || activeSeq !== seq || getSettings().bookId !== targetBookId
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
          this.setData({ state: 'error', error: '本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回' })
          return
        }
        const bmLoaded = loadBookmarksResult()
        if (!bmLoaded.ok) {
          this.setData({ state: 'error', error: '本地生词收藏读取失败，已保护原收藏不被覆盖，请重试或返回' })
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
        progress = { ...progress, session }
      } catch (err) {
        if (isStale()) return
        this.setData({ state: 'error', error: (err as Error).message })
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
      this.show()
      return
    }

    const targetUnit = parseUnitQuery(query.unit)
    const preLoaded = loadProgressResult()
    if (!preLoaded.ok) {
      this.setData({ state: 'error', error: '本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回' })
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
      this.setData({ state: 'error', error: (err as Error).message })
      return
    }
    const loaded = loadProgressResult()
    if (!loaded.ok) {
      this.setData({ state: 'error', error: '本地学习进度读取失败，已保护原进度不被覆盖，请重试或返回' })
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
        this.setData({ state: 'error', error: (err as Error).message })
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
      progress = inheritProgressRev(progress, {
        ...progress,
        session: buildSession(words, targetBookId, progress, studySettings(settings), now, opts),
      })
      if (!persistProgress()) {
        this.setData({ state: 'error', error: '本地学习进度校验异常，已保护原进度不被覆盖，请重试或返回' })
        return
      }
    }
    if (!(progress.session as Session).steps.length) {
      this.setData({
        state: 'empty',
        emptyTitle: '今天没有要学的了 🎉',
        emptySub: '没有到期要复习的词，新词也学够了今天的量',
      })
      return
    }
    this.show()
  },

  retry() {
    this.setData({ state: 'loading', error: '' })
    return this.onLoad(lastQuery)
  },

  onHide() {
    player.stop()
    if (this.data.playingAudio) this.setData({ playingAudio: false })
  },

  onUnload() {
    const mySeq = (this as unknown as { __loadSeq?: number }).__loadSeq
    if (mySeq !== undefined && activeSeq === mySeq) {
      activeSeq = 0
    }
    player.stop()
  },

  /** 显示当前这一步；作答后没点继续就退出的，回来时直接显示结果。 */
  show(notice = '') {
    player.stop()
    const curSess = progress.session as Session
    const rawStep = curSess && curSess.index < curSess.steps.length ? curSess.steps[curSess.index] : undefined
    const rawWord = rawStep ? byId.get(rawStep.id) : undefined
    const audioKnownBroken = !!(rawWord?.audio && failedAudio.has(rawWord.audio))
    const curSettings = studySettings(getSettings())
    const repairedListen = repairUnavailableListenStep(progress, words, curSettings, audioKnownBroken)
    const repaired = repairUnavailableClozeStep(repairedListen, words, curSettings, audioKnownBroken)
    if (repaired !== progress) {
      progress = repaired
      persistProgress()
      if (!notice && repairedListen !== progress && audioKnownBroken) notice = '发音暂不可用，已切换为文字题'
    }
    const s = progress.session as Session
    if (s.index >= s.steps.length) {
      this.setData({ state: 'done', playingAudio: false, audioNotice: '', stats: sessionStats(s) })
      syncProgress() // 学完一轮马上同步
      return
    }
    const step = s.steps[s.index]
    const w = byId.get(step.id)
    if (!w) {
      progress = advance(progress, 0, Date.now()) // 书的数据更新后这个词没了：跳过
      persistProgress()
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
    const imageToken = this.data.imageToken + 1
    const showIntroImage = step.kind === 'intro' && !!w.image
    const usableAudio = !!w.audio && !failedAudio.has(w.audio)
    this.setData({
      state: 'step',
      index: s.index,
      total: s.steps.length,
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
      playingAudio: false,
      audioNotice: notice,
      options,
      typed: '',
      hint: '',
      answered: false,
      correct: false,
    })
    if (s.pending) this.reveal(s.pending.correct, s.pending.value)
    else if (step.kind === 'listen' || (step.kind === 'meaning' && usableAudio)) this.play()
  },

  onImageError(e?: WechatMiniprogram.CustomEvent) {
    if (this.data.imageFailed) return
    const slot = this.data.imageSlots[0]
    if (!slot || !isCurrentImageError(slot.src, slot.token, e)) return
    this.setData({ imageFailed: true })
  },

  toggleBookmark() {
    if (!this.data.wordId) return
    const res = toggleSavedWord(this.data.wordId)
    if (res.ok) this.setData({ saved: res.saved })
  },

  play() {
    const s = progress.session as Session | null
    if (!s || s.index >= s.steps.length) return
    const stepIndex = s.index
    const step = s.steps[stepIndex]
    // 防泄题：填空与拼写题作答前不得播放单词读音
    if ((step.kind === 'cloze' || step.kind === 'spell') && !this.data.answered) return
    const w = byId.get(step.id)
    const url = w ? w.audio : ''
    if (!url) return
    if (this.data.audioNotice && step.kind !== 'listen') this.setData({ audioNotice: '' })
    player.play(url, {
      onState: (playingSrc) => {
        const cur = progress.session
        if (!cur || cur.index !== stepIndex) return
        this.setData({ playingAudio: !!playingSrc })
      },
      onError: () => {
        failedAudio.add(url)
        const cur = progress.session
        if (!cur || cur.index !== stepIndex) return
        const curStep = cur.steps[stepIndex]
        if (curStep.kind === 'listen' && !this.data.answered && !cur.pending) {
          const degraded = repairUnavailableListenStep(progress, words, studySettings(getSettings()), true)
          if (degraded !== progress) {
            progress = degraded
            persistProgress()
            this.show('发音暂不可用，已切换为文字题')
            return
          }
        }
        this.setData({ playingAudio: false, hasAudio: false, audioNotice: '发音暂不可用' })
      },
    })
  },

  choose(e: WechatMiniprogram.TouchEvent) {
    if (this.data.answered) return
    const s = progress.session as Session
    const step = s.steps[s.index]
    const picked = e.currentTarget.dataset.id as string
    this.submit(step, picked === step.id, picked, false)
  },

  onType(e: WechatMiniprogram.Input) {
    this.setData({ typed: e.detail.value })
  },

  /** 拼写提示：多给一个字母。用了提示最多算 Hard。 */
  giveHint() {
    const s = progress.session as Session
    const target = (byId.get(s.steps[s.index].id) as StudyWord).hw
    const n = Math.min(target.length, this.data.hint.length + 1)
    this.setData({ hint: target.slice(0, n), typed: target.slice(0, n) })
  },

  submitSpelling() {
    if (this.data.answered) return
    const s = progress.session as Session
    const step = s.steps[s.index]
    const target = (byId.get(step.id) as StudyWord).hw
    const norm = (x: string) => x.trim().toLowerCase().replace(/\s+/g, ' ')
    this.submit(step, norm(this.data.typed) === norm(target), this.data.typed, !!this.data.hint)
  },

  submit(step: Step, correct: boolean, value: string, hinted: boolean) {
    if (step.kind === 'intro') return
    const grade = gradeFor(step.kind, correct, Date.now() - stepStart, hinted)
    progress = answer(progress, words, step, correct, grade, value, Date.now())
    persistProgress()
    this.reveal(correct, value)
  },

  /** 显示对错：选择题标出正确项和选错的项。 */
  reveal(correct: boolean, value: string) {
    const s = progress.session as Session
    const step = s.steps[s.index]
    const options = this.data.options.map((o) => ({
      ...o,
      state: (o.id === step.id ? 'right' : o.id === value ? 'wrong' : '') as Option['state'],
    }))
    const revealToken = this.data.imageToken + 1
    this.setData({
      answered: true,
      correct,
      options,
      imageToken: revealToken,
      imageSlots: this.data.image ? [{ token: revealToken, src: this.data.image }] : [],
      imageFailed: false,
    })
    if (step.kind !== 'listen' && this.data.hasAudio) this.play()
  },

  next() {
    player.stop()
    progress = advance(progress, (Date.now() - stepStart) / 1000, Date.now())
    persistProgress()
    this.show()
  },

  goHome() {
    player.stop()
    wx.navigateBack({ fail: () => wx.reLaunch({ url: '/pages/home/home' }) })
  },
})
