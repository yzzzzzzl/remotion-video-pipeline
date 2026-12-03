# 镜头节奏：一句一屏 + 转场多样化（v1.13）

> **优先级裁决（冲突时以本文为准）**
>
> `04-shot-design.md` 的 v1.11 修正第 1 条写「单页 2~4 秒、一句台词允许配 2 页」，`04` §节奏模式鼓励「解释页每页只承担 1~2 句」，两处合起来会被 agent 读成「一行台词 = 一页」。**那是节奏基线，不是分镜单位**。本文把分镜单位改回「语义句」，并处理「默认硬切」与「不要硬切」的两档冲突。
>
> 三条不改：G1 / G2 仍是仅有的两次打断、默认横屏 1920×1080、画面四条铁律。本门禁是自动检查，**不新增确认门**。

---

## 0. 触发本次规则的返工实录

一支 21 句 / 7 章 / 48s 的 skill 介绍片，用户逐句看完后反馈：

> 「能把 codex，Claude Code 或者任何一个 AI Agent 变成会做视频的剪辑师。这句话 1 屏就行不用分这么多屏，一直闪很影响观看。支持联网搜索，代码生成，AI 生成等多种素材获取方式这句话也是。」

诊断：这两句在稿子里被拆成 3 行 / 2 行用于对轴，镜头表就照着行数写了 3 个 / 2 个 `fx()` 镜头页。每个切点还叠一层 15 帧特效转场帘幕，于是约 1.8 秒闪一次，观众还没读完一屏就换页。

| 位置 | v3 | v4 | 效果 |
|---|---|---|---|
| 第 1 章「Codex / Claude Code / 任意 Agent / 剪辑师」 | `from: 1 / 2 / 3` 三页（两 logo → 8 logo → 大字） | `from: 1` 一页，8 个 logo 同屏，末句浮出大字 | 6s 内 0 次切页 |
| 第 3 章「联网搜索 / 代码生成 / AI 生成」 | `from: 0 / 1` 两页（两卡 → 三卡） | `from: 0` 一页，三卡同屏，末句渐显底部说明 | 5.6s 内 0 次切页 |
| 成片 | 26 次切镜 / 32.5 次·分⁻¹ | **23 次切镜 / 28.75 次·分⁻¹** | 抽帧确认整段稳定、无遮罩、字幕对轴不变 |
| 量化门禁 | — | `visual_parity.py` 11 项全 PASS | 节奏降下来了，运动量 / 明暗 / 质感未退化 |

关键结论：**切镜少了，片子反而更好看**。`cuts_per_min` 在 `15-parity-gate.md` 里只有下限（防止一镜到底），它没有上限，所以「碎屏闪烁」一直是门禁盲区——这正是新增 `shot_rhythm_scan.py` 的原因。

---

## 1. 台词行 ≠ 镜头页：一句一屏

### 为什么会有这个坑

`data/scenes.json` 按行拆是为了**音画对轴**：`timeline.lines[i]` 逐个绑 `startFrame`，字幕和动画锚点都靠行索引。agent 顺手把 `lines` 当成镜头表，写出 `from: 0,1,2,3...` 一一对应，稿子拆得越细，画面切得越碎。

**分镜的单位是「一个说完的意思」（语义句），不是稿子的一行。** 行只是时间戳。

### 判据

- **语义句**：从上一句句末标点（`。！？；`）之后起，到下一句句末标点为止的连续若干行。以 `，`/`、`/无标点结尾的行，都还属于同一句，不许在它后面切页。
- **一句一屏**：一个语义句默认只用 1 个镜头页。跨 2~4 行时，页内用 `at(i)` 让元素按台词依次渐显，而不是换页。
- **允许 2 屏的唯一情形**：这一句里确实有**两个独立信息块**（如「底座是 Remotion」→「因此能把 Agent 变成剪辑师」），且拆开后每屏都有可辨认主体。要在配方卡写明理由。
- **禁止 ≥4 屏拆一句**（HARD），2~3 屏给 WARN 由阶段 4 人工裁决。

