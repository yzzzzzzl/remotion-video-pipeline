# 阶段 5 补充规范 · 画风库 style-lib（64 个画风）

> **v1.11 修正（务必先读，旧版把「画风统一」误当成「构图统一」）**
>
> 本文 §4 第 5 条与 §8 误区表旧写法，把「整片 1 个 slug」推广成了「整片一套版式」，实测结果是七章共用同一个框、留白率极高。修正：
>
> - **画风（style-lib）= 整片 1 个 slug**：只约束色板、字体、材质语言、调色。
> - **场景（SceneKit）= 每页 1 个 scene**：构图、主体占比、明暗段落、常驻框显隐，**逐页轮换**，每 20 格 ≥8 种。
> - **光照（LightKit）= 每页 1 个 preset**：同一 slug 下可切 `light` / `dark` / `black` / `window` / `gold` / `terminal`，这**不是换皮**，色板仍由 `palette` 注入。
> - 因此 §6 的「全片只出现 1 个 slug」检查保留，但**追加** `validateSceneSequence()` 的场景轮换检查；见 `16-scene-composition.md`。
> - `StyleStage` 仍是纯 CSS 底板，**不负责质感**：噪点/投影/辉光/景深/3D 高光一律由 `LightKit` + `DepthKit` 提供，见 `17-material-light.md`。

> 本文件是 `05-visual-system.md` 与 `10-first-15s.md` §5 的**画风落地层**。
> 一句话：**画风管「整片长什么样」，动效管「元素怎么动」，两层正交，不互相改源码。**

## 1. 为什么单独有一层

v1.8 之前，画风散在 `10-first-15s.md` §5 的主题映射表和 `Chrome.tsx` 的深蓝科技底座里，结果是「一套科技模板通吃」。v1.9 起把画风独立成 `style-lib/`：

| 层 | 目录 | 管什么 | 粒度 | 代码源 |
|---|---|---|---|---|
| **画风层** | `style-lib/` | 色板、字体、底板、材质、镜头语法、动作质感 | **一整支片 1 个** | `core/StyleKit.tsx` |
| **动作层** | `motion-lib/` | 元素进场、强调、连线、滚动、停稳 | **每章 1 个主动作** | `core/MotionKit.tsx` |
| 装饰层 | `10-first-15s.md` §4 | 开场 HUD / 代码雨 / 故障字 | 开场 450 帧内 | `MotionKit.tsx` H 组 |

三者可以叠加，但**不要互相修改源码**：画风通过 `getStyle(slug).palette.accent` 把颜色传给动效组件，动作锚点仍一律 `at(i)`。

## 2. 什么时候定画风

| 阶段 | 动作 |
|---|---|
| **0 定规格** | 从 `style-lib/styles/INDEX.md` 选 **1 个 slug** 写进配方卡；用户没指定就按主题自动定，**不追问、不新增确认门** |
| **1 配方卡** | 配方卡里记 `style: <slug>` 与选它的理由一行 |
| **4 分镜** | 镜头表每页只标画风 slug（整片相同），另标本章主动作；见 `style-lib/STYLE-DIRECTOR.md` |
| **5 搭画面** | 拷 `StyleKit.tsx` + `style-tokens.ts` 进 `src/components/`，`<StyleStage slug="...">` 包住所有场景页 |
| **6 质检** | 三帧抽查 + 本文件 §6 的画风专项检查 |
| **7 改稿** | 只换画风 → 改一个 slug 重渲，页面/动效/时间轴都不用动 |

## 3. 64 个画风速查（12 类 / 64 个）

