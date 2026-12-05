# remotion-video-pipeline

一套供 **Agent 直接使用**的 Remotion 口播讲解视频流水线：把主题、文章、要点或参考视频，变成带逐字字幕、分镜动画、配音和成片 MP4 的完整流程。

用法很简单：**把本仓库地址交给 Agent，再告诉它要做什么视频**。它下载后会读仓库里的 `AGENTS.md` 和 `SKILL.md`，按规范自行完成，只在两处停下问你。

## 给 Agent 的一句话

复制下面这段，把【】里的内容换成你的需求：

```text
请从 https://github.com/yzzzzzzl/remotion-video-pipeline 下载/克隆这个 skill，先读 AGENTS.md 和 SKILL.md，然后按流程做一条【主题/要求】的讲解视频。默认横屏 1920×1080 @30fps；只在 G1（选配音方式）和 G2（试听确认）停下问我，其他规格你自己定。
```

例子：

```text
请从 https://github.com/yzzzzzzl/remotion-video-pipeline 下载/克隆这个 skill，先读 AGENTS.md 和 SKILL.md，然后做一条介绍「AI 剪辑六步法」的横屏讲解视频，口播要有具体工具名。只在选配音方式和试听音轨时问我。
```

## 它能做什么

- **两种起步方式**：给参考视频链接/本地原片做拆解；或只给主题、文章、要点直接推导配方卡。
- **口播稿去 AI 味门禁（v1.12）**：阶段 2 写完初稿强制过 `references/02b-script-deai.md` 再拆句。声线基准（有用户样稿/真人录音转写时按样稿走）、信息守恒等三条硬约束、A/B/C 三组特征清单、诊断→重写→双向核查三步流、与本流水线六条冲突裁决（「第一/第二」并列结构是画面锚点，不许当 AI 味删掉）、反面清单、七条自检卡。另附标准库脚本 `scripts/script_deai_scan.py`（10 项 HARD / 5 类 WARN + 数字锚点守恒核对，`--check` 命中即退出码 1）。**只查文字，不新增用户确认门**，G1 / G2 仍是仅有的两次打断。
- **镜头节奏门禁（v1.13.1）**：分屏数量由内容、信息密度、参考片节奏与观感决定，**一行一页与一句一屏都不是硬性要求**；合屏只是「反馈闪」时的可选做法。门禁只卡短页簇、切点密度与用户明确禁止的全片单一转场；用户要求「不要硬切」时走 `RHYTHM_FX` 档，转场相邻不重复、全片 ≥3 种。`ShotEngine` 提供 7 种转场与 `pickTransition()` / `validateShotRhythm()`，阶段 4 跑 `scripts/shot_rhythm_scan.py --check` 不用等渲染。规范见 `references/04b-shot-rhythm.md`。
- **音画对轴**：原创口播稿 → 拆句 → AI 配音或真人录音 → 逐字时间戳对齐 → `timeline.json`。
- **不无聊的画面**：开头 15 秒帧级快切，正片观点页 ↔ 解释页交替，每页只放关键词。
- **素材三通道按对象分流（v1.14）**：真实存在的具体物件→联网检索（含 Openverse API / curl 模板）、虚构氛围/场景→AI 生成、精确可控的数字文字 UI→代码/本地渲染；三者可叠加，文字一律由 Remotion 渲染。阶段 4↔5 新增 `scripts/asset_sourcing_scan.py` 校验可追溯性与题材配额，成片门禁拆出 `external_asset_coverage`，本地渲染预览不再能冒充外部素材。规范见 `references/12-asset-sourcing.md`。
- **讲解型动效库**：21 个语义动作模式 + 可复用 Remotion 组件原语，做到「讲到什么就演什么」。
- **Agent 通用动效库 `motion-lib/`**：49 个效果卡（中英文触发词可查）+ 一份自包含 `MotionKit.tsx`，Claude Code / Cursor / Gemini CLI / GitHub Copilot / WorkBuddy 都能直接用，也能脱离本流水线单独用。
- **60 种整片画风 `style-lib/`**：12 类各 5 个，从深色科技发布到中国水墨、黑板粉笔、工程蓝图、像素 RPG；`StyleStage` 一个组件换皮，色板/字体/底板/材质全跟着变。与 49 个动效正交组合，一支片选 1 个画风 + 每章 1 个主动作。另附 A/B/C 可读性与色彩能量评级，防止「字看不清 / 整片偏灰」。
- **成片量化对齐门禁**：`scripts/visual_parity.py` 量切点密度 / 运动量 / 明暗起伏 / 色彩能量 / 最长静止段，与参考片基线对照；FAIL 会直接指出该改 skill 的哪一层，而不是只调这一条片子。规则见 `references/15-parity-gate.md`。
- **镜头层动作**：`ShotEngine` 的 `camera`（推 / 拉 / 摇 / 视差 / 手持）+ 两档转场（`RHYTHM_CUT` 默认硬切 / `RHYTHM_FX` 7 种特效揭示）+ 首屏 `noFadeIn`，补上「元素在动但机位不动」这个老缺口。
- **`LightKit` 质感与光照（v1.11.1）**：7 种明暗 preset、主光/补光/轮廓光、预生成贴图颗粒（`assets/media/noise.png` 拷到工程 `public/assets/`，不用逐帧重算的 `feTurbulence`）、三层软投影、辉光、景深散景、斜向窗光、暗角、调色——补上「CSS 平涂没有光照模型」这个洞。
- **`DepthKit` 3D 效果（v1.11）**：漂浮 3D 屏幕卡片与斜向卡片墙、粒子柱状图、机械翻牌、3D 挤出立体字、碎片化炸开、透视网格，纯 CSS 3D、零新增依赖、确定性无随机数。
- **`SceneKit` 十种构图（v1.11）**：满屏实拍 / 居中立体字 / 三卡横排 / 斜向卡片墙 / 黑底终端 / 纯黑碎片墙 / 数字冲击 / 透视网格 / 画中画 / 极简收束；`makeSceneShots()` 一行生成镜头表，`SceneChrome` 按场景卸掉固定框。**画风统一 ≠ 构图统一**。
- **镜头级强运镜（v1.11）**：`dolly-in` / `crash-zoom` / `orbit` / `whip` / `shatter-out` + `zoom`，替掉肉眼看不见的 1.0→1.06 缓推。
- **图像资产三通道按对象分流（v1.14）**：撤销 v1.11「AI 生成全局第一通道」——真实存在的具体物件走联网检索、虚构氛围/场景走 AI 生成、精确可控的数字文字 UI 走代码/本地渲染；三者可叠加，`fullbleed` / 画中画允许铺满实拍背景板。含提示词模板、Openverse API / curl 检索模板、素材策略与 `asset_role` 字段。
- **门禁覆盖新维度（v1.11 + v1.14）**：`visual_parity.py` 追加 `composition` / `texture` / `dark_ratio` / `lum_switches` / `asset_coverage`，全片平涂再也混不过 `--check`；v1.14 再拆出 `external_asset_coverage`（下限 0.05）与 `rendered_preview_coverage`（只报告），本地渲染预览不再能冒充外部素材，`asset_sourcing_scan.py` 在阶段 4↔5 校验来源 URL / 授权 / AI 提示词。
- **质检与渲染**：先静帧检查排版，再抽帧验动效，渲染后过量化和可读性门禁，最后交付 MP4。

