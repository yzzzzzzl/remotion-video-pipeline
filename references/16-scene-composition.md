# 阶段 4 / 5 · 场景与构图（v1.11）

> **一句话修正**：**画风统一 ≠ 构图统一。**
> 一支片仍然只用 1 个画风 slug（色板 / 字体 / 材质统一），但「场景类型」是**独立维度**，必须逐页轮换。
> v1.9~v1.10 把这两件事混为一谈，用「整片不换皮」把构图也锁死了，于是七章共用同一套「左上章标 + 右上圆章 + 中间文字框 + 底部黑字幕条 + 右下帧号」的固定框，留白率极高。

## 0. 用户反馈 → 该改哪一层

| 反馈 | 根因 | 落点 |
|---|---|---|
| 全程「文字 + 标签 + 细线」，无图像资产 | `12` 的「元素关」把满屏实拍也否决了；agent 找不到素材就 100% 退回代码 | `12` §0 解禁背景板 + 新增生成通道；`SceneKit` 的 `fullbleed` / `picture-in-picture` |
| 从头到尾一块平涂暖白纸 | `StyleKit` 12 种底板全是 CSS 渐变，没有光照模型；`Chrome.Background` 全局常驻 | `LightKit.LightStage`（7 种明暗 preset）+ `Chrome` 改为按场景显隐 |
| 镜头完全静止，只有元素淡入 | `camera` 最大 1.0→1.06、平移 72px，肉眼不可见 | `ShotEngine` 新增 `dolly-in` / `crash-zoom` / `orbit` / `whip` / `shatter-out` + `zoom` |
| 一屏一句、每屏 4.3 秒、7 章同版式 | `04` 的「4~15 秒/页」太宽松；镜头表靠手写，agent 自然复制一套组件 | 本文件 §2 配额 + `makeSceneShots()` 工厂 + `pickSceneSequence()` |
| 每屏构图都一样、主体占比小 | 缺「场景」这一层；`Video.example.tsx` 把 6 个 Chrome 组件全局常驻 | `SceneKit` 10 种场景 + `SceneChrome` 显隐 + 主体占比硬下限 |
| 平、静、白 | 门禁只量亮度/色度，不量构图多样性与高频细节 | `visual_parity.py` 新增 `composition` / `texture` / `dark_ratio` 指标 |

---

## 1. 三层关系（不要混）

| 层 | 粒度 | 管什么 | 代码源 |
|---|---|---|---|
| **画风** style-lib | **整片 1 个 slug** | 色板、字体、材质语言、调色 | `StyleKit.tsx` |
| **场景** SceneKit | **每页 1 个 scene** | 构图、主体占比、常驻框显隐、明暗段落、素材类型 | `SceneKit.tsx` |
| **动作** motion-lib | 每章 1 个主动作 | 元素进场、连线、滚动、停稳 | `MotionKit.tsx` |
| **光照** LightKit | 每页 1 个 preset | 主光 / 补光 / 轮廓光 / 暗角 / 颗粒 / 色温 | `LightKit.tsx` |
| **运镜** ShotEngine | 每页 1 个 camera | 机位变换与缩放 | `ShotEngine.tsx` |

画风通过 `palette` 注入 `SceneFrame`，场景与光照从配方表取默认值，动作仍走 `at(i)`，运镜走镜头表。**五层不互相改源码。**

---

## 2. 场景配额（硬指标，写进镜头表）

| 区间 | 页数 / 格数 | 场景种类 | 单页时长 | 明暗 preset |
|---|---|---|---|---|
| **前 15 秒** | **6~7 页** | **≥6 种，且相邻不同** | ≤2.5s，首屏 ≤1.5s | ≥3 种，深浅交替 |
| **正片每 20 格（40~60 秒）** | 20 | **8~10 种** | **2~4s，上限 6s** | ≥3 种，不连着两页同明暗 |
| **全片** | — | ≥8 种 | 无 >6s 的页 | `dark` / `black` 类占 25~40% |

- **相邻两页不得同场景**，也不得同明暗 preset（`validateSceneSequence()` 会报错）。
- **主体占比 ≥60%** 的页面不少于 75%；只有 `caption-lead` 允许高留白，且每章最多 1 页。
- 章节切换必须换场景类型，不能只换高亮位。
- 参考片那种「实拍 → 卡片墙 → 纯黑碎片墙 → 179 数字 → 黑底终端」的节奏，直接抄 `SceneKit.OPENING_SEQUENCE`。

