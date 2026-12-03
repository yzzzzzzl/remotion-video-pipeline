# 阶段 4↔5：素材获取 —— 三种方式按对象分流（v1.14）

> **v1.14 裁决（优先级最高；与下方 v1.11 修正及本文其余条款冲突时以本节为准）**
>
> v1.11 把「AI 图像生成」写成了**全局第一通道**，检索降级为兜底。结果两支实测片子都没真正走过联网图库检索：一支要虚构氛围，直接生成；一支展示 skill 自己的画风库，直接本地渲染；只有官方 logo 从 CDN 直取。**能力写进了文档，但既不可执行也不可验收**——`scripts/` 里没有任何检索脚本，`asset_coverage` 只读 `covered_shots` 两个数，不校验来源。
>
> 现改为：**三种方式不是并列三选一，也不设全局优先级，而是按「这一屏需要什么」分流**（§3.4 决策树）：
>
> - 需要**精确可控**（数字 / 文字 / logo 排列 / UI / 流程 / 特效实例）→ **代码生成 / 本地渲染**
> - 需要**真实存在的具体物件**（品牌 logo、书籍封面、地图、界面截图、历史图）→ **联网检索**（不能靠生成伪造）
> - 需要**虚构的氛围 / 场景 / 光向 / 材质** → **AI 生成**（图库里几乎找不到构图、色温、光向都一致的）
>
> 三者**可叠加**：真实素材只做背景板或元素型素材；**所有文字、数字、版本号、logo 排列、卡片、图表、转场一律由 Remotion 渲染**，生成图禁止带文字/logo（§3.0）。这也是 v1.11 解禁 `fullbleed` 背景板的本意。
>
> **覆盖率口径同时修正**：§0 把「≥960×540 的真实渲染示例图」算作非代码元素，于是本地渲染的画风预览能把 `asset_coverage` 刷到 47.6%，却一次外部素材都没找过。v1.14 起拆成三类（§0.1）：`code` / `rendered` / `external`，`visual_parity.py` 新增 `external_asset_coverage` 下限，`scripts/asset_sourcing_scan.py` 按题材裁决配额与可追溯性。
>
> 三条不改：G1 / G2 仍是仅有的两次打断、默认横屏 1920×1080、画面四条铁律。素材清单随配方卡软交付，**不是第三道门**；新增扫描脚本是自动检查，FAIL 退出码 1，不打断用户。

> **v1.11 修正（历史，专门修「全程零图像资产」）**
>
> 旧版有三处自相矛盾，导致 agent 实操时 100% 退回代码：
>
> 1. **「元素关」把满屏实拍也否决了**。「暖调实拍展厅（拱窗/绿植/窗光）」本来就该铺满，却因「素材占主体区 ≤40%」被判违规。现按**场景分两类**：**背景板型**（`fullbleed` / `picture-in-picture`）允许铺满 100% 画面、信息元素仍叠在其上并错峰进场；**元素型**（其余讲解页）≤40% 主体区。§0 表格、§10 反模式均按此解读。
> 2. **只写了「上网检索」，没有「生成」**。参考片那种特定光向 / 色温 / 构图的实拍，检索几乎找不到一致的；现补上 AI 生成通道（§3.0）。**（v1.14：这条「生成列为第一通道」的全局优先级已撤销，改为按 §3.4 决策树分流；生成仍是虚构氛围类的首选。）**
> 3. **覆盖率是软目标**（≥30% 且可写理由豁免）。现改为：参考片是素材驱动时 **≥50% 镜头页**有非代码元素；模式 B 至少 **≥30%**，且开场前 15 秒**至少 1 页**是实拍/生成图。
>
> 验收由 `visual_parity.py` 的 `texture` / `dark_ratio` 兜底，并把素材清单列为 `--check` 的硬输入（见 `15` §4）。

> **触发**：分镜设计时发现某些镜头页用真实素材能明显提升可信度 / 质感 / 信息密度。**准入是「有它更好」**，但三关否决照旧（§0）。
> **做什么**：按 §3.4 决策树选通道 → 获取 → 统一画风 → 落 `public/assets/` → `staticFile()` 引用 → 跑扫描门禁。
> **不是第三道门**：素材清单随配方卡一起给用户看（软门），**不等回复、不新增确认**；整条流水线仍只有 G1 / G2 两次打断（`09`）。

---

## 0. 什么时候该找素材，什么时候继续用代码

