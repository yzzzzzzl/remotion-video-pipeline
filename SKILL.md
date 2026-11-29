---
name: remotion-video-pipeline
description: 用 Remotion 做「口播讲解型」动画短视频的完整流水线：参考视频拆解（或只给主题直接推导）→ 原创口播稿 → 配音与逐字对轴 → 观点页/解释页交替的分镜动画 → 渲染成片。支持无参考视频、只给主题开工。含开头 15 秒黄金窗口强制规范（帧级快切 + 确定性特效 + 60 种整片画风）、成片与参考片的量化对齐门禁（切点密度/运动量/明暗起伏/色彩能量）、镜头层动作与画风可读性评级、两道必须停顿的用户确认门（选配音方式、审听音频后才做成片）。当用户要做横屏（默认）/竖屏（按需覆盖）讲解视频、知识动画、参考某条视频复刻同款风格、把一篇文章或口播稿变成带字幕和动画的 MP4、或要修改已做好的 Remotion 口播视频（删句、换录音、调节奏、重做开场）时使用。支持 60 种画风与 31 个动效组件正交组合。
version: 1.10.0
---

# Remotion 口播讲解视频流水线

> 本文件顶部的 frontmatter 供工具自动发现；正文是一套**通用的 Remotion 视频生产 SOP**。按仓库根目录的 `AGENTS.md` 指引阅读本文件即可执行，忽略 frontmatter。

把「一段要讲的内容」变成一条**能被看完**的横屏讲解动画：字幕是唯一时间基准，画面跟着语义翻页，观点页与解释页交替出现。

规格默认：**1920×1080 @30fps 横屏**（B 站 / 通用横版平台）；用户明确要求抖音/小红书竖屏时才改 1080×1920，坐标换算见 `10-first-15s.md` §10。产物 = `voiceover.mp3` + `timeline.json` + Remotion 工程 + MP4。

## 开工前：环境体检（30 秒）

```bash
python scripts/check_env.py            # 两种配音路线都查（G1 之前用这个）
python scripts/check_env.py --mode tts # G1 选了 AI 配音后复检
python scripts/check_env.py --mode whisper # G1 选了真人录音后复检
```

脚本只读，逐项报 `[OK]/[MISS]`，末尾直接列出缺失项的安装命令。**必需项全绿再进阶段 1**，否则会卡在抽帧（模式 A）/ 配音环节。
配音方式此时**还不需要定**——体检默认两条路线都查，等 G1 用户选完再按需只装/只校验对应 Python 包。

依赖清单（版本、装法、版本红线）见 `references/00-dependencies.md`：Node 18+、ffmpeg、Chrome、Remotion 工程（复用 `node_modules` 不重装）、`edge-tts`（AI 配音路线）、`faster-whisper` + **`av==15.1.0`**（真人录音对轴路线）。

## 什么时候用 / 不用

- ✅ 知识讲解、工具教程、观点输出、口播包装（真人录音或 AI 配音都行）
- ✅ **只给主题 / 文章 / 要点，没有参考视频**（走 `11-topic-only.md` 的推导模式）
- ✅ 已有成片要改一句台词、换配音、调节奏、重做开场（改数据重跑，不重做工程）
- ❌ 真人实拍剪辑、三维大片、影视级运镜——这套只能做「图文/图表/界面 mockup 级别」的动画
- ❌ 纯搬运：参考视频只拆结构与风格，文案必须原创重写

## 流水线：七阶段 + 两道确认门