> 旧的「一页 4~15 秒、一页至少扛 1~2 句」**只对纯解释页保留**；一旦参考片是快切/素材驱动，按上表把页拆到 2~4 秒，一句台词可以配 2 页（用页内帧节奏，见 `10` §2）。

---

## 3. 10 种场景（`SceneKit.SCENE_RECIPES`）

| scene | 构图 | 明暗 | 主体占比 | 运镜 | 资产 |
|---|---|---|---|---|---|
| `fullbleed` | **满屏实拍**（拱窗 / 绿植 / 窗光）+ 左下挤出字 | `window` 暖亮 | 0.85 | `dolly-in` | 必用实拍/生成图 |
| `center-type` | 居中 3D 挤出立体字 | `gold` 深绿金辉 | 0.62 | `crash-zoom` | 代码 |
| `triple-card` | 三卡横排悬浮屏幕 | `light` 米白 | 0.70 | `parallax` | 代码 |
| `diagonal-wall` | 斜向 3D 卡片墙 | `dark` 深绿 | 0.82 | `orbit` | 代码 |
| `terminal` | 黑底终端 / 数据轨 | `terminal` 纯黑 | 0.66 | `push` | 代码 |
| `fragment-wall` | 纯黑碎片墙 + 漂浮碎片 | `black` | 0.75 | `shatter-out` | 代码 |
| `number-impact` | 大数字机械翻牌 | `black` | 0.60 | `crash-zoom` | 代码 |
| `perspective-grid` | 3D 网格透视 + 地平线辉光 | `dark` | 0.72 | `dolly-in` | 代码 |
| `picture-in-picture` | 大画中画实拍 + 侧栏关键词 | `light` | 0.68 | `pan-right` | 建议实拍 |
| `caption-lead` | 极简金句 / 收束 | `gold` | 0.45 | `pull` | 代码 |

**色板锚点**（用户参考片）：深绿 `#1B3B2F` + 米白 `#F7F3EA` + 橙 `#D2691E` + 金 `#E9B44C` + 纯黑 `#050706`。`LIGHT_PRESETS` 已按这套色板配好，不要收敛成墨黑/砖红/深蓝灰三色。

---

## 4. 固定框解绑（重点）

`Video.example.tsx` 旧版把 `Background / ChapterTag / WaveAvatar / SubtitleBar / FrameCounter / ProgressBar` 写在 `<Video>` 顶层，**每帧都渲染**——这是「七章共用一个框」的直接原因。v1.11 起：

- `Background` **不再全局常驻**，底色由每页 `LightStage` 的 preset 决定（也是明暗切换的来源）。
- 其余 5 个组件作为 **slots** 传给 `SceneChrome`，按 `chrome` 等级显隐：

| 等级 | 章标 | 圆章 | 字幕 | 帧号 | 进度条 | 用在 |
|---|---|---|---|---|---|---|
| `full` | ✓ | ✓ | ✓ | ✓ | ✓ | `picture-in-picture`、常规解释页 |
| `minimal` | ✗ | ✗ | ✓ | ✓ | ✗ | 大部分 3D / 暗场页 |
| `none` | ✗ | ✗ | **✓** | ✗ | ✗ | 满屏实拍、碎片墙、数字冲击 |

- **字幕永远保留**（它是唯一时间基准），但可以换样式：亮场用黑条，暗场/满屏用浮动胶囊 + 描边，见 `05` §字幕。
- 每个场景配方都写死了推荐等级；`makeSceneShots()` 自动带上，**不要再在 `<Video>` 里全局渲染这 5 个组件**。

---

## 5. 落地代码（阶段 4 写镜头表，阶段 5 拷组件）

```bash
cp assets/components/{LightKit,DepthKit,SceneKit,ShotEngine}.tsx <workdir>/remotion-project/src/components/
```