**默认倾向：贴题、可商用、能统一画风的素材优先，代码兜底。** 真实素材在可信度与质感上天然强于代码 mockup；代价是版权与画风处理量上升，用 §4 / §5 消化，不靠降低判据回避。

### 0.1 素材策略与 `asset_role`（v1.14 新增，门禁依据）

配方卡新增「**素材策略**」字段，镜头表每页新增 `asset_role`，素材清单每条新增 `source_kind`：

| 字段 | 落在哪 | 取值 | 作用 |
|---|---|---|---|
| `asset_strategy.topic_type` | 配方卡 / 清单 JSON | `abstract` / `concrete` / `mixed` | 决定外部素材配额：纯抽象题材可零外部素材（须写 `reason`），具象/混合题材给 WARN 提示 |
| `asset_strategy.external_target` | 同上 | 整数，默认 `mixed=1` / `concrete=2` | 期望的外部素材条数（不是页数） |
| `asset_role` | 镜头表 `ShotDef` + 清单 `assets[]` | `code` / `rendered` / `external` | **只有标了 `external` 的页才触发获取动作**；也是三类覆盖率的分母依据 |
| `source_kind` | 清单 `assets[]` | `web` / `ai_generated` / `user` / `local_render` / `code` / `texture` | 可追溯性校验的依据 |

**三类覆盖率**（`visual_parity.py --assets` 与 `asset_sourcing_scan.py` 共用口径）：

| 指标 | 算法 | 下限 |
|---|---|---|
| `asset_coverage`（旧，兼容保留） | `covered_shots / total_shots`，含本地渲染预览 | 0.30（模式 B），**不变** |
| `external_asset_coverage`（新） | `external_shots / total_shots`，只算**联网检索 + AI 生成 + 用户自有**的页 | 0.05（约 21 页里 1 页），可用 `--overrides` 调 |
| `rendered_preview_coverage`（新，只报告） | `rendered_shots / total_shots`，本地渲染示例图 / 组件实例 | 不设下限，防止误伤「展示自己画风库」这类题材 |

> **关键**：本地渲染预览**能满足** `asset_coverage`，**不能**满足 `external_asset_coverage`。清单没提供 `external_shots` / `rendered_shots` 时，两个新指标不参与判定（扫描脚本给 `legacy_manifest` WARN 提示迁移），旧片子不会突然挂掉。

### 两类素材，判据不同（v1.11 解禁背景板）

| 类型 | 用在哪 | 面积 | 铁律一 |
|---|---|---|---|
| **背景板型** | `SceneKit` 的 `fullbleed` / `picture-in-picture`（暖调实拍展厅、氛围空镜、大画中画） | **允许铺满 100% 画面** | 背景板 frame 0 在场合法；**叠加的信息元素**仍要错峰进场、卡 `at(i)`、≤5 个文字元素 |
| **元素型** | 其余讲解页（三卡横排、透视网格、卡片墙里的缩略图） | ≤40% 主体区 | 素材与标题 / 卡片错峰进场，不铺满 |

- **非代码元素**包括：AI 生成图、真实素材、录屏片段、图标、纹理、以及 ≥960×540 的真实渲染示例图。
- **明暗配比**：深 / 浅素材要搭配，服务于 `lum_std`（`05` 光照层），不要全片一个亮度平台。
- **找不到就换通道，不许直接退回纯代码**：虚构氛围检索不到 → §3.0 生成；具体物件检索不到 → 改用用户自有/自录；仍不可得才在配方卡写明 C 档理由。
- **验收**：素材清单逐项无空字段 + 抽帧目检 + `asset_sourcing_scan.py --check` + `visual_parity.py` 的 `texture` / `asset_coverage`；**不要用 `edge_ratio` 判断素材够不够**——实测纯代码纸纹片的边缘密度反而比实拍参考片高（0.053 vs 0.046），见 `15` §1。

### 三档判据（逐页过，A / B 都进素材清单）

| 档 | 判据 | 处理 | `asset_role` |
|---|---|---|---|
| **A 必用** | 没有它画面就假：真实存在的具体物件、实拍质感是关键、操作录屏 | 优先找素材；找不到就调整镜头角度或台词，**不要硬用代码假扮真物件** | `external` |
| **B 优先用** | 有它明显更好：贴题实拍、现成图标字体、纹理背景、界面截图、短音效 | 按 §3.4 选通道 | `external` 或 `rendered` |
| **C 仍用代码** | 代码更清晰或素材帮不上忙：抽象概念、流程关系、卡片列表数字时间轴代码块、章节标签字幕条进度条、声波头像、纯色渐变 | 直接用代码，不浪费检索成本 | `code` |

