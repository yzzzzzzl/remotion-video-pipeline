# 抖音开放 CLI：选题调研 / 对标拆解 / 可选投稿（v1.16）

> 这是**可选前置/后置模块**，不是七阶段里的新阶段，也不新增 G3。
> 只有用户主动说「找选题 / 拆解这条抖音 / 发到抖音」时才启用；否则按原流水线交付本地 MP4 即可。
> 封装脚本：`scripts/douyin_cli.py`；官方 CLI 本体：`douyin-open-cli`。

---

## 0. 能力边界（先读，别越界）

| 能做 | 不能做 |
|---|---|
| 搜公开视频 / 账号 / 图文，按点赞或时间排序 | **播放量、完播率、5 秒完播、涨粉趋势一律没有** |
| 取平台官方逐字稿（`video text`） | 下载原片、抽帧、看画面（仍用 `capture_douyin.js`） |
| 读公开评论与楼中回复 | 批量拉某个博主主页全部作品 |
| 读自己作品列表、粉丝数、资料 | 私信、点赞、关注、推荐流、搜索词明文 |
| 投稿 / 回评论（写入需确认 + `--yes`） | 绕过审核、群发、刷量、搬运 |

**写报告时只能写「公开互动表现」，不能写「播放最高」「完播最好」。** 接口没给的数，一个都不许编。

只支持**个人号**；企业号不可用。扫码授权实验性客户端，权限以账号实际返回为准。授权 token 不写进工程、不进 Git；不用时在抖音 App「设置 → 授权管理」撤销。

---

## 1. 安装与体检（F 盘落点）

Windows（按用户 F 盘隔离规则，二进制与配置都落 F）：

```powershell
$installer = Join-Path $env:TEMP "douyin-open-cli-install.ps1"
Invoke-WebRequest -UseBasicParsing `
  "https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.ps1" `
  -OutFile $installer
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer `
  -BinDir "F:\dev-env\bin" -SkillsDir "F:\dev-env\skills" -AddToPath
$env:DOUYIN_OPEN_CLI_CONFIG_DIR = "F:\dev-env\douyin-open-cli\config"
```

- 官方 ZIP 手动安装时用 SHA256 校验；脚本自带校验，来源见官方安装指南。
- macOS / Linux 用 `install.sh`；CLI 默认 `~/.local/bin/douyin-open-cli`。
- 不装 CLI 也能跑 `python scripts/douyin_cli.py --selftest`（纯本地逻辑自检）。

体检（只读，默认不检查 CLI）：

```bash
python scripts/check_env.py                    # 原七阶段体检，不变
python scripts/check_env.py --with-douyin      # 追加 CLI / 授权状态检查，WARN 不阻塞
python scripts/douyin_cli.py doctor             # 只看 CLI 版本与授权状态
```

授权：

```bash
python scripts/douyin_cli.py login --begin      # 把返回里的 qr_image_path 图片直接给用户扫
python scripts/douyin_cli.py login --complete   # 用户扫完再收尾
```

---

## 2. R0 选题调研（用户主动要选题时才跑）

### 2.1 触发与输入

| 用户说法 | 动作 |
|---|---|
| 「帮我找选题」「看看 XX 最近什么火」「这周同行在做什么」 | 跑 R0 |
| 「直接用第 1 个」「选 2」「按你推荐的来」 | 选题确定，回 `11-topic-only.md` 模式 B |
| 「先找选题，别做片」 | 只交报告，停在这轮 |
| 「换方向」 | 同任务内重搜，不算新门 |

**只在缺方向时问一次**：用户没说领域就问「你做哪个方向？一句话就行」。拿到方向后不再追问时间窗、数量、画幅、时长。

默认值：近 7 天、按点赞排序、20 条、时长不限、Top 3。用户主动提才覆盖。

### 2.2 执行

```bash
python scripts/douyin_cli.py topics --keyword "AI编程" --days 7 --count 20 --top 3
# 产出：analysis/选题报告-YYYYMMDD.md + analysis/选题池-YYYYMMDD.json
```

脚本内部调用 `douyin-open-cli search video --keyword … --count … --sort-type 1 --publish-time 7 --duration 0`，再对标题/逐字稿做确定性关键词聚类与互动评分。报告里每条都要带**证据分、赞评藏转、视频链接**；没有逐字稿的条目降权，不编造文案。

### 2.3 交付话术

```text
选题调研｜AI编程 · 近7天 · 20条
1. …（赞 10200 / 评 380 / 链接）证据分 9.12
2. …
3. …

推荐：1（需求证据强、竞争中等）
回复 1/2/3 选一个，或“直接用1”；也可以说“换方向”。
```

用户选定后，写进配方卡：

```markdown
## 选题依据
- 来源：抖音 CLI 调研
- 视频 ID：… ｜ 公开互动：赞 … / 评 …
- 推荐角度：…（原创表达，不照搬台词）
```

### 2.4 不算第三道门

- R0 是**用户主动发起的任务**，交付报告即完成；停下等用户选选题是普通对话回合。
- 不追问画风、时长、配色、音色；选定后直接进模式 B。
- G1 / G2 仍按 `09-interaction-gates.md` 执行：写稿后才 G1，配音后才 G2。

---

## 3. 对标拆解（有链接/视频 ID 时增强 A 模式）

### 3.1 执行

```bash
python scripts/douyin_cli.py teardown --video-id 123456789
# 产出：analysis/对标拆解/123456789-拆解.md + -原始结果.json
```

脚本会并行取：

```text
video text --video-id <id>        官方逐字稿（替代 §1.3 Whisper，失败则回退）
comment list --video-id <id> --page-size 20
video get --video-id <id>         作品元数据
```

### 3.2 与现有 A 模式的关系

```text
原片下载（capture_douyin.js）→ 抽帧看视觉 → visual_parity 量节奏
                              + CLI 逐字稿 / 评论 / 元数据
                              → 配方卡（01 §1.4）