| # | 阶段 | 关键产物 | 详情 |
|---|---|---|---|
| 0 | 定规格 | 时长 / 画幅（默认 **1920×1080 横屏**）/ **1 个整片画风**（先查 `style-lib/styles/QUALITY.md` 的可读性等级，再从 `INDEX.md` 选，未指定按主题自动定，**不追问**）（**配音方式不在此定**） | 本文件 + `style-lib/STYLE-DIRECTOR.md` |
| 1 | 配方卡（**双模式**） | 原片、抽帧、转写 + **配方卡**（风格+结构+节奏）+ **量化基线 `parity-baseline.json`** | A 拆解 `01` + `15` / **B 只给主题 `11`** |
| 2 | 写口播稿 + 拆句 | `analysis/口播稿-V1.md`、`口播稿-纯文本.md`、`data/scenes.json` | `references/02-script-and-lines.md` |
| 🚪 **G1** | **交付口播稿 + 选配音方式** | **用户的一次选择：自己录 / AI 生成** | `references/09-interaction-gates.md` |
| 3 | 配音与时间轴 | `public/voiceover.mp3`、`data/timeline.json` | `references/03-audio-timeline.md` |
| 🚪 **G2** | **交付音轨试听 + 确认** | **用户明确确认（AI 配音强制）** | `references/09-interaction-gates.md` |
| 4 | 分镜设计（最关键） | 每章 `XXX_SHOTS` 镜头表（**每页标 `camera` / `transition`**）+ **开场帧级快切表** + **素材清单** + **画风 slug + 可读性等级** | `references/04-shot-design.md` + `10-first-15s.md` + `15-parity-gate.md` §4 + `motion-lib/MOTION-DIRECTOR.md` + `style-lib/STYLE-DIRECTOR.md` |
| 4↔5 | 外部素材检索下载（按需） | 素材清单 → 检索/筛选/下载 → 统一画风 → 落 `public/assets/` | `references/12-asset-sourcing.md` |
| 5 | 视觉体系搭建 | `Chrome.tsx` + 场景组件 + **画风底板 `StyleStage` / 开场特效 / 讲解型动效** + 素材引用 | `references/05-visual-system.md` + `10-first-15s.md` + `13-motion-library.md` + `references/14-style-library.md` + `motion-lib/AGENTS.md` + `style-lib/AGENTS.md` |
| 6 | 抽帧质检 + **量化对齐门禁** + 渲染 | 质检截图、**`visual_parity.py --check` 报告**、成片 MP4 | `references/06-qc-render.md` + `15-parity-gate.md` §4 |
| 7 | 改稿 | 删句/换录音/调节奏后的新成片 | `references/06-qc-render.md` §改稿 |

> **阶段 1 先判断输入**：给了视频链接 / 本地原片 → **模式 A** 拆解（`01`）；**只给主题、文章、要点或素材名 → 模式 B 推导**（`11-topic-only.md`，跳过下载/抽帧/转写，用默认值直接生成同一张配方卡）。两条路汇合到配方卡后，阶段 2~7 **完全一致**。

> **G1 / G2 是阻塞门，不是建议。** 未拿到用户明确答复，不得往下走一个阶段；**尤其禁止在 G2 通过前生成任何画面或渲染 MP4**。完整提问模板、确认判据、反馈处理与反模式见 `references/09-interaction-gates.md`。
>
> **只打断两次**：G1 一次二选一（口播稿同时交付、改稿意见同轮吸收）、G2 一次试听确认。阶段 1 的配方卡只给用户看、不等回复；**画风从 `style-lib/styles/INDEX.md` 的 60 个里按主题自动选 1 个**、特效、切几页都自行决定，**不要额外追问**。模式 B 的画幅/时长/配色等规格一律用 `11` §1 的默认值兜底，不追问。其余细节不要反复追问。
>
> **素材检索不是第三道门**：阶段 4↔5 的素材清单随配方卡一起给用户看（软门），下载与替换自行决定，**不等回复、不追问**；判断该不该找素材见 `12` §0。

**阶段 5 与阶段 6 之间必须过两遍静帧自检**：画面四条铁律的逐页自检卡（`references/08-screen-rules.md` 末尾）与**开头 15 秒专项自检**（`references/10-first-15s.md` §7），两项全绿再全片渲染。用了动效库的页追加三帧抽查（动作起点前 1 帧 / 后 2 帧 / 结果停稳帧，见 `13-motion-library.md` §6 / `motion-lib/MOTION-TECHNIQUE.md` §6）。用了画风库的片追加「整片只有一个 slug / 色板字体底板统一 / 可读性等级与最小字号 / 开场与正片不混搭」检查，见 `references/14-style-library.md` §6。