## Agent 从哪里开始

1. 下载/克隆本仓库到工作目录。
2. 读 `AGENTS.md`：通用执行规则、默认规格、两道门、四条铁律。
3. 读 `SKILL.md`：七阶段主流程 + 两个可选模块（R0 选题调研 / 阶段 8 投稿）；按任务需要查 `references/`。
4. 用 `scripts/` 做环境体检、配音、逐字对轴；从 `assets/` 拷贝组件与模板。
5. 在 G1（选配音方式）与 G2（试听确认音轨）两次停下等用户明确答复，其余环节不停。
6. 成片输出到 `<工作目录>/output/`。

如果 Agent 没有自动读取，就在需求里明确加一句「先读 `AGENTS.md`」。

## 交付物与默认规格

- **产物**：`voiceover.mp3` + `timeline.json` + Remotion 工程 + MP4
- **画幅**：默认 1920×1080 @30fps 横屏；用户明确要求抖音/小红书竖屏时才改 1080×1920（换算见 `references/10-first-15s.md` §10）
- **时间基准**：字幕是唯一基准，所有时间点查 `timeline.json`，不估秒数
- **主音轨**：`voiceover.mp3` 唯一，素材音效压 0.2~0.4
- **阻塞门**：只有 G1 与 G2；素材获取随配方卡软交付，`asset_sourcing_scan.py` 是自动检查，不是第三道门
- **可选模块（v1.16）**：用户主动要求时才跑抖音选题调研 / 对标拆解 / 投稿；任务级交互不算流水线门，默认仍只交付本地 MP4
- **画风**：从 `style-lib/` 的 60 个里选 1 个写进配方卡，整片统一；用户未指定就按主题自动定，**不新增确认门**
- **画面四条铁律**：元素进场而非整页、主画面只放关键词、动画绑台词锚点、静态画面挂运动