一句话判据：**「有它更好」就找——只要过得了版权、画风、元素化三关；代码只在素材帮不上忙或过不了关时兜底。**

### 三关否决（任一不过就换源 / 换提示词重新生成）

| 关 | 否决条件 |
|---|---|
| 版权关 | 授权不明 / 商用受限 / 无法按要求署名（§4）；AI 生成图天然无此项 |
| 画风关 | 裁色调色后仍与主题 token 明显冲突、无法纳入同一套色板（§5） |
| 元素关 | **仅约束元素型场景**：只有整页铺满才好看的流程页不许换成网图。背景板型（`fullbleed` / `picture-in-picture`）不适用此关 |

---

## 1. 触发时机与产出

```
阶段 1 配方卡
  └─ 写「素材策略」：topic_type / external_target / reason
阶段 4 分镜设计
  └─ 每页标 asset_role → 产出「素材清单」（§2）；只有 external 页进入获取流程
       ↓（随配方卡一起交付给用户看，软门，不等回复）
阶段 4↔5 素材获取
  ├─ 按 §3.4 决策树选通道：检索 / 生成 / 本地渲染
  ├─ 跑 scripts/asset_sourcing_scan.py --check（可追溯性 + 配额）
  ├─ 统一画风预处理（§5）
  └─ 落地 public/assets/ + 登记来源（§6）
       ↓
阶段 5 视觉体系搭建
  └─ 镜头组件用 staticFile() 引用，继续守四条铁律（§7）
阶段 6
  └─ visual_parity.py --check --assets 验收三类覆盖率
```

**顺序不能反**：先分镜后找素材。反过来先囤一堆图再往里塞，会退化成「一页一张网图」的 PPT 味，直接踩铁律一。

---

## 2. 素材清单（`analysis/配方卡.md` 小节 + `analysis/素材清单.json`）

清单是这一阶段的唯一新产物。Markdown 版给人看，JSON 版给门禁读，字段一一对应、逐项不留空：

```markdown
## 素材策略
- 题材：mixed（介绍 skill 自身，抽象能力 + 8 个真实品牌 logo）
- 外部素材目标：2 条（官方 logo + 1 张实拍/生成背景板）
- 理由：画风预览用本地渲染更贴题，计入 rendered 而非 external

## 素材清单
| # | 用于哪页 | asset_role | source_kind | 类型 | 需求描述 | 来源 | 授权 | 落地文件 |
|---|---|---|---|---|---|---|---|---|
| 1 | ch1/行5 | external | web | 图标 | Claude Code 官方 logo SVG | https://…/claude-code.svg | MIT | assets/agents/claude-code.svg |
| 2 | ch0/行0 | external | ai_generated | 图片 | 暖调展厅背景板，1920×1080 | AI generated | 自有生成 | assets/showroom.jpg |
| 3 | ch2/行8 | rendered | local_render | 图片 | gilded 画风预览 | style-lib demo.tsx renderStill | 本 skill 自有 | assets/style-gilded-full.jpg |
```

JSON 版（v1.14 格式，`asset_sourcing_scan.py` 直接读）：

```json
{
  "total_shots": 21,
  "covered_shots": [0, 1, 3, 8],
  "external_shots": [0, 5],
  "rendered_shots": [1, 3, 8],
  "asset_strategy": {
    "topic_type": "mixed",
    "external_target": 2,
    "reason": "画风预览本地渲染更贴题，计入 rendered"
  },
  "assets": [
    {
      "file": "assets/agents/claude-code.svg",
      "type": "official_logo",
      "asset_role": "external",
      "source_kind": "web",
      "source": "https://cdn.jsdelivr.net/.../claude-code.svg",
      "license": "MIT（图形），商标归 Anthropic",
      "prompt": null,
      "usedIn": ["ch1 8 Agent 网格"]
    },
    {
      "file": "assets/showroom.jpg",
      "type": "photo",
      "asset_role": "external",
      "source_kind": "ai_generated",
      "source": "AI generated",
      "license": "自有生成",
      "prompt": "Warm-toned photographic interior of a showroom, ... no text, 16:9",
      "usedIn": ["ch0 首屏背景板"]
    }
  ]
}
```