```tsx
import { ShotSequence, ShotDef } from "./components/ShotEngine";
import { makeSceneShots, pickSceneSequence, validateSceneSequence, SceneSlots } from "./components/SceneKit";
import { getStyle } from "./components/StyleKit";

const SLUG = "gilded";                       // 整片 1 个画风
const palette = getStyle(SLUG).palette;      // 色板注入场景层
const slots: SceneSlots = { subtitle: <SubtitleBar line={sub} />, /* 其余按需 */ };

// 20 格自动轮换 9 种场景，避免手写镜头表时又变成一套版式
const seq = pickSceneSequence(20, /*seed=*/3, /*minDistinct=*/9);
const problems = validateSceneSequence(seq, 9);   // 必须为空数组

const CH1_SHOTS: ShotDef[] = makeSceneShots([
  { from: 0, scene: "fullbleed",       camera: "dolly-in",   zoom: 1.32,
    asset: "assets/showroom.jpg", keyword: "暖调展厅", noFadeIn: true },
  { from: 1, scene: "number-impact",   camera: "crash-zoom", zoom: 1.45, value: "179" },
  { from: 2, scene: "diagonal-wall",   camera: "orbit",      lines: ["结构", "材质", "光照"] },
  { from: 3, scene: "fragment-wall",   camera: "shatter-out", keyword: "拆开看" },
  { from: 4, scene: "terminal",        camera: "push",       lines: ["$ build --style"] },
  // …其余页按 seq 排，务必相邻不同场景、不同明暗
], slots, palette);

export const Ch1Scene = (p: SceneProps) => (
  <ShotSequence shots={CH1_SHOTS} local={p.local} len={p.len} lines={p.lines} />
);
```

`ShotDef` 新增字段：`scene` / `light` / `chrome` / `asset` / `keyword` / `zoom`。旧字段 `from` / `Comp` / `camera` / `intensity` / `transition` / `noFadeIn` 全部向后兼容。

---

## 6. 与四条铁律的关系（容易误判）

- **满屏实拍是合法「背景板」，不是「整页出现」违规**。铁律一管的是**信息元素**：关键词、数字、卡片、连线仍要错峰进场，卡 `at(i)`；背景板在 frame 0 就在场是允许的（实拍镜头本来就该先给环境）。
- 背景板上**不能叠大段文字**（铁律二），最多一个 ≤12 字关键词。
- 满屏实拍也要挂运动：`dolly-in` 1.0→1.32 + 光斑漂移 + 颗粒，否则仍会被 `max_static_run` 抓到。
- 素材面积上限 ≤40% 主体区**只适用于讲解页的「元素型素材」**；`fullbleed` / `picture-in-picture` 是背景板型场景，按 `12` §0 的新分类放行。

---

## 7. 逐页自检卡（并入阶段 5↔6）

- [ ] 相邻两页 `scene` 不同、`light` preset 不同
- [ ] 每 20 格 ≥8 种场景；`validateSceneSequence()` 返回空数组
- [ ] 单页 2~4s（≤6s），前 15s ≥6 页且 ≥6 种场景
- [ ] 主体占比 ≥60% 的页 ≥75%；`caption-lead` 每章 ≤1 页
- [ ] 没有在 `<Video>` 顶层全局渲染 Chrome 五件套；按 `chrome` 等级显隐
- [ ] 每页 `camera` 是强运镜之一（`dolly-in` / `crash-zoom` / `orbit` / `whip` / `shatter-out`），并写了 `zoom`
- [ ] 全片 ≥3 种明暗 preset，`dark` / `black` 类占 25~40%
- [ ] ≥30% 页有非代码元素（实拍 / 生成图 / 录屏 / 高清示例图），见 `12` §0
- [ ] `visual_parity.py --check` 的 `composition` / `texture` / `dark_ratio` 全部 PASS

## 8. 反模式

| 反模式 | 正解 |
|---|---|
| 以为「整片 1 个 slug」= 整片一个构图 | 画风统一，场景轮换，两个维度 |
| 把 `Chrome` 五件套写在 `<Video>` 顶层 | 作为 slots 交给 `SceneChrome` |
| 每章复制一份 `Scenes.tsx` 改文字 | 用 `makeSceneShots()`，镜头表只写 scene/camera/asset |
| 总览页复用只改高亮位 | 复用时**换场景类型**（如 `triple-card` → `diagonal-wall`），不只是换 hl |
| 为了过 `cuts_per_min` 在同一页内乱闪 | 切点绑台词锚点 + 换场景，见 `15` §5 |
| 满屏实拍被「元素关」否决，退回纯代码 | 背景板型场景合法，见 §6 与 `12` §0 |
| 只用 `push` 1.0→1.06 凑运镜 | 显式写强运镜 + `zoom` ≥1.25 |
