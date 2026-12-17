// 统一的单词/例句音频播放控制器：
// - 点击即听、重复点按同一音频可立即重播
// - 切词、切换题目、页面隐藏或退出时立刻停止并销毁旧实例，避免串音
// - 以单调递增 token 拦截已失效的异步 onError / onEnded / onPlay 回调
// - 对长时间无 onPlay/onError 回调的挂起播放请求提供最小化启动超时保护

export interface AudioCallbacks {
  onState?: (playingSrc: string) => void
  onStarted?: (playingSrc: string) => void
  onError?: (src: string, err?: unknown) => void
  timeoutMs?: number
}

export const DEFAULT_PLAY_TIMEOUT_MS = 8000

interface InnerAudioLike {
  src: string
  play(): void
  stop(): void
  destroy?(): void
  onPlay?(cb: () => void): void
  onEnded?(cb: () => void): void
  onStop?(cb: () => void): void
  onError?(cb: (err?: unknown) => void): void
}

interface WxAudioGlobal {
  wx?: {
    createInnerAudioContext(): InnerAudioLike
  }
}

function defaultCreateContext(): InnerAudioLike {
  const g = globalThis as unknown as WxAudioGlobal
  if (!g.wx || typeof g.wx.createInnerAudioContext !== 'function') {
    throw new Error('InnerAudioContext unavailable')
  }
  return g.wx.createInnerAudioContext()
}

export class AudioPlayer {
  private ctx: InnerAudioLike | undefined
  private token = 0
  private activeSrc = ''
  private onState: ((playingSrc: string) => void) | undefined
  private startTimer: ReturnType<typeof setTimeout> | undefined
  private readonly createCtx: () => InnerAudioLike
  private readonly defaultTimeoutMs: number

  constructor(createCtx: () => InnerAudioLike = defaultCreateContext, defaultTimeoutMs = DEFAULT_PLAY_TIMEOUT_MS) {
    this.createCtx = createCtx
    this.defaultTimeoutMs = defaultTimeoutMs
  }

  currentSrc(): string {
    return this.activeSrc
  }

  play(src: string, callbacks: AudioCallbacks = {}): void {
    const clean = (src || '').trim()
    if (!clean) {
      this.stop()
      return
    }
    this.token += 1
    const myToken = this.token
    this.clearTimer()
    this.disposeCtx()

    this.activeSrc = clean
    this.onState = callbacks.onState
    callbacks.onState?.(clean)

    let ctx: InnerAudioLike
    try {
      ctx = this.createCtx()
    } catch (err) {
      if (myToken === this.token) {
        this.activeSrc = ''
        callbacks.onState?.('')
        callbacks.onError?.(clean, err)
      }
      return
    }

    this.ctx = ctx
    ctx.onPlay?.(() => {
      if (myToken !== this.token) return
      this.clearTimer()
      this.activeSrc = clean
      callbacks.onStarted?.(clean)
      callbacks.onState?.(clean)
    })
    ctx.onEnded?.(() => {
      if (myToken !== this.token) return
      this.clearTimer()
      this.activeSrc = ''
      this.disposeCtx()
      callbacks.onState?.('')
    })
    ctx.onStop?.(() => {
      if (myToken !== this.token) return
      this.clearTimer()
      this.activeSrc = ''
      callbacks.onState?.('')
    })
    ctx.onError?.((err?: unknown) => {
      if (myToken !== this.token) return
      this.clearTimer()
      this.activeSrc = ''
      this.disposeCtx()
      callbacks.onState?.('')
      callbacks.onError?.(clean, err)
    })

    const timeoutMs = callbacks.timeoutMs ?? this.defaultTimeoutMs
    if (timeoutMs > 0 && typeof ctx.onPlay === 'function') {
      this.startTimer = setTimeout(() => {
        if (myToken !== this.token) return
        // 递增 token 确保超时后迟到的 onPlay/onError/onEnded 一律失效
        this.token += 1
        this.clearTimer()
        this.activeSrc = ''
        this.disposeCtx()
        callbacks.onState?.('')
        callbacks.onError?.(clean, { errMsg: 'audio play timeout' })
      }, timeoutMs)
    }

    try {
      ctx.src = clean
      ctx.play()
    } catch (err) {
      if (myToken === this.token) {
        this.clearTimer()
        this.activeSrc = ''
        this.disposeCtx()
        callbacks.onState?.('')
        callbacks.onError?.(clean, err)
      }
    }
  }

  stop(): void {
    this.token += 1
    this.clearTimer()
    const hadActive = !!this.activeSrc
    this.activeSrc = ''
    this.disposeCtx()
    if (hadActive) {
      this.onState?.('')
    }
    this.onState = undefined
  }

  private clearTimer(): void {
    if (this.startTimer !== undefined) {
      clearTimeout(this.startTimer)
      this.startTimer = undefined
    }
  }

  private disposeCtx(): void {
    const prev = this.ctx
    this.ctx = undefined
    if (!prev) return
    try {
      prev.stop()
    } catch {
      // 忽略已销毁实例的 stop 异常
    }
    try {
      prev.destroy?.()
    } catch {
      // 忽略测试桩或旧基础库无 destroy 的情况
    }
  }
}

export function createAudioPlayer(createCtx?: () => InnerAudioLike, defaultTimeoutMs?: number): AudioPlayer {
  return new AudioPlayer(createCtx, defaultTimeoutMs)
}
