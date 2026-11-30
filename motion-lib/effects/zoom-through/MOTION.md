# Zoom Through — 缩放穿越 · Motion Prompt

> 新页从放大模糊收回到位，模拟镜头穿过前一镜，给硬切补上运动连续性。
>
> 来源 `honestTai/motion-lib (MIT): zoom-through` ｜ 分类 **I · 页间转场** ｜ 组件 `ZoomThrough` ｜ 建议时长 14~24 帧

## 1. 它是什么，不是什么

新页从放大模糊收回到位，模拟镜头穿过前一镜，给硬切补上运动连续性。

**不是**：不是把整页淡入淡出；停稳帧必须是清晰实字，blur 只存在于过渡帧。

## 2. 触发词与时机

- **触发词**：换页、接着看、进入下一部分
- **时序**：换页帧触发，前 18 帧完成收回；之后不留任何遮罩。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

一张居中卡片占 78% 宽，强调色描边，过渡期叠一层极低透明度色闪。

## 4. 原生动作（菜单，按需取用）

- **放大冲出＝镜头连续**｜适合：章节切换、结论转场
- **模糊收焦＝注意力落定**｜适合：重点句入场
- **停稳清零＝不压字幕**｜适合：所有正片页

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<ZoomThrough local={local} delay={at(i)} label="新一页" />` 放在新页最上层，只覆盖过渡帧。
2. 进度走 `prog(local, delay, duration)`，模糊量与 scale 都由同一 p 派生，禁 Math.random()。

```tsx
import { ZoomThrough } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<ZoomThrough label="新一页" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 停稳后仍留 blur 或色块，主标题发虚
- 把转场层贯穿整页，遮住后续进场元素
- 与 ShotEngine 的整页 fade 叠加，出现双层淡化

## 7. 变化空间（同一效果的不同用法）

- 改 label 承接上一页的关键词做 match-cut
- 缩短 duration 到 10 帧做更快的快切

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
