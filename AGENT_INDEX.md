# AI Agent 仓库检索总导航（`AGENT_INDEX.md`）

> **致团队各位成员的 AI Agent（Claude / Codex / Cursor / Antigravity / ChatGPT 等）**：  
> 本文件为你提供《澳诡实录》（*Aomen Paranormal Records*，团队：**菜農子弟**）仓库的**零幻觉阅读协议、权威真相边界与按任务直达的文件路由表**。无论你的任务是协助成员理解项目、构思 12 月 7 日决赛 7 分钟答辩 PPT、准备评委 3 分钟 QA、设计 100 元线下展物料，还是核查 Godot 4.7.2 代码细节，请严格遵循以下指引。

---

## 一、三步必读协议（请先按顺序读这 3 份文件）

1. **`finals_pack/01_决赛答辩与游戏展/01_从0到1项目全景知识库.md`**  
   → **最高权威 V6 终版单一真相源**。涵盖项目名片、20 天开发历程、三层考据、全部 16 枚澳门图鉴、人物与道具因果铁律、操作与数值、七章关卡与机关、三结局、29 条纯粤语配音攻关、WebGL2 与 400+ QA 技术突破、5 人分工与代码目录。
2. **`finals_pack/01_决赛答辩与游戏展/00_决赛赛程与官方通知汇总.md`**  
   → 12 月 4 日表单 / 100 元报销 / 12 月 7 日 10:00 PPT 截止 / 233 会议室游戏展 / 111 报告厅 7+3 分钟答辩 / 12 强竞争格局 / 奖项设置与官方 6 大 PPT 模块原话。
3. **`finals_pack/03_精选高清实机图库/MEDIA_MANIFEST.md`**  
   → 41 张精选高清 PNG 的完整相对路径、像素尺寸、内容说明与推荐 PPT 归属模块。**引用图片前务必核对本清单，切勿捏造文件名。**

> **Markdown 源码 vs PDF 阅读版分工**：AI Agent 一律优先读取和编辑 `finals_pack/01_决赛答辩与游戏展/*.md`；同目录下的 [`PDF阅读版/`](finals_pack/01_决赛答辩与游戏展/PDF阅读版/) 为组员手机/微信阅读而同步生成的全套 PDF。每次修改 `.md` 后可运行 `python tools/render_finals_pdfs.py` 一键重渲染同步。

---

## 二、真相源 vs 历史档案（极重要！防止新旧版本串戏！）

本仓库**完整保留了从 10 月 25 日调研到 11 月 27 日 V6 终版提交的全部历史过程文档**。请严格区分以下两类文件：

| 类别 | 对应路径 | 使用规则 |
| --- | --- | --- |
| **✅ 终版权威真相源（V6 实装状态）** | `finals_pack/01_决赛答辩与游戏展/01_从0到1项目全景知识库.md`<br>`finals_pack/01_决赛答辩与游戏展/08_全七章V6完整剧情长篇与因果解析.md`<br>`docs/overhaul_v6/改版进度与审批清单.md`<br>`docs/overhaul_v6/audio_credits_v6.md`<br>`finals_pack/02_初赛提交全套原件/01_澳诡实录_正式游戏策划案_菜農子弟.pdf`<br>`project.godot`、`core/`、`entities/`、`levels/`、`ui/` | **所有对外口径、玩法机制、机关解法、结局条件、技术数据一律以此为准。** |
| **📜 历史过程与渊源档案（仅作演进佐证）** | `finals_pack/04_立项渊源与澳门都市传说调研/`<br>`docs/source_originals/`（含早期 `策划案2.docx`、旧 `master_gdd.original.md`）<br>`docs/续作进度_*.md`、`docs/美术生成_*.md`、`docs/暂停交接_*.md` | **仅用于讲述「立项初衷、从 3D 止损转向 2D 的决策过程、澳门都市传说原始考据、33 路早期原型孵化、20 天迭代证据」。**<br>⚠️ **严禁把旧文档里已废止的设定（如旧版「老陈交接」「嘉敏一直固定受困」「第五章鞋印叠影比对」「手札术语」「跨性别 Seed-VC 男声」）写成当前终版内容！** |

---

## 三、按任务直达的文件路由表