```

- **CLI 不下载视频、不看画面**：`frames/` 抽帧、`visual_parity.py` 基线照跑。
- 逐字稿拿不到时，回退 `01-reference-teardown.md` §1.3 的 Whisper，并在拆解文件标注来源。
- 台词只拆结构与方法，必须原创重写；作者个人梗、水印、片头片尾不可迁移。

### 3.3 拆解报告必须包含

1. 官方逐字稿（或回退说明）
2. 开头 Hook（前 3 个语义段）
3. 结构段落清单（按标点切分，不编时间戳）
4. 评论洞察（按点赞排序）
5. 可迁移 / 不可迁移
6. **配方卡增量建议**（只写变化项，写回 `analysis/配方卡.md`）

多条对标：默认最多 10 条，批量出 `analysis/对标拆解/汇总.md`，不逐条问用户「要不要看下一个」。

---

## 4. 可选投稿（阶段 8，用户明确要求才做）

### 4.1 三步，不自动串跑

```bash
# 1) 只生成方案，零网络写入
python scripts/douyin_cli.py plan \
  --file "../output/成片-v2.mp4" --title "标题" --topic "AI编程,效率工具" \
  --out output/douyin-publish-plan.json
# 输出 confirm_hash，例如 a1b2c3d4e5f6

# 2) 本地预演，提交给平台前核对
python scripts/douyin_cli.py publish --plan output/douyin-publish-plan.json --dry-run

# 3) 用户明确说“发布”后才执行
python scripts/douyin_cli.py publish --plan output/douyin-publish-plan.json \
  --confirm a1b2c3d4e5f6 --yes
```

### 4.2 硬规则

- `plan` 只写本地 JSON，**不调用任何写入命令**。
- `publish` 必须同时有 `--confirm <哈希>` 与 `--yes`；哈希不匹配直接拒绝。
- `--dry-run` 与 `--yes` 不能同时出现；默认不替用户点发布。
- 封面 / 可见范围等 CLI 当前版本支持的字段，用 `plan --extra` 透传；先跑 `douyin-open-cli video publish -h` 确认参数名，不凭印象写。
- 官方 CLI 自身也要求写入带 `--yes`；两层闸门都在。
- 发布后跑 `verify`，核对主页并留回执：

```bash
python scripts/douyin_cli.py verify --video-id <id> --out output/douyin-publish-receipt-verify.json
```

**投稿同样不是 G3**：它是用户主动发起的独立任务。用户说「先别发」就停，不追问第二次。

---

## 5. 命令速查（实测参数，版本以 `-h` 为准）

```text
auth status / auth login [--begin|--complete]
search video --keyword "AI编程" --count 10 --sort-type 1 --publish-time 7 --duration 0
  sort-type: 0 综合 / 1 最多点赞 / 2 最新发布
  publish-time: 1 一天 / 7 七天 / 180 半年
  duration: 0 不限 / 1 1分钟内 / 2 1-5分钟 / 3 5分钟以上
search users --keyword "AI编程"
search image-text --keyword "Claude Code"
video text --video-id <id>
video get --video-id <id>
video list --count 10 [--min-time 30d]
comment list --video-id <id> --page-size 10
comment reply --video-id <id> --comment-id <id> --text "..." --dry-run | --yes
video publish --file <mp4> --title "标题 #话题" --dry-run | --yes
user profile / user follower-count
avatar biz list
```

注意：作品列表分页是 `--count`，评论分页是 `--page-size`，别混用。结果默认 JSON；封装脚本会把关键字段抽成报告，原始结果另存 JSON。

---

## 6. 反模式

- 把「公开点赞」写成「播放量/爆款流量」。
- 因为 CLI 能搜就把没有参考片的 B 模式强行改成 A 模式；没有可逐帧拆的原片就仍是 B。
- 把 R0 选题做成 G0，反复追问选题/画风/时长。
- 自动选了选题却不告诉用户依据。
- 把评论原文整段贴进成片字幕；只能提炼痛点后原创表达。
- 把 token、授权目录、用户私信内容写进工程或日志。
- 未经明确确认就 `publish --yes`；或用 `--dry-run` 结果冒充「已发布」。
- 用第三方模拟点击工具替代官方 CLI 做账号操作。

---

## 7. 与主流程的关系

| 模块 | 落点 | 是否阻塞 | 产物 |
|---|---|---|---|
| R0 选题调研 | 阶段 0 之前，按需 | 否（任务级） | `analysis/选题报告-*.md`、`选题池-*.json` |
| CLI 增强拆解 | 阶段 1 模式 A | 否（软门） | `analysis/对标拆解/*.md` + 配方卡增量 |
| 可选投稿 | 阶段 7 之后，按需 | 否（任务级，发布需明确确认） | `output/douyin-publish-plan.json`、回执 |

**七阶段、G1 / G2、只打断两次、画面四条铁律、阶段 6 量化门禁全部不变。**
