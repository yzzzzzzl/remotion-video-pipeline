# 镜头库：一句话配一个镜头（v1.19）

> 阶段 4 排镜头表时，先来 `shot-lib/` 查库，再决定这一页演什么。
> 自动门禁 `scripts/check_shot_fit.py`，**不新增确认门**。

## 0. 这次收进来了什么

v1.18 的 `21-sfx-and-shots.md` 写过「外部音效包和镜头源码的许可不允许打包进本 skill，本仓库不收录」。
用户是这些素材的作者与权利人，并明确「只要是有用的都可以当作 skill 的素材，不论它是不是宣传片用的」，
且 `assets/sfx-library/音效库记录.md` 记有「2026-11-20 确认：可以随 skill 一起发布」。
因此 v1.19 起把素材正式收进来；**许可边界见 `23-sfx-library.md` §5，必须遵守**。

| 目录 | 内容 |
|---|---|
| `shot-lib/index/koubo-fit.md` | **主入口**：按「这句话在说哪一类事」查镜头；后半是按镜头排的表 |
| `shot-lib/index/library-own.json` | 机器读的索引（25 张卡：summary / 动效核心 / 参数 / 来源 / 演示代码位置） |
| `shot-lib/index/thumbs/` | 每个镜头的抽帧缩略图（`名字_帧号.jpg`），看不到 mp4 时用它认镜头 |
| `shot-lib/cards/<类>/*.md` | 20 张镜头卡：动效核心、**参数表**、怎么换内容、声音、已知坑 |
| `shot-lib/groups/*.md` | 4 张镜头组卡：几个镜头连起来演完一段完整意思（6–15 秒） |
| `shot-lib/demos/<类>/<名字>/*.tsx` | 32 个可直接改的 Remotion 参考实现（不含预览 mp4） |
| `shot-lib/kit/` | `polish.tsx`（缓动/软阴影/颗粒/压边/运动模糊）、`paper.ts`（纸面配色）、`groupClock.ts`、`beatLand.ts` |
| `shot-lib/koubo-kit/KouboShots.tsx` | **8 个已经改成口播版的组件**，放进右边舞台就能用；`Kit.tsx` 是它的外壳零件 |

镜头卡和代码是宣传片原版，口播专用的说明（适合口播里的什么句子、取哪一段）**只在 `index/koubo-fit.md`**，
不写进卡片。用之前先读卡的「动效核心 / 参数表 / 已知坑」，动作和参数照卡来，只换内容与这条片子的样子。
卡片里 `@xxx · 某动效视频` 是动作来源标注（只学动作，画面与内容是自己设计的），不是可以直接搬的素材。

## 1. 与已有资产的分工（不要混）

| 层 | 管什么 | 在哪 |
|---|---|---|
| 画风皮 | 色板/字体/底板/材质 | `style-lib/`（64 个 slug，整片选 1） |
| 场景构图 | 这一页摆成什么版式 | `SceneKit.tsx`（10 种 `scene`） |
| 舞台与物件 | 画面上是什么东西 | `PropKit.tsx` + `20-stage-and-props.md` |
| 元素动效 | 元素怎么进场、怎么动 | `motion-lib/`（49 个组件） |
| **镜头库（本文件）** | **这一句话意思的整段演出**：怎么摆一墙、怎么挑、怎么收成清单 | `shot-lib/` |
| 镜头运镜/转场 | 机位、切页 | `ShotEngine.tsx`（`camera` / `zoom` / `transition`） |

一句话：**物件是画面上是什么，零件是怎么动，镜头是一整段怎么演。**
`21-sfx-and-shots.md` 的「每页一个 motion-lib 零件」仍然是底线；本文件在此之上，
让「这句话配哪个镜头」有据可查，而不是每页都用通用卡片凑。

## 2. 阶段 4 怎么用

