# Code Diff — 代码增删 · Motion Prompt

> 旧写法变红收起、新写法变绿展开，把「改掉什么」直接演出来，不用贴两段代码。
>
> 来源 `honestTai/motion-lib (MIT): diff` ｜ 分类 **J · 讲解零件** ｜ 组件 `CodeDiff` ｜ 建议时长 24~42 帧

## 1. 它是什么，不是什么

旧写法变红收起、新写法变绿展开，把「改掉什么」直接演出来，不用贴两段代码。

**不是**：不是完整代码块展示；一屏只留一删一增两行。

## 2. 触发词与时机

- **触发词**：改掉、不要这样写、换成
- **时序**：转折词发声帧触发，旧行 30 帧收起，新行晚 10 帧滑入。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

等宽字体两行，左侧色条区分 -/+，其余区域留白。

## 4. 原生动作（菜单，按需取用）

- **红收绿展＝结论明确**｜适合：反模式修正
- **只留两行＝不堆字**｜适合：技术教程
- **等宽对齐＝确定性**｜适合：数字/代码

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<CodeDiff local={local} delay={at(i)} removed="random()" added="sin(local/k + i*phase)" />`。
2. 旧行 `scaleY(1-0.82p)`，新行 `translateX((1-p2)*26px)`，两条进度独立。

```tsx
import { CodeDiff } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<CodeDiff removed="Math.random()" added="sin(local/k + i*phase)" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 贴 10 行真实代码，违反一屏文字上限
- 新行与旧行同帧出现，看不出「改」
- 红色用了画风之外的第三个强调色

## 7. 变化空间（同一效果的不同用法）

- removed/added 换成中文方案名做「旧方案→新方案」
- 配合 StrikeStamp 做破除误区

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
