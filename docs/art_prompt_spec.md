# 美术提示词规范（Art Prompt Spec）

本文件规定本项目所有 AI 生成美术的**提示词书写方式、记录方式与验收方式**。适用于任何接手本项目的 AI Agent（Claude / Codex / Cursor / ChatGPT / Antigravity）与人类成员。

用户当前指示优先。涉及画风基准见 `master_gdd.md` §6；涉及成果标准见 `.cursor/rules/production-quality.mdc`；本文件只管**过程**：怎么写、怎么记、怎么验。

---

## 0 三条不可协商的前提

1. **先规格，后生成**。没有写清输出尺寸、坐标、实体清单与禁止项之前，不要开始生成。
2. **没有记录等于没有发生**。任何进入 `assets/` 的图，必须有一份 `docs/美术生成_NNN.md` 记录，含完整提示词原文。
3. **候选不是成品**。生成物在用户看图或实机确认前，一律称为"候选"，不得写入"已验收""已定稿"。

---

## 1 提示词的六段式结构

每条生成提示词必须按以下顺序组织，缺段视为不合格。顺序固定，便于复核与二次编辑。

### 第 1 段 用途与资产类型（Use case / Asset type）

一句话说明这张图在游戏里是什么、服务于哪个环节。

```
Use case: style-transfer.
Asset type: production background-only texture for a 2D top-down horror RPG, not a mockup.
```

必须区分：**production**（正式接入）还是 **concept/candidate**（候选）。不允许用候选图冒充正式资产。

### 第 2 段 输出规格（可被代码直接消费）

- 画布尺寸与比例（如 `640×360`、`1536×1024`、`Landscape 16:9`）
- 网格：列 × 行 × 单元格尺寸 × 内边距（如 `EXACTLY 4 columns and 8 rows, 32 equal square cells, 12% transparent margin`）
- 背景：`genuinely TRANSPARENT` 或 `opaque albedo`
- 锚点一致性：脚底基线、镜片挂点、地面对齐线

**这一段决定下游能不能用。** 精灵表格子数错一个，代码按索引取帧就全废。

### 第 3 段 空间坐标（决定能否直接对上碰撞）

坐标必须写死，不用"大概""左侧偏上"这类词。

- 像素级（有明确画布时）：`room x58..582, top wall y48..94; walkable floor x64..576 y96..310`
- 百分比级（全局构图时）：`stair at x15% y42%, east to x38% y42%, down to y57%`
- 不可行走区要明确：`black outside`、`no debris that would require collisions`

### 第 4 段 实体与证据清单

逐项列出画面里必须存在的东西，尤其是**玩法依赖的视觉证据**：

```
Keep the old barred window centered x217..318, calendar left of window.
Preserve narrow drag marks around x395..463,y183..213 as legible puzzle evidence.
```

谜题用的痕迹（拖痕、粉笔箭头、断口、潮线）必须写位置与可读性要求。**美术服务玩法，不是玩法迁就美术。**

### 第 5 段 禁止项（比正面描述更重要）

AI 会自作主张补全画面。必须用大写 NO 明确围栏：

- 界面类：`NO text, NO labels, NO UI, NO arrows`
- 光照类：`no baked light, no beam, no flare, NO glow: the engine adds lighting separately`
- 风格类：`not chibi, no oversized head, no glossy plastic, no 3D render, no cinematic perspective`
- 构图类：`NO visible horizon, NO cinematic vanishing point, NO isometric camera`
- 内容类：`no people, no blood`（除剧情明确需要）

**光照禁令是硬红线**：本项目所有场景底图必须是中性 albedo。烤了光的图无法复用于"正常/危险/停电"三态，等于废图。

### 第 6 段 保留项与编辑范围（改局部时必写）

二次编辑必须明确"只改哪里、其余不变"：

```
EDIT the supplied sheet. Preserve the SAME identity, clothes, palette, perspective.
Change ONLY his arm/hand pose.
```

---

## 2 工作流纪律