1. **拆句后先排对照表**（`04-shot-design.md`），加一栏「镜头库」。
2. 每一句先问「这句话在说哪一类事」，到 `index/koubo-fit.md` 前半的《按句子类型查》找那一类：
   - 加粗英文名（如 `QuestionWall` / `OrbitCounter` / `TwoLines`）＝现成口播版组件，
     在 `shot-lib/koubo-kit/KouboShots.tsx`，写清**取哪一段、怎么放**（人物满屏 / 缩成卡 / 缩成窗）；
   - 只有卡名的（如 `task-card-three-verbs`）＝还没口播版，写「照卡现做：取卡里的哪个动作」，
     **开做前先读那张卡**；改好了就加进 `KouboShots.tsx` 并在 koubo-fit 表里登记；
   - 没有镜头可配的句子（讲道理、过渡）写「不用：查过 xx、yy，这句是……」，**必须点名查过哪个**。
     人物满屏、只放真素材的行也一样要写。只写「人物满屏」「真素材」不算查过。
3. 排完跑 `python scripts/check_shot_fit.py <对照表.md> --check`，HARD 全清才许开始做画面。
4. 把结果落成镜头表字段：`motion`（motion-lib 组件）、`shot`（库里的镜头名或口播版组件名）、
   `stage` / `prop`、`sfx`；时间锚点一律 `at(i)` 从 `timeline.json` 换算，禁止拍秒数。

**为什么要这样**：做全片很容易做到后面就不回来查库，不是没有合适的，是没回来查。
库里的镜头原本满屏、自己演一整段，改成口播能用要花功夫，一赶进度就会绕开它，
结果后半段很平。「口播版」就是为这个准备的：已经改好、放进右边舞台就能用。

## 3. 口播里改镜头的三条规矩

- **口播一句话只有 1–3 秒**，多数时候只取镜头中的一段（koubo-fit 表写了取哪一段），
  并且要决定人物这时候在哪：满屏 / 缩成一张卡 / 缩成窗（`Kit.tsx` 的 `SideL / SideR` / `Shell`）。
- **口播版组件吃风格值**：`KouboShots.tsx` 读 `SV`（`assets/style-projects/current.ts` 的 Proxy）拿颜色、字体、舞台大小，
  落地时把 `shot-lib/kit/polish.tsx` 与 `assets/style-projects/*/values.ts` 一起拷进工程，
  外壳每帧开头 `useStyleValues(那套)`，镜头里的色板字体就跟着变。镜头里画的小场景（夜晚、窗户）颜色不跟风格走，是故意的。
- **镜头组要找一段 6 秒以上、说的是同一件事的话**才放得下；暗场镜头（`message-ribbon-flow`、
  `orb-relay-explainer`、`trail-dot-captions`、`sticker-sphere-picker`）全片只能有一段暗场，亮色片子里慎用。

## 4. 门禁

```bash
python scripts/check_shot_fit.py analysis/对照表.md --check   # HARD 命中退出码 1
python scripts/check_shot_fit.py --selftest                  # 自检索引与正反例
```

HARD：格子空着 / 看不出查过库 / 写了「不用」却没点名查过哪个 / 用了没有口播版的卡却没写「照卡现做」。
WARN：用了镜头的行不到一半（要在对照表末尾写「## 为什么这么少」说明理由）。
**原素材的 `check_mapping_table.py` 要求表尾有「用户确认：<日期>」——本流水线删掉这一项**，
G1/G2 仍是仅有的两道门，此门禁是阶段 4 的自动检查。

`scripts/check_variety.py` 查「一个调调」：对照表加「旋钮」「高点」两栏，
按 `25-picture-and-words.md` 的六个旋钮与高点规则填；HARD 只判流程没走，不判审美。

## 5. 自检

- [ ] 对照表有「镜头库」一栏，每一格是三选一（口播版 / 照卡现做 / 不用并点名），`check_shot_fit.py --check` 无 HARD
- [ ] 用了卡名的页，已读那张卡的动效核心 / 参数表 / 已知坑，参数照卡来
- [ ] 镜头表的 `shot` 能在 `library-own.json` 或 koubo-fit 加粗名里查到；相邻页不重复用同一个镜头
- [ ] 取的是「这一段」而不是整段 10 秒；人物在哪已写明
- [ ] 斜面板镜头 `tilted-dashboard-pan-logo` 的 `textures/` 贴图已拷到 `public/textures/live/`
- [ ] 卡片里的示例品牌名、示例文案全部换成这条片子的内容
