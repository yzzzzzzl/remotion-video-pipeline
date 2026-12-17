# 舞台、物件、画风（v1.17）

> 阶段 0 定画风时一起定舞台。阶段 4 写镜头表时给每一页派一个物件。阶段 5 结束跑 `scripts/stage_prop_scan.py --check`。
> 这道门是自动检查，**不新增确认门**。

## 0. 为什么成片看起来像另一套东西

对照「口播内容视觉化」一类流程：一句话对应一个正在发生的动作，动作发生在同一个地方，地方上有能被认出的物件（纸、印章、托盘、录屏）。观众记住的是那张桌子，不是色值。

本流水线此前把三件事合成一件：

| 层 | 本应决定 | 实际被做成 |
|---|---|---|
| 展现形式 | 这句话在演什么 | 一句台词换成屏幕中央一个词 |
| 东西 | 桌上有什么、它怎么变 | 没有物件。颗粒、暗角、投影被当成「有东西」 |
| 风格 | 这个地方长什么样 | 只换色板和字体。noir-gold 与 editorial 都是「渐变底 + 居中大字」 |

门禁量的是切点、运镜、明暗、质感层数、`StyleHero` 宽度。一张 118px 的金句加上 `Grain` 和 `crash-zoom`，这些门全部能过。所以《蒸馏》那支片 35 个镜头里大多数是「一个词 + 一条金线 + 底部字幕」。字是对的，画面是空的。

铁律二「屏幕上只放关键词」管的是**不要把口播稿搬上屏**。它不表示主体就是那个词。主体是物件，词只是物件上的短标签。

## 1. 三层分开定

一支片写三行，缺一行不准进阶段 5：

```text
style: noir-gold — 结论很重，用暗金
stage: archive-desk — 同一张案卷桌，一份文件被拆开、盖章、留下
feel: smash
```

- **style** 仍是 `style-lib` 里的 1 个 slug。它只提供色、字、边缘、光。不提供剧情。
- **stage** 从下面 6 个里选 1 个，整片不换地方。
- **物件** 只从该舞台的 4 件里拿。同一件东西反复出现，状态随台词变。不要每页发明一个新图形。

| stage | 地方 | 四件物件 | 适合 | 常配 slug |
|---|---|---|---|---|
| `archive-desk` | 案卷桌 | 文件 `PaperSheet`、印章 `WaxStamp`、天平 `Balance`、留下的一叠 `KeptPile` | 观点、判断、取舍、方法 | `noir-gold` `editorial` `archive-light` `documentary` |
| `workbench` | 工作台 | 三格托盘 `SourceTrays`、文件夹 `OpenFolder`、脚印路径 `Footpath`、屏幕里的文件 | 工具、步骤、材料从哪来 | `terminal-crt` `dark-tech-keynote` `violet-tech` `blueprint` |
| `lectern` | 讲台 | 路径 `Footpath`、天平 `Balance`、文件夹 `OpenFolder`、文件 | 课堂、推导、第一第二第三 | `chalkboard` `whiteboard` |
| `news-desk` | 报版台 | 文件、天平、留下的一叠、三格托盘 | 报道、对照、证据 | `newsreel` `caption-news` `editorial` |
| `lab-bench` | 实验桌 | 托盘、路径、天平、文件夹 | 拆解、样本、流程 | `microscope` `data-physical` `blueprint` |
| `night-table` | 夜桌 | 印章、留下的一叠、文件、天平 | 宣言、收束、去不掉的东西 | `noir-gold` `deep-space` `found-footage` |

定不下来：观点片用 `archive-desk`，教程片用 `workbench`。写进配方卡，不追问。

## 2. 一句话对应一个动作，不是一个词

先读这句在做什么，再派物件。标签 ≤ 6 个字，完整句子只留在字幕条。

| 这句话在做 | 物件与状态 | 不要做成 |
|---|---|---|
| 下定义、给标题 | 允许 **1 次** 纯字页（开场或章名） | 连续三页都是大字 |
| 材料从哪来 | `SourceTrays`，说到哪一格哪一格打开 | 三个词横排 |
| 一步一步 | `Footpath` 或 `OpenFolder`，说到第几步点亮第几步 | 编号文字列表 |
| 对照、取舍 | `Balance` 倾斜，或 `KeptPile` 一边划掉一边留下 | 两个大词对半分屏 |
| 摊开、写下、盖章 | `PaperSheet` 行被填上，说到「留下」时 `WaxStamp` 落下 | 再写一遍「摊开」「留下」 |
| 拿不走、过期 | `KeptPile` 左侧被划掉，右侧还在 | 删除线底下再放一个词 |
| 证据、截图、录屏 | 物件上嵌真实图（`staticFile`），图是主体 | 用色块假装有图 |
| 收束 | 回到这一舞台上已经出现过的那一件，状态停在最终 | 新造一个金句海报 |

纯字页（`layout: "hero"` 或 `scene: "center-type"`，且这一页没有上表里的物件）全片 ≤ 20%，并且**不得连续 3 页**。开场标题算进这 20%。

## 3. 物件怎么动

代码在 `assets/components/PropKit.tsx`。色从本片 slug 的色板传入，不要在物件里写死另一套颜色。

- 状态由本页 `local` 和 `at(i)` 驱动。说到那句，印章才落下、天平才倾斜、下一格才打开。
- 同一文件、同一枚印章在后面的页里还是它。换页是换状态，不是换一套图标。
- 镜头可以推这张桌子。**字幕条不要放进被 `camera` 缩放的那一层**，否则 `zoom ≥ 1.25` 会把字幕推出画面。`Video.example.tsx` 把 `SubtitleBar` 放在场景后面，作为同级层。
- 实拍或截图能说明这句时，嵌进 `PaperSheet` / `SourceTrays`，不要退回纯字。抽象题材没有真实照片时，用本舞台的物件，不要用「抽象所以只能大字」当理由。

## 4. 和旧规则怎么共存

- 铁律二仍然有效：物件上不写整句口播。
- `StyleHero` 仍然要满幅：满幅的是这张桌子上的那一件东西，不是字号。
- 场景轮换（`16`）仍然有效。轮换的是机位和明暗，舞台不换。
- 素材门禁（`12`）仍然有效。有真实物件就检索；没有就用 PropKit，并在配方卡写明舞台，而不是写「全片代码、零外部素材」就结束。

## 5. 扫描

```bash
python scripts/stage_prop_scan.py --src <workdir>/remotion-project/src --check
```

HARD：

- `no_prop`：场景文件里没有 PropKit 物件，也没有 `staticFile` / `<Img` 图片
- `keyword_run`：连续 3 页纯字（`layout: "hero"` 或 `scene: "center-type"`）
- `poster_ratio`：纯字页超过全部镜头的 20%（至少 5 个镜头时才判）

`PropKit.tsx` 自身不扫。命中先改镜头表再渲染。

## 6. 自检卡

- [ ] 配方卡有 `style`、`stage`、`feel` 三行
- [ ] 抽 4 帧（开场、一个过程页、一个对照页、收尾），遮住字幕仍能说出这页的物件在做什么
- [ ] 纯字页没有连着出现 3 次
- [ ] 收尾用的是前面已经出现过的物件
- [ ] 字幕在急推之后仍完整留在画面底部
- [ ] `stage_prop_scan.py --check` 无 HARD
- [ ] 这一页的动作有对应音效，见 `21-sfx-and-shots.md`