**阶段 6 渲染后还须过第三遍：成片级量化门禁**。`python scripts/visual_parity.py --render <成片> --baseline analysis/parity-baseline.json --check`，任一 FAIL 不得交付；FAIL 项会直接指出该改 skill 的哪一层，按 `references/15-parity-gate.md` §5 回到对应规范改完再重走阶段 4~6，**不要只在工程里手调这条片子**。这道门是自动检查，不是第三道用户确认门。

环境与依赖：装什么、什么版本、缺了怎么补 → `references/00-dependencies.md`；Windows 平台坑、镜像源、工具位置 → `references/07-gotchas.md`。这两份每一条都是踩过的。

## 交互检查点（强制停顿）

流程顺序固定为：**先出稿 → 问一次配音方式 → AI 配音先给用户听、确认没问题 → 才做成片**。

- **G1（阶段 2 后）**：口播稿与纯文本提词器稿交付给用户，用一次结构化二选一询问「自己拿着稿子录」还是「让 AI 直接生成」。只问一次，稿子要改也在同一轮说完。未选择前不生成任何音频。
- **G2（阶段 3 后）**：AI 生成配音时，必须把 `voiceover.mp3` 呈现给用户试听并附逐句对照，得到明确确认后才进阶段 4。沉默、「你看着办」不算通过；用户不满意就改完重新交付试听。真人录音路线的拼接音轨同样建议过一遍。
- **改稿**：只要音轨变了（换配音/重录/增删句），重走 G2；只动画面不用。

详见 `references/09-interaction-gates.md`。这一门的优先级高于下面所有工程技巧：**门没过，不出成片。**

## 核心铁律

> 优先级最高的是上面那道流程门。以下 1~9 条讲的是「怎么做对」，门讲的是「什么时候必须停下来问人」。

### 画面四条（违反任何一条即出「PPT 味」，逐条判据见 `references/08-screen-rules.md`）

1. **禁止整页出现**。进场单位是**元素**不是页面——标题、数字、图标、卡片、连线各自有进场时刻，顺序由口播决定。自检：场景切入第 3 帧应看起来是「半成品」，整页已铺好即违规。
2. **屏幕上只放关键词**。主画面只有关键词/短语/数字，一屏 ≤5 个文字元素、单个 ≤12 字；**完整句子只出现在字幕条**。丰富度靠动画不靠加字——流程线生长、方块堆叠、元素迁移、筛选下落，一个示意动画顶三行字。自检：画面文字连起来读像口播稿，即违规。
3. **音画同步靠查字幕，不靠估**。每个动画锚点绑到某句台词，用 `at(i)` 从 timeline 换算到页内帧，禁止拍常数。自检必抽两帧：「该词发声后 2 帧」应正在进场，「发声前 5 帧」应还没出现。
4. **静态画面撑不了场**。任何元素停留 >3 秒必须挂运动：缓推近（1.0→1.06）、缓平移、打字机、遮罩揭示；讲操作过程优先录屏，不用静态截图 + 花字。自检：任取 3 秒抽 3 帧，完全相同即违规；成片级还要求**最长静止段 ≤6 秒**（`visual_parity.py` 的 `max_static_run`），且每页在镜头表里标 `camera`（`ShotEngine` 默认缓推近），不能只靠元素淡入。**入场动作 ≠ 页内运动**：6 秒以上的长页除进场外，还要有按 `local` 周期持续到页尾的确定性 beat（扫动 / 脉冲 / 滚动），否则大字定格就会造出 7s 静止段；相邻页还要交替底板明暗，否则硬切在 scene 检测里仍算同一场（`cuts_per_min` 上不去）。见 `04` 正片节奏配额。

