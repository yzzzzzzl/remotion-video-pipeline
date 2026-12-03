# 阶段 1 / 4 / 6 通用规范 · 画面量化对齐门禁

> **v1.11 修正（门禁指标本身有洞）**
>
> v1.10 的 6 个指标只量亮度 / 色度 / 切点 / 静止，**量不出「构图是否多样」「有没有纹理和光影厚度」「有没有明暗段落」**。于是一支全片平涂的片子，只要切点够、亮度抖两下也能 PASS。v1.11 新增 3 项：
>
> | 新指标 | 量什么 | 对应反馈 | FAIL 改哪层 |
> |---|---|---|---|
> | `composition` | 帧间结构差异 / 构图多样性 | 「每屏构图都不同」 | `16-scene-composition.md` + `SceneKit` |
> | `texture` | 高频细节能量（颗粒 / 边缘 / 光影层次） | 「零纹理、零投影、零景深」 | `17-material-light.md` + `LightKit` |
> | `dark_ratio` | 深场帧占比 | 「全片无明暗段落切换」 | `LIGHT_PRESETS` 配比 + `05` 光照层 |
>
> 另加 `asset_coverage`（素材清单覆盖的镜头页比例，从配方卡读入，非纯视频指标）。**v1.14 起再拆出 `external_asset_coverage`（外部素材页 / 总页，下限 0.05）与 `rendered_preview_coverage`（本地渲染预览页 / 总页，只报告）**：旧指标含本地渲染示例图，一支片子可以覆盖率 47.6% 却一次联网检索 / AI 生成都没走过。口径见 `12` §0.1，判定见 §4。**任一 FAIL 不得交付**。

> **这份文件的立场**：用户指出「参考片和我方成片差得远」时，答案不是「把这条片子重调一版」，而是**把差距映射到 skill 的哪一层、把那一层补上**，让以后所有片子不再犯同一个错。
> 一次性改工程里的 `Chrome.tsx` / `Scenes.tsx` 属于**反模式**——bug 会原样复发在下一支片上。

## 0. 为什么要有这道门禁

v1.9 之前，本 skill 对「画面好不好」只有两类判据：**主观目测**（配方卡里写「原片节奏偏慢」）+ **开头 15 秒的硬指标**（≥6 页）。正片只有「一页 4~15 秒 / 不超过 15 秒」这类宽松上限，成片验收全靠抽几张静帧看有没有溢出。

结果是：一支完全合规的片子（`motion-lib-intro-v3`，逐句对轴、静帧 39 张全部正常、`tsc` 0 错误、音画同步）在整体观感上和参考片差了一大截，而且**配方卡把结论写反了**——实际参考片 21.6 次切/分，配方卡却写「原片单页停留偏长，我方按铁律加快切点」。

根因不是执行失误，是 **skill 缺少「全片级、可量化、能与参考片对照」的验收层**。本文档补这一层。

---

## 1. 校准样本：V3 复盘实测

用 `scripts/visual_parity.py` 对同一对片子实测（口径见 §2）：

| 指标 | 参考片 125s | V3 成片 161s | 成片 / 参考 |
|---|---|---|---|
| `cuts_per_min`（scene>0.20） | **21.60** | 1.49 | 0.069 |
| 强切次数（scene>0.40） | 23 | 0 | — |
| `motion`（帧间亮度差） | **35.86** | 4.51 | 0.126 |
| `lum_std`（全片明暗起伏） | **59.88** | 9.84 | 0.164 |
| `max_static_run`（最长静止段） | 3s | 7s | 2.33 |
| `chroma`（YUV 色度强度） | 0.0519 | 0.0326 | 0.628 |
| `edge_ratio`（边缘占比） | 0.0464 | 0.053 | 1.142 |
| `lum_range`（帧内明暗跨度） | 79.90 | 76.98 | 0.963 |

**读法（重要）**：

- 最致命的三项是**切点密度、运动量、明暗起伏**，都差了一个数量级；静止段 7s 也超了铁律四的 3s 上限。
- 之前判断「参考片是素材驱动、V3 纯代码所以质感差」**方向对，但证据不是 `edge_ratio`**：V3 的纸纹与文字线条让边缘密度反而更高。真正的证据是 `lum_std`——参考片在黑场碎片与亮白卡之间大幅切换，V3 从头到尾是一个暖白纸底。
- `chroma` 在 YUV 口径下两片都低，别拿旧版 RGB HSV 的饱和值（0.211 / 0.064）套到本门禁上；它只作相对判据。

---

