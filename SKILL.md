---
name: remotion-video-pipeline
description: 用 Remotion 做「口播讲解型」动画短视频的完整流水线：参考视频拆解（或只给主题直接推导）→ 原创口播稿 → 配音与逐字对轴 → 观点页/解释页交替的分镜动画 → 渲染成片。支持无参考视频、只给主题开工。含开头 15 秒黄金窗口强制规范（帧级快切 + 确定性特效 + 64 种整片画风）、成片与参考片的量化对齐门禁（切点密度/运动量/明暗起伏/色彩能量）、镜头层动作与画风可读性评级、两道必须停顿的用户确认门（选配音方式、审听音频后才做成片）。当用户要做横屏（默认）/竖屏（按需覆盖）讲解视频、知识动画、参考某条视频复刻同款风格、把一篇文章或口播稿变成带字幕和动画的 MP4、或要修改已做好的 Remotion 口播视频（删句、换录音、调节奏、重做开场）时使用。支持 64 种画风与 49 个动效组件正交组合。v1.11 起补齐「实拍质感 + 3D 渲染 + 平面排版」混合能力：LightKit 光照/噪点/投影/景深、DepthKit 漂浮 3D 卡片/粒子柱图/机械翻牌/挤出立体字/碎片炸开、SceneKit 10 种逐页轮换构图、ShotEngine 镜头级强运镜，并把构图多样性与高频质感纳入成片量化门禁。v1.12 起口播稿写完强制过去 AI 味门禁（声线基准、逐句特征诊断、双向核查、确定性扫描脚本），专治工整排比、名词串与书面腔。v1.13.1 起分屏密度由内容与参考片决定（一行一页与一句一屏都不是硬性要求），转场必须多样化（相邻不重复、全片 ≥3 种），阶段 4 镜头节奏静态门禁只卡短闪屏结果与转场单一。v1.14 起素材获取按对象分流（具体物件→联网检索 / 虚构氛围→AI 生成 / 精确可控→代码），阶段 4↔5 新增素材可追溯性门禁与三类覆盖率指标。v1.15 起阶段 6 改稿支持帧序列缓存：只动画面不改时间轴时只重渲改动页与前后转场帧，从图片序列重新封装成片并手动混流音轨，改 1 页从约 26 分钟降到约 4 分钟。v1.16 起阶段 5 强制观感工艺：主动作用 StyleHero 满幅演出，入场必须吃该画风的 motion.feel（feelOf / enterStyle），禁止角落几何壁纸和把主体关进白卡片；用 scripts/look_craft_scan.py --check 验收。v1.17 起画风只负责皮，另定一个舞台和一组反复出现的物件：一句话对应物件的一次状态变化，禁止整片居中大字；用 scripts/stage_prop_scan.py --check 验收。v1.18 起每页再配一个已有镜头零件和一声原创短音效，音效由 scripts/build_sfx.py 合成，播放走 SfxBed。v1.19 起收录用户自有素材：20 张口播镜头卡 + 4 个镜头组 + 32 个 Remotion 参考实现 + 8 个口播版组件（shot-lib/，按句意查库并有静态门禁）、218 个逐条量过对齐点与响度的实录音效（assets/sfx-library/，含 22 类用途表与许可边界）、4 套在真片子上被认可过的整片风格工程（assets/style-projects/），并补上「画面怎么配合口播」的原理层与变奏旋钮门禁。
version: 1.19.0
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
- ✅ **实拍质感 + 3D 渲染 + 平面排版的混合片**（v1.11）：生成/检索的实拍背景板 + `LightKit` 光照与质感 + `DepthKit` CSS 3D 效果 + `SceneKit` 10 种构图 + `ShotEngine` 镜头级强运镜
- ❌ 真人出镜剪辑、影视级长镜头调度、完整三维场景建模（WebGL / 三维工程）——这套仍是「图文 / 生成图 / CSS 3D / 界面 mockup 级别」的动画，不做真人表演与复杂三维物理
- ❌ 纯搬运：参考视频只拆结构与风格，文案必须原创重写

## 流水线：七阶段 + 两道确认门

| # | 阶段 | 关键产物 | 详情 |
|---|---|---|---|
| 0 | 定规格 | 时长 / 画幅（默认 **1920×1080 横屏**）/ **1 个整片画风** + **1 个舞台**（先查 `style-lib/styles/QUALITY.md` 的可读性等级，再从 `INDEX.md` 选皮，从 `20-stage-and-props.md` 选地方和物件；再按题材与手上素材自动匹配 `assets/style-projects/` 的 4 套实战风格工程之一，记 `style_project`，未指定按主题自动定，**不追问**）（**配音方式不在此定**） | 本文件 + `style-lib/STYLE-DIRECTOR.md` + `17-material-light.md` + **`20`** + **`24`** |
| 1 | 配方卡（**双模式**） | 原片、抽帧、转写 + **配方卡**（风格+结构+节奏）+ **量化基线 `parity-baseline.json`** | A 拆解 `01` + `15` / **B 只给主题 `11`** |
| 2 | 写口播稿 + **去 AI 味门禁** + 拆句 | `analysis/口播稿-V1.md`、`口播稿-纯文本.md`、`data/scenes.json` | `references/02-script-and-lines.md` + **`02b-script-deai.md`** |
| 🚪 **G1** | **交付口播稿 + 选配音方式** | **用户的一次选择：自己录 / AI 生成** | `references/09-interaction-gates.md` |
| 3 | 配音与时间轴 | `public/voiceover.mp3`、`data/timeline.json` | `references/03-audio-timeline.md` |
| 🚪 **G2** | **交付音轨试听 + 确认** | **用户明确确认（AI 配音强制）** | `references/09-interaction-gates.md` |
| 4 | 分镜设计（最关键） | `makeSceneShots()` 镜头表（每页标 **`scene` / `camera` / `zoom` / `light` / `chrome` / `asset` / `transition` / `asset_role` / `motion` / `shot` / `sfx`**）+ **按句意查 `shot-lib/` 镜头库（`check_shot_fit.py --check`）** + **分屏密度按内容定（不按行数配额）** + **转场多样化** + **镜头节奏门禁 `shot_rhythm_scan.py --check`** + 开场 6~7 种场景快切表 + 素材清单 + 画风 slug + **`旋钮` / `高点` 两栏（`check_variety.py`）** | `04` + **`04b-shot-rhythm.md`** + `10` + `16` + `15` §4 + **`22`** + **`25`** + `motion-lib/MOTION-DIRECTOR.md` |
| 4↔5 | 素材获取（**按对象分流**） | **素材策略**（题材/外部目标）+ 每页 `asset_role` → **§3.4 决策树**：具体物件→联网检索 / 虚构氛围→AI 生成 / 精确可控→代码 → 统一画风 → 落 `public/assets/`；**`asset_sourcing_scan.py --check`** 校验可追溯性与配额 | **`12` §0.1 / §3.4 / §9** |
| 5 | 视觉体系搭建 | **`LightStage` 光照 + `DepthKit` 3D + `SceneFrame` 构图** + `StyleStage` 画风底板 + 动效 + 素材引用；**镜头库参考实现按卡落地**，**实录音效按 `23` 扣对齐点后拷进 `public/sfx/` 由 `SfxBed` 播放**；**Chrome 五件套改为按场景显隐**；**观感工艺：`StyleHero` 满幅 + `enterStyle` 吃画风质感 + `look_craft_scan.py --check`** | `05` + **`17-material-light.md`** + `16` + `10` + `13` + `14` + **`19-look-craft.md`** + **`21` / `22` / `23` / `24`** |
| 6 | 抽帧质检 + **量化对齐门禁** + 渲染 | 质检截图、**`visual_parity.py --check`（11 项指标）报告**、`validateSceneSequence()`、成片 MP4 | `06` + `15` §4 + `16` §7 + `17` §7 |
| 7 | 改稿 | 删句/换录音/调节奏后的新成片；**只动画面不改时间轴时用帧缓存只重渲改动页（`render_cache.py patch`）** | `references/06-qc-render.md` §改稿 + **`18-render-cache.md`** |

