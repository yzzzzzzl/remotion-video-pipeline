# AGENTS.md — 通用 Agent 使用说明

本仓库是一套 **Remotion 口播讲解视频流水线**，供 Agent 读取并执行。把本仓库地址交给 Agent，让它先读本文件与 `SKILL.md`，再按流程做视频即可；任何能读写文件、执行命令的 Agent 都适用。

## 先读什么

1. **`SKILL.md`** —— 主流程：七阶段、两道确认门、画面四条铁律、开头 15 秒规范。它顶部的 YAML 元数据供工具自动发现，Agent 读正文即可。
2. 按任务需要再读 `references/`：

| 需要做什么 | 读哪份 |
|---|---|
| 拆参考视频（有链接/原片） | `01-reference-teardown.md` |
| 只给主题/文章推导配方卡 | `11-topic-only.md` |
| 写口播稿、拆句 | `02-script-and-lines.md` |
| 配音、真人录音逐字对轴 | `03-audio-timeline.md` |
| 分镜设计 | `04-shot-design.md` |
| 视觉体系与画幅安全区 | `05-visual-system.md` |
| 抽帧质检、渲染 | `06-qc-render.md` |
| 环境依赖与版本红线 | `00-dependencies.md` |
| Windows / 工具平台坑 | `07-gotchas.md` |
| 开头 15 秒黄金窗口 | `10-first-15s.md` |
| 画面四条铁律的判据 | `08-screen-rules.md` |
| G1 / G2 交互门协议 | `09-interaction-gates.md` |
| 外部素材检索与版权 | `12-asset-sourcing.md` |
| 讲解型动效库（21 个模式） | `13-motion-library.md` |
| **Agent 通用动效库（31 个效果 + 代码）** | `motion-lib/AGENTS.md` → `motion-lib/INDEX.md` → `motion-lib/core/README.md` |
| **画风（60 选 1，整片统一）** | `style-lib/AGENTS.md` → `style-lib/styles/INDEX.md` → `style-lib/core/README.md` |
| **画风可读性 / 色彩能量（选型前先过）** | `style-lib/styles/QUALITY.md` + `style-lib/STYLE-DIRECTOR.md` §2.5 |
| 画风与动效如何组合 / 质检 | `references/14-style-library.md` |
| **参考片与成片差距 → 该改 skill 哪一层 / 量化验收** | `references/15-parity-gate.md` + `scripts/visual_parity.py` |

## 默认规格

- **画幅**：1920×1080 @30fps 横屏；用户明确要求抖音/小红书竖屏时才改 1080×1920，换算见 `10-first-15s.md` §10。
- **产物**：`voiceover.mp3` + `timeline.json` + Remotion 工程 + MP4。
- **画风**：先查 `style-lib/styles/QUALITY.md` 的 A/B/C 可读性（大字信息型只允许 A/B），再从 `style-lib/styles/INDEX.md` 的 60 个画风里选 **1 个 slug** 写进配方卡；用户未指定则按主题自动定，**不追问**。整片不换皮，开场与正片同画风。
- **量化基线**：模式 A 阶段 1 必须跑 `scripts/visual_parity.py --reference … --out analysis/parity-baseline.json`；阶段 6 必须跑 `--check`，FAIL 不得交付（自动检查，**不是第三道用户确认门**）。
- **时间基准**：字幕是唯一基准，所有时间点从 `timeline.json` 查，禁止估秒数。
- **主音轨**：`voiceover.mp3` 唯一；素材音效压 0.2~0.4，不能盖过口播。

## 必须遵守（不可协商）