| 类别 | 代表 slug | 适合 |
|---|---|---|
| 科技与界面 | `dark-tech-keynote` / `holo-hud` / `terminal-crt` / `desktop-cards` / `spreadsheet-film` / `violet-tech` | 产品发布、工具教程、命令行 |
| 数据与图表 | `dataviz-clean` / `blueprint` / `radar-sweep` / `thermal` / `xray` | 统计、结构、监测、透视图 |
| 板书与手绘 | `chalkboard` / `whiteboard` / `sketchnote` / `marker` / `one-line` | 教学、推导、笔记、金句 |
| 印刷与编辑 | `editorial` / `newspaper` / `risograph` / `woodcut` / `type-swiss` | 长文、报道、观点、设计 |
| 纸艺与工艺 | `paper-cut` / `paper-lightbox` / `stained-glass` / `gilded` / `ink-wash` | 人文、传统、节庆、东方美学 |
| 卡通与动画 | `cel-anime` / `rubber-hose` / `midcentury` / `manga` / `pixel-rpg` / `pixel-paper` | 轻科普、趣味、游戏化 |
| 立体与材质 | `low-poly` / `isometric` / `brick-toy` / `tilt-shift` / `glass-product` | 结构拆解、产品、空间 |
| 胶片与纪实 | `newsreel` / `caption-news` / `documentary` / `found-footage` / `broadcast` / `noir-gold` | 历史、新闻、调查、盘点 |
| 光与线 | `neon-tubes` / `circuit-board` / `oscilloscope` / `flow-field` / `firefly` / `deep-space` | 科技感、节奏、抽象概念 |
| 地图与实证 | `satellite` / `transit-map` / `microscope` / `archive-light` / `data-physical` | 地理、考据、样本、规模 |
| 绘画笔触 | `watercolor` / `impasto` / `colored-pencil` / `crayon-book` / `ukiyo-e` | 故事、情绪、审美、儿童 |
| 几何与构成 | `bauhaus` / `art-deco` / `memphis` / `constructivist` / `pictogram` | 概念、分类、方法论 |

完整表（含触发词、底板族、强调色、**可读性 A/B/C**、**色彩能量**）见 `style-lib/styles/INDEX.md`；每张卡的色板/字体/不变量/坑/可读性硬规则见 `style-lib/styles/<slug>/STYLE.md`；64 个画风的可读性总表与硬过滤规则见 `style-lib/styles/QUALITY.md`。

**看图选更直观**：`style-lib/styles/PREVIEW.md` 按 12 类排了 60/64 张真实渲染静帧，`PREVIEW-grid.jpg` 是一图看全的总览；每个画风目录下也有 `preview.jpg`。不是示意图，是该画风自己的 `demo.tsx` 渲出来的。

## 4. 怎么选（不追问）

0. 先查 `style-lib/styles/QUALITY.md`：**大字信息型内容只允许 A/B 级画风**，参考片 `chroma` 高时优先 `energy=high`。这一步优先于主题映射（`STYLE-DIRECTOR.md` §2.5）。
1. 读 `10-first-15s.md` §5 的**主题→类别**映射，先定 12 类里的哪一类。
2. 在该类的 5 个画风里按 `STYLE.md` §7 与 §12 的「适合 / 不适合 / 触发词 / 可读性」选 1 个。
3. 冲突时优先级：**可读性 > 不适合 > 适合 > 好看**。比如讲财报不要用 `crayon-book`，讲儿童不要用 `documentary`，31 条清单演示不要用 `risograph`（C 级、套印重影）。
4. 定不下来就用该类第 1 个 A/B 级画风，写进配方卡即可，**不要问用户**。
5. 一整支片只用这 1 个 slug；开场 15 秒、正片、结尾全部同一画风。

## 5. 落地代码

```tsx
import { StyleStage, StyleHero, StyledCaption, getStyle } from "./components/StyleKit";
import { feelOf, enterStyle } from "./components/MotionKit";

const SLUG = "blueprint";                 // 整片唯一
const t = getStyle(SLUG);
const feel = feelOf(t.motion.easing, t.motion.feel);

export const Shot = ({ local, at }) => (
  <StyleStage slug={SLUG}>
    <StyleHero slug={SLUG}>
      <div style={{ ...enterStyle(local, at(2), feel), fontSize: 160, color: t.palette.accent }}>
        47万
      </div>
    </StyleHero>
    <StyledCaption slug={SLUG}>{/* 完整句子只进字幕条 */}</StyledCaption>
  </StyleStage>
);
```

主动作放 `StyleHero`，占画面宽度 ≥55%。`StyleCard` 只做证据条（宽 ≤42%，一页一块），不能把主体关进去。入场用 `enterStyle`，质感来自这张画风卡，不要用 `popStyle`。细则见 `19-look-craft.md`。

三条硬规则：

