# Wipe Push — 擦除推移 · Motion Prompt

> 新页沿一个方向用 clipPath 盖上来，比硬切多一点方向感，又不会拖慢节奏。
>
> 来源 `honestTai/motion-lib (MIT): wipe / push` ｜ 分类 **I · 页间转场** ｜ 组件 `WipePush` ｜ 建议时长 12~22 帧

## 1. 它是什么，不是什么

新页沿一个方向用 clipPath 盖上来，比硬切多一点方向感，又不会拖慢节奏。

**不是**：不是元素逐个进场；擦除是页级的一次性动作，一页只用一次。

## 2. 触发词与时机

- **触发词**：另一方面、接下来、换一页
- **时序**：换页帧触发，12~16 帧推满；dir 由版式方向决定，不由口播情绪决定。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

整页一个容器 + 一侧 6px 强调色边，文字居中实字。

## 4. 原生动作（菜单，按需取用）

- **方向推进＝视线引导**｜适合：左右对照、时间线
- **硬边擦除＝不拖泥带水**｜适合：清单页
- **四向可选＝适配竖屏**｜适合：竖屏换算后复用

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<WipePush local={local} delay={at(i)} dir="right" label="新一页" />`。
2. clipPath 用 `inset(0 0 0 ${(1-p)*100}%)`，p 来自 `at(i)` 换算的 delay。

```tsx
import { WipePush } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<WipePush dir="right" label="新一页" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 擦除超过 22 帧，切点密度被拖低
- 同时叠加 fade，切点变糊
- 首屏页用它，frame 0 会空白（首屏必须 noFadeIn 且静态可见）

## 7. 变化空间（同一效果的不同用法）

- dir 改成 up/down 做时间线推进
- 边框色换成画风 accent，与 StyleStage 统一

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