| 步骤 | 要求 |
|---|---|
| 参考图 | 优先用项目已有资产做风格锚（写清文件名），不用外部游戏截图直接喂图 |
| 生成 | 内置 ImageGen 优先；使用编辑模式而非重画 |
| 出图后自检 | 按第 4 节清单逐项核对，不合规直接重生成，不带病接入 |
| 裁切缩放 | 只做裁切、缩放、网格变形，不用程序重绘替代设备与材质 |
| 抠图 | 透明边缘由人工处理（椭圆镂空、去黑框），AI 给的 alpha 不可信 |
| 接入 | 同步更新碰撞、遮挡、光源锚点；人物比例实机核对 |
| 记录 | 新建 `docs/美术生成_NNN.md`，写完再提交 |

---

## 3 记录文件规范

**路径**：`docs/美术生成_NNN.md`，NNN 为三位递增编号（新文件一律三位，不用 `_13`、`_20` 这种两位写法）。

**必含字段**（缺一不可）：

```markdown
# 美术生成 NNN：<场景或对象名>

日期：YYYY-MM-DD
生成方式：内置 ImageGen（模式：生成 / 精修 / 编辑）
输入参考：<项目内资产路径>
输出文件：<assets/... 路径>
接入位置：<场景脚本或 tscn>
验收状态：候选 / 用户已看图 / 已实机接入 / 已验收

## 完整提示词
<逐字保留原文，不翻译、不改写、不删减>

## 自检结果
- 输出规格：通过 / 不通过（说明）
- 坐标一致性：通过 / 不通过
- 证据可读性：通过 / 不通过
- 禁止项：通过 / 不通过
- 待确认项：<列出>

## 备注
<与原图的差异、被否决的版本、遗留风险>
```

**铁律：提示词原文不可事后补写。** 若原始提示词确实未保留，写 `未保留原始提示词，不补写、不猜测`，只描述可见内容与用途（参照 `美术生成_056_057.md` 中 058 的处理）。

---

## 4 出图后自检清单

接入前逐项确认，任一项不通过就不接入：

- [ ] 画布尺寸与比例符合规格段
- [ ] 网格列×行数与单元格数正确，无缺帧、无跨格
- [ ] 透明背景是真透明，边缘无红边、无黑框
- [ ] 关键坐标（墙线、地面区、证据痕迹）与规格一致
- [ ] 没有烤入光照、光束、辉光
- [ ] 人物为成年比例，头身比与既有角色一致
- [ ] 视角是 3/4 俯视正交，无地平线、无灭点
- [ ] 同一人物的服装、发色、体态在全部帧一致
- [ ] 脚底基线在每格同一高度，动画不滑步
- [ ] 无文字、无水印、无第三方 IP 元素

---

## 5 禁止事项

1. 不得把参考游戏的截图、素材、UI、音频直接提取使用，只能观察其透视与表现方法。
2. 不得把平涂占位物、粉红方块、"临时色块"放进正式可见场景。
3. 不得在未记录来源的情况下让任何外部素材进入 `assets/`。
4. 不得用"自动检查通过"代替艺术验收、听感验收与真人试玩。
5. 不得修改画风基准（成年比例、暗色低饱和、日式恐怖 RPG）而不先取得用户明确同意。
6. 不得改动已验收资产的构图与坐标，除非同轮同步更新碰撞、遮挡与相关线索。

---

## 6 与其他规则的关系

| 文件 | 管什么 |
|---|---|
| `master_gdd.md` §6 | 画风基准、视口与瓦片规格、场景建筑特征 |
| `.cursor/rules/production-quality.mdc` | 成果质量标准（碰撞、动作、音效、交互） |
| `AGENTS.md` | 项目总约定与用户已确认基准 |
| **本文件** | **提示词怎么写、记录怎么留、出图怎么验** |
| `docs/美术生成_*.md` | 逐次生成的执行记录 |

发生冲突时：用户当前指示 > 本文件 > 其他文件。