字段说明：

- **用于哪页 / `usedIn`**：精确到章节 + 台词行索引，和 `04` 的 `ShotDef.from` 对得上；找不到对应台词的素材不要下。
- **`asset_role`**：`code` / `rendered` / `external`。**只有 `external` 参与外部覆盖率**。
- **`source_kind` 与 `source` 必须成对可追溯**：`web` → 可打开的条目页/文件 URL；`ai_generated` → `AI generated` + **完整提示词**（`prompt`）；`user` → `用户自有` / `自录`；`local_render` → 组件/demo 路径；`code` / `texture` → 本 skill 自有。
- **`license` 不允许留空**：这是 §4 版权自检与扫描脚本 HARD 判定的唯一依据。
- **`covered_shots` 保持旧语义**（所有非代码页），新增 `external_shots` / `rendered_shots` 两个子集；旧清单缺这两个字段时新指标不参与判定，只给迁移 WARN。

---

## 3. 三种获取方式（**先按 §3.4 决策树选通道**）

### 3.0 AI 图像生成（虚构氛围 / 场景类首选）

「暖调实拍展厅（拱窗 / 绿植 / 柔和窗光）」「漂浮 3D 屏幕卡片」「纯黑碎片墙」这类画面，图库里几乎找不到构图、色温、光向都匹配的，检索耗时且版权要逐条核。**这类需求直接生成最稳**；但**真实存在的具体物件（品牌 logo、书籍封面、产品截图）不许生成伪造**，走 §3.1。

| 项 | 要求 |
|---|---|
| 工具 | 当前环境的文生图能力（WorkBuddy 用 ImageGen；其他 Agent 用各自工具）；没有该能力且素材可虚构时，再走 §3.1 检索 |
| 尺寸 | ≥1920×1080 横构图；生成后按 §8 预缩放 |
| 光向 | 必须与 `LIGHT_PRESETS[preset].keyAt` 一致（如 `window` 是左上 `28% 18%`），否则和 `WindowLight` 叠出来会打架 |
| 色板 | 提示词里写死本片 5 个色相锚点：深绿 `#1B3B2F` / 米白 `#F7F3EA` / 橙 `#D2691E` / 金 `#E9B44C` / 纯黑 `#050706` |
| 留白 | 主体偏一侧（左下或右中），给关键词留 ≥40% 干净区域；**不要生成任何文字或 logo**（文字一律由 Remotion 渲染） |
| 版权 | 生成图无第三方版权；清单 `source` 写 `AI generated`、`license` 写 `自有生成`，`prompt` 记完整提示词 |

**可直接改用的提示词模板**：

```text
Warm-toned photographic interior of a showroom, tall arched windows on the upper left,
soft afternoon sunlight casting long diagonal beams and gentle dust motes, a few green
plants in terracotta pots, plaster walls, shallow depth of field, cinematic film grain,
color palette deep green #1B3B2F, cream #F7F3EA, orange #D2691E, gold accents #E9B44C,
no text, no logo, no people, clean negative space in lower right, 16:9, photorealistic
```

变体：把 `showroom` 换成 `archive hall` / `workshop` / `gallery`；光向改成 `upper right` 时同步改 `keyAt`。**一支片最多用 2~3 张生成图，靠不同场景与运镜复用，不要每页生成一张**（会退化成一页一图）。

落地与预处理仍走 §5 / §6；`fullbleed` 页用 `ShotDef.asset` 传路径，`SceneFrame` 会铺满并叠加 `WindowLight` + 景深。

### 3.1 联网检索（真实存在的具体物件，唯一正解）

按「版权清晰度 × 贴题度」排序，从上往下找，够用就停：

| 优先级 | 渠道 | 适合 | 授权特点 | 检索 / 下载方式 |
|---|---|---|---|---|
| 1 | **用户自有素材** | 任何 | 用户自己负责 | 直接问用户要，或读 `source/` |
| 2 | **自录 / 自拍 / 录屏** | 操作过程、真人小窗 | 自有 | ffmpeg 录屏 / 手机拍，落 `source/` |
| 3 | **Wikimedia Commons** | 书籍封面、历史图、地理实景 | CC / 公有领域为主，逐条看 | Commons 搜索页，注意署名要求 |
| 4 | **Openverse**（openverse.org） | 通用图片，CC 聚合搜索 | 按 CC 类型逐条筛 | 见下方 §3.1.1 API 模板 |
| 5 | **Unsplash / Pexels / Pixabay** | 高质量实拍、纹理、空镜 | 各自的内容许可，通常可商用免署名 | 直接抓图片页；音频走 Pixabay |
| 6 | **图标库 / 官方品牌源**（Simple Icons / theSVG / 官网 press kit） | logo、线性图标 | CC0 / MIT / 各自商标 | 下 SVG；**商标归属写进 `license`** |