### 例外（不按一句一屏）

1. **第 0 章开场**：`10-first-15s.md` 的帧级快切（≥6 页、单页 ≤2.5s）优先，开场不受本文约束。
2. **并列要点总览页复用**：`04` 节奏模式里「第一 / 第二 / 第三」的总览页回到同一页点亮下一条，是结构锚点，合法。
3. **参考片确实快节奏**：模式 A 拆解出基线 `cuts_per_min` 明显高于内置下限时，在配方卡写明覆盖理由并保留 `shot_rhythm_scan.py` 的 WARN 记录。

### 单页时长

`04` 的「2~4 秒、上限 6 秒」是**防长页静止**的上限，不是催着切页的下限。合并长页按「这句话说完为止」定长（实测 5.6~5.9s 完全可接受），但必须满足 `08-screen-rules.md` 铁律四：静止元素 >3s 要挂永动 / 缓推动效，`visual_parity.py` 的 `max_static_run ≤6s` 仍要过。

---

## 2. 合并模式（可直接抄的实现）

把多页合成一页时，**动的只能是元素，不能是整页**：

```tsx
// 行 1~3 合并为一页：主体一次铺齐，末句才浮出结论
fx(1, "diagonal-wall", "light", "dolly-in", ({ local, at }) => {
  const p = interpolate(local - at(3), [0, 16], [0, 1], CL); // 锚到最后一句
  return (
    <AbsoluteFill>
      <AgentGrid local={local} />                    {/* 8 个 logo 错峰渐入 */}
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 248,
        textAlign: "center", fontSize: 60, fontWeight: 900,
        opacity: p }}>会做视频的剪辑师</div>
    </AbsoluteFill>
  );
}, "minimal", 1.16, false, "wipe"),
```

四条约束：

1. **字幕不受影响**：`SubtitleBar` 由 `<Video>` 按全局 `timeline` 渲染，合并不改变逐句对轴。别为了「配合画面」去改 `scenes.json` 的行。
2. **页内节奏靠 `at(i)` / `vis(local, i*gap)`**：元素错峰进场、焦点顺序点亮、结论在 `at(末句)` 浮出。铁律一「禁止整页出现」与铁律三「查字幕不估」在长页里反而更容易做到。
3. **长页只用缓推轨**：`camera: "dolly-in"` + `zoom 1.12~1.18`。`crash-zoom` / `whip` / `orbit` / `shatter-out` 在 5~6 秒的页上会晕，也会把「稳定一屏」重新晃成「一直动」。
4. **转场只在页首 1 次**：合并后页内不再叠 `TransitionCover`。每少一次切页，就少一层 15 帧帘幕——这是「不闪」的直接来源。

> 反例：为了保留原来三页的视觉，把它们做成页内三段 `if (local > at(2))` 整页替换。**那还是切屏**，只是没走 `ShotSequence`。整页替换一律禁止，只允许元素的增减 / 渐显 / 高亮。

---

## 3. 转场不能全片单一

### 3.1 两档裁决（解决与 `04`「默认硬切」的冲突）

| 档位 | 何时用 | 镜头表怎么写 | 门禁 |
|---|---|---|---|
| `RHYTHM_CUT`（默认） | 追求切点密度、参考片节奏快、用户没提过渡 | 正片 `transition` 留空 / `"cut"`，章界可用 `"fade"` | `shot_rhythm_scan.py` 不加 `--require-fx`；只查碎屏与 from 顺序 |
| `RHYTHM_FX` | 用户说「不要硬切 / 要有特效过渡」、广告片 / 整改片 | 所有切点换成 5 种特效转场之一，且**必须多样化** | 加 `--require-fx`；纯 `cut` 直接 FAIL |