- **不改 `MotionKit.tsx`**：颜色走 `color` / `style` prop 或 `var(--style-accent)`。
- **不改时序**：`delay` 仍一律 `at(i)`，画风不接管动画锚点。
- **不换皮**：`slug` 是整片常量，不是每页变量。`StyleStage` 应包在 `Video.tsx` 最外层或每个场景页最外层，但值相同。

`StyleKit.tsx` 的 12 种底板族（grid / scanlines / paper / chalk / stroke / flat / glow / film / dots / toy / lens / lines）全是纯 CSS 渐变，**零新增 npm 依赖、不加载外部字体或图片、无 `Math.random()`**。

## 6. 画风专项质检（并入阶段 6）

- [ ] 全片只出现 **1 个** `slug`（全局搜索 `StyleStage` / `getStyle` 的参数）。
- [ ] 开场 15 秒与正片**同一套色板/字体/底板**；`10` 的 HUD 装饰在 450 帧后卸载，但画风底板保留。
- [ ] 强调色 `accent` 只落在最重要的元素上；没有出现第二个同等权重的强调色。
- [ ] 三帧抽查：起点前 1 帧底板已就位、主体未出现；起点后 2 帧色板/字体/材质全部生效且无溢出；停稳帧暗角/辉光不压字幕条。
- [ ] 字幕条在任何画风下都可读（对比度 ≥4.5，`StyledCaption` 用面板色 + 细边，别用画风强调色铺底）。
- [ ] **可读性硬约束**：所选画风的 `QUALITY.md` 等级符合内容类型；主标题是实字、字号 ≥ `minTitlePx`；画中画示例图 ≥960×540（`14` §4、`STYLE-TECHNIQUE.md` §8）。
- [ ] **对齐门禁**：`visual_parity.py --check` 的 `chroma` 达标；未达标按 `15-parity-gate.md` 与 `STYLE-DIRECTOR.md` §2.5 改选型/覆盖面积。
- [ ] `python style-lib/scripts/validate_styles.py` 通过（2366 项断言，含 quality 契约）。
- [ ] 与 `08-screen-rules.md` 四条铁律不冲突：画风只换皮，不增加文字块、不整页进场。

## 7. 改画风 / 做自己的画风

- 改库里的：改 `style-lib/scripts/styles.json` → `python style-lib/scripts/build_styles.py` → `python style-lib/scripts/validate_styles.py`。
- 用户自己的：按 `style-lib/MY-STYLES.md`，成品放 `~/remotion-my-styles/<slug>/`，重跑生成脚本并入索引。
- 只换一支片的画风：**改一个 slug 重渲**，页面/动效/时间轴全部不用动。

## 8. 常见误区

| 误区 | 正解 |
|---|---|
| 每页换个画风才叫「多画风」 | 「多画风」指**这个 skill 能产出 60 种不同片子**，不是一支片里混 60 种。一支片只用 1 个 **slug**；但**场景类型必须逐页轮换**（`SceneKit` 10 种 / 每 20 格 ≥8 种），这是两个独立维度，见 `16` §1 |
| 切明暗 preset 算换皮、违反画风统一 | 不算。`palette` 仍由同一个 slug 注入，只是底板明暗与光照强度变了；`LIGHT_PRESETS` 的切换正是 `lum_std` 的来源 |
| `StyleStage` 底板够用了，不必再加质感层 | `StyleKit` 是纯 CSS 平涂，没有投影 / 辉光 / 景深 / 颗粒；必须叠 `LightKit` + `DepthKit`，见 `17` |
| 画风库要装字体/图片/新依赖 | 不需要，字体栈全是系统字体，底板全是 CSS |
| 画风选了就不能用动效库 | 正相反，两层正交，取色传进去就行 |
| 开场可以用另一套更炫的画风 | 开场与正片必须同画风；炫靠 H 组装饰特效，不靠换皮 |
| 用户没说画风就得问他 | 按主题自动定，**不新增确认门**（G1/G2 仍是仅有的两道门） |
| 画风好看就能用在清单/教程片 | 先看 `QUALITY.md` 的 A/B/C；C 级套印/发光会让大字发虚，实测被打回过 |
| 用 `preview.jpg` 放大做画中画示例 | 那是 480×270 索引缩略图；用 `--scale 0.5 --suffix -hd` 渲 ≥960×540 |
| 成片偏灰就再加一个强调色 | 违反画风不变量；应提高现有强调色覆盖或换 `energy=high` 画风 |