> **阶段 1 先判断输入**：给了视频链接 / 本地原片 → **模式 A** 拆解（`01`）；**只给主题、文章、要点或素材名 → 模式 B 推导**（`11-topic-only.md`，跳过下载/抽帧/转写，用默认值直接生成同一张配方卡）。两条路汇合到配方卡后，阶段 2~7 **完全一致**。

> **阶段 2 内部还有一道自动门禁**：初稿写完必须按 `references/02b-script-deai.md` 过去 AI 味（逐句诊断 → 重写 → 双向核查 → §7 七条自检卡），全绿才许拆句落 `scenes.json`。它只检查文字，**不打断用户、不新增确认门**；跳过它的稿子会是工整排比 + 名词串 + 空泛升华，念起来像说明书。
>
> **阶段 4 内部也有一道自动门禁**：镜头表出来就跑 `scripts/shot_rhythm_scan.py --src … --scenes … --timeline … --check`（`RHYTHM_FX` 档加 `--require-fx`），只查两件事——**「闪」的结果**（连续 ≥3 个正片短页 HARD、切点密度软上限 WARN）和**转场不能全片单一**（相邻不重复、全片 ≥3 种 HARD）。**分屏数量不设配额**：一行一页、一句一屏、多句一页都合法，`--scenes` 只给 WARN 补上下文，不按台词行数定罪。规范见 `references/04b-shot-rhythm.md`。它不等渲染、不打断用户；`visual_parity.py` 的 `cuts_per_min` 只有下限，量不出「一直闪」。
>
> **G1 / G2 是阻塞门，不是建议。** 未拿到用户明确答复，不得往下走一个阶段；**尤其禁止在 G2 通过前生成任何画面或渲染 MP4**。完整提问模板、确认判据、反馈处理与反模式见 `references/09-interaction-gates.md`。
>
> **只打断两次**：G1 一次二选一（口播稿同时交付、改稿意见同轮吸收）、G2 一次试听确认。阶段 1 的配方卡只给用户看、不等回复；**画风从 `style-lib/styles/INDEX.md` 的 60 个里按主题自动选 1 个**、特效、切几页都自行决定，**不要额外追问**。模式 B 的画幅/时长/配色等规格一律用 `11` §1 的默认值兜底，不追问。其余细节不要反复追问。
>
> **素材获取不是第三道门**：阶段 4↔5 的素材策略与清单随配方卡一起给用户看（软门），通道选择与下载自行决定，**不等回复、不追问**；按 `12` §3.4 决策树分流（`asset_role`），跑完 `scripts/asset_sourcing_scan.py --check` 再进阶段 5。HARD 只管可追溯性，题材配额给 WARN，**不硬塞网图、不新增确认门**。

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

8. **黄金 15 秒必须抢人**（最容易被当场打回的地方）。前 15s **≥6 个镜头页**、单页 ≤2.5s、首屏页 ≤1.5s、frame 0 就在动、任何元素连续静止 ≤1.5s；前 3 秒必须有数字冲击 / 反常识断言 / 悬念之一。**首屏页镜头表必须写 `noFadeIn: true` 且 frame 0 就有静态可见元素**，否则 `ShotSequence` 的整页淡入会让首帧空白（实测返工过一次）。开场是**唯一**允许 `from` 用帧号做帧级快切的地方（正片一律行索引）。画风必须**贴合主题**且与正片共用同一套色板、字体、背景色——按 `references/10-first-15s.md` §5 的主题→类别映射，先过 `style-lib/styles/QUALITY.md` 的可读性硬过滤，再从 `style-lib/styles/INDEX.md` 的 64 个画风里选 **1 个 slug**，用 `StyleStage` 包住所有场景页，一整支片不换皮，禁止一套科技模板通吃；特效全部确定性（禁 `Math.random()`），HUD 只在开场出现、章末必须完全消失。**这一条不新增确认门**：画风与特效按阶段 1 配方卡自行决定。

### 成片对齐（第 9 条 · 阶段 6 硬门禁）

9. **成片必须过量化对齐门禁**。静帧全部合格 ≠ 整片好看：实测有一支片子逐句对轴、39 张静帧无溢出，却因为「每页整页淡入淡出 + 全片一个亮度平台 + 没有镜头层运动」，切点密度只有参考片的 7%、运动量 13%、明暗起伏 16%（见 `references/15-parity-gate.md` §1）。因此：阶段 1 用 `visual_parity.py` 从参考片建基线 → 阶段 4 把切点/运动/明暗/色彩目标翻译成镜头表配额（`camera`、`transition: "cut"`、≥2 种明暗场景、素材覆盖率）→ 阶段 6 全片渲染后跑 `--check`，**FAIL 不得交付**。没有参考片的模式 B 用内置保守下限。差距反复出现时说明缺的是一条规则或一个组件，**先补 skill 再回工程应用**，禁止只在 `<workdir>` 里手调单片。

### 质感与构图（第 10 条 · v1.11）

10. **画面必须有厚度，构图必须逐页变**。一次真实复发：全程「文字 + 标签 + 细线」、从头到尾一块平涂暖白纸、七章共用「左上章标 + 右上圆章 + 中间文字框 + 底部黑字幕条 + 右下帧号」、镜头完全静止。根因不是缺规则，是**规则写了但代码资产没有**：`StyleKit` 只有 CSS 渐变，`Video.example.tsx` 把 Chrome 五件套全局常驻并套了整页淡入，`12` 的「元素关」还把满屏实拍否决了。因此：
   - **画风 1 个 + 场景 N 个**：整片 1 个 slug，但 `SceneKit` 的 10 种构图逐页轮换，每 20 格 ≥8 种、相邻不同、主体占比 ≥60% 的页 ≥75%（`16` §2）。**画风统一 ≠ 构图统一**。
   - **单页 2~4 秒（≤6s）**；前 15 秒 6~7 页 = **6~7 种场景**，抄 `SceneKit.OPENING_SEQUENCE`（`04` / `10`）。
   - **每屏质感四件套 ≥3 项**：颗粒 / 投影 / 3D 高光 / 光照暗角，用 `LightStage` + `SoftShadow` + `Specular` + `Grain`（`17` §1）。
   - **每页一个明暗 preset**：全片 ≥3 种，`dark` / `black` 类占 25~40%，相邻页不重复（`17` §3）。
   - **每页强运镜**：`dolly-in` / `crash-zoom` / `orbit` / `whip` / `shatter-out` + `zoom ≥1.25`；只写 `push` 视为没写。
   - **背景板型实拍允许铺满**：`12` §0 按两类素材判；v1.14 起按 §3.4 决策树分流（具体物件→检索 / 虚构氛围→生成 / 精确可控→代码），**找不到就换通道，不许悄悄退回纯代码**。
   - **常驻框解绑**：`Chrome` 五件套作为 slots 交给 `SceneChrome` 按 `full`/`minimal`/`none` 显隐，`Background` 由 `LightStage` 接管；不再套 `sceneOpacity` 整页淡入。
   - 阶段 6 用 `visual_parity.py` 的 `composition` / `texture` / `dark_ratio` / `lum_switches` / `asset_coverage` 验收，FAIL 按 `15` §5 回到对应 skill 层。