**在配方卡里写明选了哪档**。v1.11 之后 ShotEngine 支持 7 种转场（下表），但「能写」不等于「会换」——实测最容易被写死成全片 `"wipe"` 或全片 `"fade"`，用户明确禁止。

### 3.2 七种转场与适用场景

| 值 | 行为 | 适合 |
|---|---|---|
| `cut` | 硬切，无覆盖层 | `RHYTHM_CUT` 正片默认；切点密度基线 |
| `fade` | 7 帧淡入 + 36px 上滑 | 章与章之间的柔和过渡；**不要全片用** |
| `iris` | 圆形光圈从中心揭开（15 帧） | 开场 / 亮场转亮场、聚焦主体 |
| `wipe` | 左→右帘幕推走 + 8px 亮边 | 信息递进、列表展开 |
| `blinds` | 6 条百叶错峰横向收起 | 多元素 / 卡片墙页入场 |
| `zoom` | 满屏色块放大退去 | 结论页、数字冲击页 |
| `flash` | 亮场一闪淡出 | 节奏重音、特效展示页 |

`transitionTone` 可覆盖帘幕颜色（默认暖金 `#C9A227`），按整片画风 accent 改。

### 3.3 硬配额

- **相邻两个镜头不得用同一种转场**（`cut` 豁免：它是节奏基线，不是「转场方式」）。
- **全片特效转场 ≥3 种**，推荐 4~5 种都用上。
- **单一转场占比 ≤45%**（软上限，给 WARN）。
- **章界与章内混用**：不要只在每章开头换一次、章内全一样。
- **禁止全片只用一种**（HARD），包括全片 `fade`、全片 `wipe`、全片 `cut` + `--require-fx`。

### 3.4 实现

```tsx
import {
  ShotSequence, TRANSITION_KINDS, FX_TRANSITIONS,
  pickTransition, validateShotRhythm,
} from "./components/ShotEngine";

// ① 生成器：步长 2 与 5 互质，连续 5 次覆盖全部且相邻不重复，纯确定性
const tr = (i: number) => pickTransition(i, /* seed */ chapterId);

// ② 手写表也行，但要过运行时自检
const issues = validateShotRhythm(CH1_SHOTS);   // 返回空数组才进渲染
```

`ShotDef.transition` 类型是 `TransitionKind`（7 种），`transitionTone?: string` 控制帘幕色。渲染时 `ShotSequence` 只在镜头头 `FX_FRAMES = 15` 帧叠 `TransitionCover`，之后完全不占开销。

---

## 4. 门禁与挂点

**阶段 4（出镜头表后、渲染前）——静态门禁，不用等 20 分钟渲染：**

```bash
python scripts/shot_rhythm_scan.py \
  --src src/scenes/Scenes.tsx \
  --scenes data/scenes.json \
  --timeline data/timeline.json \
  --check --require-fx \
  --json analysis/qc/shot-rhythm.json
```

`--src` 直接扫 `fx(...)` 调用与手写 `{ from: N, ... }` 对象，零额外产物；章节组件不按 `HookScene / ChNScene / EndScene` 命名时，改用 `--shots analysis/shot-plan.json` 显式给镜头表。

| 判定 | 级别 | 含义 |
|---|---|---|
| `fragmented_sentence` | HARD | 同一语义句被拆 ≥4 屏 |
| `split_sentence` | WARN | 同一语义句用了 2~3 屏，人工确认是否两个独立信息块 |
| `transition_repeat` | HARD | 相邻镜头转场相同 |
| `single_transition` / `transition_variety` | HARD | 全片一种 / 少于 3 种特效转场 |
| `all_hard_cut` | HARD | 声明 `--require-fx` 却没有特效转场 |
| `from_order` | HARD | `from` 非递增 |
| `short_flash_cluster` | HARD | 连续 ≥3 个正片页 <1.6s |
| `transition_dominance` / `short_screen` / `no_fx_transition` | WARN | 占比过高 / 单页偏短 / 纯节奏基线档 |

