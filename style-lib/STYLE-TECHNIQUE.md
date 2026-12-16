# Style Technique · 实现契约与质检

> `core/StyleKit.tsx` 是唯一渲染代码源；`core/style-tokens.ts` 由 `scripts/build_styles.py` 生成，**勿手改**。
> 改内容改 `scripts/styles.json`，重跑生成 + 校验。

## 1. 技术边界（不可突破）

- 只用 **React + Remotion + 原生 CSS**；`npm install` 零新增包。
- 字体栈全是系统字体（`Inter / PingFang SC / Microsoft YaHei / Georgia / Songti SC / Consolas / Kaiti SC …`），**不加载外部字体文件**。
- 底板全部是 CSS 渐变 / 内联样式，**不加载图片、不用 Three.js、不用 Canvas**。
- **禁 `Math.random()`**：Remotion 逐帧独立渲染，随机会让画面每帧抖动；要「随机感」用 `sin(local/k + i*phase)` 或固定序列派生。
- **不改 `motion-lib/core/MotionKit.tsx`**：取色走 prop / CSS 变量。

## 2. StyleToken 契约

```ts
{
  slug, cn, en, cat, catCn, catEn, signature,
  palette: { bg, surface, surface2, text, dim, accent, accent2, line, problem },
  fonts:   { display, body, mono, weight, tracking },
  stage:   { type, typeCn, texture, grid, glow, vignette },
  motion:  { feel, easing, spawn, density, fps },
  camera, goodFor[], badFor[], triggers[], invariants[], pitfalls[],
  recommendedMotions[]
}
```

派生规则（`build_styles.py`）：`surface2 = mix(surface, text, .10)`，`dim = mix(text, bg, .45)`，`line = mix(text, bg, .12)`，`problem = #FF5C5C`。所有色值必须是 6 位 hex。

## 3. 12 种底板族

| `stage.type` | CSS 实现 | 用于 |
|---|---|---|
| `grid` | 双向 1px 网格 + 强调色径向微光 + 暗角 | 科技 / 数据 / 蓝图 |
| `scanlines` | 横向重复扫描线 + inset 发光边框 | 终端 / HUD |
| `paper` | 双向极淡斜纹 | 印刷 / 纸艺 / 绘本 |
| `chalk` | 斜向擦痕 + 两处粉尘晕 | 板书 |
| `stroke` | 三处柔和色斑 | 绘画笔触 |
| `flat` | 斜切色块 + 圆/方/三角装饰 | 卡通 / 几何 |
| `glow` | 双层径向辉光 + inset 边框 | 霓虹 / 光效 |
| `film` | 正交细颗粒 + 两条竖向划痕 + 暗角 | 胶片纪实 |
| `dots` | 径向点阵平铺 | 像素 / 网点 |
| `toy` | 30°/150° 等距网格 + 顶部高光 | 立体 / 等距 |
| `lens` | 圆形径向遮罩 + inset 暗角 | 显微 / 卫星 |
| `lines` | 双方向细斜线流场 | 流场 / 电路 |

`StyleStage` 的层序固定：**底色 → 纹理 → 划痕（胶片类）→ 暗角 → children**。底板不再贴圆/方/三角，也不再套整页细边框。`showTexture={false}` 只留底色，用于对比调试。

## 4. 组合契约（画风 × 动效）

```tsx
const SLUG = "blueprint";              // 整片唯一常量
const t = getStyle(SLUG);
const feel = feelOf(t.motion.easing, t.motion.feel);

<StyleStage slug={SLUG}>
  <StyleHero slug={SLUG}>
    <div style={enterStyle(local, at(2), feel)}>47万</div>
  </StyleHero>
  <StyledCaption slug={SLUG}>{完整句子}</StyledCaption>
</StyleStage>
```

- `StyleStage` 放 `Video.tsx` 最外层，或每个场景页最外层但 **slug 值相同**。
- 取色：`getStyle(slug)` / `useStyle(slug)` / `styleVars(slug)`（CSS 变量 `--style-accent` 等）。
- `delay` 仍一律 `at(i)`；画风不产生时间轴。
- 字幕条用 `StyledCaption`，**不要用强调色铺底**；任何画风下都要可读。

## 5. 三帧抽查（并入 `../references/06-qc-render.md`）

| 帧 | 期望 |
|---|---|
| 动作起点前 1 帧 | 底板已就位（色板/网格/材质可见），主体尚未出现 |
| 起点后 2 帧 | 标题字体、字重、字距、卡片色、强调色全部生效；无溢出/重叠 |
| 结果停稳帧 | 强调色只落最重要元素；暗角/辉光不压字幕条；永动小元素仍在动 |

额外画风专项（见 `../references/14-style-library.md` §6）：