## 目录结构

```text
remotion-video-pipeline/
├── AGENTS.md                    唯一通用入口：Agent 先读这份
├── SKILL.md                     主流程：七阶段、两道门、四条铁律 + R0/阶段8 两个可选模块
├── README.md                    本说明
├── references/                  各阶段详细规范（00~19 + 02b 口播稿去 AI 味门禁 + 04b 镜头节奏；15 量化门禁 / 16 场景构图 / 17 材质光照 / 18 渲染缓存 / 19 抖音 CLI 可选模块）
├── scripts/                     环境体检、配音、对轴、时间轴生成、抖音流截获、visual_parity.py（11 项 + 2 细分覆盖率）、script_deai_scan.py（口播稿去 AI 味）、shot_rhythm_scan.py（镜头节奏）、asset_sourcing_scan.py（素材可追溯性与题材配额）、render_cache.py（帧缓存局部重渲）、douyin_cli.py（选题/拆解/可选投稿封装）
├── motion-lib/                  Agent 通用动效库（49 个效果，可单独使用）
│   ├── AGENTS.md                通用入口；INDEX.md 效果索引
│   ├── MOTION-DIRECTOR.md / MOTION-TECHNIQUE.md / MY-MOTIONS.md
│   ├── core/MotionKit.tsx       31 个自包含组件的唯一代码源
│   ├── effects/<slug>/          MOTION.md + motion.json + demo.tsx
│   └── plugin/ .cursor/ .github/ 各 Agent 的自动发现入口
├── style-lib/                  Agent 通用画风库（64 个画风，可单独使用）
│   ├── AGENTS.md                通用入口；styles/INDEX.md 画风索引
│   ├── STYLE-DIRECTOR.md / STYLE-TECHNIQUE.md / MY-STYLES.md
│   ├── core/StyleKit.tsx       12 种底板族的唯一渲染代码源
│   ├── core/style-tokens.ts    脚本生成的 60 份 token
│   ├── styles/<slug>/          STYLE.md + style.json + demo.tsx + preview.jpg
│   ├── styles/QUALITY.md       64 个画风的可读性 A/B/C 与色彩能量总表
│   └── plugin/ .cursor/ .github/ 各 Agent 的自动发现入口
└── assets/
    ├── components/              可复用 Remotion 组件：
    │                            Chrome / ShotEngine / Opening / Motion.primitives
    │                            + LightKit（光照质感）/ DepthKit（3D 效果）/ SceneKit（10 种构图）
    └── templates/               Video / Root / scenes.json 模板（Video 已按 v1.11 重写）
```

## 版本

当前版本：**v1.16.0**（质感能力 + 去 AI 味门禁 + 转场多样化 + 素材三通道门禁 + 帧缓存局部重渲 + 抖音 CLI 选题/拆解/可选投稿）。

v1.16 接的是「官方抖音 CLI 怎么用进做片流程」：用户追问抖音 CLI 有什么用、能不能接入 skill、对标拆解和选题怎么做、交互怎么设计。新增 `references/19-douyin-cli.md` 与 `scripts/douyin_cli.py`——R0 选题调研搜公开视频并出 Top 3 报告，CLI 增强拆解拿官方逐字稿与评论补进配方卡，阶段 8 投稿走 `plan → --dry-run → --confirm <哈希> --yes`。**关键裁决**：R0 和投稿都是用户主动发起的任务级交互，不计入「只打断两次」；G1/G2 仍是仅有的两道阻塞门。CLI 没有播放量/完播率，也不下载原片，抽帧与量化门禁照跑；投稿默认不发，拿到明确指令才写。`check_env.py --with-douyin` 可选体检，缺失只报 WARN。

