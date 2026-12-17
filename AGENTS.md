# AGENTS.md — 通用 Agent 使用说明

本仓库是一套 **Remotion 口播讲解视频流水线**，供 Agent 读取并执行。把本仓库地址交给 Agent，让它先读本文件与 `SKILL.md`，再按流程做视频即可；任何能读写文件、执行命令的 Agent 都适用。

## 先读什么

1. **`SKILL.md`** —— 主流程：七阶段、两道确认门、画面四条铁律、开头 15 秒规范。它顶部的 YAML 元数据供工具自动发现，Agent 读正文即可。
2. 按任务需要再读 `references/`：

| 需要做什么 | 读哪份 |
|---|---|
| 拆参考视频（有链接/原片） | `01-reference-teardown.md` |
| 只给主题/文章推导配方卡 | `11-topic-only.md` |
| 写口播稿、拆句（**含去 AI 味门禁**） | `02-script-and-lines.md` + `02b-script-deai.md` |
| 配音、真人录音逐字对轴 | `03-audio-timeline.md` |
| 分镜设计 | `04-shot-design.md` |
| **分屏密度按内容定 / 短闪屏 / 转场多样化（v1.13.1）** | `04b-shot-rhythm.md` + `scripts/shot_rhythm_scan.py` |
| 视觉体系与画幅安全区 | `05-visual-system.md` |
| 抽帧质检、渲染 | `06-qc-render.md` |
| **改稿帧缓存：只重渲改动页（v1.15）** | `18-render-cache.md` + `scripts/render_cache.py` |
| 环境依赖与版本红线 | `00-dependencies.md` |
| Windows / 工具平台坑 | `07-gotchas.md` |
| 开头 15 秒黄金窗口 | `10-first-15s.md` |
| 画面四条铁律的判据 | `08-screen-rules.md` |
| G1 / G2 交互门协议 | `09-interaction-gates.md` |
| **素材三通道分流 / 可追溯性门禁（v1.14）** | `12-asset-sourcing.md` + `scripts/asset_sourcing_scan.py` |
| 讲解型动效库（21 个模式） | `13-motion-library.md` |
| **Agent 通用动效库（49 个效果 + 代码）** | `motion-lib/AGENTS.md` → `motion-lib/INDEX.md` → `motion-lib/core/README.md` |
| **画风（60 选 1，整片统一）** | `style-lib/AGENTS.md` → `style-lib/styles/INDEX.md` → `style-lib/core/README.md` |
| **画风可读性 / 色彩能量（选型前先过）** | `style-lib/styles/QUALITY.md` + `style-lib/STYLE-DIRECTOR.md` §2.5 |
| 画风与动效如何组合 / 质检 | `references/14-style-library.md` |
| **参考片与成片差距 → 该改 skill 哪一层 / 量化验收** | `references/15-parity-gate.md` + `scripts/visual_parity.py` |
| **场景 / 构图轮换（每 20 格 ≥8 种、拆掉固定框）** | `references/16-scene-composition.md` + `assets/components/SceneKit.tsx` |
| **质感 / 光照 / 3D（噪点、投影、景深、挤出字、碎片）** | `references/17-material-light.md` + `LightKit.tsx` / `DepthKit.tsx` |
| **观感工艺：材料质感 / 满幅主体 / 禁止几何壁纸（v1.16）** | `references/19-look-craft.md` + `scripts/look_craft_scan.py` |
| **舞台与物件：一句话对应一件东西在动（v1.17）** | `references/20-stage-and-props.md` + `assets/components/PropKit.tsx` + `scripts/stage_prop_scan.py` |
| **音效与镜头零件（v1.18，v1.19 扩充）** | `references/21-sfx-and-shots.md` + `assets/sfx/` + `assets/components/SfxBed.tsx` |
| **按句意查镜头库 / 查库门禁（v1.19）** | `references/22-shot-library.md` + `shot-lib/AGENTS.md` → `shot-lib/index/koubo-fit.md`、`shot-lib/cards/`、`shot-lib/koubo-kit/KouboShots.tsx` + `scripts/check_shot_fit.py` |
| **218 个实录音效（v1.19）** | `references/23-sfx-library.md` + `assets/sfx-library/音效库记录.md` + `scripts/sfx_pick.py` |
| **4 套实战风格工程（v1.19）** | `references/24-style-projects.md` + `assets/style-projects/README.md` → 各套 `STYLE.md` 与 `样片/` |
| **画面配合口播的「为什么」/ 变奏旋钮（v1.19）** | `references/25-picture-and-words.md` + `scripts/check_variety.py` |

