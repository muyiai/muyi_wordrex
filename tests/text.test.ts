import { describe, expect, it } from 'vitest'
import { collocations, displayHeadword, examplesFor, lexicalEntryFor, mediaUrl, phonetics, quizMeaning, sensesText, shortMeaning, tagNames, textbookMeaning, unitStats } from '../miniprogram/lib/text'
import { BookWord, Entry } from '../miniprogram/lib/types'

const entry: Entry = {
  id: 'library',
  w: 'library',
  kind: 'word',
  uk: '/ˈlaɪbrəri/',
  us: '/ˈlaɪbreri/',
  senses: [
    { pos: 'n.', zh: '图书馆；藏书室', en: 'A place where people read or borrow books.' },
    { pos: 'n.', zh: '资料库' },
    { pos: 'n.', zh: '第三个义项' },
  ],
  ex: [
    { en: 'I borrowed three books from the library.', zh: '我从图书馆借了三本书。' },
    { en: 'Public libraries support lifelong learning.', zh: '公共图书馆支持终身学习。' },
  ],
  col: ['public library｜公共图书馆', 'no-translation'],
  aid: 'library',
  m: 1 | 2, // 有插画和英音，没有美音
  tags: ['zk', 'gk', 'unknown'],
  src: 'atlas',
}

const word = (patch: Partial<BookWord> = {}): BookWord => ({ id: 'library', hw: 'library', senses: [], req: true, ...patch })