### 节奏与工程三条

5. **观点页 ↔ 解释页交替**（用户最在意的一条）。总观点一页列出全部要点 → 讲第一条时**回到总观点页**点亮它 → 切到 1-2 页解释 → 讲第二条再回总观点页点亮 → 再切出去解释。**任何一页停留不超过 15 秒。**
6. **字幕是唯一基准**。所有时间点从 `timeline.json` 查，绝不凭感觉估秒数。改文案只改 `scenes.json`，动画不用动。
7. **先定版再动画**。新画面先做静态帧（`remotion still`）看排版，确认不溢出再上动效，不要一上来就写动画然后全片渲染试错。

> 冲突时的优先级：不整页出现 > 只放关键词 > 查字幕锚点 > 加运动。信息超载的唯一解法是**拆页**，不是缩字号或堆元素。

### 开头 15 秒（第 8 条 · 独立于正片节奏）

8. **黄金 15 秒必须抢人**（最容易被当场打回的地方）。前 15s **≥6 个镜头页**、单页 ≤2.5s、首屏页 ≤1.5s、frame 0 就在动、任何元素连续静止 ≤1.5s；前 3 秒必须有数字冲击 / 反常识断言 / 悬念之一。**首屏页镜头表必须写 `noFadeIn: true` 且 frame 0 就有静态可见元素**，否则 `ShotSequence` 的整页淡入会让首帧空白（实测返工过一次）。开场是**唯一**允许 `from` 用帧号做帧级快切的地方（正片一律行索引）。画风必须**贴合主题**且与正片共用同一套色板、字体、背景色——按 `references/10-first-15s.md` §5 的主题→类别映射，先过 `style-lib/styles/QUALITY.md` 的可读性硬过滤，再从 `style-lib/styles/INDEX.md` 的 60 个画风里选 **1 个 slug**，用 `StyleStage` 包住所有场景页，一整支片不换皮，禁止一套科技模板通吃；特效全部确定性（禁 `Math.random()`），HUD 只在开场出现、章末必须完全消失。**这一条不新增确认门**：画风与特效按阶段 1 配方卡自行决定。

### 成片对齐（第 9 条 · 阶段 6 硬门禁）

9. **成片必须过量化对齐门禁**。静帧全部合格 ≠ 整片好看：实测有一支片子逐句对轴、39 张静帧无溢出，却因为「每页整页淡入淡出 + 全片一个亮度平台 + 没有镜头层运动」，切点密度只有参考片的 7%、运动量 13%、明暗起伏 16%（见 `references/15-parity-gate.md` §1）。因此：阶段 1 用 `visual_parity.py` 从参考片建基线 → 阶段 4 把切点/运动/明暗/色彩目标翻译成镜头表配额（`camera`、`transition: "cut"`、≥2 种明暗场景、素材覆盖率）→ 阶段 6 全片渲染后跑 `--check`，**FAIL 不得交付**。没有参考片的模式 B 用内置保守下限。差距反复出现时说明缺的是一条规则或一个组件，**先补 skill 再回工程应用**，禁止只在 `<workdir>` 里手调单片。

## 工程结构（沿用即可）

```
<workdir>/
├── source/            原片、用户录音（模式 B 可为空）
├── frames/            参考片抽帧（模式 B 可为空）
├── analysis/          口播稿（版本化：V1、纯文本提词器、续录部分…）+ 配方卡.md
├── output/            成片 MP4（文件名带版本后缀）
└── remotion-project/
    ├── data/scenes.json      台词与章节定义（人工编辑）
    ├── data/timeline.json    帧级时间轴（脚本生成，勿手改）
    ├── public/voiceover.mp3  最终音轨（G2 要交付给用户试听的那一份）
    ├── public/assets/        外部素材（图片/视频/音效；按需，见 12-asset-sourcing.md）
    ├── scripts/              make_audio / align / build_timeline
    └── src/                  Video.tsx + components/Chrome.tsx
                              + scenes/Scenes.tsx + scenes/Opening.tsx（开场）
```