- 全片只有 **1 个** slug（全局搜 `StyleStage` / `getStyle` 参数）。
- 开场 15 秒与正片同一套色板/字体/底板；H 组装饰 450 帧后卸载，画风底板保留。
- 字幕条在所有画风下可读（对比度 ≥4.5）；没有第二个同等权重的强调色。
- **主标题是实字**：没有位移重影 / 发光 / 模糊 / 低透明度描边；字号 ≥ `styles/QUALITY.md` 的 `minTitlePx`。
- **画中画示例图 ≥960×540**：用 `render_previews.py --scale 0.5 --suffix -hd` 重渲，不放大 `preview.jpg`。
- `python scripts/validate_styles.py` 通过（含 64 个画风的 quality 契约断言）。

## 6. 常见错误

| 错误 | 后果 | 修法 |
|---|---|---|
| 每页传不同 slug | 视觉散架 | 提为整片常量 |
| 在 demo 里写 `Math.random()` | 每帧抖动 | 固定序列 / 正弦派生 |
| 装外部字体或下载材质图 | 工程变重、离线跑不了 | 用系统字体栈 + CSS 渐变 |
| 直接改 `style-tokens.ts` | 下次生成被覆盖 | 改 `scripts/styles.json` 后重跑 |
| 用强调色铺字幕底 | 字幕读不清 | 用 `StyledCaption` |
| 把动画 `delay` 写死帧号 | 音画不同步 | 一律 `at(i)` |
| 改 `MotionKit.tsx` 来适配画风 | 两层耦合、升级冲突 | 用 `color` / `style` prop |
| 开场另用一套更炫的画风 | 违反铁律第 8 条 | 同画风，炫靠 H 组装饰 |
| 主标题叠套印重影 / 发光 / 模糊 | 大字发虚，用户直接打回 | 标题层用实字；材质只留在 StyleStage 底板 |
| 把 480×270 的 `preview.jpg` 放大当画中画 | 示例图糊，观感像整个画风都糊 | `--scale 0.5 --suffix -hd` 渲 ≥960×540 |
| 教程片选了 C 级画风 | 清单/数字读不清 | 按 `QUALITY.md` 换 A/B 级，或按 §8 降级使用 |

## 7. 自检命令

```bash
python scripts/build_styles.py     # 重建 180 份三件套 + INDEX/PREVIEW/QUALITY + style-tokens.ts
python scripts/validate_styles.py  # 2366 项断言：含 64 个画风的 quality 契约与可读性规则
python scripts/render_previews.py --remotion-project <工程> --ffmpeg <ffmpeg> \
    --scale 0.5 --suffix -hd       # 画中画用的 960x540 高清示例图
```

在任何 Remotion 工程里验证可渲染：把 `core/StyleKit.tsx` + `core/style-tokens.ts` 拷进 `src/components/`，注册一个 `Composition` 用 `<StyleStage>`，跑 `remotion still` 抽帧目检。用 esbuild 批量编译全部 `demo.tsx` 可一次性查语法：

```js
esbuild.build({
  entryPoints: ["core/StyleKit.tsx", ...allDemoPaths],
  bundle: true, write: false,
  external: ["react", "react-dom", "remotion"],
  outdir: "out/compile",
});
```

## 8. 可读性硬约束（v1.10）

这一节是**实现层**的兜底；选型层的过滤在 `STYLE-DIRECTOR.md` §2.5，指标层的门禁在 `../references/15-parity-gate.md`。

1. **标题层与底板层分离**：`StyleStage` 的纹理 / 网格 / 辉光 / 划痕只作用于底板；标题、数字、卡片文字必须画在独立的实字层，不得继承 `textShadow` 彩 offset、`filter: blur()`、`mixBlendMode` 或低透明度描边。套印类效果只允许出现在底板或装饰图形上。
2. **字号下限**：主标题 ≥ `getStyle(slug).quality.minTitlePx`（A 44 / B 56 / C 72 @1920×1080）；竖屏按 `../references/10-first-15s.md` §10 换算后仍不得缩到下限以下。
3. **对比度**：字幕条文字 / 面板 ≥4.5；主文字 / 底色按 `QUALITY.md` 的 `contrast` 记录值，实测低于 4.5 一律按 C 级处理。
4. **示例图分辨率**：任何要在成片里当画中画展示的画风示例，必须 ≥960 宽；`preview.jpg` 是 480×270 的**索引缩略图**，只用于 `PREVIEW.md` 与 `STYLE.md` 内嵌。
5. **不改源码取巧**：可读性问题通过换画风 / 换实字层 / 提高覆盖解决，不要为了「看起来清楚」改 `StyleKit.tsx` 的底板实现；改了要同步 `styles.json` → `build_styles.py` → `validate_styles.py`。
6. **验收**：`validate_styles.py` 会校验 60 个 `style.json` 的 `quality` 字段、每张 `STYLE.md` 的 §12、C 级画风的大字禁令、`QUALITY.md` 收录完整性。任一失败都不要交付成片。
