# Paper Unfold — 纸张展开 · Motion Prompt

> 沿折痕从上方翻摊平，带一次小过冲，给纸艺/印刷画风的换页一个物理感动作。
>
> 来源 `honestTai/motion-lib (MIT): paper-unfold` ｜ 分类 **L · 纸艺拼贴** ｜ 组件 `PaperUnfold` ｜ 建议时长 22~36 帧

## 1. 它是什么，不是什么

沿折痕从上方翻摊平，带一次小过冲，给纸艺/印刷画风的换页一个物理感动作。

**不是**：不是 3D 卡片翻转；只用 CSS perspective + rotateX，不引 Three.js。

## 2. 触发词与时机

- **触发词**：翻开、新的一页、展开看
- **时序**：换页帧触发，28 帧摊平；过冲由正弦派生而非随机。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

米色纸卡 + 底部强调色边 + 一条渐隐折痕线。

## 4. 原生动作（菜单，按需取用）

- **翻摊平＝纸感**｜适合：书籍、档案、人文
- **一次过冲＝不僵硬**｜适合：开场揭题
- **纯 CSS＝零依赖**｜适合：所有工程

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<PaperUnfold local={local} delay={at(i)} label="新的一页" />`。
2. 过冲 `p = min(1, r + sin(r*π)*0.06)`，rotateX 从 -86° 回到 0。

```tsx
import { PaperUnfold } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<PaperUnfold label="新的一页" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 过冲幅度过大，文字晃动看不清
- 折痕线在停稳帧还残留
- 在科技画风里硬用米色纸，破坏整片色板统一

## 7. 变化空间（同一效果的不同用法）

- dir 变体从下方展开
- label 换成章节名做目录页

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
