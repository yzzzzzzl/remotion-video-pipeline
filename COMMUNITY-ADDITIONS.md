# 社区动效 / 画风移植说明

来源：[honestTai/motion-lib](https://github.com/honestTai/motion-lib)（MIT License，感谢原作者）。
该库是 **HyperFrames + GSAP 的 HTML→视频声明式动效库**（282 动效 / 24 转场 / 7 套皮肤 / Three.js 3D / Canvas 粒子）。
本 skill 是 **Remotion + React + 原生 CSS/SVG、零新增依赖、确定性渲染**，因此**只移植语义与设计思路，不复制其实现代码**；
所有组件都在 `motion-lib/core/MotionKit.tsx` 内按本库 `local / delay = at(i)` 契约重写，色板走 `getStyle(slug)`。

## 已移植（18 个动效 / 4 个画风）

| 组 | 数量 | 落点 | 原库对应 |
|---|---|---|---|
| I · 页间转场 | 5 | `motion-lib/effects/*`、`MotionKit.tsx` | `zoom-through`、`wipe/push`、`iris`、`flash/dip`、`blinds` |
| J · 讲解零件 | 8 | 同上 | `spotlight`、`callout`、`rotate-words`、`true-focus`、`reorder`、`surround-in`、`msg/stream-in`、`diff` |
| K · 手绘批注 | 3 | 同上 | `ink-circle`、`ink-arrow`、`ink-underline` |
| L · 纸艺拼贴 | 2 | 同上 | `paper-unfold`、`cut-in` |
| 画风 | 4 | `style-lib/styles/*`、`scripts/styles.json` | `theme-violet`、`theme-gold`、`theme-pixel`、`theme-space` |

新增条目的 `source` 字段均为 `honestTai/motion-lib (MIT): <原动效名>`，可据此追溯。
画风沿用所属类别的底板族与字体族，靠色板 / 纹理描述区分；**不引入新底板族、不加载外部字体或图片**。

## 未移植（技术红线或重复）

- **Three.js / VRM / Canvas 粒子 / 角色骨骼 / 3D 展厅 / 空间舞台**：依赖 WebGL、外部模型与运行时，违反「零新增 npm 依赖、不加载外部资源」，且超出本 skill「图文 / 图表 / 界面 mockup 级别」能力边界。
- **GSAP 插件专属**（`shape-morph` / `path-move` / `wiggle` 需 MorphSVGPlugin、MotionPathPlugin、CustomWiggle）：Remotion 无对应插件，需另写 SVG 插值，暂不移植。
- **通用入场 / 退场 36 个**：与本库 `popStyle` / `prog` / 元素错峰进场重复。
- **镜头 14 个**：已由 `assets/components/ShotEngine.tsx` 的 `camera`（推 / 拉 / 摇 / 视差 / 手持）覆盖。
- **组件生成器 76 个 / 皮肤 7 套中的其余 3 套**（studio / paper / white3d）：与现有 `broadcast`、`paper-cut`、`low-poly` 等画风高度重叠。
- **程序化音效 27 种**：思路可借鉴（按动效触发时间合成音效），但本 skill 音轨由 `voiceover.mp3` + `timeline.json` 统一管理，暂不引入 sfx 运行时。
- **24 个转场中依赖世界画布 / 3D 巨卡的 8 个**（`cam-to`、`cam-jump`、`card-wipe`、`shatter` 等）：需要世界画布或 3D 层，未移植。

## 维护

新增条目与其他条目一样由 `python motion-lib/scripts/build_library.py` / `python style-lib/scripts/build_styles.py` 从数据源生成，
改动请改 `scripts/effects.json` / `scripts/styles.json`，不要手改效果卡与索引。