## 默认规格

- **画幅**：1920×1080 @30fps 横屏；用户明确要求抖音/小红书竖屏时才改 1080×1920，换算见 `10-first-15s.md` §10。
- **产物**：`voiceover.mp3` + `timeline.json` + Remotion 工程 + MP4。
- **画风**：先查 `style-lib/styles/QUALITY.md` 的 A/B/C 可读性（大字信息型只允许 A/B），再从 `style-lib/styles/INDEX.md` 的 64 个画风里选 **1 个 slug** 写进配方卡；用户未指定则按主题自动定，**不追问**。整片不换皮，开场与正片同画风。另按题材与手上素材自动匹配 `assets/style-projects/` 的 4 套实战风格工程之一，记 `style_project`（`24-style-projects.md`），同样**不追问**。
- **量化基线**：模式 A 阶段 1 必须跑 `scripts/visual_parity.py --reference … --out analysis/parity-baseline.json`；阶段 6 必须跑 `--check`（共 11 项指标，含构图 / 质感 / 深场占比 / 素材覆盖率；清单提供细分字段时追加覆盖率判定），FAIL 不得交付（自动检查，**不是第三道用户确认门**）。
- **场景与质感（v1.11）**：整片 1 个画风 slug，但**场景逐页轮换**（每 20 格 ≥8 种、相邻不同、主体占比 ≥60% 的页 ≥75%）；每页 1 个明暗 preset（≥3 种，`dark`/`black` 占 25~40%）；每屏质感四件套至少 3 项。规范见 `16` / `17`。
- **时间基准**：字幕是唯一基准，所有时间点从 `timeline.json` 查，禁止估秒数。
- **主音轨**：`voiceover.mp3` 唯一；素材音效压 0.2~0.4，不能盖过口播。

## 必须遵守（不可协商）

