import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { filterStageCatalog, splitBookTitle, stageFilterOptions } from '../miniprogram/lib/catalog-filter'
import { Catalog, Stage } from '../miniprogram/lib/types'

const CATALOG_PATH = path.resolve(__dirname, '../pipeline/out/build/catalog.json')

const PILOT_CATALOG: Catalog = {
  version: 'pilot',
  dictChunks: 1,
  stages: [
    {
      code: 'ps',
      name: '小学',
      editions: [{
        code: 'pep',
        name: '人教版（三年级起点）',
        publisher: '人民教育出版社',
        books: [{ id: 'ps-pep-3a', title: '三年级上册', grade: 3, units: 6, words: 64, req: 64, qa: true }],
      }],
    },
    {
      code: 'jh',
      name: '初中',
      editions: [{
        code: 'pep',
        name: '人教版',
        publisher: '人民教育出版社',
        books: [{ id: 'jh-pep-7a', title: '七年级上册', grade: 7, units: 12, words: 433, req: 396, qa: true }],
      }],
    },
    {
      code: 'sh',
      name: '高中',
      editions: [{
        code: 'wy',
        name: '外研版',
        publisher: '外语教学与研究出版社',
        books: [{ id: 'sh-wy-b1', title: '必修 第一册', grade: 10, units: 6, words: 411, req: 357, qa: true }],
      }],
    },
  ],
}

describe('catalog-filter 选书年级与高中课程筛选', () => {
  it('splitBookTitle 仅在课程与册次或年级与全一册间换行，不改原 title，避免 320px 末字孤行', () => {
    expect(splitBookTitle('选择性必修 第一册')).toEqual({ main: '选择性必修', sub: '第一册' })
    expect(splitBookTitle('必修 第三册')).toEqual({ main: '必修', sub: '第三册' })
    expect(splitBookTitle('三年级上册')).toEqual({ main: '三年级上册', sub: '' })
    expect(splitBookTitle('九年级全一册')).toEqual({ main: '九年级', sub: '全一册' })
  })

  it('兼容旧三册目录，且不生成空筛选项或推测高中年级', () => {
    const [ps, jh, sh] = PILOT_CATALOG.stages
    expect(stageFilterOptions(ps).map((o) => [o.key, o.label, o.count])).toEqual([['all', '全部', 1], ['3', '三年级', 1]])
    expect(stageFilterOptions(jh).map((o) => [o.key, o.label, o.count])).toEqual([['all', '全部', 1], ['7', '七年级', 1]])
    expect(stageFilterOptions(sh).map((o) => [o.key, o.label, o.count])).toEqual([['all', '全部', 1], ['compulsory', '必修', 1]])

    const shRes = filterStageCatalog(sh, 'compulsory')
    expect(shRes.filteredBooks).toBe(1)
    expect(shRes.editions[0].books[0].id).toBe('sh-wy-b1')
    expect(shRes.editions[0].books[0].title).toBe('必修 第一册')
  })

  it('全量 146 册目录：84/28/34 册，一二各 6、三至六各 18、七八各 10、九 8、高中 15/19，且选择正确书并可恢复全部', () => {
    if (!fs.existsSync(CATALOG_PATH)) return
    const catalog = JSON.parse(fs.readFileSync(CATALOG_PATH, 'utf8')) as Catalog
    const byCode = Object.fromEntries(catalog.stages.map((s) => [s.code, s])) as Record<'ps' | 'jh' | 'sh', Stage>

    // 小学 84 册
    const psAll = filterStageCatalog(byCode.ps, 'all')
    expect(psAll.totalBooks).toBe(84)
    expect(psAll.filteredBooks).toBe(84)
    expect(psAll.options.map((o) => [o.key, o.label, o.count])).toEqual([
      ['all', '全部', 84],
      ['1', '一年级', 6],
      ['2', '二年级', 6],
      ['3', '三年级', 18],
      ['4', '四年级', 18],
      ['5', '五年级', 18],
      ['6', '六年级', 18],
    ])
    const psG1 = filterStageCatalog(byCode.ps, '1')
    expect(psG1.filteredBooks).toBe(6)
    expect(psG1.editions.every((e) => e.books.length > 0)).toBe(true)
    expect(psG1.editions.every((e) => e.name.includes('一年级起点'))).toBe(true)
    expect(psG1.editions.flatMap((e) => e.books).map((b) => b.id)).toContain('ps-pep1-1a')
    expect(filterStageCatalog(byCode.ps, 'all').filteredBooks).toBe(84)

    // 初中 28 册（九年级含全一册）
    const jhAll = filterStageCatalog(byCode.jh, 'all')
    expect(jhAll.totalBooks).toBe(28)
    expect(jhAll.options.map((o) => [o.key, o.label, o.count])).toEqual([
      ['all', '全部', 28],
      ['7', '七年级', 10],
      ['8', '八年级', 10],
      ['9', '九年级', 8],
    ])
    const jhG9 = filterStageCatalog(byCode.jh, '9')
    expect(jhG9.filteredBooks).toBe(8)
    expect(jhG9.editions.flatMap((e) => e.books).some((b) => b.title === '九年级全一册')).toBe(true)

    // 高中 34 册：必修 15、选择性必修 19，无推测年级标签，且选必绝不混入必修
    const shAll = filterStageCatalog(byCode.sh, 'all')
    expect(shAll.totalBooks).toBe(34)
    expect(shAll.options.map((o) => [o.key, o.label, o.count])).toEqual([
      ['all', '全部', 34],
      ['compulsory', '必修', 15],
      ['selective', '选择性必修', 19],
    ])
    expect(shAll.options.some((o) => /高一|高二|高三|年级/.test(o.label))).toBe(false)
    const shComp = filterStageCatalog(byCode.sh, 'compulsory')
    const shSel = filterStageCatalog(byCode.sh, 'selective')
    expect(shComp.filteredBooks).toBe(15)
    expect(shSel.filteredBooks).toBe(19)
    expect(shComp.editions.flatMap((e) => e.books).every((b) => !b.title.startsWith('选择性必修'))).toBe(true)
    expect(shSel.editions.flatMap((e) => e.books).every((b) => b.title.startsWith('选择性必修'))).toBe(true)
    expect(shSel.editions[0].books[0]).toMatchObject({
      title: '选择性必修 第一册',
      titleMain: '选择性必修',
      titleSub: '第一册',
    })
    // 切学段或无效 key 时回退全部
    expect(filterStageCatalog(byCode.jh, 'selective').activeKey).toBe('all')
    expect(filterStageCatalog(byCode.jh, 'selective').filteredBooks).toBe(28)
  })
})