## 2. 指标口径与命令

`scripts/visual_parity.py` 只依赖 **ffmpeg + Python 标准库**（`signalstats` / `tblend` / `edgedetect` / scene detection），不需要 numpy / OpenCV / PIL；所有统计在 `fps=1, scale=192:108` 上做，两片同口径。

| 指标 | 定义 | 反映什么 | 失败含义 |
|---|---|---|---|
| `cuts_per_min` | scene score > 0.20 的切点数 / 分钟 | 镜头节奏 | 页挂太久、总览页复用不换景别 |
| `strong_cuts` | scene score > 0.40 | 大幅换场 | 缺少场景级变化 |
| `motion` | 相邻 1fps 帧 `tblend=difference` 的平均亮度差（0~255） | 镜头 / 元素整体运动量 | 只有淡入，没有推拉平移 |
| `lum_std` | 每帧 `YAVG` 的全片标准差 | 明暗场景变化 | 全片一个亮度平台 |
| `lum_range` | `YHIGH − YLOW` 均值 | 帧内光影层次 | 画面平、没有前后景 |
| `chroma` | `SATAVG / 180` 归一（0~1） | 色彩能量 | 偏灰、强调色覆盖不足 |
| `edge_ratio` | `edgedetect` 后 `YAVG / 255` | 画面结构密度 | **不能单独判断素材多少**，只兜底「纯色平铺」 |
| `max_static_run` | 连续 `motion < 3` 的最长秒数 | 静止段 | 违反铁律四 |
| `composition`（v1.11） | 1fps 缩略图分块灰度直方图的**相邻帧距离均值 + 全片帧型聚类数** | 构图 / 场景多样性 | 全片一套版式、留白率极高；`16` §2 配额没落地 |
| `texture`（v1.11） | `edgedetect` 与高频差分能量 / 帧内局部对比，量颗粒、投影层次、光影厚度 | 高频细节与材质 | 纯 CSS 平涂、零噪点零投影；`17` §1 没落地 |
| `dark_ratio`（v1.11） | `YAVG < 70` 的深场帧占比 + 亮/暗段切换次数 | 明暗段落切换 | 从头到尾一张暖白纸；`LIGHT_PRESETS` 配比不对 |
| `asset_coverage`（v1.11） | 配方卡素材清单覆盖的镜头页 / 总镜头页（含本地渲染预览） | 图像资产用量 | 全程文字 + 细线，退回纯代码；`12` §0 覆盖率没落地 |
| `external_asset_coverage`（v1.14） | `external_shots / total_shots`，只算联网检索 / AI 生成 / 用户自有的页 | 外部素材用量 | 覆盖率全是本地渲染预览，检索与生成通道一次没用；`12` §0.1 / §3.4 |
| `rendered_preview_coverage`（v1.14） | `rendered_shots / total_shots`，本地渲染示例图 / 组件实例页 | 产物实例展示量 | 只报告、不设下限，避免误伤「展示自己画风库」这类题材 |

> v1.11 四项都用同一套 `fps=1, scale=192:108` 采样，与旧指标同口径、可跨机器复现；三个覆盖率指标例外，它们读配方卡的素材清单 JSON，没传 `--assets` 时只报告不判定。**v1.14 的两个细分指标只在清单提供 `external_shots` / `rendered_shots` 时参与判定**，旧片子不会因缺字段突然挂掉；`external_asset_coverage` 下限 0.05（约 21 页里 1 页），可用 `--overrides` 按题材调整。
>
> **`texture` 门槛 1.0 是实测校准值**（v1.11.1）：同一算法下纯平涂片 ≈0.01、带噪点/实拍/投影的正常成片 ≈1.3~1.7；早期设成 2.0 会把合格片误杀（连带强噪点的测试片也只有 1.63）。判定意图是拦住「零高频细节」，不是要求噪点铺满。

```bash
# 阶段 1：拆完参考片立刻建基线，写进工程
python scripts/visual_parity.py --reference source/reference.mp4 \
    --out analysis/parity-baseline.json

# 阶段 6：成片门禁（FAIL 退出码 1）
python scripts/visual_parity.py --render output/final.mp4 \
    --baseline analysis/parity-baseline.json --check

# 模式 B（无参考片）：用内置保守下限
python scripts/visual_parity.py --render output/final.mp4 --check

# 复盘两片差距
python scripts/visual_parity.py --reference source/reference.mp4 \
    --render output/final.mp4 --json analysis/qc/parity.json
```