describe('text', () => {
  it('课本释义优先，没有或仅为未闭合括号形态注时回退词典前两个义项，并清理孤立前闭括号', () => {
    expect(shortMeaning(word({ senses: [{ pos: 'n.', zh: '图书馆' }] }), entry)).toBe('n. 图书馆')
    expect(shortMeaning(word(), entry)).toBe('n. 图书馆；藏书室；n. 资料库')
    expect(shortMeaning(word({ id: 'do', hw: 'do', senses: [{ pos: '', zh: '（第三人称单数形式' }] }), { ...entry, id: 'do', w: 'do', senses: [{ pos: 'v.', zh: '做；进行；完成' }] })).toBe('v. 做；进行；完成')
    expect(shortMeaning(word({ id: 'found', hw: 'found', senses: [{ pos: '', zh: '）找到；发现' }] }), entry)).toBe('找到；发现')
    expect(textbookMeaning(word({ id: 'found', hw: 'found', senses: [{ pos: '', zh: '）找到；发现' }] }))).toBe('找到；发现')
    expect(textbookMeaning(word({ id: 'find', hw: 'find', senses: [{ pos: 'v.', zh: '（过去式、过去分词' }] }))).toBe('')
    // 剔除粘在前一义项末尾的裸音标，保留第二真实义项与括号内形态注
    const grad = word({
      id: 'graduate',
      hw: 'graduate',
      senses: [{ pos: 'vi. & vt.', zh: '毕业；获得学位/ˈgrædʒuət/' }, { pos: 'n.', zh: '毕业生' }],
    })
    expect(shortMeaning(grad, entry)).toBe('vi. & vt. 毕业；获得学位；n. 毕业生')
    expect(textbookMeaning(grad)).toBe('vi. & vt. 毕业；获得学位；n. 毕业生')
    const bow = word({
      id: 'bow',
      hw: 'bow',
      senses: [{ pos: 'vi.', zh: '鞠躬；点头' }, { pos: 'vt.', zh: '低（头）/bəʊ/' }, { pos: 'n.', zh: '弓；蝴蝶结' }],
    })
    expect(shortMeaning(bow, entry)).toBe('vi. 鞠躬；点头；vt. 低（头）；n. 弓；蝴蝶结')
    const readPast = word({ id: 'read', hw: 'read', senses: [{ pos: '', zh: '（read /riːd/ 的过去式） 读' }] })
    expect(shortMeaning(readPast, entry)).toBe('（read /riːd/ 的过去式） 读')
    expect(quizMeaning(readPast, entry)).toBe('读')
    const cd = word({ id: 'cd', hw: 'CD', senses: [{ pos: 'abbr.', zh: '= compact disc 光盘，激光唱片' }] })
    expect(shortMeaning(cd, entry)).toBe('abbr. = compact disc 光盘，激光唱片')
    expect(quizMeaning(cd, entry)).toBe('abbr. 光盘，激光唱片')
    const pop = word({ id: 'pop', hw: 'pop', senses: [{ pos: 'n.', zh: '= pop music 流行音乐' }] })
    expect(quizMeaning(pop, entry)).toBe('n. 流行音乐')
    const shes = word({ id: "she's", hw: "she's", senses: [{ pos: '', zh: '她是（= she is）' }] })
    expect(shortMeaning(shes, entry)).toBe('她是（= she is）')
    expect(quizMeaning(shes, entry)).toBe('她是')
    const petrol = word({ id: 'petrol', hw: 'petrol', senses: [{ pos: 'n.', zh: '（NAmE gas）汽油' }] })
    expect(quizMeaning(petrol, entry)).toBe('n. 汽油')
    const metre = word({ id: 'metre', hw: 'metre', senses: [{ pos: '', zh: '米（美式英语：meter /ˈmiːtə(r)/）' }] })
    expect(quizMeaning(metre, entry)).toBe('米')
    const beat = word({ id: 'beat', hw: 'beat', senses: [{ pos: 'v.', zh: 'beat, beaten 赢； 打败（某人）' }] })
    expect(quizMeaning(beat, entry)).toBe('v. 赢； 打败（某人）')
    const net = word({ id: 'net', hw: 'net', senses: [{ pos: 'n.', zh: '=Internet；网' }, { pos: 'adj.', zh: '净得的；纯的' }] })
    expect(quizMeaning(net, entry)).toBe('n. 网；adj. 净得的；纯的')
    const realize = word({ id: 'realize', hw: 'realize', senses: [{ pos: '', zh: '意识到；实现 = realise' }] })
    expect(quizMeaning(realize, entry)).toBe('意识到；实现')
    const organized = word({ id: 'organized', hw: 'organized', senses: [{ pos: 'adj.', zh: 'also organised有条理的；有效率的' }] })
    expect(quizMeaning(organized, entry)).toBe('adj. 有条理的；有效率的')
    // 含常见字母前缀的正常中文词义（T恤衫、X光、AC 米兰队）不被误裁
    expect(quizMeaning(word({ id: 't_shirt', hw: 'T-shirt', senses: [{ pos: 'n.', zh: 'T恤衫' }] }), entry)).toBe('n. T恤衫')
    expect(quizMeaning(word({ id: 'x_ray', hw: 'X-ray', senses: [{ pos: 'n.', zh: 'X射线；X光' }] }), entry)).toBe('n. X射线；X光')
    expect(quizMeaning(word({ id: 'ac_milan', hw: 'AC Milan', senses: [{ pos: '', zh: 'AC 米兰队' }] }), entry)).toBe('AC 米兰队')
    // 防缩写泄题（DVD 光盘、WWW 万维网）与 be/have/do 形态词纯中文防泄题/防雷同
    expect(quizMeaning(word({ id: 'dvd', hw: 'DVD', kind: 'abbr', senses: [{ pos: '', zh: '数字化视频光盘，DVD光盘' }] }), entry)).toBe('数字化视频光盘')
    expect(quizMeaning(word({ id: 'the_world_wide_web', hw: 'the World Wide Web', kind: 'abbr', senses: [{ pos: 'abbr.', zh: 'WWW万维网；环球信息网' }] }), entry)).toBe('abbr. 万维网；环球信息网')
    expect(shortMeaning(word({ id: 'am', hw: 'am/is', senses: [] }), entry)).toBe('v. 是（be 的第一、第三人称单数现在式）')
    expect(quizMeaning(word({ id: 'am', hw: 'am/is', senses: [] }), entry)).toBe('v. 是（第一、第三人称单数现在式）')
    expect(quizMeaning(word({ id: 'has', hw: 'has', senses: [{ pos: '', zh: '（have 的第三人称单数现在式）' }] }), entry)).toBe('有（第三人称单数现在式）')
    expect(quizMeaning(word({ id: 'did', hw: 'did', senses: [{ pos: '', zh: 'do的过去式' }] }), entry)).toBe('做，干（过去式）')
    expect(quizMeaning(word({ id: 'does', hw: 'does', senses: [{ pos: '', zh: 'do的第三人称单数形式' }] }), entry)).toBe('做，干（第三人称单数形式）')
    expect(quizMeaning(word({ id: "we'll", hw: "we'll", senses: [] }), { ...entry, id: "we'll", w: "we'll", senses: [{ pos: '', zh: '我们将（= we will）' }] })).toBe('我们将')
    expect(shortMeaning(word())).toBe('')
  })

  it('没有词性的义项不加前缀', () => {
    expect(sensesText([{ pos: '', zh: '尺子' }, { pos: 'v.', zh: '统治' }])).toBe('尺子；v. 统治')
  })

  it('小学、初中只给日常短句，高中两条都给', () => {
    expect(examplesFor(entry, 'ps')).toHaveLength(1)
    expect(examplesFor(entry, 'jh')).toHaveLength(1)
    expect(examplesFor(entry, 'sh')).toHaveLength(2)
    expect(examplesFor({ ...entry, ex: undefined }, 'sh')).toEqual([])
  })

  it('搭配按全角竖线拆开', () => {
    expect(collocations(entry)).toEqual([{ en: 'public library', zh: '公共图书馆' }, { en: 'no-translation', zh: '' }])
  })

  it('媒体地址按位标记判断有没有文件', () => {
    expect(mediaUrl('https://cdn.x/atlas/', 'img', entry)).toBe('') // 旧图片位不再生效
    expect(mediaUrl('https://cdn.x/atlas/', 'thumb', entry)).toBe('')
    expect(mediaUrl('https://cdn.x/atlas', 'uk', entry)).toBe('https://cdn.x/atlas/audio/uk/library.mp3')
    expect(mediaUrl('https://cdn.x/atlas', 'us', entry)).toBe('') // 没有美音
    expect(mediaUrl('', 'img', entry)).toBe('') // 没配置地址
    expect(mediaUrl('https://cdn.x', 'img', { ...entry, aid: undefined })).toBe('') // 不是词光的词
  })

  it('音标词光优先，其次课本', () => {
    expect(phonetics(word({ ipa: '/laɪbrəri/' }), entry)).toEqual({ uk: '/ˈlaɪbrəri/', us: '/ˈlaɪbreri/' })
    expect(phonetics(word({ ipa: '/laɪbrəri/' }))).toEqual({ uk: '/laɪbrəri/', us: '' })
  })

  it('考试标签只显示认识的', () => {
    expect(tagNames(entry)).toEqual(['中考', '高考'])
  })

  it('考试标签只接受自有键，保留顺序与重复，缺失或空数组返回空', () => {
    expect(
      tagNames({
        ...entry,
        tags: ['gk', 'zk', 'unknown', 'constructor', 'toString', '__proto__', 'zk', 'gre'],
      }),
    ).toEqual(['高考', '中考', '中考', 'GRE'])
    expect(tagNames()).toEqual([])
    expect(tagNames({ ...entry, tags: undefined })).toEqual([])
    expect(tagNames({ ...entry, tags: [] })).toEqual([])
  })

  it('人名共享普通词典词条（如 Bill/bill、Wood/wood）时仅复用同音英美读音，隔离普通义项、例句与例句音频', () => {
    const billDict: Entry = {
      ...entry,
      id: 'bill',
      w: 'bill',
      kind: 'word',
      uk: '/bɪl/',
      us: '/bɪl/',
      senses: [{ pos: 'n.', zh: '账单；钞票' }],
      ex: [{ en: 'Could we have the bill, please?', zh: '请问可以结账吗？' }],
      aid: 'bill',
      m: 2 | 4 | 8,
    }
    const personBill = word({ id: 'bill', hw: 'Bill', kind: 'name', senses: [{ pos: '', zh: '比尔（男名）' }], req: false })
    const commonBill = word({ id: 'bill', hw: 'bill', senses: [{ pos: 'n.', zh: '账单' }], req: true })

    expect(lexicalEntryFor(personBill, billDict)).toBeUndefined()
    expect(lexicalEntryFor(commonBill, billDict)).toBe(billDict)
    // 人名保留同音英美读音与音标，绝不播放普通词例句音频
    expect(phonetics(personBill, billDict)).toEqual({ uk: '/bɪl/', us: '/bɪl/' })
    expect(mediaUrl('https://cdn.x', 'uk', billDict, personBill)).toBe('https://cdn.x/audio/uk/bill.mp3')
    expect(mediaUrl('https://cdn.x', 'us', billDict, personBill)).toBe('https://cdn.x/audio/us/bill.mp3')
    expect(mediaUrl('https://cdn.x', 'ex', billDict, personBill)).toBe('')
    // 同名普通词不受影响，保留例句音频
    expect(mediaUrl('https://cdn.x', 'ex', billDict, commonBill)).toBe('https://cdn.x/audio/ex/bill.mp3')
    // 即使人名意外无课本释义也不回退普通词义项
    expect(shortMeaning(word({ id: 'bill', hw: 'Bill', kind: 'name', senses: [] }), billDict)).toBe('')
    expect(quizMeaning(personBill, billDict)).toBe('比尔（男名）')

    // 全大写缩略词（FAST 中国天眼、MR 混合现实）与拓展专名（Guy 盖伊）同样隔离普通词词典语义与例句，保留同音英美读音
    const fastDict: Entry = { ...billDict, id: 'fast', w: 'fast', aid: 'fast', senses: [{ pos: 'adj.', zh: '快速的' }] }
    const fastAbbr = word({ id: 'fast', hw: 'FAST', kind: 'abbr', req: false, senses: [{ pos: '', zh: '500米口径球面射电望远镜，也被誉为“中国天眼”' }] })
    expect(lexicalEntryFor(fastAbbr, fastDict)).toBeUndefined()
    expect(mediaUrl('https://cdn.x', 'uk', fastDict, fastAbbr)).toBe('https://cdn.x/audio/uk/fast.mp3')
    expect(mediaUrl('https://cdn.x', 'ex', fastDict, fastAbbr)).toBe('')
    const guyDict: Entry = { ...billDict, id: 'guy', w: 'guy', aid: 'guy', senses: [{ pos: 'n.', zh: '男人；小伙子' }] }
    const guyProper = word({ id: 'guy', hw: 'Guy', kind: 'proper', req: false, senses: [{ pos: '', zh: '盖伊' }] })
    expect(lexicalEntryFor(guyProper, guyDict)).toBeUndefined()
    expect(mediaUrl('https://cdn.x', 'ex', guyDict, guyProper)).toBe('')
    // 常规大写专名（如 China，词典 w 同为 China）与普通词（fast/guy）不受影响
    const chinaDict: Entry = { ...billDict, id: 'china', w: 'China', aid: 'china', senses: [{ pos: 'n.', zh: '中国' }] }
    expect(lexicalEntryFor(word({ id: 'china', hw: 'China', kind: 'proper', req: true, senses: [{ pos: '', zh: '中国' }] }), chinaDict)).toBe(chinaDict)
    expect(lexicalEntryFor(word({ id: 'fast', hw: 'fast', req: true, senses: [{ pos: 'adj.', zh: '快速的' }] }), fastDict)).toBe(fastDict)
  })

  it('phonetics 优先尊重课本异读、缩写与斜杠并列音标，不被冲突词典读音覆盖', () => {
    const baseDict: Entry = { id: 'x', w: 'x', aid: 'x', kind: 'word', src: 'atlas', m: 6, uk: '/x/', us: '/x/', senses: [] }
    // IT / MR / ID / No. / 上午 am
    expect(phonetics(
      word({ id: 'it_abbr', hw: 'IT', kind: 'abbr', ipa: '/ˌaɪ ˈtiː/' }),
      { ...baseDict, id: 'it_abbr', w: 'IT', src: 'textbook', uk: '/ˌaɪ ˈtiː/', us: '/ˌaɪ ˈtiː/' },
    )).toEqual({ uk: '/ˌaɪ ˈtiː/', us: '/ˌaɪ ˈtiː/' })
    expect(phonetics(
      word({ id: 'it_abbr', hw: 'IT', kind: 'abbr', ipa: '/ˌaɪ ˈtiː/' }),
      { ...baseDict, id: 'it', w: 'it', uk: '/ɪt/', us: '/ɪt/' },
    )).toEqual({ uk: '/ˌaɪ ˈtiː/', us: '' })
    expect(phonetics(
      word({ id: 'mr', hw: 'MR', kind: 'abbr', ipa: '/ˌem ˈɑː(r)/' }),
      { ...baseDict, id: 'mr', w: 'Mr', uk: '/ˈmɪstə(r)/', us: '/ˈmɪstər/' },
    )).toEqual({ uk: '/ˌem ˈɑː(r)/', us: '' })
    expect(phonetics(
      word({ id: 'no', hw: 'No.', kind: 'abbr', ipa: '/ˈnʌmbə(r)/' }),
      { ...baseDict, id: 'no', w: 'no', uk: '/nəʊ/', us: '/noʊ/' },
    )).toEqual({ uk: '/ˈnʌmbə(r)/', us: '' })
    expect(phonetics(
      word({ id: 'am', hw: 'am', kind: 'abbr', ipa: '/ˌeɪ ˈem/' }),
      { ...baseDict, id: 'am', w: 'am', uk: '/æm/', us: '/æm/' },
    )).toEqual({ uk: '/ˌeɪ ˈem/', us: '' })
    // 过去式 read / 动词 excuse / 动词 buffet / 动词 contrast / 并列 am/is
    expect(phonetics(
      word({ id: 'read', hw: 'read', ipa: '/red/' }),
      { ...baseDict, id: 'read', w: 'read', uk: '/riːd/', us: '/riːd/' },
    )).toEqual({ uk: '/red/', us: '' })
    expect(phonetics(
      word({ id: 'excuse', hw: 'excuse', ipa: '/ɪkˈskjuːz/' }),
      { ...baseDict, id: 'excuse', w: 'excuse', uk: '/ɪkˈskjuːs/', us: '/ɪkˈskjuːs/' },
    )).toEqual({ uk: '/ɪkˈskjuːz/', us: '' })
    expect(phonetics(
      word({ id: 'buffet', hw: 'buffet', ipa: '/ˈbʌfɪt/' }),
      { ...baseDict, id: 'buffet', w: 'buffet', uk: '/ˈbʊfeɪ/', us: '/bəˈfeɪ/' },
    )).toEqual({ uk: '/ˈbʌfɪt/', us: '' })
    expect(phonetics(
      word({ id: 'contrast', hw: 'contrast', ipa: '/kənˈtrɑːst/' }),
      { ...baseDict, id: 'contrast', w: 'contrast', uk: '/ˈkɒntrɑːst/', us: '/ˈkɑːntræst/' },
    )).toEqual({ uk: '/kənˈtrɑːst/', us: '' })
    expect(phonetics(
      word({ id: 'am/is', hw: 'am/is', ipa: '/æm; ɪz/' }),
      { ...baseDict, id: 'am/is', w: 'am/is', uk: '/æm/', us: '/æm/' },
    )).toEqual({ uk: '/æm; ɪz/', us: '' })

    // 多词短语局部单词音标不作为整条短语全音标展示，完整短语音标照常保留
    expect(phonetics(word({ id: 'come_on', hw: 'come on', ipa: '/kʌm/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'senior_high', hw: 'senior high', ipa: '/ˈsiniə(r)/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'refer_to', hw: 'refer to', ipa: '/rɪˈfɜː(r)/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'ought_to', hw: 'ought to', ipa: '/ɔːt/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'living_room', hw: 'living room' }), { ...baseDict, id: 'living_room', w: 'living room', uk: '/ˈlɪvɪŋ/', us: '' })).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'river_thames', hw: 'River Thames', ipa: '/teɪmz/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'of_course', hw: 'of course', ipa: '/kɔː(r)s/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'air_conditioner', hw: 'air conditioner', ipa: '/kənˈdɪʃənə(r)/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'pacific_ocean', hw: 'Pacific Ocean', ipa: '/ˈəʊʃn/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'john_adams', hw: 'John Adams', ipa: '/ˈædəms/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'big_ben', hw: 'Big Ben', ipa: '/ben/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'national_stadium', hw: 'National Stadium', ipa: '/ˈsteɪdiəm/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'caribbean_sea', hw: 'Caribbean Sea', ipa: '/ˌkærəˈbiːən/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'great_barrier_reef', hw: 'Great Barrier Reef', ipa: '/ˈbæriə//riːf/' }), undefined)).toEqual({ uk: '', us: '' })
    expect(phonetics(word({ id: 'ice_cream', hw: 'ice cream', ipa: '/ˌaɪs ˈkriːm/' }), undefined)).toEqual({ uk: '/ˌaɪs ˈkriːm/', us: '' })
    expect(phonetics(word({ id: 'post_office', hw: 'post office', ipa: '/ˈpəʊst ˌɒfɪs/' }), undefined)).toEqual({ uk: '/ˈpəʊst ˌɒfɪs/', us: '' })
    expect(phonetics(word({ id: 'have', hw: 'have/has', ipa: '/hæv; hæz/' }), { ...baseDict, id: 'have', w: 'have', uk: '/hæv/', us: '/hæv/' })).toEqual({ uk: '/hæv; hæz/', us: '' })
    expect(phonetics(word({ id: 'am', hw: 'am/is', ipa: '/æm; ɪz/' }), { ...baseDict, id: 'am', w: 'am', uk: '/æm/', us: '/æm/' })).toEqual({ uk: '/æm; ɪz/', us: '' })
    expect(phonetics(word({ id: 'fairy_tale', hw: 'fairy tale', ipa: '/feəri/,/feri//teɪl/' }), undefined)).toEqual({ uk: '/feəri/,/feri//teɪl/', us: '' })
    expect(phonetics(word({ id: 'marie_curie', hw: 'Marie Curie', ipa: '/mɑːˈriː//ˈkjuəri; kjuːˈriː/' }), undefined)).toEqual({ uk: '/mɑːˈriː//ˈkjuəri; kjuːˈriː/', us: '' })
    expect(phonetics(word({ id: 'home_town', hw: 'home town', ipa: '/ˈhəʊmtaʊn/' }), undefined)).toEqual({ uk: '/ˈhəʊmtaʊn/', us: '' })
    expect(phonetics(word({ id: 'give', hw: 'give (sb.)', ipa: '/ɡɪv/' }), undefined)).toEqual({ uk: '/ɡɪv/', us: '' })
    // sh-pep-x1 U5 estimate：vt. 在先但纸面仅注名词音标 /ˈestɪmət/，客户端优先展示词光正确动词音标 /ˈestɪmeɪt/；名词在先词（如 graduate n.）不受影响
    expect(
      phonetics(
        word({ id: 'estimate', hw: 'estimate', ipa: '/ˈestɪmət/', senses: [{ pos: 'vt.', zh: '估计' }, { pos: 'n.', zh: '估计' }] }),
        { ...baseDict, id: 'estimate', w: 'estimate', uk: '/ˈestɪmeɪt/', us: '/ˈestəmeɪt/' },
      ),
    ).toEqual({ uk: '/ˈestɪmeɪt/', us: '/ˈestəmeɪt/' })
    expect(
      phonetics(
        word({ id: 'graduate', hw: 'graduate', ipa: '/ˈɡrædʒuət/', senses: [{ pos: 'n.', zh: '毕业生' }, { pos: 'v.', zh: '毕业' }] }),
        { ...baseDict, id: 'graduate', w: 'graduate', uk: '/ˈɡrædʒueɪt/', us: '/ˈɡrædʒueɪt/' },
      ),
    ).toEqual({ uk: '/ˈɡrædʒuət/', us: '' })
  })

  it('displayHeadword 仅在展示层剥离尾部粘连中文省略号（如 jh-pep-7a How old ...?……），不改正常英文省略号', () => {
    expect(displayHeadword('How old ...?……')).toBe('How old ...?')
    expect(displayHeadword('… years old……')).toBe('… years old')
    expect(displayHeadword('What about…?')).toBe('What about…?')
    expect(displayHeadword('provide … with …')).toBe('provide … with …')
  })

  it('IT（含旧缓存 atlas 错挂）与上午 am 严格隔离普通代词/动词释义、例句与例句音，普通 it/am 不受影响', () => {
    const itCachedBad: Entry = {
      id: 'it_abbr', w: 'IT', kind: 'abbr', src: 'atlas', aid: 'it', m: 14, uk: '/ˌaɪ ˈtiː/', us: '/ˌaɪ ˈtiː/',
      senses: [{ pos: 'pron.', zh: '它；这；那' }],
      ex: [{ en: 'I found your scarf and put it by the door.', zh: '我找到了你的围巾。' }],
      col: ['it depends｜视情况而定'],
    }
    const itWord = word({ id: 'it_abbr', hw: 'IT', kind: 'abbr', ipa: '/ˌaɪ ˈtiː/', senses: [{ pos: 'abbr.', zh: '= information technology 信息技术' }] })
    expect(lexicalEntryFor(itWord, itCachedBad)).toBeUndefined()
    expect(mediaUrl('https://m.test', 'ex', itCachedBad, itWord)).toBe('')
    expect(phonetics(itWord, itCachedBad)).toEqual({ uk: '/ˌaɪ ˈtiː/', us: '' })

    const pronounIt: Entry = { ...itCachedBad, id: 'it', w: 'it', kind: 'word', uk: '/ɪt/', us: '/ɪt/' }
    const pronounWord = word({ id: 'it', hw: 'it', senses: [{ pos: 'pron.', zh: '它' }] })
    expect(lexicalEntryFor(pronounWord, pronounIt)).toBe(pronounIt)
    expect(mediaUrl('https://m.test', 'ex', pronounIt, pronounWord)).toBe('https://m.test/audio/ex/it.mp3')

    const verbAm: Entry = { id: 'am', w: 'am', kind: 'word', src: 'ecdict', uk: '/æm/', senses: [{ pos: 'v.', zh: '是（be 的第一人称单数现在式）' }] }
    const morningAm = word({ id: 'am', hw: 'am', ipa: '/ˌeɪ ˈem/', senses: [{ pos: '', zh: '午前，上午' }] })
    const ordinaryAm = word({ id: 'am', hw: 'am', senses: [{ pos: 'v.', zh: '是' }] })
    expect(lexicalEntryFor(morningAm, verbAm)).toBeUndefined()
    expect(phonetics(morningAm, verbAm)).toEqual({ uk: '/ˌeɪ ˈem/', us: '' })
    expect(lexicalEntryFor(ordinaryAm, verbAm)).toBe(verbAm)
  })

  it('单元统计', () => {
    expect(unitStats({ name: 'Unit 1', words: [word(), word({ req: false })] })).toEqual({ total: 2, req: 1 })
  })
})
