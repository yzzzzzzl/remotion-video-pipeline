# Chat Stream — AI 对话吐字 · Motion Prompt

> 提问气泡先弹，回答按吐字节奏逐字冒出，新字先淡色再转实色，讲 AI 工具最贴题。
>
> 来源 `honestTai/motion-lib (MIT): msg / stream-in` ｜ 分类 **J · 讲解零件** ｜ 组件 `ChatStream` ｜ 建议时长 40~90 帧

## 1. 它是什么，不是什么

提问气泡先弹，回答按吐字节奏逐字冒出，新字先淡色再转实色，讲 AI 工具最贴题。

**不是**：不是聊天记录截图；一屏只留一问一答，完整句子仍归字幕条。

## 2. 触发词与时机

- **触发词**：提问、AI 回答、它怎么说
- **时序**：提问句发声帧触发，回答晚 12 帧开始，逐字进度由台词帧长换算。
- `delay` 必须来自 `at(i)`（本章台词行索引 → 本页帧偏移，见 `../../../references/03-audio-timeline.md`），**禁止写死秒数或常数帧**。
- 局部帧 `t = local - delay`；`t < 0` 时必须保持未触发的初始态。

## 3. 画面构成

左右两个气泡，回答区用 slice 分「已定稿/正在吐」两段。

## 4. 原生动作（菜单，按需取用）

- **逐字吐出＝AI 感**｜适合：工具演示、Agent 话题
- **一问一答＝信息不超载**｜适合：解释页
- **定长进度＝确定性**｜适合：可复渲

每章挑 **1 个主动作用透**，比每页换花活更强；装饰特效只补运动密度。

## 5. 实现配方

1. `<ChatStream local={local} delay={at(i)} question="怎么让画面一直动？" answer="挂永动小元素" />`。
2. 字数 `n = floor(prog(local, delay+12, duration, linear) * (len+1))`，禁随机吐字节奏。

```tsx
import { ChatStream } from "./MotionKit";
// local = 本页内帧号；delay = at(i)
<ChatStream question="怎么让画面一直动？" answer="挂永动小元素" local={local} delay={at(0)} />
```

`core/MotionKit.tsx` 是全部效果的唯一代码源：拷进 `remotion-project/src/components/` 即可，**不引入新 npm 依赖**。

## 6. 反模式 / 坑

- 把整段口播稿塞进气泡
- 回答吐完就立刻切页，没留停稳帧
- 气泡压住底部字幕条

## 7. 变化空间（同一效果的不同用法）

- answer 换成命令输出做「工具跑起来」
- 加第三气泡做多轮追问（注意一屏文字上限）

## 8. 质检（三帧抽查）

- 动作起点**前 1 帧**：元素尚未出现。
- 起点**后 2 帧**：正在进场。
- **结果停稳帧**：可读、无重叠、无溢出；停稳期保留一个永动小元素（铁律四）。
- 一屏文字块 ≤3~4，完整句子只进字幕条；`Math.random()` 一律禁用。
- 装饰类效果（H 组）额外确认：**frame 450 后无任何 HUD 残留**。

---

[返回索引](../../INDEX.md) · [核心代码](../../core/MotionKit.tsx) · [API 说明](../../core/README.md) · [本效果 demo](demo.tsx)