- **只有两道阻塞门**：G1 交付口播稿并让用户选「自己录 / AI 配音」；G2 交付音轨试听并拿到明确确认。**G2 通过前不得生成任何画面或渲染 MP4**。沉默或「你看着办」不算通过。
- **只打断两次**：画风、特效、切几页、时长、配色等规格用默认值兜底，不额外追问。素材检索随配方卡软交付，**不是第三道门**。
- **画面四条铁律**：进场单位是元素不是整页；主画面只放关键词，完整句子只进字幕条；动画锚点绑台词行索引 `at(i)`；静态元素停留 >3s 必须挂运动。
- **开头 15 秒**：≥6 个镜头页、单页 ≤2.5s、首屏 ≤1.5s、frame 0 就在动；特效确定性，禁用 `Math.random()`；HUD 只在开场、450 帧后必须消失。
- **先定版再动画**：新页面先渲静帧看排版，不溢出再上动效，别直接全片渲染试错。
- **成片对齐（铁律 9）**：镜头表每页标 `camera`、正片默认硬切、首屏 `noFadeIn`；渲染后跑 `visual_parity.py --check`，任一 FAIL 按 `15-parity-gate.md` §5 **回到 skill 对应层修**，禁止只在工程里手调单片。
- **可读性硬门槛**：主标题实字、字号 ≥ `QUALITY.md` 的 `minTitlePx`；画中画示例图 ≥960×540，不放大 480×270 缩略图。
- **两层正交**：`style-lib/` 管「整片长什么样」（色板/字体/底板），`motion-lib/` 管「元素怎么动」（触发词/`at(i)`）。一支片 1 个画风 + 每章 1 个主动作；取色用 `getStyle(slug).palette.accent` 传给动效组件，**不改 MotionKit 源码**。

## 可直接用的工具与资产

- `scripts/check_env.py`：环境体检（只读，输出缺失项安装命令）
- `scripts/visual_parity.py`：**成片量化对齐门禁**——ffmpeg 标准库实现，建基线 / 两片对比 / `--check`（FAIL 退出码 1，并指出该改 skill 哪一层）
- `scripts/make_audio.py` / `align_real_voice.py` / `build_timeline.py`：AI 配音、真人录音逐字对轴、时间轴生成
- `scripts/capture_douyin.js`：无头 Chrome + CDP 截获抖音媒体流（模式 A 用）
- `assets/components/`：`Chrome.tsx`（画幅自适应底座）、`ShotEngine.tsx`（镜头页引擎，v1.10 含 `camera` 镜头动作 / 默认硬切 / `noFadeIn`）、`Opening.tech.tsx`（已验证横屏开场）、`Motion.primitives.tsx`（旧版讲解型动效原语）
- `assets/templates/`：`Video.tsx` / `Root.tsx` / `scenes.json` 模板
- `motion-lib/`：**Agent 通用动效库（31 个效果）**——`AGENTS.md` 通用入口、`INDEX.md` 按触发词检索、每个效果一张卡 + demo；`core/MotionKit.tsx` 是首选代码源，`MOTION-DIRECTOR.md` 选效果、`MOTION-TECHNIQUE.md` 质检、`MY-MOTIONS.md` 自定义效果。脱离本流水线也能单独用
- `style-lib/`：**Agent 通用画风库（60 个画风 / 12 类）**——`AGENTS.md` 通用入口、`styles/INDEX.md` 按主题与触发词选、每个画风一张 `STYLE.md` + `style.json` + `demo.tsx`；`core/StyleKit.tsx` 是唯一渲染代码源（12 种底板族、纯 CSS、零新增依赖）。`STYLE-DIRECTOR.md` 选画风、`STYLE-TECHNIQUE.md` 质检、`MY-STYLES.md` 自定义画风。与动效库正交

## 工作目录约定

```text
<workdir>/
├── source/            原片、用户录音（只给主题时可为空）
├── frames/            参考片抽帧（只给主题时可为空）
├── analysis/          口播稿各版本 + 配方卡
├── output/            成片 MP4（文件名带版本后缀）
└── remotion-project/
    ├── data/scenes.json
    ├── data/timeline.json
    ├── public/voiceover.mp3
    ├── public/assets/
    └── src/
```

完整结构说明见 `SKILL.md`「工程结构」。

## 开始工作

收到视频需求后，按上面的「先读什么」加载规范，进入 `SKILL.md` 的七阶段流程。规格用默认值兜底；只在 G1（选配音方式）与 G2（试听确认）停下等用户答复，其余环节不要追问。
