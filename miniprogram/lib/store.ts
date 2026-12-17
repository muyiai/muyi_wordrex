// 本地设置。学习进度另存（progress-store.ts），云同步在 M4。
// 严格区分首次无键、读异常与损坏态，防止单字段更新把已有 bookId 等设置覆写成默认值。
export const SETTINGS_KEY = 'wordrex:settings'

export interface Settings {
  bookId: string // 当前在学的书，空串表示还没选
  hideMeaning: boolean // 单词列表里遮住释义
  reqOnly: boolean // 单词列表只看要求掌握的词
  dailyNew: number // 每天新学几个词
  spell: boolean // 出拼写题
}

export type SettingsLoadStatus = 'empty' | 'ok' | 'read_error' | 'corrupt'

export interface SettingsLoadResult {
  status: SettingsLoadStatus
  ok: boolean
  settings: Settings
  error?: string
}

const DEFAULTS: Settings = { bookId: '', hideMeaning: false, reqOnly: false, dailyNew: 10, spell: true }

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return !!v && typeof v === 'object' && !Array.isArray(v)
}

function notifySettingsWarning(title: string): void {
  try {
    if (typeof wx.showToast === 'function') wx.showToast({ title, icon: 'none' })
  } catch {
    // 忽略提示失败
  }
}

export function loadSettingsResult(): SettingsLoadResult {
  try {
    const raw = wx.getStorageSync(SETTINGS_KEY)
    if (raw === '' || raw === undefined) {
      if (typeof wx.getStorageInfoSync === 'function') {
        try {
          const info = wx.getStorageInfoSync()
          if (!info || !Array.isArray(info.keys)) {
            return { status: 'read_error', ok: false, settings: { ...DEFAULTS }, error: '校验设置存储键失败' }
          }
          if (info.keys.includes(SETTINGS_KEY)) {
            return { status: 'read_error', ok: false, settings: { ...DEFAULTS }, error: '设置键存在但读取返回空值' }
          }
        } catch {
          return { status: 'read_error', ok: false, settings: { ...DEFAULTS }, error: '校验设置存储键失败' }
        }
      }
      return { status: 'empty', ok: true, settings: { ...DEFAULTS } }
    }
    if (!isPlainObject(raw)) {
      return { status: 'corrupt', ok: false, settings: { ...DEFAULTS }, error: '设置数据损坏' }
    }
    const saved = raw as Partial<Settings>
    return {
      status: 'ok',
      ok: true,
      settings: {
        bookId: typeof saved.bookId === 'string' ? saved.bookId : DEFAULTS.bookId,
        hideMeaning: typeof saved.hideMeaning === 'boolean' ? saved.hideMeaning : DEFAULTS.hideMeaning,
        reqOnly: typeof saved.reqOnly === 'boolean' ? saved.reqOnly : DEFAULTS.reqOnly,
        dailyNew: typeof saved.dailyNew === 'number' && Number.isFinite(saved.dailyNew) && saved.dailyNew > 0
          ? saved.dailyNew
          : DEFAULTS.dailyNew,
        spell: typeof saved.spell === 'boolean' ? saved.spell : DEFAULTS.spell,
      },
    }
  } catch (err) {
    console.warn('读取设置失败', err)
    return { status: 'read_error', ok: false, settings: { ...DEFAULTS }, error: '读取设置失败' }
  }
}

export function getSettings(): Settings {
  return loadSettingsResult().settings
}

export function updateSettings(patch: Partial<Settings>): Settings {
  const loaded = loadSettingsResult()
  if (!loaded.ok) {
    console.warn('设置读取异常，拒绝覆盖既有设置', loaded.status, loaded.error)
    notifySettingsWarning('设置读取异常，未保存修改')
    return loaded.settings
  }
  // 写前二次探针拦截单次静默空读导致清空既有 bookId
  const verify = loadSettingsResult()
  if (!verify.ok || (loaded.status === 'empty' && verify.status === 'ok')) {
    console.warn('设置写前校验异常，拒绝覆盖既有设置', loaded.status, verify.status)
    notifySettingsWarning('设置读取异常，未保存修改')
    return verify.ok ? verify.settings : loaded.settings
  }
  const next = { ...verify.settings, ...patch }
  try {
    wx.setStorageSync(SETTINGS_KEY, next)
    return next
  } catch (err) {
    console.warn('设置保存失败', err)
    notifySettingsWarning('存储空间不足，设置未保存')
    return verify.settings
  }
}