判定：有参考片时取 `max(内置下限, 参考片 × 相对系数)`，系数见脚本 `RELATIVE`；`max_static_run` 是上限，取 `max(内置上限, 参考片 × 1.8)`。**不要求 1:1 复刻参考片**——那会变成搬运，只要不跌破下限。

---

## 3. 差距 → skill 缺陷 → 落点（核心映射表）

用户提出的每一个观感维度，都必须落到一层可修改的 skill 资产：

| 差距维度 | 具体表现（V3） | skill 原有缺陷 | 本次修在哪一层 |
|---|---|---|---|
| **节奏** | 4 次切 / 161s；总览页复用时只改高亮，画面几乎不动 | `04` 正片只有 4~15s/页与 ≤15s 上限，无全片切点密度；`01` 配方卡靠目测且没有量化字段 | `01` 配方卡新增「量化基线」节；`04` §正片节奏配额；`15` 阶段 6 门禁 |
| **镜头运动** | `motion` 4.51；只有 7 帧淡入 + 36px 上滑 | `assets/components/ShotEngine.tsx` 只有页面转场，**没有镜头层**；`motion-lib` 31 个效果全是「元素动作」 | `ShotEngine` 新增 `camera` 字段（push / pull / pan / tilt / parallax / handheld）；`04` 每页强制标景别 |
| **光影** | `lum_std` 9.84，全片一个暖白纸底 | `05` 只有安全区与色板，没有明暗场景配额；`12` 素材是软门、无覆盖率 | `05` §光照/明暗层；`12` §0.1 素材覆盖率目标；`15` 把 `lum_std` 列入门禁 |
| **画面内容** | 7 章全用代码版式，无真实素材 / 录屏 / 景别变化 | `12` 写的是「按需」，实操时 100% 退回代码；配方卡没有素材占比字段 | `12` 加覆盖率目标（模式 A 按参考片，模式 B ≥30% 页有非代码元素）；`04` 镜头表增加 `beats` / `camera` |
| **色彩** | `chroma` 只有参考片 63%；大面积白 | 画风选型只看主题适配，不看参考片色彩能量；60 个画风没有能量标签 | `style-lib` 新增 `energy` 派生评级并写进 `INDEX.md` / 每张 `STYLE.md`；`STYLE-DIRECTOR.md` §2.5 二次裁决 |
| **构图** | 居中卡片 + 底部字幕，全片一个景别 | `04` 镜头表 DSL 只有 `from` / `Comp`；`05` 只管安全区 | `04` 镜头表加 `camera` 与「每章 ≥2 种景别」；`15` 用 `cuts`/`motion` 兜底 |
| **清晰度** | `risograph` 套印重影让大字发虚；480×270 预览图放大当画中画 | `STYLE-TECHNIQUE` 只有「字幕条可读」一句软要求；校验脚本无对比度/重影断言；预览图无使用尺寸下限 | `style-lib` 新增 `legibility` 评级（A/B/C）+ 最小标题字号 + 硬过滤；`validate_styles.py` 加断言；画中画示例图必须 ≥960×540 |
| **风格** | 画风本身合规（整片 1 slug），但选它时没考虑「大字信息型」 | `STYLE-DIRECTOR` 的冲突裁决只有「不适合 > 适合 > 好看」 | 增加**可读性优先**与**色彩能量**两条前置裁决 |
| **整体质感** | 每项单看都合格，合起来和参考片不像 | **阶段 6 没有「成片 vs 参考片」的量化门禁**，只能等人肉眼反馈再返工 | `06` 新增成片级验收步骤；`SKILL.md` 铁律第 9 条 + 交付清单勾选项 |
| **构图（v1.11）** | 七章共用一套固定框，留白率极高 | 「整片 1 个画风 slug」被误读成「整片一套版式」；`Video.example.tsx` 把 Chrome 五件套全局常驻 | `16-scene-composition.md` + `SceneKit`（10 场景 / `SceneChrome` 显隐 / `makeSceneShots`）；`composition` 指标 |
| **厚度（v1.11）** | 零投影、零发光、零景深、零纹理 | `StyleKit` 只有 CSS 平涂，没有光照模型；门禁 6 指标量不出高频细节 | `17-material-light.md` + `LightKit` / `DepthKit`；`texture` 指标 |
| **画面内容（v1.11）** | 全程文字 + 标签 + 细线，无任何图像资产 | `12` 元素关否决满屏实拍、只写检索没写生成、覆盖率是软目标 | `12` §0 两类素材 + §3.0 生成通道；`asset_coverage` 指标 |
| **明暗段落（v1.11）** | 从头到尾一块暖白纸，无明暗切换 | `lum_std` 只量亮度方差，不量「深场帧占比」 | `LIGHT_PRESETS` 配比；`dark_ratio` 指标 |

