# 音效与镜头零件（v1.18，v1.19 扩充）

> 阶段 4 给每一页写 `motion` 和 `sfx`。阶段 5 把用到的 wav 拷到工程 `public/sfx/`，用 `SfxBed` 播放。
> 不新增确认门。

## 0. 材料来源（v1.19 修订）

v1.18 曾写「另一套剪辑 skill 里的采样音效和镜头源码许可不允许打包进本 skill，本仓库不收录」。
用户是这些素材的作者与权利人，并明确「只要是有用的都可以当作 skill 的素材，不论它是不是宣传片用的」；
音效库记录里也确认过「可以随 skill 一起发布」。**v1.19 起正式收录**，本条旧结论作废。

现在三层材料各管一件事，**叠加使用而不是互相替代**：

| 层 | 内容 | 规范 |
|---|---|---|
| **镜头库** | `shot-lib/`：20 张镜头卡 + 4 个镜头组 + 32 个参考实现 + 8 个口播版组件 | `22-shot-library.md` |
| **音效库** | `assets/sfx-library/`：218 个实录音效，逐条量过对齐点 / 响度 / 许可 | `23-sfx-library.md` |
| **风格工程** | `assets/style-projects/`：4 套在真片子上被认可过的整片样子 | `24-style-projects.md` |
| **本文件** | 一页一件零件、一个声音的落地规矩 | 本文件 §1~§3 |

- **音效**：优先 `assets/sfx-library/` 的实录库；`scripts/build_sfx.py` 合成的 12 个短声音（`assets/sfx/`）
  降级为**库里没有合适音色时的兜底**。许可边界见 `23-sfx-library.md` §5。
- **镜头零件**：`motion-lib/` 的 49 个组件仍是元素级动效；`shot-lib/` 是「一整段怎么演」的镜头库，
  在其之上按句意选镜头。两者不冲突：镜头表里 `motion` 和 `shot` 各写一列。
- **物件**：`PropKit.tsx` 的文件、印章、天平、路径、托盘。零件负责怎么动，物件负责画面上是什么。

## 1. 一页一件零件、一个声音

镜头表每一页增加两列：

```tsx
{ from: 4, motion: "StrikeStamp", sfx: "stamp.wav", /* 其余字段照旧 */ }
```

- `motion` 必须是 `motion-lib/INDEX.md` 里的组件名。相邻两页不要用同一个。
- `shot` 必须是 `shot-lib/index/library-own.json` 的卡名或 `koubo-fit.md` 里加粗的口播版组件名；
  排对照表时按 `22-shot-library.md` §2 查库并跑 `check_shot_fit.py`。
- `sfx` 优先用 `assets/sfx-library/音效库记录.json` 里「文件」字段的**库内相对路径**
  （如 `补缺/01_纸卡落定/xxx.wav`）；`23-sfx-library.md` 的 22 类用途表决定选哪一类。
  实在没有合适音色才退回下表 12 个合成文件。音量默认 0.2，重击不超过 0.28。
- 声音的起点用该句 `startFrame`，不要估。
- 纯字标题页可以只有 `whoosh.wav` 或 `thud.wav`。正文页声音跟着物件的那一下，不另起一个无关的效果。

| 这句话在做 | 零件 | 物件 | 音效 |
|---|---|---|---|
| 标题、揭题 | `ForeBackTitle` | 无，或一页文件 | `whoosh.wav` / `thud.wav` |
| 打开一份材料 | `PaperUnfold` | `PaperSheet` 或 `OpenFolder` | `open.wav` + `paper.wav` |
| 一步一步 | `TrueFocus` 或 `DrawPath` | `Footpath` | `tick.wav` |
| 三处来源 | `SurroundIn` | `SourceTrays` | `click.wav` |
| 对照、取舍 | `ParallelMerge` | `Balance` | `rise.wav` |
| 留下、盖章 | `StrikeStamp` | `WaxStamp` | `stamp.wav` |
| 划掉、带不走 | `InkUnderline` | `KeptPile` | `scratch.wav` |
| 确认、做完 | `ChecklistTrend` | 文件夹当前步 | `check.wav` |
| 数字、规模 | `NumberAccent` | 无 | `chime.wav` |
| 收束 | `ResultHold` | 前面已经出现过的那一件 | `shut.wav` |

一页最多两个音效，并且必须是同一下动作的两层（纸张打开 = `open` 接 `paper`）。不要给每个字都配一声。

## 2. 怎么放进成片

1. 把清单里用到的 wav 从 `assets/sfx-library/<库内相对路径>` 拷到 `<工程>/public/sfx/`
   （`sfx_pick.py --check` 校验引用合法）；没有合适实录时再拷 `assets/sfx/` 的合成音。
2. 把 `assets/components/SfxBed.tsx` 拷到 `src/components/`。
3. 在 `Video.tsx` 里、场景同级、字幕那一层旁边挂上：

```tsx
<SfxBed
  cues={lines.map((line) => ({
    frame: line.startFrame,
    file: sfxFor(line.idx),
    volume: 0.2,
  }))}
/>
```

`SfxBed` 使用 `Sequence`，声音不在被镜头缩放的那一层里面。口播 `<Audio>` 仍是主音轨。音效只点一下，不循环，不盖过人声。

要重做这 12 个合成声音：`python scripts/build_sfx.py`；往 `assets/sfx/` 里只放自己合成的，
不要手动丢外部音效。实录库统一放 `assets/sfx-library/`，并按 `23-sfx-library.md` §5 守住许可红线。

**用了实录库时，播放帧要扣对齐点**：`SfxBed` 的 `frame` = 画面那一帧 − `对齐点 × fps`，
对齐点从 `音效库记录.json` 读；合成音的对齐点是 0，直接用 `startFrame`。

## 3. 自检

- [ ] 每一页的镜头表能指出 `motion`、`shot` 和 `sfx`
- [ ] 相邻页的 `motion` 不同；`shot` 查过库（`check_shot_fit.py --check` 无 HARD）
- [ ] `public/sfx/` 里有用到的 wav，文件名与清单一致；`sfx_pick.py --check` 无 HARD
- [ ] 抽一句的 `startFrame`，这一帧画面开始动，声音也从这一帧起（实录库已扣对齐点）
- [ ] 音效听得见，但把口播音量拉回正常后说话仍然是主体