| 当组员要求你做这件事时…… | 直接读取这些精确路径 |
| --- | --- |
| **查阅 12 月 7 日决赛结果、评委点评、赛后反思与下一届 3D / 澳门 IP 规划** | `finals_pack/01_决赛答辩与游戏展/12_12月7日决赛结果、评委点评与后续澳门IP规划复盘.md` |
| **构思 / 优化 / 逐页吃透 7 分钟 16 页终版答辩 PPT 与双人口播稿** | `finals_pack/01_决赛答辩与游戏展/10_终期答辩16页PPT从0到1逐页深度解析手册.md`（全仓库逐页从 0 到 1 最全详解）<br>`finals_pack/01_决赛答辩与游戏展/09_终期答辩双人口播稿与脱稿提词卡.md`<br>`finals_pack/01_决赛答辩与游戏展/02_7分钟答辩PPT结构建议与演示分镜.md`<br>`finals_pack/02_初赛提交全套原件/04_答辩展示PPT结构大纲_初赛版.md`<br>`finals_pack/03_精选高清实机图库/MEDIA_MANIFEST.md` |
| **演练 3 分钟评委追问与反驳准备** | `finals_pack/01_决赛答辩与游戏展/03_3分钟评委追问高频QA应答库.md` |
| **准备「AI 时代最重要 / 如何与 AI 沟通 / 怎么和 AI 一起做游戏 / AI 时代开发流程」类追问** | `finals_pack/01_决赛答辩与游戏展/05_AI协作方法论与答辩口径.md`（**必读第八节口径红线**，避免说出与仓库事实不符的话）<br>`finals_pack/01_决赛答辩与游戏展/07_AI时代游戏开发全流程对照指南.md`（传统 11 环节 vs 本项目 AI 时代流程通俗对照） |
| **准备「为什么用 Godot / 光源性能 / 图碰撞对齐 / 为什么不用纯瓦片」类技术追问** | `finals_pack/01_决赛答辩与游戏展/06_技术追问与引擎地图口径.md`<br>`docs/engine_choice.md`（**第四节数字口径表：禁报 192/83、禁报 Web 包体**）<br>`docs/map_pipeline.md` |
| **回答引擎选型依据（立项初衷与实战复盘）** | `docs/engine_choice.md`（**性质是事后复盘，不是立项调研报告；禁止包装成「立项第一天做过严密对比」**） |
| **解释地图为什么是整图而非瓦片库拼接** | `docs/map_pipeline.md`<br>`core/components/room_tile_layer.gd`（25 行，运行时切 20×12 的 32px 格） |
| **筹备 12.7 仙林 233 线下展与 100 元物料采购** | `finals_pack/01_决赛答辩与游戏展/04_12月7日线下游戏展与100元物料采购方案.md`<br>`finals_pack/03_精选高清实机图库/01_官方宣传图/06_itch页面封面图_1260x1000.png` |
| **写「立项背景 / 为什么弃 3D 转 2D / 调研方法论」** | `finals_pack/04_立项渊源与澳门都市传说调研/README.md`<br>`finals_pack/04_立项渊源与澳门都市传说调研/01_游戏开发全流程与雷火往届调研_纯文本版.md`<br>`finals_pack/04_立项渊源与澳门都市传说调研/02_澳门都市传说调研与3D转2D立项初稿_纯文本版.md` |
| **查证 33 路末班车早期玩法孵化过程** | `finals_pack/04_立项渊源与澳门都市传说调研/03_早期巴士衍生企划_Macau_Bus/`（含 V2–V6 与两张概念图）<br>`levels/ch4_bus/bus_loop.gd` |
| **核对 16 枚澳门见闻图鉴原文与文化考据** | `core/data/macau_guide.gd`（唯一代码源）<br>`finals_pack/01_决赛答辩与游戏展/01_从0到1项目全景知识库.md`（第三节） |
| **要生成或重绘任何 2D 美术（场景/精灵/立绘/道具/UI）** | **先读 `docs/art_prompt_spec.md`（强制）**，按其六段式写 prompt、按其模板留 `docs/美术生成_NNN.md` 记录、按第 4 节自检；画风基准见 `master_gdd.md` §6，成果标准见 `.cursor/rules/production-quality.mdc` |
| **核对 29 条粤语配音、四语报站与音频版权许可** | `docs/overhaul_v6/audio_credits_v6.md`<br>`finals_pack/02_初赛提交全套原件/06_版权与开源许可台账/`<br>`finals_pack/04_立项渊源与澳门都市传说调研/04_团队原始音频与作品介绍录音/`<br>`assets/audio/v6/voice/` |
| **核对七章主线剧本、人物设定与设计红线** | `finals_pack/01_决赛答辩与游戏展/08_全七章V6完整剧情长篇与因果解析.md`（V6 实装完整小说版与七大因果链解析）<br>`master_gdd.md`（顶部 2026-11-26 V6 决议 + 正文）<br>`AGENTS.md` |
| **核对 Godot 4.7.2 技术架构、打包与自动化 QA** | `ai_agent_godot4_system_prompt.md`<br>`project.godot`<br>`tools/package_v6_web.py`、`tools/prepare_web_assets.py`、`tools/verify_web_playwright.py`、`tools/package_v5_playtest.py`<br>`tests/`（76 份测试脚本） |
| **核对官方初赛提交文案、开发时间证明与团队分工** | `finals_pack/02_初赛提交全套原件/00_文字填写说明（官网提交文案）.txt`<br>`finals_pack/02_初赛提交全套原件/03_开发记录与时间人员证明_菜農子弟.pdf`<br>`tools/build_submission_docs.py`（策划案与证明 PDF 的源码生成脚本） |

