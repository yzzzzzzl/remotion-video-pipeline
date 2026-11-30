# Ink Underline — 手绘下划线 · Motion Prompt

> 波浪线/划掉/双线/括号四种手绘笔触按笔顺描出来，给关键词做最轻的强调。
>
> 来源 `honestTai/motion-lib (MIT): ink-underline` ｜ 分类 **K · 手绘批注** ｜ 组件 `InkUnderline` ｜ 建议时长 18~30 帧

## 1. 它是什么，不是什么

波浪线/划掉/双线/括号四种手绘笔触按笔顺描出来，给关键词做最轻的强调。

**不是**：不是给整段文字加下划线；只作用于一个短语，且描完必须是实字。

## 2. 触发词与时机

- **触发词**：划一下、重点是、划掉
- **时序**：重音词发声帧触发，24 帧描完；kind 由语义决定（划掉用 strike）。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

居中一个 ≤8 字短语，SVG 覆盖一层描线。

## 4. 原生动作（菜单，按需取用）

- **波浪线＝随手一批**｜适合：观点输出
- **划掉＝旧方案作废**｜适合：破除误区
- **括号＝归类**｜适合：清单

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<InkUnderline local={local} delay={at(i)} text="关键结论" kind="squiggle" />`。
2. 波浪点由 `sin(i*0.8)*8` 派生；四种 kind 各给一条 path。

```tsx
import { InkUnderline } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<InkUnderline text="关键结论" kind="squiggle" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 给主标题加 blur 或重影来「强调」
- text 超过 8 字，横屏溢出
- 描线压在字上，降低可读性

## 7. 变化空间（同一效果的不同用法）

- kind=double 做二次强调
- 配合 marker 画风做荧光笔效果

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
