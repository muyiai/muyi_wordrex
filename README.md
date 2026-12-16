# muyi_wordrex

从小学到高中、按教材版本和年级单元背英语单词的微信小程序。

- 单词来源：[ChinaTextbook](https://github.com/TapXWorld/ChinaTextbook) 里的英语教材 PDF（书后的按单元单词表）。
- 词典释义、例句、搭配和可选录音来自 [词光 Word Atlas](https://github.com/designfuchen/word-atlas)，按教材学习场景整理。署名为 Word Atlas contributors，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[ECDICT](https://github.com/skywind3000/ECDICT)（MIT）补充释义和音标。
- 插图由 Wordrex 按单元词义绘制，本地离线生成。
- 本仓库不包含教材 PDF，也不再分发 PDF，只发布从中整理出的单词列表。

## 数据管线 `pipeline/`

```bash
python3 -m venv .venv && .venv/bin/pip install -r pipeline/requirements.txt
cd pipeline
../.venv/bin/python run.py vendor      # 下载词光数据和 ECDICT
../.venv/bin/python run.py manifest    # 生成教材清单（config/editions.yaml 白名单）
../.venv/bin/python run.py fetch       # 下载 PDF（约 3.4 GB，分卷自动拼接）
../.venv/bin/python run.py all         # 提取 -> 清洗 -> QA -> 补全 -> 打包
../.venv/bin/python -m pytest -q
```

| 步骤 | 模块 | 产出 |
|---|---|---|
| 清单 | `tw/manifest.py` | `out/manifest.json` |
| 下载 | `tw/fetch.py` | `out/pdf/<bookId>.pdf` |
| 提取 | `tw/extract.py` | `out/extract/`：按单元词条 + 书后字母序总表 |
| 清洗 | `tw/normalize.py` | `out/normalized/`：修复连字丢字、分类、wordId、是否要求掌握 |
| QA | `tw/qa.py` | `out/qa/report.md`：按单元表与总表互相核对 |
| 补全 | `tw/enrich.py` | `out/enriched.json`：词光 / ECDICT 词条 |
| 打包 | `tw/build.py` | `out/build/`：`catalog.json`、`books/`、`dict/` |

bookId 形如 `jh-pep-7a`（初中·人教·七年级上册）、`sh-pep-b1`（高中·人教·必修第一册）。

### Wordrex 原创单词插图

画稿由 `tw/art/` 中的矢量路径、形状和配色组成。`tw/illustrations.py` 在本机把它们渲染成 640 × 400 的无损 WebP。配图过程可断网运行，无需模型、API 密钥、外部图片或系统字体。词典中的旧图片标志和本机旧图库都不会用于配图。

| 教材 | 编号 | 已配图的单元词条 |
|---|---|---:|
| 人教三年级上册 | `ps-pep-3a` | 64 / 64 |
| 人教七年级上册 | `jh-pep-7a` | 433 / 433 |
| 外研高中必修第一册 | `sh-wy-b1` | 411 / 411 |

三册共 908 条，复用后为 844 张独立画稿，含 28 张虚构姓名人物卡。其他教材及尚未核定的新释义保持文字学习。小学 `orange` 表示橙色，初中对应橙子。七年级 Unit 3 的 `watch` 是手表，Unit 5 的 `watch` 是观看。

安装管线依赖并生成对应的 `out/build` 以后，在 `pipeline/` 目录执行以下命令。

```bash
# 可选。单独导出画稿和 out/original-art/inventory.json 供核对
../.venv/bin/python run.py illustrate ps-pep-3a jh-pep-7a sh-wy-b1
# 编制本地数据目录。自动渲染原图，不会联网或上传
../.venv/bin/python run.py publish ps-pep-3a jh-pep-7a sh-wy-b1
```

- `config/illustrations.tsv` 以教材、单元、词条 ID、拼写和词性释义指纹匹配画稿。新增词义时，先核对画稿与语义，再登记对应行。姓名和普通词分开匹配。
- `out/publish/data/books/` 中的单元词条用 `art` 引用 `out/publish/media/art/` 下的内容哈希文件。原有词条 ID、收藏、复习记录保持不变。仅重建部分教材也会保留其他教材原有的目录和词条，按保留的实际词义更新插图。
- 运行新版客户端并更新本地数据后，目录版本变化会触发缓存刷新。旧数据、未匹配的词义、无法加载的图片或留空的 `MEDIA_BASE` 均回退到文字。新词卡和单词详情直接展示插图，复习题作答后才展示。
- 旧命令 `vendor --images` 和 `forge images` 仍可导出本机画稿。单独执行 `vendor --media` 只为词典准备可选录音。没有可用录音时隐藏相应控件，不出听音题。

### 单词发音配置与物理隔离

发音资源按授权边界分为两套物理隔离目录，均位于 git 忽略的 `pipeline/out/` 下：

1. **可分发发布目录 `pipeline/out/publish/`（默认，可用于云存储上传）**：仅使用固定版词光 Word Atlas（`0f1bae41fe5428f0f44781e60282525407b5ae46`，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，英音 Alice / 美音 Sarah 与例句朗读）已验证的成品 MP3，严禁下载词光插图。`pipeline/config/pronunciation.tsv` 显式核对多义异读词（如动词 `excuse`、动词 `graduate`、名词 `update`）与精确别名（如 `sh-wy-b1` 下午 `pm` -> `p-m`），缺音词条保留文字与音标回退。
2. **个人本机试用目录 `pipeline/out/publish-local-preview/`（仅限本机预览，禁止分发或上传）**：依据 macOS Sonoma 许可协议第 2.F 节，仅在显式执行 `pronounce` 与 `publish --local-preview` 时用本机 `say`（`Daniel` `en_GB` / `Samantha` `en_US`，`-r 155`，44.1kHz 单声道 64kbps MP3）补齐缺音词条到 `pipeline/out/local-audio/` 与 `pipeline/out/publish-local-preview/`。本版普通 `publish` 与 `upload` 均在代码中遍历书词典、全局分块词典（含 `m=0`）、清单与试用标记硬拦截 `wr-local-*`，不会污染可分发包。
   > **上传安全边界**：云端上传**只能**使用本版经预检的 `run.py upload` 且仅限默认目录 `pipeline/out/publish/`；早期分支或旧工作区中的旧版上传脚本不含本机试用防护，**严禁**用旧版上传工具或通用同步工具上传 `pipeline/out/publish-local-preview/`。

```bash
cd pipeline
# 1) 按需拉取固定版词光录音（仅 audio/{uk,us,ex}，不拉图片）
../.venv/bin/python run.py vendor --media ps-pep-3a jh-pep-7a sh-wy-b1
# 2) 生成可分发三册发布目录 -> pipeline/out/publish/
../.venv/bin/python run.py publish ps-pep-3a jh-pep-7a sh-wy-b1
../.venv/bin/python run.py verify-audio ps-pep-3a jh-pep-7a sh-wy-b1

# 3) 可选：仅限个人本机试用的全覆盖补读 -> pipeline/out/publish-local-preview/
../.venv/bin/python run.py pronounce ps-pep-3a jh-pep-7a sh-wy-b1 --verify
../.venv/bin/python run.py publish --local-preview ps-pep-3a jh-pep-7a sh-wy-b1
../.venv/bin/python run.py verify-audio --local-preview ps-pep-3a jh-pep-7a sh-wy-b1
```

## 小程序 `miniprogram/`

原生微信小程序 + TypeScript（微信开发者工具内置的 TypeScript 编译插件）。

```bash
# 开发工具：Node.js 22（npm）
npm install
npm run typecheck   # 用官方 miniprogram-api-typings 做类型检查
npm test            # vitest：哈希与 Python 一致、数据加载与缓存、展示逻辑、管线产物格式
npm run dev:data    # 在 http://localhost:8787 提供 pipeline/out/publish（先 python run.py publish）：data/ 数据、media/ 插画和录音
```

用微信开发者工具「导入项目」选择仓库根目录（`project.config.json` 指向 `miniprogram/`），AppID 先用测试号；
第一次打开先点「工具 → 构建 npm」（把根目录 `package.json` 的 `dependencies`，即 `ts-fsrs`，构建到 `miniprogram/miniprogram_npm/`）。
开发时数据从本机读取：工具里「详情 → 本地设置」勾选「不校验合法域名」；真机预览需把 `miniprogram/config.ts`
的 `DATA_BASE` 和 `MEDIA_BASE` 一并改用电脑的局域网 IP。上线前换成云存储 / CDN 地址（M4）。

| 页面 | 内容 |
|---|---|
| `pages/home` | 当前教材、今日学习（待复习、新词、已学、记得牢、连续天数）、单元列表；没选教材时引导去选 |
| `pages/select` | 学段 → 版本 → 册 |
| `pages/unit` | 单元单词：音标、释义（课本释义优先），遮住释义、只看要求掌握 |
| `pages/word` | 单词详情：英美音标、课本释义、原创插图、词典释义、例句（小学初中只给短句）、搭配、词族、提示，上一个/下一个 |
| `pages/learn` | 学习：先复习到期的词，再按课本顺序学新词（5 个一组，先认识再回忆）；题型：选义、例句填空、听音（有音频时）、拼写；FSRS 安排复习 |
| `pages/settings` | 每天新学几个词、拼写题开关 |
| `pages/about` | 数据来源与授权署名 |

浏览器预览（weweb，可选）：`npm install -g weweb-cli` 后 `npm run web`（会先把 TypeScript 编译到 `.weweb/`），
打开 http://localhost:3000。数据服务 `npm run dev:data` 带 CORS 和 JSONP（weweb 在浏览器里把 `wx.request` 实现成 JSONP）。
注意：weweb（2018 年前后的实现）没有 `wx.env`、`wx.getFileSystemManager`，它导航栏的全局 `.head` 样式也会和页面样式冲突，
所以目前页面在 weweb 里打不开。小程序代码不为 weweb 做改动，以微信开发者工具和真机为准。

数据：`catalog.json` 每次启动拉取；`books/<id>.json` 和这本书的词典 `books/<id>.dict.json` 按目录版本号缓存在
用户文件目录（`lib/data.ts`、`lib/wx-io.ts`）。

## 上线（M4）：云开发

1. 注册小程序拿到 AppID，在开发者工具里开通云开发，拿到环境 ID。
2. 填配置：`project.config.json` 的 `appid`；`miniprogram/config.ts` 的 `CLOUD_ENV`。
3. 进度同步：开发者工具里右键 `cloudfunctions/sync` →「上传并部署：云端安装依赖」；云数据库新建集合 `progress`
   （云函数按 openid 读写，每个用户一条）。没填 `CLOUD_ENV` 时进度只存在本机。
4. 数据和媒体：
   ```bash
   cd pipeline
   ../.venv/bin/python run.py vendor --media   # 可选，下载录音
   ../.venv/bin/python run.py publish          # 整理数据、原创插图和可用录音到 out/publish/
   npx -p @cloudbase/cli@3 tcb login           # 登录一次
   ../.venv/bin/python run.py upload --env <环境ID>   # 只传新增或变化的文件
   ```
   云存储权限设为「所有用户可读」，把访问域名填进 `config.ts`：`DATA_BASE = 'https://<域名>/wordrex/data'`、
   `MEDIA_BASE = 'https://<域名>/wordrex/media'`；数据域名加到小程序后台的 request 合法域名。

## 进度

- [x] M0 单本书跑通管线
- [x] M1 主流版本全部提取：110 本，103 本通过 QA（按单元表与书后总表互相核对），共 9,547 个词
  - 35 本扫描版用 macOS Vision OCR（`tools/ocr.swift`，`run.py ocr`）
  - 未通过的 7 本：沪教高中 6 本书后没有总表可核对（已人工抽查，中文释义字体损坏，改用词典释义）；外研小学五下 97.98%（差的 3 个词来自课外阅读词表）
- [x] 词条补全：词光没有的单词和短语按词光的做法生成（`run.py forge text`，gpt-6.2-sol），3,617 条；
  要求掌握的单词有例句和用法的：小学 98.8%、初中 99.3%、高中 99.0%；短语：小学 92.7%、初中 90.0%、高中 80.3%。
  发音和例句朗读（`forge audio`，需 ElevenLabs key）尚未生成。词条标记见 `out/forge/flags.md`。
- [x] 原创插图首批三册共 908 条单元词条，详情与学习流程均已接入本地画稿。
- [x] M2 小程序骨架（选教材 / 单元 / 单词浏览）：代码完成，类型检查和单测通过，待在微信开发者工具里实际运行
- [x] M3 FSRS 复习与题型：代码完成，单测（含用真实课本组题）通过，待在开发者工具里实际运行；
  学习进度存在本地，复习只覆盖当前这本书的词；听音题需要实际可用的录音和媒体地址
- [x] M4 云开发同步与资源上云：代码完成（云函数 sync 及合并规则、小程序端同步、publish / upload 命令），
  测试通过；待填 AppID、云开发环境 ID 后部署云函数、上传数据和媒体
- [ ] M5 提审
