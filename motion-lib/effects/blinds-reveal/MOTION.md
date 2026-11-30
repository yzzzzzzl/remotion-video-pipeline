# Blinds Reveal — 百叶窗翻转 · Motion Prompt

> n 根条带按固定错峰逐条收起露出新页，制造「逐格揭示」而不是整页出现。
>
> 来源 `honestTai/motion-lib (MIT): blinds` ｜ 分类 **I · 页间转场** ｜ 组件 `BlindsReveal` ｜ 建议时长 18~30 帧

## 1. 它是什么，不是什么

n 根条带按固定错峰逐条收起露出新页，制造「逐格揭示」而不是整页出现。

**不是**：不是让条带各自带文字；条带只是覆盖层，文字层始终是一整块实字。

## 2. 触发词与时机

- **触发词**：逐条、一栏一栏、换个角度看
- **时序**：换页帧触发，条带按 i*gap 错峰；总时长不超过 30 帧。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

底层整块文字，上层 n 根纯色条带，scaleY 从 1 收到 0。

## 4. 原生动作（菜单，按需取用）

- **逐条收起＝元素级进场**｜适合：清单、并列要点
- **固定错峰＝确定性**｜适合：可重复渲染
- **条数可调**｜适合：密度配额

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<BlindsReveal local={local} delay={at(i)} bands={8} label="新一页" />`。
2. 每根条带 `prog(local, delay + i*gap, 10)`，gap 由 duration 整除得到。

```tsx
import { BlindsReveal } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<BlindsReveal bands={8} label="新一页" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- bands 超过 12，画面碎
- 条带间距不均，看起来像渲染错误
- 条带盖住字幕条区

## 7. 变化空间（同一效果的不同用法）

- bands 减到 4 做大块揭示
- 条带改画风 surface 色，弱化科技感

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