**阶段 6（成片）**仍跑 `visual_parity.py --check`：它量的是运动量、明暗、质感、切点密度；本文门禁量的是**镜头表结构**。两者互补，不能用其中一个替代另一个。

**脚本自检**：`python scripts/shot_rhythm_scan.py --selftest`（合规样例 PASS、违规样例命中四类 HARD）。

**v4 实测**：17 个镜头、16 个特效切点、5 种转场（`iris`6 / `wipe`5 / `flash`2 / `blinds`2 / `zoom`1）、无相邻重复、`--check` PASS；5 条 `split_sentence` WARN 与 1 条 `short_screen` WARN 留作人工裁决记录。报告落在 `analysis/qc/shot-rhythm.json`。

### FAIL 之后改哪一层

| FAIL 项 | 回到 | 动作 |
|---|---|---|
| `fragmented_sentence` / `split_sentence` | 本文 §1 / §2、`04` 镜头表 | 合并 `fx()`，页内改用 `at(i)` 渐显 |
| `transition_*` / `all_hard_cut` | 本文 §3、`ShotEngine.tsx` | 用 `pickTransition()` 重排转场表，补 `transitionTone` |
| `short_flash_cluster` | 本文 §1 例外 + `10` 开场 | 合并长页；开场短页保留但确认 `noFadeIn` |

按 `15-parity-gate.md` §5 的老规矩：**改镜头表 / 改 skill 模板，不是只在工程里手调这一条片子**。

---

## 5. 渲染前自检卡

- [ ] 镜头表按**语义句**划分，不是按 `scenes.json` 的行；以 `，`/、`、`/无标点结尾的行后面没有切页
- [ ] 一个语义句 ≥4 屏的已合并；2~3 屏的已在配方卡写明「两个独立信息块」理由
- [ ] 合并页内只有元素增减 / 渐显 / 高亮，没有 `if (local > …)` 整页替换
- [ ] 合并页锚点用 `at(末句)`，机位是 `dolly-in` 缓推（zoom 1.12~1.18），无 `crash-zoom` / `whip`
- [ ] 配方卡写明 `RHYTHM_CUT` / `RHYTHM_FX` 档位
- [ ] `RHYTHM_FX` 档：相邻转场不重复、全片 ≥3 种、无一种占比 >45%、帘幕色跟整片 accent
- [ ] `validateShotRhythm(SHOTS)` 返回空数组；`shot_rhythm_scan.py --check` 通过（WARN 已逐条裁决）
- [ ] 抽帧确认合并段内任意两帧主体都在场、无转场帘幕；字幕仍逐句对轴
- [ ] `visual_parity.py --check` 11 项全 PASS（切点降了但运动量 / 明暗 / 质感没退化）

---

## 6. 反面案例

- **按行生成镜头表**：`lines.map((_, i) => fx(i, ...))` —— 本次返工的根因，稿子拆得细就一直闪
- **并列词逐个切页**：「联网搜索 / 代码生成 / AI 生成」三张卡分三页进，观众读完第一张就换屏
- **合并时用整页替换**：`local > at(2) ? <PageB/> : <PageA/>`，等于把切页藏进组件里，闪照旧
- **合并长页还用急推/甩镜**：稳住了切页却晃起机位，另一种「一直动」
- **全片 `"wipe"`**：因为「用户说不要硬切」，于是每个切点都写同一个特效，形式上不硬切、观感上更单调
- **全片 `"fade"`**：v1.9 之前的毛病，切点被磨没，`cuts_per_min` 掉到参考片 7%（`15` §1）
- **只在章界换转场、章内全一样**：`RHYTHM_FX` 档的伪多样化，`--check` 会命中 `single_transition` / `transition_repeat`
- **为了过 `cuts_per_min` 下限拒绝合屏**：下限是防一镜到底，不是要求每秒都切；碎屏该合就合，`motion` 靠页内元素与缓推轨补