#### 3.1.1 可复制的检索执行模板（v1.14 新增）

⚠️ 这一节是把「联网搜索」从「agent 自觉」变成**可执行动作**的关键。不要只写「用联网搜索」四个字就跳过。

```bash
# ① Openverse 公开 API：按关键词 + 许可过滤，拿到条目页与授权
curl -sS -A "remotion-video-pipeline/1.14" \
  "https://api.openverse.org/v1/images/?q=archive%20interior&license=cc0,pdm&page_size=10" \
  -o "F:/dev-env/tmp/openverse.json"

# ② 挑出可用条目：url（原图）、foreign_landing_url（条目页）、license、creator
python -c "import json;d=json.load(open('F:/dev-env/tmp/openverse.json',encoding='utf-8'));\
[print(r['title'],'|',r['license'],'|',r.get('creator'),'|',r['url'],'|',r['foreign_landing_url']) for r in d['results']]"

# ③ 打开条目页确认授权（WebFetch / 浏览器），再下原图，直接落工程目录
curl -L --ssl-no-revoke -o "<workdir>/remotion-project/public/assets/archive-hall.jpg" \
  "<上一步选中的 url>"
```

- **不要用搜索结果缩略图当素材**（带水印、分辨率低、授权不明）；下的是 `url` 原图。
- `foreign_landing_url` 写进清单 `source`，`license` + `creator` 写进 `license`；CC BY 类必须在配方卡署名。
- 品牌 logo 优先走官方源 / Simple Icons CDN，清单里注明「图形 CC0/MIT，商标归 XXX」。
- 下载落点统一走 **F 盘**：直接下到工程 `public/assets/`，别先下到 Downloads 再搬；临时文件用 `F:\dev-env\tmp`。SSL 吊销校验失败时可加 `--ssl-no-revoke`（实测 Windows 环境常见）。

### 3.2 代码生成 / 本地渲染（精确可控类，默认骨架）

**这是每一屏的骨架，不是兜底。** 所有文字、数字、版本号、logo 排列、卡片、时间轴、图表、代码块、转场、特效演示（真实组件实例）都由 Remotion 确定性渲染；展示本 skill 画风库时，`style-lib` 的 `demo.tsx` 经 `renderStill` 渲出的预览图属于 `rendered`，比随便搜来的网图更贴题、更可信。

- `asset_role: code` 或 `rendered`，`source_kind: code` / `local_render`，`source` 写组件或 demo 路径，`license` 写「本 skill 自有」。
- 画中画示例图 ≥960×540（大字信息型片按 `style-lib/styles/QUALITY.md` 的 A/B 级），本地预览可直接重渲到 1920×1080。
- **`rendered` 能满足 `asset_coverage`，但不能满足 `external_asset_coverage`**（§0.1）。

### 3.3 配比与兜底

| 题材 | 建议配比 | 配额判定 |
|---|---|---|
| `abstract`（纯抽象概念/流程/数字） | 代码骨架为主，可 0 条外部素材 | 允许零外部，但 `asset_strategy.reason` 必须写明，扫描脚本只给 INFO |
| `mixed`（抽象 + 少量真实物件） | 2~3 张生成图做背景板复用 + 每章 1~2 个检索物件锚点 + 其余代码 | 外部素材 <1 条给 WARN |
| `concrete`（大量具体物件/实拍参考） | 外部素材为主，`external_asset_coverage` 明显更高 | 外部素材 <2 条给 WARN |

**兜底链**：检索不到且素材可虚构 → §3.0 生成；检索不到且不可虚构（具体品牌/封面）→ 用户自有 / 自录；仍不可得 → 配方卡写 C 档理由，**不许悄悄退回纯代码平涂**。

**不是每片必搜**：纯抽象题材硬塞网图会踩 §10 的「一页一图」反模式。配额是 WARN 不是 HARD，扫描脚本的 HARD 只管**可追溯性**（来源/授权/落地文件）。

