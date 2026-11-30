# Ink Circle — 手绘圈注 · Motion Prompt

> 一条带轻微抖动的闭合路径按笔顺描出来，把重点圈住，配白板/手绘画风最自然。
>
> 来源 `honestTai/motion-lib (MIT): ink-circle` ｜ 分类 **K · 手绘批注** ｜ 组件 `InkCircle` ｜ 建议时长 22~36 帧

## 1. 它是什么，不是什么

一条带轻微抖动的闭合路径按笔顺描出来，把重点圈住，配白板/手绘画风最自然。

**不是**：不是标准圆或高亮框；抖动由正弦派生，不用 Math.random()。

## 2. 触发词与时机

- **触发词**：圈出来、就是这个、划重点
- **时序**：重音词发声帧触发，28 帧描完，标签晚 20 帧出现。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

SVG 44 点闭合路径 + 一句 ≤6 字旁注。

## 4. 原生动作（菜单，按需取用）

- **手绘抖动＝人味**｜适合：白板、讲义
- **按笔顺描＝动作可见**｜适合：口播解释
- **旁注短句＝不加字**｜适合：关键词页

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<InkCircle local={local} delay={at(i)} label="重点" />`。
2. 抖动 `sin(i*1.7)*4 + sin(i*0.53)*3`，用 `pathLength={1}` 配 dashoffset 描线。

```tsx
import { InkCircle } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<InkCircle label="重点" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 用 Math.random() 做抖动，逐帧渲染会抖
- 圈住字幕条或章节标签
- 旁注写成整句解释

## 7. 变化空间（同一效果的不同用法）

- 圈改成双重圈做「特别注意」
- 颜色换成画风 accent

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