- **只有两道阻塞门**：G1 交付口播稿并让用户选「自己录 / AI 配音」；G2 交付音轨试听并拿到明确确认。**G2 通过前不得生成任何画面或渲染 MP4**。沉默或「你看着办」不算通过。
- **只打断两次**：画风、特效、切几页、时长、配色等规格用默认值兜底，不额外追问。素材获取随配方卡软交付，**不是第三道门**；`asset_sourcing_scan.py` 是自动检查。
- **画面四条铁律**：进场单位是元素不是整页；主画面只放关键词，完整句子只进字幕条；动画锚点绑台词行索引 `at(i)`；静态元素停留 >3s 必须挂运动。
- **开头 15 秒**：≥6 个镜头页、单页 ≤2.5s、首屏 ≤1.5s、frame 0 就在动；特效确定性，禁用 `Math.random()`；HUD 只在开场、450 帧后必须消失。
- **写稿去 AI 味（自动门禁，v1.12）**：初稿写完按 `02b-script-deai.md` 逐句诊断、重写、双向核查，过完 §7 七条自检卡才许拆句落 `scenes.json`；有用户样稿/真人录音转写时先按 §1 提取声线，样稿优先于通用规则。**不打断用户，不新增确认门**。
- **镜头节奏（铁律 11，自动门禁，v1.13.1）**：**分屏密度不设配额**——一行一页、一句一屏、多句一页、一句多页都合法，由内容、信息密度、参考片节奏与观感决定；用户明确「一行台词一页也不是硬性要求」。合屏只是「反馈闪」时的可选做法，页内只许元素增减 / 渐显，不许整页替换。配方卡写明 `RHYTHM_CUT` / `RHYTHM_FX` 档；`RHYTHM_FX` 档转场**相邻不重复、全片 ≥3 种、禁止全片单一**。阶段 4 镜头表出来就跑 `scripts/shot_rhythm_scan.py --check`（`--require-fx` 按档位），`validateShotRhythm()` 返回空数组才进渲染；门禁只卡连续短页、切点密度与转场单一，**不按台词行数定罪**。规范见 `04b-shot-rhythm.md`。**不打断用户，不新增确认门**。
- **先定版再动画**：新页面先渲静帧看排版，不溢出再上动效，别直接全片渲染试错。
- **改稿帧缓存（铁律 13，v1.15）**：只动画面内容、不改 `timeline.json` 的 `durationInFrames` 与任何 `lines[i].startFrame` 时，用 `scripts/render_cache.py init` 建帧序列缓存，之后 `plan` 看影响范围、`patch --pages N` 只重渲改动页（前后各扩 15 帧覆盖转场）并封装；1444 帧片子改 1 页从约 26min 降到约 4min。**中间增删页 / 改时长 / 换录音导致帧号位移时禁用缓存并删旧缓存**；局部改完仍要全片跑 `visual_parity.py --check`，无门禁豁免。规范见 `18-render-cache.md`。**不打断用户，不新增确认门**。
- **成片对齐（铁律 9）**：镜头表每页标 `camera`、正片默认硬切（`RHYTHM_CUT` 档；用户要过渡时走 `RHYTHM_FX`，见 `04b` §3）、首屏 `noFadeIn`；渲染后跑 `visual_parity.py --check`，任一 FAIL 按 `15-parity-gate.md` §5 **回到 skill 对应层修**，禁止只在工程里手调单片。
- **质感与构图（铁律 10，v1.11）**：整片 1 个画风 slug，但场景逐页轮换（每 20 格 ≥8 种、相邻不同）、单页 2~4s、每屏质感四件套 ≥3 项、每页一个明暗 preset、每页强运镜 + `zoom ≥1.25`；`Chrome` 五件套不得写在 `<Video>` 顶层，背景板型实拍允许铺满。规范见 `16` / `17`。
- **素材三通道按对象分流（铁律 12，v1.14）**：撤销 v1.11「AI 生成全局第一通道」。**真实存在的具体物件→联网检索**（官方源 / Openverse，禁止生成伪造）、**虚构氛围/场景→AI 生成**、**精确可控的数字文字 UI→代码/本地渲染**；三者可叠加，文字与 logo 排列一律 Remotion 渲染。配方卡写 `asset_strategy`（题材 / 外部目标 / 理由），镜头表每页标 `asset_role`，清单每条标 `source_kind` + 可追溯 `source` / `license`（生成图附完整 `prompt`）。阶段 4↔5 跑 `scripts/asset_sourcing_scan.py --manifest analysis/素材清单.json --root remotion-project --check`，HARD 只管可追溯性、配额给 WARN；阶段 6 `external_asset_coverage` ≥0.05（本地渲染预览不能冒充外部素材）。规范见 `12` §0.1 / §3.4 / §9。**不打断用户，不新增确认门**。
- **可读性硬门槛**：主标题实字、字号 ≥ `QUALITY.md` 的 `minTitlePx`；画中画示例图 ≥960×540，不放大 480×270 缩略图。
- **两层正交**：`style-lib/` 管「整片长什么样」（色板/字体/底板/材料质感），`motion-lib/` 管「元素怎么动」（触发词/`at(i)`）。一支片 1 个画风 + 每章 1 个主动作；取色用 `getStyle(slug).palette.accent`，入场质感用 `feelOf(token.motion.easing, token.motion.feel)` + `enterStyle`，**不改 MotionKit 源码，场景页也不要调用 `popStyle`**。
- **观感工艺（v1.16）**：主动作放 `StyleHero`（宽 ≥55%），`StyleCard` 只做证据条；常驻底板禁止圆+三角+方；遮住标题仍要认得出画风。阶段 5 跑 `scripts/look_craft_scan.py --src <工程>/src --check`，HARD 不得进渲染。规范见 `references/19-look-craft.md`。**不打断用户，不新增确认门**。
- **舞台与物件（v1.17）**：配方卡除 `style` 外还要有 `stage`。正文是物件随这句话改变状态，不是居中大字。阶段 5 再跑 `scripts/stage_prop_scan.py --src <工程>/src --check`。规范见 `references/20-stage-and-props.md`。**不打断用户，不新增确认门**。
- **真实素材库（铁律 13，v1.19）**：阶段 4 对照表每句按 `shot-lib/index/koubo-fit.md` 查镜头库，三选一（口播版组件 / 照卡现做 / 不用并点名查过哪个），跑 `scripts/check_shot_fit.py --check` 才许做画面；镜头表每页补 `shot` 列。`sfx` 优先 `assets/sfx-library/` 的 218 个实录，**开始播放帧 = 画面帧 − 对齐点 × fps**，`scripts/sfx_pick.py --check` 校验清单引用；12 个合成音只作兜底。许可红线：Sonniss 音效可作成片素材，**不得原样单独出售、不得用于训练或开发 AI 模型**（`23-sfx-library.md` §5）。对照表另加「旋钮 / 高点」两栏，跑 `scripts/check_variety.py`；硬指标背后的理由见 `25-picture-and-words.md`。**全部自动检查与自动选型，不打断用户，不新增确认门**。