---

## 4. 三阶段门禁（不新增确认门）

### 阶段 1 · 建基线（模式 A 必做）

拆完参考片**必须**跑 `--reference … --out analysis/parity-baseline.json`，把下面这节写进 `analysis/配方卡.md`，字段不许留「待定」：

```markdown
## 量化基线（由 scripts/visual_parity.py 产出，禁止目测填写）
- 基线文件：analysis/parity-baseline.json
- cuts_per_min / strong_cuts / motion / lum_std / chroma / max_static_run：__
- 参考片明暗结构：__（有没有黑场 / 亮场交替、大致占比）
- 参考片素材类型：__（实拍 / 录屏 / 卡通 / 纯图形），占比估计 __
- 我方目标：切点密度 ≥ 基线×0.45、运动量 ≥ 基线×0.45、明暗起伏 ≥ 基线×0.60
- 覆盖项（题材确实不适用时写理由）：__
```

**禁止**再写「原片节奏偏慢」这种没有数据支撑的主观结论。模式 B 没有参考片时，本节写「模式 B：采用内置下限」，并直接跑 `--check`。

### 阶段 4 · 把指标翻译成镜头配额

配方卡的数字必须在镜头表里落地，否则等于没写：

| 基线指标 | 分镜动作 |
|---|---|
| `cuts_per_min` 高 | 拆页：一页只扛 1~2 句；总览页复用时**换景别或换 camera**，不能只改高亮位。**v1.13.1：下限不是「越碎越好」，密度也不是硬配额**；分屏数量由内容与参考片定，密度高时对照基线确认没有短页簇与重复帘幕，`motion` 靠页内 beat 与缓推轨补（`04b` §1） |
| `motion` 高 | 每页标 `camera`（至少 `push` / `pan` / `parallax` 之一），并给页内 ≥2 个 beat（元素错峰进场 / 数字滚动 / 遮罩揭示） |
| `lum_std` 高 | 安排 ≥2 种明暗场景（如深底冲击页 ↔ 亮底解释页），不是整片一张底板；同一画风 slug 下切换 `StyleStage` 的明暗变体或叠一层可控光照 |
| `max_static_run` 短 | 任取 3 秒抽 3 帧必须不同；静止元素 >3s 挂缓推 / 缓移 |
| `chroma` 高 | 选 high-energy 画风，或提高强调色在主体区的覆盖，不是加第二个强调色 |
| 参考片是素材驱动 | 按 `12` §0.1 定覆盖率，A/B 档页写进素材清单 |

> **v1.13.1：阶段 4 加一道「镜头节奏」静态门禁**（`04b-shot-rhythm.md` §4）。
> `cuts_per_min` 只有下限，量不出「每页 1.8 秒、每个切点叠 15 帧帘幕」这种碎屏闪烁——
> 实测一支把一句拆 3 页的成片 32.5 次/分照样全 PASS，用户却反馈「一直闪很影响观看」。
> 所以镜头表一出来就跑，**不用等 20 分钟渲染**：
>
> ```bash
> python scripts/shot_rhythm_scan.py --src src/scenes/Scenes.tsx \
>     --scenes data/scenes.json --timeline data/timeline.json \
>     --check --require-fx --json analysis/qc/shot-rhythm.json
> ```
>
> **门禁只卡结果与硬规则**：连续 ≥3 个正片短页（HARD）、转场相邻重复 / 全片单一 / 种类不足 / 声明要过渡却纯硬切（HARD）；切点密度软上限、同句多屏等一律 WARN 人工裁决。**分屏数量不设配额**（用户明确「一行台词一页也不是硬性要求」），`--scenes` 只给 WARN 补上下文。
> `--require-fx` 只在配方卡选了 `RHYTHM_FX` 档（画面间不要硬切）时加；同时过
> `validateShotRhythm(SHOTS)` 运行时自检。判定项、WARN 人工裁决与 FAIL 映射见 `04b` §4。
> 阶段 6 的 `visual_parity.py` 仍照跑：一个查镜头表结构，一个查成片像素，互不替代。

### 阶段 6 · 成片验收（硬门禁）