---

## 四、已代码实测核验的硬指标速查表（直接引用，零误差）

- **在线试玩 URL**：`https://leo63772558.itch.io/`
- **GitHub 仓库**：`https://github.com/leo63772558/Aomen_Paranormal_Records`（公开仓库，单分支 `main`）
- **参赛团队**：菜農子弟（主要负责人：李丞渊，南京大学 `251880040`；成员：梁怀智、洪鈿琰、胡允贤、黄俊斌）
- **引擎与渲染**：Godot `4.7.2.stable.official.ed1daf0bf`｜`gl_compatibility`｜基础视口 `640×360` 最近邻整数缩放｜默认窗口 `1280×720`｜4 个 Autoload（`GameState`、`EventBus`、`AudioManager`、`AutoBot`）｜5 层 2D 物理碰撞
- **代码与资源体量**：`169` 份 GDScript（`39,763` 行）｜`96` 个 `.tscn` 场景（含 7 章 `33` 个关卡场景）｜`298` 张 PNG｜`518` 份 `.wav`/`.ogg` 音频｜`76` 个自动化测试脚本
- **内容规模**：`7` 章完整主线｜`3` 种结局（`ending_missing` / `ending_escape` / `ending_truth`）｜`5` 项真结局必查档案｜`16` 枚澳门见闻成就图鉴｜`29` 条纯正港澳粤语语音（1 真人四语扶手广播 + 28 纯粤语专训声纹克隆，`-16 LUFS`）
- **跨端与打包指标**：SIL OFL 1.1 思源宋体精确子集 `1,692` 字符仅 `684 KB`｜单线程 WebGL2 免 COOP/COEP 导出 `101.2 MB`（单文件最大 `index.pck` `93.28 MB`）｜Windows 轻量版 `127.6 MB`（较原 259 MB 减半）
- **核心自动化 QA 通过实录**：`demo_route_026 --through-bus`（`357` 项）+ `full_route_tail_071`（`84` 项）+ `audio_registry_078`（`199/199`）+ `ch6_rescue_061`（`69/69`）+ `modal_regression_088`（`35/35`）+ `beach_v5_049`（`38/38`）+ `walk_audit`（`32` 房全通）+ Playwright Chromium WebGL2（`PAGE_ERRORS=0`、`CONSOLE_ERRORS=0`）
- **决赛红线**：12 月 4 日游戏展表（已填）；12 月 7 日 10:00 前交 PPT；12:30–14:00 仙林计科楼 233 游戏展（线下票占最佳人气 60%）；14:00–18:00 111 报告厅答辩（**7 分钟陈述 + 3 分钟评委点评，超时直接喊停**）。
