# Word Rotate — 词语轮换 · Motion Prompt

> 同一位置每隔固定帧数换一个词，旧词上翻走、新词翻上来，讲并列概念不占版面。
>
> 来源 `honestTai/motion-lib (MIT): rotate-words` ｜ 分类 **J · 讲解零件** ｜ 组件 `WordRotate` ｜ 建议时长 24~72 帧

## 1. 它是什么，不是什么

同一位置每隔固定帧数换一个词，旧词上翻走、新词翻上来，讲并列概念不占版面。

**不是**：不是整句替换；一次只出现一个词，≤8 字。

## 2. 触发词与时机

- **触发词**：不只是、既可以也能、三个词
- **时序**：每个词锚到一句台词；every 由该句时长换算，禁止拍秒数。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

居中一个 84px 词，垂直位移 42px 内完成换词。

## 4. 原生动作（菜单，按需取用）

- **同位换词＝省版面**｜适合：三要素、并列标签
- **固定周期＝可对齐台词**｜适合：口播节奏
- **上翻走＝动作连续**｜适合：观点页

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<WordRotate local={local} delay={at(i)} words={["高效","可控","可复用"]} every={24} />`。
2. 索引由 `Math.floor((local-delay)/every) % words.length` 派生，确定性。

```tsx
import { WordRotate } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<WordRotate words={['高效','可控','可复用']} local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 词太长或超过 3 个，观众读不完
- every 与台词时长不一致，音画脱节
- 换词时叠模糊，主标题发虚

## 7. 变化空间（同一效果的不同用法）

- words 换成数字做「逐年数据」
- every 改成台词帧长做严格对轴

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