新工程不要 `npm install`：把已有 Remotion 工程的 `node_modules` 用**硬链接**复制过去（同盘秒级、不占空间）：

```bash
cd <已有remotion工程> && cp -al node_modules <新工程路径>/node_modules
```

## 可直接复用的资源

| 资源 | 用途 |
|---|---|
| `references/09-interaction-gates.md` | **G1/G2 交互门完整协议**：提问模板、确认判据、试听自检卡、反模式 |
| `references/10-first-15s.md` | **开头 15 秒黄金窗口规范**：五条硬指标、Hook 四拍、帧级快切、**开场装饰特效库**、主题→画风映射、竖屏换算（按需覆盖） |
| `references/13-motion-library.md` | **讲解型动效库（正片语义动作）**：21 个动效模式（钩子/文字/过程/操作/数据/对比/收尾），每个含可复制提示词模板 + Remotion 实现 + 真人转译；含三期 40 条→模式映射。与 `10` 的装饰特效分工：`10` 管开场质感，`13` 管「讲到什么就演什么」 |
| `references/11-topic-only.md` | **无参考视频 / 只给主题模式**：最小输入集与默认值、推导式配方卡、主题→章节骨架模板、与拆解模式的差异清单 |
| `references/12-asset-sourcing.md` | **外部素材检索下载规范**：何时该找素材、素材清单、渠道优先级、版权判定、统一画风预处理、`public/assets/` + `staticFile()` 落地、素材覆盖率目标、四条铁律验收与反模式 |
| `references/15-parity-gate.md` | **画面量化对齐门禁**：差距→skill 缺陷映射表、指标口径与校准样本、阶段 1/4/6 三处落点、FAIL 后改 skill 哪一层（不是改单片） |
| `scripts/visual_parity.py` | **成片量化验收脚本**：ffmpeg 标准库实现，量切点密度 / 运动量 / 明暗起伏 / 色彩能量 / 边缘 / 最长静止段；支持建基线、两片对比、`--check` 硬门禁（FAIL 退出码 1） |
| `style-lib/styles/QUALITY.md` | **60 画风可读性与色彩能量总表**：A/B/C 评级、对比度、最小标题字号、画中画示例图 ≥960×540、大字信息型片只允许 A/B |
| `scripts/check_env.py` | 环境体检：Node/ffmpeg/Chrome/Remotion/Python 包逐项检查，输出缺失项安装命令 |
| `scripts/capture_douyin.js` | 无头 Chrome + CDP 截获抖音视频/音频流地址（yt-dlp 需要 cookie，通常拿不到） |
| `scripts/make_audio.py` | edge-tts 逐句配音 → 测时长 → 拼接 → 生成时间轴 |
| `scripts/align_real_voice.py` | 真人录音 → faster-whisper 逐字时间戳 → 与台词字级对齐 |
| `scripts/build_timeline.py` | 合成音轨 + 生成 `timeline.json`（含分段录音拼接） |
| `assets/components/Chrome.tsx` | 深蓝科技风视觉底座：背景/章节标签/声波头像/字幕条/帧计数器/进度条（已验证；画幅自适应，默认横屏 1920×1080，竖屏切坐标） |
| `assets/components/ShotEngine.tsx` | 镜头页引擎 `ShotSequence`（v1.10）：台词索引 → 当前镜头页；**默认硬切**、每页 `camera` 镜头动作（推/拉/摇/视差/手持）、首屏 `noFadeIn`、`at(i)` 台词锚点。要柔和转场才显式写 `transition: "fade"` |
| `assets/components/Opening.tech.tsx` | **已验证横屏科技风开场**：7 页帧级快切 + 常驻 HUD；换主题改文件头色板与页表即可，见 `10-first-15s.md` §10 |
| `motion-lib/` | **Agent 通用动效库（31 个效果）**：`AGENTS.md` 通用入口、`INDEX.md` 按触发词检索、每个效果一张 `MOTION.md` + `motion.json` + `demo.tsx`，`core/MotionKit.tsx` 是唯一代码源；`MOTION-DIRECTOR.md` 选效果、`MOTION-TECHNIQUE.md` 实现与质检、`MY-MOTIONS.md` 自定义效果。脱离本流水线也能单独用 |
| `style-lib/` | **Agent 通用画风库（60 个画风 / 12 类）**：`AGENTS.md` 通用入口、`styles/INDEX.md` 按主题与触发词选、每个画风一张 `STYLE.md` + `style.json` + `demo.tsx`，`core/StyleKit.tsx` 是唯一渲染代码源（12 种底板族，纯 CSS 确定性）；`STYLE-DIRECTOR.md` 选画风、`STYLE-TECHNIQUE.md` 实现与质检、`MY-STYLES.md` 自定义画风。与动效库正交，也能脱离流水线单独用 |
| `assets/components/Motion.primitives.tsx` | **旧版讲解型动效原语库**（v1.6 起）：逐项进场/扫描线/走线/数据流/打字机/数字滚动/划掉/扫入高亮/翻页/结果停稳；新工程优先用 `motion-lib/core/MotionKit.tsx`，此处保留兼容旧稿 |
| `assets/templates/` | `Video.example.tsx`（编排层）、`Root.example.tsx`、`scenes.example.json` |