### 3.4 分流决策树（先看这一节）

```mermaid
flowchart TD
  A[这一屏要表达什么] --> B{需要精确可控?<br/>数字/文字/logo排列/UI/流程/特效实例}
  B -->|是| C[代码生成 / 本地渲染<br/>asset_role: code 或 rendered]
  B -->|否| D{真实存在的物理对象?}
  D -->|品牌/封面/地图/截图/历史图| E[联网检索<br/>官方源 → Openverse → 图库<br/>asset_role: external]
  D -->|氛围/场景/光向/材质| F[AI 生成<br/>色板+光向+留白写进提示词<br/>asset_role: external]
  E -->|检索不到且可虚构| F
  E -->|检索不到且不可虚构| C
  F --> G[统一画风预处理 + 三关否决]
  E --> G
  G --> H[只做背景板/元素型素材]
  C --> H
  H --> I[文字数字logo排列一律 Remotion 叠加]
```

| 方式 | 不可替代的职责 | 不能做什么 |
|---|---|---|
| 联网检索 | 真实存在的具体物件、可追溯授权、可信度 | 特定构图/色温/光向一致；生成伪造真实物件 |
| AI 生成 | 虚构氛围、与色板严格对齐、零第三方版权、可控留白 | 生成文字/logo；伪造品牌与封面 |
| 代码 / 本地渲染 | 精确数字与文字、产物实例展示、确定性、节奏骨架 | 提供物理真实感、实拍质感 |

**判断结合得好不好，三条可检验**：① 观众分不出哪块是网图 / 生成图 / 代码（画风统一）；② 真实物件可追溯、不靠生成伪造；③ 既没有「全程零图像资产」，也没有「一页一张网图」，每屏信息元素仍由代码错峰进场。

---

## 4. 版权判定（必过，不可跳过）

按下表逐条判定，**任何一条不满足就换素材，不要「先用着再说」**：

| 检查 | 判据 | 不过就 |
|---|---|---|
| 授权类型 | 公有领域 / CC0 / CC BY / 平台内容许可 —— 逐条看条目页 | 换源；CC BY 必须在成片或工程里署名 |
| 可商用 | 条目页明确允许商用 | 换源，尤其是「仅个人使用」的图 |
| 人脸 / 商标 / 作品 | 出现可识别人脸、品牌 logo、受版权保护的作品封面 | 换源，或确认属于合理使用/公有领域 |
| 署名要求 | CC BY 类必须在 `analysis/配方卡.md` 的素材清单注明作者 + 链接 + 协议 | 补署名，否则删掉换 CC0 |
| 来源可追溯 | `web` 类 `source` 是能打开的条目页/文件 URL；`ai_generated` 类有完整 `prompt` | 补 URL / 提示词，别留「网上找的」 |

**红线**：
- 不下载带水印的图当素材，也不自己去水印后用（去除水印本身即侵权）。
- 不把别人的完整视频片段剪进成片当内容（参考片只拆结构，不搬运画面——SKILL.md「纯搬运」禁令）。
- 不确定授权时，**用代码画一个近似示意**替代，这是这套流程的兜底优势。

---

## 5. 统一画风预处理（最容易翻车的一步）

外部素材的默认风格几乎一定和主题画风（`10` §5 的映射表 + `05` 的 `C` token）对不上。**不处理直接用 = 视觉割裂，验收会被打回。** 逐项处理后再落地：

| 问题 | 处理 | 命令 / 代码 |
|---|---|---|
| 色彩和主题色板冲突 | 降饱和 + 往主题底色压一层 | `<Img style={{filter:'saturate(.7) contrast(1.08)'}}/>` 或 ffmpeg `eq=saturation=0.7` |
| 背景太杂抢字幕 | 去背转透明 PNG，或裁主体 | `rembg` / ffmpeg `chromakey` |
| 亮度不一致，切章闪一下 | 统一亮度/对比度到同一档 | ffmpeg `eq=brightness=-0.04:contrast=1.1` |
| 分辨率过大拖慢渲染 | 长边预缩到 1.5× 画幅宽以内 | 横屏 `ffmpeg -vf scale='min(2880,iw)':-2`；竖屏覆盖时 `min(1620,iw)` |
| 格式 webp / avif 兼容问题 | 转 PNG（带透明）或 JPG | `ffmpeg -i in.webp out.png` |
| 实拍太「真」和动画不融 | 叠一层主题色半透明蒙版 + 细描边 | 组件里盖 `background:C.bgDeep; opacity:.12` 的 div |