1. 静帧目检、`08` 自检卡（含 v1.11 质感 / 构图 / 运镜三条）、开头 15 秒专项 —— 照旧。
2. **跑 `visual_parity.py --check`**（11 项指标；清单提供 `external_shots` 时追加 `external_asset_coverage`），把输出贴进 `analysis/qc/`；**任一 FAIL 不得交付**。
3. **场景序列单独验**：把镜头表的 `scene[]` 喂给 `validateSceneSequence(seq, 8)`，必须返回空数组；同时传 `--assets analysis/素材清单.json` 让三个覆盖率指标参与判定。**阶段 4↔5 还要跑 `asset_sourcing_scan.py --check`**：来源 URL / 授权 / AI 提示词可追溯是 HARD，题材配额只给 WARN，规范见 `12` §9。
4. FAIL 时按脚本输出的 `→ skill 文件` 回到对应层改，再重走阶段 4~6。
5. **可读性单独验**：`style-lib/styles/QUALITY.md` 的 `legibility` 评级、主标题字号下限、画中画示例图分辨率，见 `14` §6。
6. **抽帧放大 200%** 复核质感四件套（`17` §7）——量化指标过了也可能只是「噪点够多但没投影」，主观目检不能省。

> 这道门是**自动检查**，不是用户确认。G1 / G2 仍是整条流水线仅有的两道阻塞门，**不新增第三道门**。

---

## 5. FAIL 之后：改 skill，不是改单片

决策树（每一项都指向可复用资产）：

```
cuts_per_min / max_static_run 低
  → 改 04 的节奏配额 + 08 铁律四判据 → 镜头表重排 → 重渲
motion 低
  → 用 ShotEngine 的 camera 能力（若缺失，说明 skill 能力有洞，先补组件）
  → 在 04 写清「每页必须标 camera」，别只在某个工程里手写 transform
lum_std 低
  → 05 补光照/明暗层规范；12 补明暗配比 → 分镜表加场景类型
chroma 低
  → style-lib 的 energy 评级 + STYLE-DIRECTOR 二次裁决；选画风时就把色彩能量纳入
清晰度被吐槽
  → style-lib 的 legibility 评级 + validate_styles.py 断言；
    把「可读性不合格的画风禁止用于大字信息片」写进 STYLE-DIRECTOR
composition 低 / 每屏构图雷同
  → 改 16 的场景配额；镜头表用 makeSceneShots() 而非手写 Scenes.tsx；
    确认 Video.tsx 没有把 Chrome 五件套全局常驻
texture 低 / 「平、白、没厚度」
  → 改 17 的质感四件套；页面套 LightStage / SoftShadow / Specular / Grain，
    不要只用 StyleStage 的 CSS 平涂
dark_ratio 低 / 全片一个亮度平台
  → 改 LIGHT_PRESETS 配比（≥3 种、dark/black 占 25~40%、相邻页不同）
asset_coverage 低 / 全程无图像资产
  → 改 12 §3.4：按决策树选通道放行背景板，别退回代码
external_asset_coverage 低 / 覆盖率全是本地渲染预览
  → 改 12 §0.1 + §3.4：真实物件走联网检索、虚构氛围走生成，清单补 external_shots；或跑 asset_sourcing_scan.py 看 WARN 裁决
某类差距反复出现
  → 说明缺的是一条规则或一个组件，先补到 skill，再回到工程应用
```

**反模式**（出现即判本次返工无效）：

- 只在 `<workdir>/remotion-project/src/` 里手调某个颜色 / 加个 transform，skill 一字未改。
- 用「这次主题特殊」解释 FAIL，却不在配方卡里写覆盖理由。
- 把参考片的镜头数硬抄过来（1:1 复刻 = 搬运，且会与原创口播稿对不上轴）。
- 为了过 `cuts_per_min` 而在同一页内无意义闪切；切点必须跟着 `timeline.json` 的台词锚点。
- 拿 `edge_ratio` 当「素材用得够不够」的证据（见 §1）。

---

## 6. 例外与覆盖

纯板书推导、单页金句、极简数据片这类题材，切点密度天然低于泛娱乐剪辑片。允许在配方卡「覆盖项」里写明理由，并用 `--overrides '{"cuts_per_min":4}'` 放宽下限；**但 `motion` 与 `max_static_run` 不放宽**——铁律四（静止 >3s 必须挂运动）是底线。

## 7. 版本

- v1.10.0 新增。触发它的是一次真实返工：V3 与抖音参考片的对比分析（数据见 §1）。那次分析如果只用来改 V3，下一支片会原样复发；因此沉淀成本门禁 + `ShotEngine.camera` + `style-lib` 可读性/能量评级三处**能力型改动**。