## 交付前检查

- [ ] **G1 已拿到配音方式的明确选择、G2 已拿到音轨的明确确认**；音轨后续有变动要重走 G2
- [ ] **配方卡已产出**（A 拆解 / B 推导），来源已标注、无「待定」字段
- [ ] **前 15s ≥6 个镜头页、单页 ≤75 帧、首屏页 ≤45 帧**；frame 0 在动、无连续 1.5s 静止（`10-first-15s.md` §1/§7）
- [ ] **开场画风贴合主题且与正片同一套色板/字体/背景色**；`frame 450` 之后无任何 HUD 残留
- [ ] **整片只用 1 个画风 slug**（`style-lib/styles/INDEX.md`），`StyleStage` 覆盖所有场景页；色板/字体/底板统一，开场与正片不混搭（`14-style-library.md` §6）
- [ ] **画风可读性等级符合内容类型**（`style-lib/styles/QUALITY.md`：教程/清单/数字只允许 A/B）；主标题是实字、字号 ≥ `minTitlePx`；画中画示例图 ≥960×540
- [ ] **量化基线已产出**：模式 A 有 `analysis/parity-baseline.json` 且配方卡「量化基线」节无「待定」；模式 B 已注明采用内置下限（`15-parity-gate.md` §4）
- [ ] **镜头表每页标 `camera`**、正片默认硬切（无整页淡入淡出）、首屏页 `noFadeIn: true` 且 frame 0 有内容（`04` / `10`）
- [ ] **用了讲解型动效的页**：动作绑台词锚点（`at(i)`，非拍秒数）、一页一个主动作、抽帧过「发声前 5 帧未出现 / 后 2 帧正进场 / 结果停稳」三帧（`13-motion-library.md` §6 / `motion-lib/MOTION-TECHNIQUE.md` §6）
- [ ] **若用了外部素材**：素材清单来源/授权/落地文件无空字段、授权可追溯；素材已统一画风、用 `staticFile()` 从 `public/assets/` 引用；逐页过 `12` §7 四条铁律（非整页/有运动/卡字幕帧/不叠大段文字），音效未盖过口播
- [ ] **`python scripts/visual_parity.py --render <成片> --baseline analysis/parity-baseline.json --check` 全项 PASS**，报告落在 `analysis/qc/`；任一 FAIL 已按 `15` §5 回到对应 skill 层修复并重走阶段 4~6
- [ ] `ffprobe` 时长 = `timeline.durationInFrames / fps`，音轨长度对齐（差 < 0.1s）
- [ ] 抽检 ≥6 个切换点（每章起始 + 观点页点亮 + 解释页），字幕与语音逐句对得上
- [ ] 无文字溢出/重叠（默认横屏底部字幕区、顶部章节标签安全区；竖屏另按 `10` §10 换算后复核）
- [ ] 结尾有收束（按钮/结论/勾选），不要停在半句话
- [ ] 全局搜索成片文案，确认没有残留的旧台词