v1.15 修的是「改一处要整片重渲」：用户连续追问后发现只是时间轴没动、画面内容变了也要等 26 分钟。新增 `references/18-render-cache.md` 与 `scripts/render_cache.py`——首次把全片渲成图片序列缓存，之后 `plan` 看影响范围、`patch --pages N` 只重渲改动页与前后各 15 帧转场覆盖、`pack` 从序列手动混流音轨封装。**只动画面不改时间轴**时改 1 页从约 26 分钟降到约 4 分钟；中间增删页/改时长/换录音导致帧号位移时禁用缓存，且局部改完仍要全片跑量化门禁，无豁免。G1/G2、只打断两次、默认横屏、四条铁律全部不变，**不新增确认门**。

v1.14 修的是「素材能力写了却没用过」：用户指出「skill 不是可以联网搜素材吗，怎么感觉没用过」。诊断：v1.11 把 AI 生成写成全局第一通道，检索降级兜底；`scripts/` 里没有任何检索脚本，清单 `source` 无 URL / 提示词也无人校验；`asset_coverage` 只读 `covered_shots` 两个数，两支实测片子的覆盖率全靠本地渲染的画风预览与官方 logo CDN 直取撑起，一次图库检索都没走过。落地：`12-asset-sourcing.md` 重写为按对象分流的决策树（具体物件→联网检索 / 虚构氛围→AI 生成 / 精确可控→代码），新增素材策略、`asset_role`、`source_kind`、Openverse API + curl 可复制模板；新增 `scripts/asset_sourcing_scan.py` 校验可追溯性（HARD）与题材配额（WARN）；`visual_parity.py` 拆出 `external_asset_coverage`（下限 0.05）与 `rendered_preview_coverage`（只报告），旧清单缺细分字段时判定完全向后兼容。**不是每片必搜**：纯抽象题材写 C 档理由即可，配额是 WARN。**G1/G2、只打断两次、默认横屏、四条铁律、阶段 6 原有 11 项判定全部不变，不新增确认门**。

v1.13 修的是「一直闪」和「转场全片一个样」：稿子按行拆是为了音画对轴，那次镜头表照行数切出的页只有约 1.8 秒，每个切点再叠 15 帧帘幕；而 `cuts_per_min` 只有下限，这种短页闪烁一直混得过量化门禁。本次新增 `references/04b-shot-rhythm.md`（观感判据、可选合屏模式、两档转场裁决）与 `scripts/shot_rhythm_scan.py`（阶段 4 静态门禁），把 `ShotEngine` 的 7 种特效转场回灌进 skill 模板并补 `pickTransition()` / `validateShotRhythm()`。实测一支介绍片合并两处碎屏后切镜 26→23 次、量化门禁 11 项全 PASS、节奏门禁 PASS（5 种转场）。

v1.13.1 修正了 v1.13 的过度泛化：用户明确「一行台词一页也不是硬性要求」，于是撤销「一句一屏 / 禁止按行拆页」硬配额，分屏数量交回内容与观感决定；门禁改为只卡短页簇、切点密度软上限与转场单一，`fragmented_sentence` 降为中性 WARN。**「不要硬切」「转场不要全部一种」两条硬要求未放宽**。G1 / G2、只打断两次、默认横屏、四条铁律均不变，**不新增确认门**。

v1.11 修的是「平、静、白」：v1.10 把规则写进了文档，但真正渲染的 `Chrome.tsx` / `StyleKit.tsx` 仍是纯 CSS 平涂 + 全局固定框，且 `12` 的「元素关」把满屏实拍也否决了，于是成片全程只有文字和细线。本次新增 `LightKit` / `DepthKit` / `SceneKit` 三个**代码资产**、`ShotEngine` 强运镜、重写 `Video.example.tsx` 解绑固定框、拆掉互相矛盾的规则，并把构图多样性 / 高频质感 / 明暗段落 / 素材覆盖率写进量化门禁。G1 / G2、只打断两次、默认横屏、四条铁律均不变，**不新增确认门**。

完整变更记录见 `SKILL.md` 末尾「参考」章节，设计规范见 `references/16-scene-composition.md` 与 `17-material-light.md`。