### 观感工艺（v1.16）

11. **指标过了，材料还可能是假的。** 切点、运动量、明暗全 PASS 的片子，仍可能是「每帧角落钉着圆三角方 + 白卡片里演示意图 + 所有画风同一种淡入上滑」。因此阶段 5 另过观感工艺，见 `references/19-look-craft.md`：
   - **画风是六件事**：字、网格、边缘、材质、光、母题。只换色板不算换画风。遮住标题仍要认得出 slug。
   - **母题是主体，不是壁纸。** 常驻 `Background` 里禁止同时放圆、三角、方。
   - **主动作放 `StyleHero`**，占画面宽度 ≥55%。`StyleCard` 只做宽 ≤42% 的证据条，一页最多一块。
   - **入场吃这张画风卡的质感**：`feelOf(token.motion.easing, token.motion.feel)` 再 `enterStyle(...)`。包豪斯是 `snap`（无缩放、无回弹），墨和水彩是 `ink`，只有弹性材料才用 `spring`。场景页禁止 `popStyle()`。
   - 阶段 5 跑 `python scripts/look_craft_scan.py --src <工程>/src --check`，HARD 不得进渲染。这道门不打断用户。

### 舞台与物件（v1.17）

12. **画风是皮，舞台才是地方，物件才是内容。** 一次成片（蒸馏讲解）切点、字幕、明暗都按规范做了，画面仍是 35 页里的大多数「一个词 + 一条金线」。根因：铁律二被理解成「主体就是关键词」，质感门禁把颗粒和投影当成「有东西」，换 slug 只换了颜色。因此阶段 0 在 slug 之外再定 1 个舞台，阶段 4 每一页派该舞台里的一件物件，让它随这句台词改变状态。纯字页全片 ≤20%，不得连续 3 页。规范与 6 个舞台见 `references/20-stage-and-props.md`，物件代码在 `assets/components/PropKit.tsx`。阶段 5 跑 `python scripts/stage_prop_scan.py --src <工程>/src --check`。这道门不打断用户。

### 真实素材库与「为什么」层（v1.19）

