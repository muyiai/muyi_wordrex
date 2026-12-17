// 与 pipeline/tw/build.py 产出的 JSON 对应

export type StageCode = 'ps' | 'jh' | 'sh'

export interface BookMeta {
  id: string
  title: string // 三年级上册 / 必修 第一册
  grade: number
  units: number
  words: number
  req: number // 要求掌握的词数
  qa: boolean // 是否通过提取质量检查
}

export interface Edition {
  code: string
  name: string
  publisher: string
  books: BookMeta[]
}

export interface Stage {
  code: StageCode
  name: string
  editions: Edition[]
}

export interface Catalog {
  version: string
  dictChunks: number
  stages: Stage[]
}

export interface Sense {
  pos: string
  zh: string
  en?: string // 词光的英文释义
}

export interface BookWord {
  id: string
  hw: string
  senses: Sense[] // 课本上的释义（可能为空：课本释义缺失或乱码）
  req: boolean // 要求掌握
  core?: boolean // 黑体词
  new?: boolean // 本系列第一次出现
  ipa?: string // 课本音标
  kind?: 'phrase' | 'abbr' | 'proper' | 'name'
  art?: string // 当前单元中这个词义的 Wordrex 原创插图内容标识
  aid?: string // 同册跨单元异读词（如 record n./v.、survey n./v.、increase v./n.）的单元级音频覆盖
  m?: number // 同册跨单元异读覆盖音频位（2 英音、4 美音；0 表示该单元禁播默认词典异读）
  ex0?: -1 | 0 | 1 | 2 | 3 | 4 | 5 | 6 // 核准的单元级例句覆写：-1 全屏蔽；0 屏蔽首句；1 保留首句；2 屏蔽次句；3 保留次句；4 保留首句并屏蔽次句；5 屏蔽首句并保留次句；6 保留全部
}

export interface Unit {
  name: string
  words: BookWord[]
}

export interface Book {
  id: string
  stage: StageCode
  edition: string
  editionName: string
  publisher: string
  grade: number
  term: string
  volume: string
  units: Unit[]
}

export interface Example {
  en: string
  zh: string
}

export interface Entry {
  id: string
  w: string
  kind: string
  uk?: string
  us?: string
  senses: Sense[]
  ex?: Example[]
  col?: string[] // "english｜中文"
  fam?: string[]
  syn?: string[]
  ant?: string[]
  tip?: string
  cefr?: string
  aid?: string // 词典录音文件名
  m?: number // 音频位：2 英音、4 美音、8 例句朗读
  tags?: string[] // zk 中考、gk 高考、cet4 ……
  src: 'atlas' | 'gen' | 'ecdict' | 'textbook' // gen：词光没有、按词光做法生成的词条（pipeline/tw/forge.py）
  lemma?: string
}

export type BookDict = Record<string, Entry>
