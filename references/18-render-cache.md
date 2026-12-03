# 渲染缓存：改内容不改时间轴时只重渲改动页（v1.15）

> 适用阶段：**阶段 6 渲染与改稿**。本规范不新增用户确认门，G1/G2、四条铁律、量化门禁全部不变。

## 0. 为什么需要它

全片渲染在本 skill 的典型配置下约 **6× 实时**（1444 帧片子约 26 分钟）。但很多改稿只动画面内容——换个配色、调个标签、改某页文案——音轨和时间轴一字未动。这种情况下重渲全片是纯浪费。

Remotion 没有内置增量渲染。本规范给出一套基于**图片序列缓存**的工作流，把这些场景的迭代成本从 26 分钟压到约 4 分钟。

## 1. 三条适用线（先判断能不能省）

| 改动类型 | 能否用缓存 | 原因 |
|---|---|---|
| 只改某页视觉内容（换文案/配色/组件/动画），**不动时长与切点** | ✅ 能，省 80%+ | 帧号不变，其余帧完全可复用 |
| 片尾追加一页 | ✅ 能，省 85%+ | 前面帧号不动 |
| **中间增删页 / 改时长 / 改切点** | ❌ 不能 | 帧号整体位移，旧缓存全部对不上 |
| 改口播稿 / 换录音 / 重对轴 | ❌ 不能 | timeline 变，所有页时间锚点变 |

**判定口诀**：`timeline.json` 的 `durationInFrames` 和所有 `lines[i].startFrame` 没变 → 可以用缓存；变了 → 老实全片重渲，并**删掉旧缓存**（留着会造成「省了时间但片子是旧的」）。

转场是跨页的：`TransitionCover` 覆盖切点前后各 15 帧。所以改第 N 页时，受影响帧 = 该页区间 **前后各扩 15 帧**，不是只改那页自己的帧。脚本自动算。

## 2. 工作流

### 首次：建缓存

```bash
python scripts/render_cache.py init \
  --project <workdir>/remotion-project --composition SkillPromo --concurrency 8
```

全片渲成 `frames-cache/frame-N.jpeg`（不补零，`frame-0.jpeg` / `frame-100.jpeg`）。这一步和正常全片渲染一样慢，只做一次。**`--composition` 务必写对**：本工程是 `SkillPromo`，不是 `Video`。

### 之后：先看计划，再局部重渲

```bash
# 只看影响范围，不渲染（几秒出结果）
python scripts/render_cache.py plan \
  --project <workdir>/remotion-project --composition SkillPromo --pages 6,12

# 只渲第 6、12 页 + 前后转场，覆盖帧文件，并自动封装 MP4
python scripts/render_cache.py patch \
  --project <workdir>/remotion-project --composition SkillPromo --pages 6,12 --concurrency 8
```

`--pages` 是 **0-based 全局页序号**，支持 `0` / `3-5` / `0,3-5,9`。不确定页序号时先跑 `plan`，它会逐页打印 `chapter / 行号 / 帧区间`。

### 单独封装

```bash
python scripts/render_cache.py pack \
  --project <workdir>/remotion-project --composition SkillPromo \
  --output <workdir>/output/xxx-v5.mp4
```

## 3. 实测收益（1444 帧 / 1920×1080 / 30fps）

| 场景 | 重渲帧 | 渲染 | 封装 | 合计 | 对比全片 | 节省 |
|---|---|---|---|---|---|---|
| 改 1 页内容 | ~100（含前后转场） | ~1.8 min | ~2 min | ~4 min | 26 min | **~85%** |
| 改 3 页 | ~300 | ~5.5 min | ~2 min | ~7.5 min | 26 min | ~71% |
| 片尾加 1 页 | ~69 | ~1.3 min | ~2 min | ~3.3 min | 26 min | ~87% |
| 中间增删页 | 帧号位移 | — | — | ~26 min | 26 min | 0 |
| 改口播 | 全片 | — | — | ~28 min | 26 min | 负 |

封装的约 2 分钟是固定成本（从 1444 张图重新编码），改得越少占比越高。`--concurrency` 从默认的 4 提到 CPU 线程数，全片和局部都能再快一截。

## 4. 三个坑（必须知道）

1. **音频要手动混流**：`<Video>` 里的 `<Audio src={staticFile("voiceover.mp3")} />` 在 `--sequence` 模式下不会进图片序列。`pack` 自动从 `public/voiceover.mp3` 找音轨并用 `-shortest` 混流；找不到会输出无声片并告警。改稿路线 B（真人录音）时确认 `public/voiceover.mp3` 是最新那版。
2. **帧序列不补零**：Remotion `[frame]` 占位符实测输出 `frame-0.jpeg` 而非 `frame-0000.jpeg`（与文档描述不符）。脚本已按此实现；不要用 `frame-%04d` 之类的模式手工 glob。
3. **缓存完整性**：`pack` 会检查帧号是否从首帧到末帧连续。缺中间帧会拒绝封装并列出缺失帧号——ffmpeg 遇到缺口会静默停止，产出错误时长的片子，所以宁可先报错。

## 5. 交付前仍要过门禁

局部渲染**不替代**量化门禁。改完仍要：

```bash
python scripts/visual_parity.py --render output/new.mp4 --check
python scripts/shot_rhythm_scan.py --src .../Scenes.tsx --timeline .../timeline.json --check
```

`cuts_per_min` / `texture` / 转场多样化都是全片统计，局部抽帧看不出来。门禁用几分钟，换回它拦下一次返工，永远划算。

## 6. 与其他规范的关系

- `06-qc-render.md` §改稿速查：本规范是"仅渲染"那一行的加速选项，不改变"改什么→动哪里"的判断。
- `04b-shot-rhythm.md`：转场前后 15 帧覆盖来自该规范的 `TransitionCover`；改页时扩 pad 的默认值 15 即由此而来。纯 `RHYTHM_CUT` 档（无跨页转场）可传 `--pad 0` 多省一点。
- `15-parity-gate.md`：缓存产出的成片和正常渲染的成片走同一套门禁，无豁免。
