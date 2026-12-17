# shot-lib/AGENTS.md — 口播镜头库通用入口

供 Agent 直接读取。做口播画面时先来这里找「这一句话的整段演出」，而不是每页都用通用卡片凑。
在本流水线里的落点、门禁与自检见 `../references/22-shot-library.md`。

## 先读什么

1. **`index/koubo-fit.md`** —— 主入口。前半《按句子类型查》：这句话在说哪一类事 → 用哪个镜头、
   有没有现成口播版、取哪一段、人物放哪；后半《按镜头排的表》：20 个镜头 + 4 个镜头组逐个说明。
2. **选中镜头后读 `cards/<类>/<名字>.md`** —— 动效核心、**参数表**、怎么换内容、声音、已知坑。
   动作和参数照卡来，只换内容与这条片子的样子。
3. 落地代码看 `demos/<类>/<名字>/*.tsx`；现成口播版组件在 `koubo-kit/KouboShots.tsx`。

| 目录 | 是什么 |
|---|---|
| `index/koubo-fit.md` | 按句子类型查镜头 / 按镜头排的表 |
| `index/library-own.json` | 机器读索引（25 张卡：summary、动效核心、参数、来源、演示代码位置） |
| `index/thumbs/` | 每个镜头的关键帧缩略图 `名字_帧号.jpg` |
| `cards/<类>/` | 20 张镜头卡（camera / data / interaction / opening / outro / transition / ui-entrance） |
| `groups/` | 4 张镜头组卡：几个镜头连起来演完一段完整意思（6–15 秒） |
| `demos/<类>/<名字>/` | 32 个 Remotion 参考实现；`camera/tilted-dashboard-pan-logo/textures/` 是它的贴图 |
| `kit/` | `polish.tsx`（缓动/软阴影/颗粒/压边/运动模糊）、`paper.ts`、`groupClock.ts`、`beatLand.ts` |
| `koubo-kit/` | `KouboShots.tsx`（8 个口播版组件）、`Kit.tsx`（外壳零件）、`Notebook.tsx`、示例与 README |

## 三条硬规矩

- **口播一句话只有 1–3 秒**：多数时候只取镜头里的一段（koubo-fit 表写了取哪一段），
  并写明人物这时在哪（满屏 / 缩成一张卡 / 缩成窗）。镜头组要找 6 秒以上、说同一件事的话才放得下。
- **用之前先读卡**：卡里的示例品牌名、文案只是占位，换成自己的内容；
  「来源」里 `@xxx · 某动效视频` 是动作来源标注（只学动作），不是能直接搬的画面素材。
- **口播版吃风格值**：`KouboShots.tsx` 读 `SV`（`assets/style-projects/current.ts` 的 Proxy）拿颜色、字体、舞台大小。
  落地时把 `kit/polish.tsx` 与 `assets/style-projects/*/values.ts` 一起拷进工程，
  外壳每帧开头 `useStyleValues(那套)`。镜头里画的小场景（夜晚、窗户）颜色不跟风格走，是故意的。

## 与本仓库其余资产的分工

| 层 | 管什么 | 在哪 |
|---|---|---|
| 画风皮 | 色板/字体/底板/材质 | `../style-lib/`（64 个 slug，整片选 1） |
| 场景构图 | 这一页摆成什么版式 | `../assets/components/SceneKit.tsx`（10 种 `scene`） |
| 舞台与物件 | 画面上是什么东西 | `../assets/components/PropKit.tsx` + `../references/20-stage-and-props.md` |
| 元素动效 | 元素怎么进场、怎么动 | `../motion-lib/`（49 个组件） |
| **镜头库（本目录）** | **这一句话意思的整段演出** | 本目录 |
| 镜头运镜/转场 | 机位、切页 | `../assets/components/ShotEngine.tsx` |

**物件是画面上是什么，零件是怎么动，镜头是一整段怎么演。**

## 门禁

```bash
python ../scripts/check_shot_fit.py <对照表.md> --check   # 每格三选一，HARD 命中不许做画面
python ../scripts/check_shot_fit.py --selftest
python ../scripts/check_variety.py <对照表.md>           # 「旋钮 / 高点」两栏
```

三选一：写了口播版组件名 + 取哪一段怎么放 / 写了卡名 + 「照卡现做：取卡里的哪个动作」/
「不用：查过 xx、yy，为什么不合适」（**必须点名查过哪个**，只写「人物满屏」「真素材」不算）。
门禁是自动检查，**不新增用户确认门**。

许可能否分发的问题只涉及音效库（见 `../references/23-sfx-library.md` §5）；
本目录的卡片、代码与缩略图都是用户自有素材，可按卡片标注的动作来源使用。