13. **不是每句都要硬塞镜头，但每句都要查过镜头库。** 做全片最容易「做到后面就不回来查库」，不是没有合适的，是没回来查——结果后半段全是通用卡片。因此阶段 4 排对照表时每一句按 `shot-lib/index/koubo-fit.md` 的句子类型表查库，写「口播版组件 + 取哪一段」/「照卡现做 + 取哪个动作」/「不用：查过 xx、yy，为什么不合适」三选一，跑 `scripts/check_shot_fit.py --check` 才许做画面。音效同理：优先 `assets/sfx-library/` 的 218 个实录（**开始播放帧 = 画面帧 − 对齐点 × fps**），合成的 12 个只作兜底；许可红线见 `references/23-sfx-library.md` §5——Sonniss 音效可作成片素材、不得原样单独出售、不得用于训练或开发 AI 模型。整片意象层面按题材自动匹配 `assets/style-projects/` 的 4 套实战风格工程之一，读它的《好在哪》《锁死的和要拧的》《红线》，对照表加「旋钮 / 高点」两栏跑 `scripts/check_variety.py`。硬指标背后的「为什么」在 `references/25-picture-and-words.md`：数字只当体温计，找到该停下的地方要回答「这里有没有理由」。**以上全部是自动检查与自动选型，G1/G2 仍是仅有的两道门。**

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
| `references/02b-script-deai.md` | **口播稿去 AI 味（阶段 2 强制门禁）**：声线基准与样稿优先、三条硬约束、A/B/C 三组特征清单、三步工作流、与本流水线六条冲突裁决、反面清单、拆句前七条自检卡、真实改写对照 |
| `scripts/script_deai_scan.py` | **口播稿去 AI 味客观扫描**：10 项 HARD / 5 类 WARN、数字锚点与英文专名守恒核对、`--check` 命中即退出码 1；只查形式，语义层仍须通读 |
| `references/04b-shot-rhythm.md` | **镜头节奏（v1.13.1，阶段 4 强制门禁）**：分屏密度不设配额（一行一页与一句一屏都合法）、四种分屏方式与「闪」的结果判据、可选合屏模式代码、长页运镜约束、`RHYTHM_CUT`/`RHYTHM_FX` 两档裁决、7 种转场配额与适用场景、门禁判定表、自检卡、返工实测数据 |
| `scripts/shot_rhythm_scan.py` | **镜头节奏静态扫描（v1.13.1）**：直接扫 `fx(...)` / 手写镜头对象，支持 `--scenes`（语义句只给 WARN 补上下文）、`--timeline`（页长 + `cuts_per_min`）、`--shots` 显式表；HARD 只判短闪屏簇 / 相邻转场重复 / 种类不足 / 全片单一 / 纯硬切但声明要过渡，同句多屏与密度偏高为中性 WARN；`--check` 命中 HARD 即退出码 1；内建 `--selftest` |
| `references/09-interaction-gates.md` | **G1/G2 交互门完整协议**：提问模板、确认判据、试听自检卡、反模式 |
| `references/10-first-15s.md` | **开头 15 秒黄金窗口规范**：五条硬指标、Hook 四拍、帧级快切、**开场装饰特效库**、主题→画风映射、竖屏换算（按需覆盖） |
| `references/13-motion-library.md` | **讲解型动效库（正片语义动作）**：21 个动效模式（钩子/文字/过程/操作/数据/对比/收尾），每个含可复制提示词模板 + Remotion 实现 + 真人转译；含三期 40 条→模式映射。与 `10` 的装饰特效分工：`10` 管开场质感，`13` 管「讲到什么就演什么」 |
| `references/11-topic-only.md` | **无参考视频 / 只给主题模式**：最小输入集与默认值、推导式配方卡、主题→章节骨架模板、与拆解模式的差异清单 |
| `references/12-asset-sourcing.md` | **素材三通道按对象分流（v1.14，阶段 4↔5 强制门禁）**：§3.4 决策树（具体物件→联网检索 / 虚构氛围→AI 生成 / 精确可控→代码）、素材策略与 `asset_role` / `source_kind`、三类覆盖率口径、Openverse API + curl 检索模板、AI 生成提示词模板、版权判定、统一画风预处理、`staticFile()` 落地、四条铁律与反模式 |
| `scripts/asset_sourcing_scan.py` | **素材可追溯性静态扫描（v1.14）**：校验清单每条 `source` URL / `license` / `file` / AI `prompt`，统计三类覆盖率，按 `topic_type` 给配额 WARN；`--root` 校验文件存在、`--check` 命中 HARD 退出码 1、`--selftest`；旧清单只给迁移 WARN 不判死 |
| `references/15-parity-gate.md` | **画面量化对齐门禁**：差距→skill 缺陷映射表、指标口径与校准样本、阶段 1/4/6 三处落点、FAIL 后改 skill 哪一层（不是改单片） |
| `style-lib/styles/QUALITY.md` | **60 画风可读性与色彩能量总表**：A/B/C 评级、对比度、最小标题字号、画中画示例图 ≥960×540、大字信息型片只允许 A/B |
| `COMMUNITY-ADDITIONS.md` | 社区动效 / 画风移植说明：来源与 MIT 许可、18 动效 + 4 画风清单、未移植原因、维护方式 |
| `scripts/check_env.py` | 环境体检：Node/ffmpeg/Chrome/Remotion/Python 包逐项检查，输出缺失项安装命令 |
| `scripts/capture_douyin.js` | 无头 Chrome + CDP 截获抖音视频/音频流地址（yt-dlp 需要 cookie，通常拿不到） |
| `scripts/make_audio.py` | edge-tts 逐句配音 → 测时长 → 拼接 → 生成时间轴 |
| `scripts/align_real_voice.py` | 真人录音 → faster-whisper 逐字时间戳 → 与台词字级对齐 |
| `scripts/build_timeline.py` | 合成音轨 + 生成 `timeline.json`（含分段录音拼接） |
| `assets/components/Chrome.tsx` | 深蓝科技风视觉底座：背景/章节标签/声波头像/字幕条/帧计数器/进度条（已验证；画幅自适应，默认横屏 1920×1080，竖屏切坐标） |
| `assets/components/ShotEngine.tsx` | 镜头页引擎 `ShotSequence`（**v1.13**）：台词索引 → 当前镜头页；`camera` 强运镜 + `zoom`、首屏 `noFadeIn`、`at(i)` 台词锚点、透传 `scene/light/chrome/asset`；**7 种转场** `cut/fade/iris/wipe/blinds/zoom/flash` + `TransitionCover` 15 帧揭示层 + 可配 `transitionTone`；导出 `pickTransition()` 确定性轮换与 `validateShotRhythm()` 节奏自检。规则见 `04b` §3 |
| `assets/components/LightKit.tsx` | **质感与光照层（v1.11.1）**：7 种明暗 preset、`LightStage`、`Grain`（预生成贴图平铺，非 `feTurbulence`）、`KeyLight`、`WindowLight`、`Glow`、`Bokeh`、`DepthBlur`、`Vignette`、`Specular`、`SoftShadow`、`ColorGrade`；纯 CSS/SVG 确定性、零依赖 |
| `assets/media/noise.png` | **颗粒贴图**：512×512 灰度 PNG，`Grain` 依赖；落地时拷到工程 `public/assets/noise.png`（漏拷会静默丢颗粒层）。见 `17` §2 / §8 |
| `assets/components/DepthKit.tsx` | **3D 与体积层（v1.11）**：`PerspectiveStage`、`Grid3D`、`ScreenCard3D`、`CardWall3D`、`ParticleBars`、`FlipBoard`、`ExtrudeText`、`Shatter`、`FloatField`、`NumberImpact`；不用 three.js |
| `assets/components/SceneKit.tsx` | **构图与场景层（v1.11）**：10 种 `SCENE_RECIPES`、`SceneFrame`、`SceneChrome` + `SceneSlotsProvider`（拆掉固定框）、`makeSceneShots()` 镜头表工厂、`pickSceneSequence()` 确定性轮换、`validateSceneSequence()` 质检、`OPENING_SEQUENCE` |
| `references/16-scene-composition.md` | **场景与构图规范（v1.11）**：画风统一 ≠ 构图统一、10 种场景配额、前 15s 6~7 种、每 20 格 ≥8 种、主体占比、常驻框解绑、落地代码与自检卡 |
| `references/17-material-light.md` | **材质 / 光照 / 3D 规范（v1.11）**：每屏质感四件套 4 选 3、光照模型、7 种明暗 preset、3D 三件套契约、色彩能量、生成素材通道、抽帧验收 |
| `scripts/visual_parity.py` | **成片量化验收脚本（v1.14，11 项 + 2 细分覆盖率）**：原有切点 / 运动 / 明暗 / 色彩 / 边缘 / 静止段，新增 `composition` / `texture` / `dark_ratio` / `lum_switches` / `asset_coverage`；v1.14 拆出 `external_asset_coverage`（下限 0.05）与 `rendered_preview_coverage`（只报告，清单缺细分字段时不参与判定）；支持 `--assets` / `--overrides`，FAIL 退出码 1 并指出该改 skill 哪一层 |
| `references/18-render-cache.md` | **帧缓存改稿规范（v1.15）**：只动画面不改时间轴时用图片序列缓存只重渲改动页（前后各扩 15 帧转场覆盖），1444 帧片子改 1 页从 26min 降到 ~4min；含三条适用线、init/plan/patch/pack 工作流、实测收益表、音频手动混流与帧不补零两坑、缓存完整性检查；不新增确认门 |
| `scripts/render_cache.py` | **帧缓存渲染器（v1.15）**：`init` 全片渲序列 / `plan` 只看影响范围 / `patch` 只渲改动页并覆盖 / `pack` 从序列+音轨封装 MP4；0-based 页号支持逗号与范围；ffmpeg 混流 `public/voiceover.mp3`、帧号连续性检查、`--selftest` |
| `references/19-look-craft.md` | **观感工艺（v1.16）**：画风六件事、母题不能当壁纸、主动作满幅、8 种材料质感对照表、遮字测试、自检卡 |
| `scripts/look_craft_scan.py` | **观感工艺静态扫描（v1.16）**：查角落几何壁纸、画风页却用 `popStyle`、`StyleCard` 当主体；`--check` 命中 HARD 退出码 1；`--selftest` |
| `references/20-stage-and-props.md` | **舞台与物件（v1.17）**：画风只是皮；6 个舞台、句意→物件状态、纯字页配额、字幕不要放进镜头缩放层 |
| `assets/components/PropKit.tsx` | **舞台物件**：文件、印章、天平、路径、三格托盘、取舍叠、文件夹。色从本片色板传入 |
| `scripts/stage_prop_scan.py` | **舞台物件静态扫描（v1.17）**：`no_prop` / `keyword_run` / `poster_ratio`；`--check` 命中 HARD 退出码 1；`--selftest` |
| `references/21-sfx-and-shots.md` | **音效与镜头零件（v1.18，v1.19 扩充）**：每页一个 motion-lib 零件 + `shot` 镜头 + 一声短音效；句意对照表、`SfxBed` 落地 |
| `references/22-shot-library.md` | **镜头库（v1.19，阶段 4 强制查库）**：20 张卡 / 4 个镜头组 / 32 个参考实现 / 8 个口播版组件，与 motion-lib·SceneKit·PropKit 分工、口播里改镜头三规矩、门禁与自检 |
| `references/23-sfx-library.md` | **218 音效库（v1.19）**：22 类用途表、记录字段与对齐点/响度、配一条片子的七步、清单与许可边界（`Sonniss` 不得原样单独出售 / 不得用于训练或开发 AI 模型）、经验回库 |
| `references/24-style-projects.md` | **4 套实战风格工程（v1.19）**：笔记本 / 操作台 / 书桌 / 简历的选型与风格卡格式、锁死的和要拧的六个旋钮、画幅与明暗红线冲突裁决、入库规则 |
| `references/25-picture-and-words.md` | **画面怎么配合口播（v1.19）**：多媒体学习九条 +《主题不变，变奏不停》；硬指标背后的「为什么」层，数字只当体温计 |
| `shot-lib/` | **口播镜头库（v1.19）**：`index/koubo-fit.md` 按句子类型查、`index/library-own.json` 机器索引、`index/thumbs/` 缩略图、`cards/` 20 张卡、`groups/` 4 张组卡、`demos/` 32 个 TSX 参考实现、`kit/` 共用零件、`koubo-kit/KouboShots.tsx` 8 个口播版组件 |
| `assets/sfx-library/` | **218 个实录短音效（v1.19）**：12 个分类 + `补缺/` 22 个子目录；`音效库记录.json/.md`（逐条量过对齐点/响度/许可）、`sounds.json`、`记录草稿.json`、`试听.html`、`Sonniss-GDC-License.pdf` |
| `assets/style-projects/` | **4 套被认可过的整片样子（v1.19）**：每套 `STYLE.md`（逐场《好在哪》/ 值 / 招牌动作 / 锁死的和要拧的 / 红线 / 用过的片子）+ `values.ts` + `样片/` 关键帧；书桌含 OFL 字体 |
| `scripts/check_shot_fit.py` | **镜头库查库门禁（v1.19）**：扫对照表「镜头库」栏，HARD 判空着 / 没点名查过 / 无口播版却没写「照卡现做」，列出开做前要读的卡；`--check` / `--selftest`；**不新增确认门** |
| `scripts/check_variety.py` | **变奏与高点门禁（v1.19）**：扫对照表「旋钮 / 高点」两栏，查没拧的拍、连续同旋钮、高点没写「★ 现做」；只判流程不判审美；`--selftest` |
| `scripts/sfx_pick.py` | **音效检索与清单校验（v1.19）**：按「还能当什么用 / 描述 / 分类 / 材质」或 `--kind` 22 类检索候选（输出对齐点、响度、许可）；`--check` 校验引用都在库内且路径一致；`--list` / `--selftest` |
| `scripts/sfx_library.py` / `_ff.py` / `sfx_mix.py` / `sfx_cue_page.py` | **音效库工具（v1.19）**：`build` 重测量并重建记录 / `usage` 把片子清单汇总回库 / 混音 / 生成逐条试听页。`usage` 与 `sfx_cue_page.py` 零额外依赖；`build` 与 `sfx_mix.py` 需 `numpy` + ffmpeg（已改为延迟导入，缺 numpy 不影响回库） |
| `assets/sfx/` | **12 个原创合成短音效**（划过、点击、落印、纸张、轻点、上扬、重击、提示、打开、合上、确认、划掉）。由 `scripts/build_sfx.py` 合成；v1.19 起作实录库兜底 |
| `assets/components/SfxBed.tsx` | 按帧播放短音效，放在镜头缩放层之外 |
| `assets/components/Opening.tech.tsx` | **已验证横屏科技风开场**：7 页帧级快切 + 常驻 HUD；换主题改文件头色板与页表即可，见 `10-first-15s.md` §10 |
| `motion-lib/` | **Agent 通用动效库（49 个效果）**：`AGENTS.md` 通用入口、`INDEX.md` 按触发词检索、每个效果一张 `MOTION.md` + `motion.json` + `demo.tsx`，`core/MotionKit.tsx` 是唯一代码源；`MOTION-DIRECTOR.md` 选效果、`MOTION-TECHNIQUE.md` 实现与质检、`MY-MOTIONS.md` 自定义效果。脱离本流水线也能单独用 |
| `style-lib/` | **Agent 通用画风库（64 个画风 / 12 类）**：`AGENTS.md` 通用入口、`styles/INDEX.md` 按主题与触发词选、每个画风一张 `STYLE.md` + `style.json` + `demo.tsx`，`core/StyleKit.tsx` 是唯一渲染代码源（12 种底板族，纯 CSS 确定性）；`STYLE-DIRECTOR.md` 选画风、`STYLE-TECHNIQUE.md` 实现与质检、`MY-STYLES.md` 自定义画风。与动效库正交，也能脱离流水线单独用 |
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
- [ ] **镜头表每页标 `camera` + `zoom`**（强运镜之一、`zoom ≥1.25`）、`RHYTHM_CUT` 档正片默认硬切（无整页淡入淡出）、首屏页 `noFadeIn: true` 且 frame 0 有内容（`04` / `10`）
- [ ] **（v1.13.1 节奏）** 分屏密度按内容与参考片定，没有为凑「一句一屏」或躲「一行一页」改镜头表；无连续 ≥3 个正片短页（<1.6s）；若合屏则页内无整页替换、机位 `dolly-in` 缓推；抽帧确认主体来得及读完、切点无帘幕叠加（`04b` §1/§2/§5）
- [ ] **（v1.13.1 转场多样）** 配方卡写明 `RHYTHM_CUT` / `RHYTHM_FX` 档位；`RHYTHM_FX` 档相邻转场不重复、全片 ≥3 种、单一占比 ≤45%；`validateShotRhythm()` 返回空数组（`04b` §3）
- [ ] **`python scripts/shot_rhythm_scan.py --src src/scenes/Scenes.tsx --scenes data/scenes.json --timeline data/timeline.json --check`（`RHYTHM_FX` 加 `--require-fx`）无 HARD FAIL、WARN 已逐条裁决，报告落在 `analysis/qc/`**
- [ ] **（v1.11 构图）** 镜头表由 `makeSceneShots()` 生成；`validateSceneSequence(seq, 8)` 返回空数组；每 20 格 ≥8 种场景、相邻两页 `scene` 与 `light` 都不同、主体占比 ≥60% 的页 ≥75%、单页 2~4s（`16` §2）
- [ ] **（v1.11 质感）** 每屏质感四件套 ≥3 项；抽帧放大 200% 数得出颗粒 / 投影 / 高光 / 暗角至少 3 层（`17` §7）；`assets/media/noise.png` 已拷到工程 `public/assets/`，`Grain` 用贴图平铺而非 `feTurbulence`（v1.11.1，`17` §2/§8）
- [ ] **（v1.11 明暗）** 全片 ≥3 种 `LIGHT_PRESETS`，`dark`/`black` 类占 25~40%，色板仍是整片 1 个 slug（`17` §3）
- [ ] **（v1.14 素材策略）** 配方卡写了 `asset_strategy`（题材 / 外部目标 / 理由）、镜头表每页标 `asset_role`；按 `12` §3.4 决策树分流，真实物件不是生成伪造的
- [ ] **（v1.14 可追溯性）** `python scripts/asset_sourcing_scan.py --manifest analysis/素材清单.json --root remotion-project --check` 无 HARD FAIL、WARN 已逐条裁决；`web` 类 `source` 是可打开 URL、`ai_generated` 类有完整 `prompt`、每条 `license` 非空
- [ ] **（v1.11 资产）** 参考片素材驱动时 ≥50% 页有非代码元素、开场至少 1 页实拍/生成图；满屏实拍按 `12` §0「背景板型」放行；素材清单已导出 `analysis/素材清单.json` 供 `--assets` 使用（含 `external_shots` / `rendered_shots`）
- [ ] **（v1.11 固定框）** `<Video>` 顶层没有全局渲染 `Background` / 章标 / 圆章 / 帧号 / 进度条，也没有 `sceneOpacity` 整页淡入；五件套走 `SceneSlotsProvider` 按 `chrome` 等级显隐
- [ ] **`python scripts/visual_parity.py --render <成片> --baseline analysis/parity-baseline.json --check --assets analysis/素材清单.json` 11 项全 PASS**（含 `composition` / `texture` / `dark_ratio` / `lum_switches` / `asset_coverage`；清单提供细分字段时 `external_asset_coverage` ≥0.05），报告落在 `analysis/qc/`
- [ ] **用了讲解型动效的页**：动作绑台词锚点（`at(i)`，非拍秒数）、一页一个主动作、抽帧过「发声前 5 帧未出现 / 后 2 帧正进场 / 结果停稳」三帧（`13-motion-library.md` §6 / `motion-lib/MOTION-TECHNIQUE.md` §6）
- [ ] **（v1.16 观感）** 主动作在 `StyleHero` 里且宽 ≥55%；入场是 `enterStyle(feelOf(...))`，不是 `popStyle`；常驻底板没有圆+三角+方；遮字仍能认出画风；`python scripts/look_craft_scan.py --src <工程>/src --check` 无 HARD（`19-look-craft.md`）
- [ ] **（v1.17 舞台）** 配方卡有 `stage`；正文页是物件在变，不是居中大字；纯字页 ≤20% 且不连续 3 页；字幕在场景缩放层之外；`python scripts/stage_prop_scan.py --src <工程>/src --check` 无 HARD（`20-stage-and-props.md`）
- [ ] **（v1.18 音效与零件）** 每页有 `motion`（motion-lib 组件）和 `sfx`（`assets/sfx-library/` 库内相对路径或 12 个合成兜底文件）；`public/sfx/` 已拷入；`SfxBed` 与口播同级播放，音量不盖住人声（`21-sfx-and-shots.md`）
- [ ] **（v1.19 查库）** 对照表有「镜头库」栏且每格三选一；`python scripts/check_shot_fit.py <对照表.md> --check` 无 HARD，WARN 已裁决；镜头表每页标 `shot` 且与 `library-own.json` / koubo-fit 加粗名对得上；用了卡名的页已读卡的动效核心 / 参数表 / 已知坑（`22-shot-library.md`）
- [ ] **（v1.19 音效库）** `python scripts/sfx_pick.py --check analysis/音效清单.json` 无 HARD；开始播放帧已扣 `对齐点 × fps`；`压在说话下面 = 只放句间` 的音没压在人声上；试听页随 G2 一并交付；许可按 `23-sfx-library.md` §5 复核（Sonniss 不单独出售、不用于训练/开发 AI 模型）
- [ ] **（v1.19 风格工程与变奏）** 配方卡写了 `style_project`（或不用的理由）；读过该套 `STYLE.md` 的《好在哪》《锁死的和要拧的》《红线》与样片；对照表有「旋钮」「高点」两栏，`python scripts/check_variety.py <对照表.md>` 无 HARD；高点是从这条片子的素材现做的（`24-style-projects.md` / `25-picture-and-words.md`）
- [ ] **若用了外部素材**：清单来源/授权/落地文件无空字段、授权可追溯，且计入 `external_shots` 而非 `rendered_shots`；素材已统一画风、用 `staticFile()` 从 `public/assets/` 引用；逐页过 `12` §7 四条铁律（非整页/有运动/卡字幕帧/不叠大段文字），音效未盖过口播
- [ ] 任一门禁 FAIL 已按 `15` §5 **回到对应 skill 层修复并重走阶段 4~6**，不是只在 `<workdir>` 里手调单片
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
- v1.11.0：**修「平、静、白」——补能力型资产，而不是再写一层规则**。触发它的是一次完整复盘：用户列出画面内容（无图像资产）、风格（只有一块平涂暖白纸）、镜头（完全静止）、节奏（一屏一句 4.3 秒 × 37 句、7 章同版式）、色彩（收敛成三色、饱和度仅参考片 31%）、光影（零投影/零发光/零景深）、构图（固定框 + 极高留白）、高频细节（缺纹理/噪点/渐变/投影/3D 高光）八项差距。诊断结论：v1.10 的规范该写的都写了，但**规则互相打架 + 缺代码资产**——`StyleKit` 只有 CSS 渐变、`Chrome` 五件套在 `Video.example.tsx` 全局常驻且套整页 `sceneOpacity` 淡入、`ShotEngine.camera` 只有 1.0→1.06、`12` 的「元素关」把满屏实拍也否决了、门禁 6 指标量不出构图与质感。
  本次落地：新增 **`LightKit.tsx`**（7 明暗 preset / 主补轮廓光 / SVG 颗粒 / 三层投影 / 辉光 / 景深散景 / 窗光 / 暗角 / 调色）、**`DepthKit.tsx`**（透视舞台 / 漂浮 3D 屏幕卡片 / 斜向卡片墙 / 粒子柱图 / 机械翻牌 / 挤出立体字 / 碎片炸开 / 透视网格）、**`SceneKit.tsx`**（10 场景配方 / `SceneFrame` / `SceneChrome` + `SceneSlotsProvider` / `makeSceneShots()` / `pickSceneSequence()` / `validateSceneSequence()` / `OPENING_SEQUENCE`）；`ShotEngine.tsx` 加 5 种强运镜与 `zoom`、透传 `scene/light/chrome/asset`；**重写 `Video.example.tsx`** 解绑固定框、去掉整页淡入。
  规则层：`16-scene-composition.md`（画风统一 ≠ 构图统一、场景配额、常驻框解绑）与 `17-material-light.md`（质感四件套、光照模型、3D 三件套、色彩能量）；修正 `04`/`05`/`08`/`10`/`12`/`14`/`15` 的冲突条款——**满屏实拍背景板合法**、AI 生成列为第一通道、覆盖率 ≥50%、单页 2~4s、开场 6~7 种场景。`visual_parity.py` 升到 10 项指标（新增 `composition`/`texture`/`dark_ratio`/`lum_switches`/`asset_coverage` + `--assets`）。新增铁律第 10 条。**G1/G2、只打断两次、默认横屏、四条铁律、不新增确认门全部不变。**