## 参考

- 方法来源：一条 13 分钟教程片拆解 + 一轮完整复刻（80 句台词 / 34 个镜头页 / 3 分 52 秒成片），用户反馈「页面停留太久」后重构为观点页↔解释页节奏。`references/04-shot-design.md` 是那轮返工沉淀出的规则。
- v1.2.0：按用户反馈把「一口气跑到底」改成「先出稿 → 问一次配音方式 → AI 配音先试听确认 → 再做成片」，新增 `references/09-interaction-gates.md`。
- v1.3.0：按用户「开头 15 秒必须足够吸引人、多拆画面 / 炫酷特效 / 更贴合主题的画风」的要求，新增 `references/10-first-15s.md`（黄金窗口强制规范）与 `assets/components/Opening.tech.tsx`（已验证开场参考实现），主干新增铁律第 8 条。来源是一次真实返工：前 8 秒 1 页静止 6 秒被退回，改成 7 页帧级快切 + 常驻科技 HUD。
- v1.4.0：支持**无参考视频、只给主题**开工。阶段 1 改双模式（A 拆解 / B 推导），新增 `references/11-topic-only.md`（最小输入集与默认值、推导式配方卡、主题→章节骨架），两条路汇合到配方卡后阶段 2~7 完全不变；G1 / G2 与「只打断两次」不变，B 模式不新增确认门。
- v1.5.0：新增阶段 4↔5「外部素材检索下载」——代码画不出的画面（真实物件/实拍质感/操作录屏/图标音效）允许 agent 主动上网检索可商用素材，经版权判定与统一画风预处理后落 `public/assets/`，用 `staticFile()` 引用。新增 `references/12-asset-sourcing.md`（渠道优先级、版权红线、画风统一、四条铁律验收）。素材清单随配方卡软交付，**不新增确认门**，G1 / G2 与「只打断两次」不变。
- v1.5.1：**放宽素材准入**——从「没有它画面就假」改为「有它更好就找」，判据由两栏表改三档（A 必用 / B 优先用默认找 / C 仍用代码）；同时钉死版权/画风/元素三关否决与「素材是元素不是背景」，防止放宽后退成一页一图。门、主音轨、四条铁律均不变。
- v1.6.0：新增**讲解型动效库**——从「启序AI-豆包口播导演工具箱」三期 40 条动效提示词提炼出 21 个可复用语义动作（开场钩子/文字强调/过程/操作/数据/对比/收尾七类），补上此前特效库偏重「开场装饰」、缺「讲到什么就演什么」的短板。新增 `references/13-motion-library.md`（每个模式含可复制提示词模板 + Remotion 实现 + 真人转译 + 40 条→模式映射）与 `assets/components/Motion.primitives.tsx`（11 个高频动作的代码原语，纯 Remotion API、确定性、delay 走 `at(i)`）。**真人口播 MG 转译到本 skill 能力边界**：真人出镜改声波头像/前景元素遮挡，历史秒数一律重卡 `timeline`，音效压 0.2~0.4 不盖主音轨。与 `10` 分工：`10` 管开场装饰特效，`13` 管正片语义动作，可叠加。G1/G2、只打断两次、四条铁律均不变。
- v1.7.0：**默认画幅改为横屏 1920×1080 @30fps**（原竖屏 1080×1920 改为用户明确要求时才用）。同步更新 `11` §1 默认值、`05` 横屏安全区、`02` / `scenes.example.json` 模板、`12` 素材尺寸基准与 `10` §10 换算表；`Chrome.tsx` 改为按 `useVideoConfig()` 自动切横/竖屏坐标（横屏采用已实测成片坐标）。G1/G2、只打断两次、四条铁律与动效库均不变。同版补充 `AGENTS.md` 作为唯一通用 Agent 入口：仓库定位为「给 Agent 一个 Git 链接 + 一句需求即可开工」，frontmatter 仅工具自动发现用，正文通用。
- v1.8.0：新增 **`motion-lib/` Agent 通用动效库**——参照 `lemomo-ai/lemo-opuscar` 的组织方式（通用入口 + 逐效果卡 + 索引 + 技术/导演指南 + 自定义目录 + 各 Agent 适配），把 `13-motion-library.md` 的 21 个语义模式与 `10` §4 的 10 个装饰特效落成 **31 张效果卡**（`MOTION.md` + `motion.json` + `demo.tsx`）与一份自包含 `core/MotionKit.tsx`（31 个组件，纯 Remotion API、确定性、delay 走 `at(i)`）。新增 `MOTION-DIRECTOR.md`（选效果/时序/密度）、`MOTION-TECHNIQUE.md`（实现契约与三帧质检）、`MY-MOTIONS.md`（自定义效果存 `~/remotion-my-motions/`）；支持 Claude Code / Cursor / Gemini CLI / GitHub Copilot / WorkBuddy 入口。G1/G2、只打断两次、画面四条铁律、默认横屏均不变。
- v1.9.0：新增 **`style-lib/` Agent 通用画风库**——60 个原创画风按 12 类组织，每个含 `STYLE.md`（色板/字体/材质/镜头/不变量/坑）+ `style.json` + `demo.tsx`，由 `scripts/styles.json` 数据驱动生成；`core/StyleKit.tsx` 用 12 种纯 CSS 底板族把画风真正渲染出来（`<StyleStage slug>`），零新增依赖、确定性、无 `Math.random()`。画风层与 `motion-lib/` 动作层**正交**：一支片选 1 个画风 + 每章 1 个主动作，取色走 `getStyle(slug).palette.accent`，不改 MotionKit 源码。新增 `references/14-style-library.md`（选画风 / 组合 / 质检 / 自定义）、`STYLE-DIRECTOR.md`、`STYLE-TECHNIQUE.md`、`MY-STYLES.md`，并补齐 Claude Code / Cursor / Gemini CLI / GitHub Copilot / WorkBuddy 入口。**G1/G2、只打断两次、画面四条铁律、默认横屏全部不变**；画风仍由 Agent 按主题自行决定，不新增确认门。
- v1.10.0：**把「成片与参考片的差距」映射回 skill**（一次真实返工：V3 对比抖音参考片，切点 21.6→1.49 次/分、运动 35.86→4.51、明暗起伏 59.88→9.84）。新增 `references/15-parity-gate.md`（差距→缺陷→落点映射表 + 三阶段门禁）与 `scripts/visual_parity.py`（ffmpeg 量化验收、FAIL 直接指出该改 skill 哪一层）；`assets/components/ShotEngine.tsx` 补上**镜头层 `camera`**、把默认整页淡入淡出改为**硬切**、回灌首屏 `noFadeIn`；`style-lib/` 新增由色板派生的 **A/B/C 可读性评级 + 色彩能量**（`QUALITY.md`、每张 `STYLE.md` §12、`INDEX.md` 两列、`validate_styles.py` 断言），并给 `render_previews.py` 加 `--scale/--suffix` 以产出 ≥960×540 画中画示例图；`STYLE-DIRECTOR.md` 加可读性/能量硬过滤（大字信息型片禁止 C 级画风）。**G1/G2、只打断两次、默认横屏、四条铁律全部不变，不新增确认门**；新门禁是自动检查。
- 官方 Remotion skill（项目脚手架与 API 速查）：`<skill 根目录同级>/remotion-skills/skills/remotion-create`