**尺寸基准（默认横屏）**：1920×1080 主体内容区约 1560×740（y 130~870），素材长边 ≥1920；用户明确要竖屏覆盖时，主体 1080×1030（y 420~1450）、长边 ≥1080。低于这个会糊。

**处理原则**：宁可把素材处理得「有点风格化」，也别让它以原始面貌直接混进动画——观众对风格断裂非常敏感，对「稍微调过色」无感。

---

## 6. 落地与引用（Remotion 工程约定）

### 目录

```
remotion-project/
├── public/
│   ├── voiceover.mp3          # 已有：音轨
│   └── assets/                # 外部素材 + 本地渲染预览统一放这里
│       ├── showroom.jpg
│       ├── agents/claude-code.svg
│       └── style-gilded-full.jpg
├── analysis/配方卡.md          # 素材策略 + 清单（人看）
├── analysis/素材清单.json      # 清单（门禁读）
└── src/
    └── scenes/Scenes.tsx      # 镜头组件引用素材
```

命名：`小写英文-短横线.扩展名`，不用中文/空格——避免路径转义和跨平台问题。

### 引用代码

Remotion 的 `public/` 是静态资源根，用 `staticFile()` 引用（不是相对路径）：

```tsx
import { Img, OffthreadVideo, Audio, staticFile } from 'remotion';

// 图片：作为元素进场，不是整页背景
<Img
  src={staticFile('assets/capital-cover.jpg')}
  style={{ width: 420, borderRadius: 12, filter: 'saturate(.7)' }}
/>

// 视频片段 / 录屏：必须带 muted，音轨统一由 voiceover.mp3 承担
<OffthreadVideo
  src={staticFile('assets/export-demo.mp4')}
  muted
  style={{ width: 720, borderRadius: 12 }}
/>

// 音效：短片段，单独挂，体积压到最小
<Audio src={staticFile('assets/whoosh.mp3')} volume={0.35} />
```

**为什么用 `OffthreadVideo` 而不是 `<Video>`**：解码在独立线程，渲染时不易掉帧/卡死（`07-gotchas.md` 的渲染 crash 坑）。

**音轨纪律**：`voiceover.mp3` 仍是**唯一主音轨**，素材音效只是点缀、音量压到 0.2~0.4，且必须挂到台词锚点上，不能全程铺——否则会盖住口播、破坏 G2 试听基准。

---

## 7. 素材进场也要守四条铁律（`08-screen-rules.md`）

| 铁律 | 对素材的具体要求 |
|---|---|
| ① 禁止整页出现 | **背景板型**（`fullbleed` / `picture-in-picture`）允许铺满、frame 0 在场；**元素型**素材仍要和标题/卡片错峰进场，不铺满。两类都要求叠加信息元素逐个进场、卡 `at(i)` |
| ② 只放关键词 | 素材上不要叠大段文字；说明文字放字幕条，素材旁最多一行关键词 |
| ③ 音画同步靠查字幕 | 素材的进场时刻用 `at(i)` 从 `timeline.json` 换算，**禁止拍常数**；抽两帧验「发声后 2 帧在进场、发声前 5 帧没出现」 |
| ④ 静态不能撑场 | 静态图停留 >3s 必须挂运动：缓推近 1.0→1.06、缓平移、遮罩揭示；**录屏片段优先于静态截图 + 花字** |

另外两条来自别的文档，一并守：

- **画风一致**（`10` §5）：开场 15 秒若用素材，必须和正片同一套色板/滤镜；HUD 在 frame 450 后消失。
- **单页时长**（`04`）：含素材的页也遵守节奏裁决，不能因为素材好看就延长。

---

## 8. 常见坑