- v1.11.1：**渲染性能修复**——`Grain` 从 SVG `feTurbulence`（1920×1080 全屏逐帧重算，实测约 1.2s/帧）改为预生成 512×512 灰度贴图平铺；贴图随 skill 交付在 `assets/media/noise.png`，落地到工程 `public/assets/noise.png`。确定性、视觉外观与门禁指标不变，渲染快一个数量级。`17` §2/§8、`SKILL` 资源表、README 同步更新。由一条 155.6s / 4668 帧成片的实测触发。
- v1.11.2：**修「整句台词期间屏幕没东西 / 数字读不清」**——逐句抽帧实测发现三类缺陷：①外层把组件 `local` 写死成 0 导致进场 `opacity` 恒为 0（整页/半页空屏）；②终端页用裸 `TerminalType`（fontSize 20）在 1080p 上等于空屏；③`FlipBoard` 把字符拆上下半块各自翻转，中间态出现「8/6」「2/4」撕裂字。落地：`DepthKit.FlipBoard` 改为整牌 `rotateX` 翻转、字符单元素居中不拆分、中缝仅装饰（任何帧可读）；`08-screen-rules.md` 自检卡新增「按句抽 startFrame+8 与句中点两帧核验主体」与三类反面坑，终端内容必须做成占屏中心的大字窗口面板（≥40px + 标题栏 + 逐行打字 + 结果行变色）。由一条 40 句逐句对齐成片的返工触发。
- v1.12.0：**补「写稿语言层」——口播稿去 AI 味强制门禁**。触发它的是用户反馈「skill 生成的口播稿 AI 味比较严重」。诊断：`02-script-and-lines.md` 与 `11-topic-only.md` 只规定了叙事骨架、Hook 四拍、并列章节、字数预算、拆句规则，**完全没有一条讲怎么把书面腔翻成嘴边活词**；模型按骨架填空必然产出工整排比、名词串、空泛升华和书面动宾。落地：新增 `references/02b-script-deai.md`（声线基准与样稿优先、信息守恒等三条硬约束、A/B/C 三组特征清单、诊断→重写→双向核查三步流、与并列结构/Hook/回扣结尾的六条冲突裁决、反面清单、拆句前七条自检卡、真实改写对照示例）；新增 `scripts/script_deai_scan.py`（标准库确定性扫描，10 项 HARD / 5 类 WARN、数字与英文专名守恒核对、`--check` 命中即退出码 1；实测一条 40 句成片稿改前 7/10、按规范改后 10/10 PASS）；`02` §2.1 加门禁块与声线先定、§2.2 加拆句前自检；`SKILL` 阶段 2 / 引用块 / 资源表与 `AGENTS.md` 同步挂上。方法主干取自用户本机已装的 `spoken-script-polish`（中文短视频口播专用），证据分级、硬约束、反面清单与口播文体专项取自 `tangwenwen-md/chinese-de-ai-writing`（GitHub），结构层特征与 Voice Calibration 取自 `blader/humanizer`（GitHub，MIT）；**全部内嵌进本 skill，不依赖用户本机是否装了外部 skill**。**G1/G2、只打断两次、默认横屏、画面四条铁律、量化门禁全部不变，不新增确认门**，这道门是文字层的自动检查。
- v1.13.0：**把「节奏」从观感问题变成可验收的结构规则**。触发它的是一支 21 句介绍片的两句反馈：「这句话 1 屏就行不用分这么多屏，一直闪很影响观看」「转场的时候不要全部都用一种方式」。诊断：`scenes.json` 按行拆是为了逐句对轴，镜头表却照行数写了 3 个 / 2 个 `fx()` 页面，每个切点再叠 15 帧特效帘幕，约 1.8s 闪一次；而 `visual_parity.py` 的 `cuts_per_min` 只有下限（防一镜到底），碎屏闪烁一直是门禁盲区；`04` 的「一句台词允许配 2 页」「默认硬切」又给逐行切页提供了依据。落地：新增 `references/04b-shot-rhythm.md`（台词行 ≠ 镜头页、语义句判据与三类例外、可复制的合并模式、长页运镜约束、`RHYTHM_CUT`/`RHYTHM_FX` 两档裁决、7 种转场配额与适用场景、门禁判定表、FAIL 映射、自检卡、返工实测）；新增 `scripts/shot_rhythm_scan.py`（标准库静态扫描 `fx(...)` / 手写镜头对象，支持 `--scenes` 按句末标点还原语义句、`--timeline` 算页长、`--shots` 显式表，HARD/WARN 分级 + `--selftest`）；`assets/components/ShotEngine.tsx` 回灌工程里已实测的 7 种转场与 `TransitionCover`、新增可配 `transitionTone`，导出 `TRANSITION_KINDS` / `pickTransition()` 确定性轮换 / `validateShotRhythm()` 运行时自检；`04` 顶部加优先级最高的 v1.13 裁决、`08` 自检卡与反面坑、`15` §4 加阶段 4 静态门禁、`SKILL` / `AGENTS` / `README` 同步挂接。实测：v4 成片两处合并后切镜 26→23 次（32.5→28.75 次/分）、量化门禁 11 项全 PASS，新门禁 `--check --require-fx` PASS（16 个特效切点 / 5 种转场 / 无相邻重复）。**G1/G2、只打断两次、默认横屏、画面四条铁律、阶段 6 量化门禁全部不变，不新增确认门**；这道门是阶段 4 的自动检查，不用等渲染。
- v1.13.1：**撤销「一句一屏」硬配额**。用户纠正「一行台词一页也不是硬性要求」——v1.13.0 把一次「这两句 1 屏就行」的返工泛化成了分屏配额，属于过度抽象。落地：`04b-shot-rhythm.md` 改为「分屏密度按内容定」，四种分屏方式（一行一页 / 一句一屏 / 多句一页 / 一句多页）全部合法，合屏降级为「反馈闪」时的可选解法；`shot_rhythm_scan.py` 把 `fragmented_sentence` 从 HARD 降为中性 WARN、`--scenes` 只给 WARN 补上下文，新增 `cuts_per_min` 软上限 WARN（`--max-cuts-per-min`）与 `total_duration_seconds()`；HARD 只保留短闪屏簇与转场类硬规则。`04` 顶部裁决、`08` 自检卡与反面坑、`15` §4、`SKILL` / `AGENTS` / `README` 同步改口径。**用户明确要求的「不要硬切」「转场不要全部一种」仍是硬规则，未放宽**；G1/G2、只打断两次、默认横屏、四条铁律、阶段 6 门禁全部不变。
- v1.15.0：**让「改一处不用重渲全片」**。触发它的是用户连续追问「为什么改一处要整个视频重做」「修改时只改修改的部分行不行」「不对门禁是不是就不用全片渲染」「加帧缓存能省多少时间」。诊断：Remotion 没有内置增量渲染，MP4 是逐帧编码的成品码流；本工程的镜头表 `from` 是全局帧号，中间增删页会让后续帧号全体位移，这种改动躲不掉全渲；但「只改某页视觉内容、不动时间轴」时帧号不变，其余帧完全可复用，全片重渲纯属浪费。落地：新增 `references/18-render-cache.md`（三条适用线、init/plan/patch/pack 工作流、实测收益表、三个坑、与门禁/转场规范的关系）与 `scripts/render_cache.py`（`init` 全片渲序列 / `plan` 只看影响范围 / `patch` 只渲改动页并覆盖 / `pack` 从序列+音轨封装；0-based 页号支持 `3-5` 范围；按页区间前后各扩 15 帧覆盖 `TransitionCover`；ffmpeg 手动混流 `public/voiceover.mp3`、帧号连续性检查、`--selftest`）。实测两个 Remotion 行为并据此实现：`--image-format` 合法值是 `jpeg` 不是 `jpg`、`--sequence` 的 `[frame]` **不补零**（`frame-0.jpeg` 非 `frame-0000.jpeg`）；4 帧样本 pack 出 1920×1080 H.264+AAC 成片。**只动画面不改时间轴**的改 1 页省约 85%、片尾加页省约 87%，中间增删页/改口播无收益（须删旧缓存）；门禁不豁免，局部改完仍要全片跑 `visual_parity.py --check`。**G1/G2、只打断两次、默认横屏、画面四条铁律、阶段 6 门禁全部不变，不新增确认门**。
- v1.14.0：**让「联网搜素材」从文档能力变成可执行 + 可验收的能力**。触发它的是用户质疑「skill 不是可以联网搜素材吗，怎么感觉没用过」。诊断：v1.11 把 AI 生成写成全局第一通道、检索降级兜底；`scripts/` 8 个脚本无一负责检索下载，`12` §3.1 只写「用联网搜索」四个字；`asset_coverage` 只读 `covered_shots` 两个数，而 `12` §0 又把 ≥960×540 本地渲染示例图算作非代码元素——实测 `skill-promo` 覆盖率 0.476 全靠本地重渲的画风预览与官方 logo CDN 直取，`v111-update` 只用了一张 AI 生成的 showroom，两支都没走过 §3.1 渠道表里的任何图库。落地：`references/12-asset-sourcing.md` 重写为**按对象分流的决策树**（真实存在的具体物件→联网检索、虚构氛围/场景→AI 生成、精确可控→代码/本地渲染；三者可叠加，文字一律 Remotion 渲染），新增「素材策略」`asset_strategy`、镜头表 `asset_role`、清单 `source_kind`、三类覆盖率口径、Openverse API + curl 可复制模板与配比表；新增 `scripts/asset_sourcing_scan.py`（可追溯性 HARD：source URL / license / file / AI prompt；题材配额 WARN；旧清单只给迁移 WARN 不判死；`--selftest`）；`visual_parity.py` 升 1.2.0，拆出 `external_asset_coverage`（下限 0.05）与 `rendered_preview_coverage`（只报告），清单缺细分字段时 11 项判定完全不变；`15` §2/§6、`SKILL` / `AGENTS` / `README` 同步挂接。实测：两支旧清单 `--check` 均 PASS（分别 2 / 4 条迁移 WARN，`v111-update` 正确命中 `no_external_asset` + `rendered_only_coverage`），v4 成片量化门禁 11 项全 PASS。**不是每片必搜**：纯抽象题材写 C 档理由即可，配额是 WARN。G1/G2、只打断两次、默认横屏、四条铁律、阶段 6 原有判定全部不变，**不新增确认门**。
- v1.16.0：**补「材料感」——量化门禁过了，画面仍像同一套幻灯片。** 触发它的是一支包豪斯介绍片：切点、运动、明暗全部 PASS，看起来仍是每帧角落钉着圆三角方、要讲的东西缩在白卡片里、所有画风共用淡入上滑。根因是 `STYLE.md` 的 `motion.feel` 没有进代码，`StyleStage` 给平涂族贴同一组角标，官方示例又把主动作放进 `StyleCard`。落地：新增 `references/19-look-craft.md`（画风六件事、母题不能当壁纸、主动作满幅、8 种质感对照、遮字测试）与 `scripts/look_craft_scan.py`（`wallpaper_kit` / `generic_pop` / `card_without_hero` 三项 HARD，`--selftest`）；`MotionKit` 新增 `feelOf` / `enterStyle`，场景页按画风卡选择 `snap` / `ink` / `spring` 等，`popStyle` 仅留给旧组件内部；`StyleKit` 去掉平涂族的圆方三角角标和整页细边框，新增 `StyleHero`，`StyleCard` 降为证据条。官方示例改为满幅主体 + `enterStyle`。**G1/G2、只打断两次、默认横屏、画面四条、阶段 6 量化门禁全部不变，不新增确认门**；这道门在阶段 5，不用等渲染。
- v1.17.0：**补「地方和物件」——皮换了，画面仍是居中大字。** 触发它的是把本流水线与一套口播视觉化流程对照：那边一句话是一个地方上的物件在动，这边一支蒸馏讲解片大多数镜头是「一个词 + 金线 + 字幕」。诊断：铁律二被当成「主体就是关键词」；质感门禁认可颗粒和投影；64 个 slug 只换色和字，不提供反复出现的东西。落地：新增 `references/20-stage-and-props.md`（6 个舞台、句意到物件状态、纯字页 ≤20% 且不得连续 3 页）、`assets/components/PropKit.tsx`（文件 / 印章 / 天平 / 路径 / 托盘 / 取舍 / 文件夹）、`scripts/stage_prop_scan.py`（`no_prop` / `keyword_run` / `poster_ratio`，`--selftest`）。`Video.example.tsx` 把字幕移出镜头缩放层，避免急推把字幕推出画面。`04`、`08`、`STYLE-DIRECTOR` 写明：词是标签，物件才是主体。**G1/G2、只打断两次、默认横屏、画面四条、阶段 6 量化门禁全部不变，不新增确认门。**
- v1.18.0：**补上音效和「每页一个镜头零件」。** 外部音效包和镜头源码不能打包进本 skill。落地用自己合成的 12 个短音效（`scripts/build_sfx.py` → `assets/sfx/`）、已有的 49 个 motion-lib 组件按句意选用，以及 `SfxBed` 在口播旁边点一下。规范见 `references/21-sfx-and-shots.md`。**G1/G2、只打断两次、不新增确认门。**
- v1.19.0：**把用户自己的素材库正式收进来，并补上「为什么」层。** 触发它的是用户提供 `F:\口播skill素材\` 并明确「只要是有用的都可以当作 skill 的素材，不论他是不是宣传片用的」——诊断结论：v1.18 的「外部许可不允许打包」这条前提已不成立（用户是权利人，音效库记录里也确认过可随 skill 发布），而此前用 12 个合成音与 49 个通用动效顶着，缺的是三样真东西：① **一整段怎么演**的镜头库（`shot-lib/`：20 张卡 / 4 组 / 32 个 TSX 参考实现 / 8 个口播版组件 / 按句子类型查的 `koubo-fit.md`）与「每句都查过库」的自动门禁 `scripts/check_shot_fit.py`；② **逐条量过对齐点与响度的 218 个实录音效**（`assets/sfx-library/`，含 22 类用途表、许可原文、试听页）与 `scripts/sfx_pick.py` 检索/清单校验，合成音降为兜底；③ **4 套在真片子上被认可过的整片风格工程**（`assets/style-projects/`，逐场《好在哪》/ 样片 / 旋钮与高点 / 红线）与「主题不变变奏不停」的原理层 `25-picture-and-words.md`、`scripts/check_variety.py`。新增 `references/22`~`25`，改写 `21` §0 的旧结论，阶段 0/4/5、铁律 13、资源表、交付前检查、`AGENTS.md` / `README.md` 同步挂接。原始素材的许可边界写进 `23` §5 并原样保留 `Sonniss-GDC-License.pdf`；`check_shot_fit.py` 特意删掉原脚本的「用户确认」要求，**G1/G2、只打断两次、默认横屏、画面四条铁律、阶段 6 量化门禁全部不变，不新增确认门**。
- 官方 Remotion skill（项目脚手架与 API 速查）：`<skill 根目录同级>/remotion-skills/skills/remotion-create`