## 可直接用的工具与资产

- `scripts/check_env.py`：环境体检（只读，输出缺失项安装命令）
- `scripts/script_deai_scan.py`：**口播稿去 AI 味客观扫描**（v1.12）——`--script` 读纯文本稿 / `--scenes` 读 `scenes.json`，`--check` 时 10 项 HARD 任一命中退出码 1；另报数字锚点、英文专名、语气词密度。只查形式，语义层按 `02b` §3/§4 通读
- `scripts/visual_parity.py`：**成片量化对齐门禁**——ffmpeg 标准库实现，建基线 / 两片对比 / `--check`（FAIL 退出码 1，并指出该改 skill 哪一层）
- `scripts/shot_rhythm_scan.py`：**镜头节奏静态门禁（v1.13.1）**——阶段 4 不用等渲染，扫 `src/scenes/Scenes.tsx` 的 `fx(...)` / 手写对象；`--scenes` 按句末标点还原语义句（**只给 WARN 补上下文**），`--timeline` 算页长与 `cuts_per_min`，`--shots` 接显式镜头表；`--check` 命中 HARD（正片短页簇 / 相邻转场重复 / 种类不足 / 全片单一 / 纯硬切但声明要过渡）退出码 1；同句多屏、密度偏高只给 WARN；`--selftest` 自检算法。规范见 `04b` §4
- `scripts/asset_sourcing_scan.py`：**素材可追溯性与题材配额门禁（v1.14）**——阶段 4↔5 读 `analysis/素材清单.json`；校验 `source_kind` / `source` / `license` / `file` / `prompt`（HARD 只管可追溯性）、统计 code / rendered / external 三类覆盖率、按 `topic_type` 给配额 WARN；`--root` 校验落地文件存在，`--check` 命中 HARD 退出码 1，`--selftest` 自检；旧清单只给迁移 WARN 不判死。规范见 `12` §0.1 / §3.3 / §9
- `scripts/look_craft_scan.py`：**观感工艺静态扫描（v1.16）**——阶段 5 扫场景源码，HARD 为角落几何壁纸、画风页使用 `popStyle`、`StyleCard` 当主体；`--check` 命中退出码 1，`--selftest` 自检。规范见 `19-look-craft.md`
- `scripts/stage_prop_scan.py`：**舞台物件静态扫描（v1.17）**——阶段 5 扫场景源码，HARD 为没有物件、连续 3 页纯字、纯字页超过 20%；`--check` 命中退出码 1，`--selftest` 自检。规范见 `20-stage-and-props.md`
- `scripts/check_shot_fit.py`：**镜头库查库门禁（v1.19）**——阶段 4 扫对照表「镜头库」栏，HARD 判空格 / 没点名查过 / 无口播版却没写「照卡现做」，并列出开做前必须读的卡；`--check` / `--selftest`。**删掉了原素材脚本的「用户确认」要求，不新增确认门**。规范见 `22-shot-library.md`
- `scripts/check_variety.py`：**变奏与高点检查（v1.19）**——扫对照表「旋钮 / 高点」两栏，报没拧的拍、连续三拍只拧同一旋钮、高点没写「★ 现做」；只判流程不判审美；`--selftest`。规范见 `25-picture-and-words.md`
- `scripts/sfx_pick.py`：**音效检索与清单校验（v1.19）**——按「还能当什么用 / 描述 / 分类 / 材质」或 `--kind` 22 类用途检索 218 个实录，输出对齐点 / 响度 / 许可；`--check` 校验清单引用都在库内；`--list` / `--selftest`。规范见 `23-sfx-library.md`
- `scripts/sfx_library.py` / `_ff.py` / `sfx_mix.py` / `sfx_cue_page.py`：**音效库工具（v1.19）**——`build` 重测量并重建 `音效库记录.json/.md`、`usage` 汇总片子清单回库、按清单混音、生成逐条试听页（随 G2 交付）；`usage` / 试听页零额外依赖，`build` / `sfx_mix.py` 需 `numpy` + ffmpeg（numpy 延迟导入，缺它不影响回库）
- `scripts/render_cache.py`：**帧缓存渲染器（v1.15）**——`init` 全片渲图片序列 / `plan` 只看改动页的影响范围与耗时估算 / `patch --pages` 只渲改动页+前后转场并覆盖帧 / `pack` 从序列+音轨封装 MP4；0-based 页号支持 `3-5` 范围；ffmpeg 手动混流 `voiceover.mp3`、帧号连续性检查、`--selftest`。规范见 `18-render-cache.md`
- `scripts/make_audio.py` / `align_real_voice.py` / `build_timeline.py`：AI 配音、真人录音逐字对轴、时间轴生成
- `scripts/capture_douyin.js`：无头 Chrome + CDP 截获抖音媒体流（模式 A 用）
- `assets/components/`：`Chrome.tsx`（章标/头像/字幕/帧号/进度条，**仅作 slots，不再全局常驻**）、`ShotEngine.tsx`（**v1.13** 强运镜 + `scene/light/chrome/asset` 透传 + 7 种转场 + `TransitionCover` + `transitionTone`，导出 `pickTransition()` / `validateShotRhythm()`）、`Opening.tech.tsx`（已验证横屏开场）、`Motion.primitives.tsx`（旧版原语）
- `assets/components/LightKit.tsx` + `DepthKit.tsx` + `SceneKit.tsx`（**v1.11 三件套**）：光照质感 / 3D 效果 / 10 种构图与 `makeSceneShots()`；阶段 5 与 `ShotEngine.tsx` 一起拷进 `src/components/`
- `assets/templates/Video.example.tsx`：**v1.11 已重写**——Chrome 五件套走 `SceneSlotsProvider` 按场景显隐、去掉整页 `sceneOpacity` 淡入、底色改由 `LightStage` 接管，直接照抄即可
- `assets/templates/`：`Video.tsx` / `Root.tsx` / `scenes.json` 模板
- `motion-lib/`：**Agent 通用动效库（49 个效果）**——`AGENTS.md` 通用入口、`INDEX.md` 按触发词检索、每个效果一张卡 + demo；`core/MotionKit.tsx` 是首选代码源，`MOTION-DIRECTOR.md` 选效果、`MOTION-TECHNIQUE.md` 质检、`MY-MOTIONS.md` 自定义效果。脱离本流水线也能单独用
- `style-lib/`：**Agent 通用画风库（64 个画风 / 12 类）**——`AGENTS.md` 通用入口、`styles/INDEX.md` 按主题与触发词选、每个画风一张 `STYLE.md` + `style.json` + `demo.tsx`；`core/StyleKit.tsx` 是唯一渲染代码源（12 种底板族、纯 CSS、零新增依赖）。`STYLE-DIRECTOR.md` 选画风、`STYLE-TECHNIQUE.md` 质检、`MY-STYLES.md` 自定义画风。与动效库正交
- `shot-lib/`：**口播镜头库（v1.19，20 镜头卡 + 4 镜头组 + 32 TSX 参考实现 + 8 口播版组件）**——`index/koubo-fit.md` 按句子类型查、`index/library-own.json` 机器索引、`index/thumbs/` 缩略图；`cards/` 每张卡有动效核心 / 参数表 / 怎么换内容 / 声音 / 已知坑；`demos/` 可直接改的 Remotion 代码；`kit/` 共用零件；`koubo-kit/KouboShots.tsx` 是已改好放进舞台就能用的口播版。规范见 `22-shot-library.md`
- `assets/sfx-library/`：**218 个实录音效（v1.19）**——`音效库记录.json/.md` 逐条量过时长 / 起音 / 最响处 / 响度 / 峰值 / 对齐点 / 许可，按「还能当什么用」检索；`试听.html` 逐条试听页；`Sonniss-GDC-License.pdf` 许可原文。规范见 `23-sfx-library.md`
- `assets/style-projects/`：**4 套实战风格工程（v1.19）**——笔记本 / 操作台（横屏）、书桌 / 简历（竖屏），每套 `STYLE.md`（逐场《好在哪》/ 值 / 招牌动作 / 锁死的和要拧的 / 红线 / 用过的片子）+ `values.ts` + `样片/` 关键帧；书桌含 OFL 字体。规范见 `24-style-projects.md`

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