| 症状 | 病因 |
|---|---|
| 下载了但渲染报 404 | 文件没落 `public/` 或路径拼错；`staticFile()` 的参数要相对 `public/`，不含 `public/` 前缀 |
| 画面风格割裂，像拼贴 | 跳过 §5 预处理，直接用了原始网图 |
| 一整页就是一张网图，被判 PPT 味 | 违反铁律一，把素材当背景铺了；改成元素 + 错峰进场 |
| 素材停几秒不动，观感卡住 | 违反铁律四，静态图没挂运动；换成缓推近或录屏 |
| 素材比口播早/晚出现 | 进场时刻拍了常数；改用 `at(i)` 从 timeline 换算 |
| 渲染中途卡死 / 掉帧 | 用了 `<Video>` 或素材分辨率过大；换 `OffthreadVideo` + 预缩放 |
| 音轨被素材音效盖住 | 音效音量过大或全程铺；压到 0.2~0.4 并挂台词锚点 |
| 被指出用了有版权的图 | 清单里 `license` 留空或 `source` 不明；回到 §4 换源并补署名 |
| 素材下到了 Downloads / C 盘 | 违反 F 盘隔离规则；直接下到工程 `public/assets/` |
| 覆盖率很高但一看全是自己渲的图 | 本地渲染预览只算 `rendered`；补 `external_shots` 并按 §3.4 找真实外部素材 |
| 清单里写「网上找的」 | `source` 不可追溯，扫描脚本 `untraceable_source` HARD |

---

## 9. 交付前检查（素材相关，并入 SKILL.md 总清单）

- [ ] **配方卡写了「素材策略」**：`topic_type` / `external_target` / `reason`，镜头表每页标了 `asset_role`
- [ ] **阶段 4↔5 跑了 `python scripts/asset_sourcing_scan.py --manifest analysis/素材清单.json --root remotion-project --check`**：无 HARD FAIL，WARN 已逐条裁决，报告落 `analysis/qc/`
- [ ] 素材清单每一项都有 `source_kind` / `source` / `license` / `file`，无空字段；生成图 `source=AI generated` + `license=自有生成` + 完整 `prompt`
- [ ] 每一份 `web` 素材的 `source` 是可打开的条目页/文件 URL，署名要求已满足；真实物件不是生成伪造的
- [ ] 所有素材已统一画风（色彩/亮度/分辨率），与正片同一套 token；**生成图的光向与 `keyAt` 一致**
- [ ] 素材用 `staticFile()` 从 `public/assets/` 引用，无外链、无相对路径
- [ ] 逐页过 §7 四条铁律：背景板型允许铺满但信息元素错峰进场、有运动、卡字幕帧、不叠大段文字
- [ ] **三类覆盖率口径正确**：`asset_coverage` 达标（模式 A 素材驱动 ≥50% / 模式 B ≥30%）、`external_asset_coverage` ≥0.05、开场前 15 秒至少 1 页实拍或生成图；深浅素材有搭配；示例图 ≥960×540
- [ ] `visual_parity.py --check --assets analysis/素材清单.json` 的 `asset_coverage` / `texture` PASS
- [ ] G2 试听时主音轨清晰，素材音效未盖过口播

---

## 10. 反模式

- **把「AI 生成优先」当全局规则**——v1.11 的口径把所有题材导向生成/本地渲染，联网检索被边缘化；改按 §3.4 决策树分流。
- **用本地渲染预览刷 `asset_coverage`，却把它当外部素材**——两类覆盖率要分开记（§0.1）。
- **生成伪造真实物件**——品牌 logo、书籍封面、产品截图只能检索/用户自有；生成图里出现文字/logo 一律重生成。
- **清单 `source` 写「网上找的」或不写 URL / 提示词**——不可追溯，扫描脚本 HARD。
- **每片必搜**——纯抽象题材硬塞网图会退化成「一页一图」；写 C 档理由即可。
- 先囤素材再写分镜——必然退化成「一页一图」。
- 用搜索缩略图当素材——低清、带水印、授权不明。
- 下载带水印的图再去水印使用——侵权。
- **元素型讲解页**把网图铺满主体区当背景——违反铁律一；但 `fullbleed` / `picture-in-picture` 的**背景板型**铺满是合法的（§0）。
- **检索不到就悄悄退回纯代码平涂**——按 §3.3 兜底链换通道，并在配方卡写明理由。
- 每页生成一张新图——会退化成一页一图；一支片 2~3 张，靠场景与运镜复用。
- 静态图停 3 秒以上不动——违反铁律四。
- 素材进场时刻拍常数而非查字幕——违反铁律三。
- 用 `<Video>` 放大分辨率原片——渲染掉帧，换 `OffthreadVideo` + 预缩放。
- 音效全程铺满、盖住口播——破坏 G2 的试听基准。
- 因为用了外部素材就新增一道确认门——不，仍然只有 G1 / G2。
- 把参考视频的画面剪进成片——那是搬运，不是素材。
