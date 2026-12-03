#!/usr/bin/env python3
"""帧序列缓存渲染器：让「只改视觉内容」的迭代不用重渲全片（v1.15）。

 Remotion 没有内置增量渲染。本脚本把全片渲成图片序列（--sequence），
 之后只重渲改动页 + 前后转场覆盖区，覆盖同名帧文件，再从完整帧序列
 重新封装 MP4（音频从 public/voiceover.mp3 手动混流——composition 内
 的 <Audio> 在 --sequence 模式下不会进图片）。

 命令：
   python scripts/render_cache.py init   --project <workdir> --composition <id> [--frames N] [--concurrency 8]
   python scripts/render_cache.py patch  --project <workdir> --composition <id> --pages 6,12 [--concurrency 8]
   python scripts/render_cache.py pack   --project <workdir> --composition <id>
   python scripts/render_cache.py plan   --project <workdir> --composition <id> --pages 6,12
   python scripts/render_cache.py --selftest

 依赖：标准库 + 系统 remotion CLI（工程内 node_modules/.bin/remotion）+ ffmpeg。
 不联网、不渲染时纯静态计算。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "1.0.0"

FRAME_SEQ_PATTERN = "frame-[frame].[ext]"
FRAME_FILE_RE = re.compile(r"^frame-(\d+)\.(png|jpe?g)$", re.I)
DEFAULT_FPS = 30
DEFAULT_CRf = 18
DEFAULT_PAD = 15          # TransitionCover 切点前后各 15 帧（04b 规范）
DEFAULT_CONCURRENCY = 4
EST_SEC_PER_FRAME = 1.1   # 实测基准：1920×1080 / 30fps / concurrency=4

CH_DEF_RE = re.compile(r"(?:export\s+)?const\s+(\w*Scene)\s*[:=]")
FX_FROM_RE = re.compile(r"\bfx\s*\(\s*(\d+)\s*,")
OBJ_FROM_RE = re.compile(r"\{\s*from\s*:\s*(\d+)\s*[,}]")


# ---------------------------------------------------------------- 基础工具

def _chapter_of(name: str) -> int:
    m = re.match(r"Ch(\d+)Scene", name)
    if m:
        return int(m.group(1))
    if name.startswith("Hook"):
        return 0
    if name.startswith("End"):
        return 6
    return 0


def find_pages(src: Path, timeline: dict) -> list[dict]:
    """从 Scenes.tsx 解析镜头页并算绝对帧范围 [start, end)。

    约定同 shot_rhythm_scan.py：章节组件名 HookScene / ChNScene / EndScene，
    页用 fx(n, ...) 或 { from: n, ... }。n 是章节内行索引。
    返回 [{"index": 全局页序, "chapter":, "from":, "start":, "end":}]。
    """
    text = src.read_text(encoding="utf-8")
    defs = [(m.start(), _chapter_of(m.group(1))) for m in CH_DEF_RE.finditer(text)]

    def chapter_at(pos: int) -> int:
        ch = 0
        for p, c in defs:
            if p <= pos:
                ch = c
            else:
                break
        return ch

    # 先按源码位置收集 (pos, chapter, from)
    raw: list[tuple[int, int, int]] = []
    for m in FX_FROM_RE.finditer(text):
        raw.append((m.start(), chapter_at(m.start()), int(m.group(1))))
    for m in OBJ_FROM_RE.finditer(text):
        # 排除嵌在 fx(...) 里的对象字面量（fx 的第 5 参是箭头函数，少见 from: 字面）
        if any(a <= m.start() < b for a, b in []):  # 占位，保持逻辑简单
            continue
        raw.append((m.start(), chapter_at(m.start()), int(m.group(1))))
    raw.sort(key=lambda x: x[0])

    # 去重：同 chapter + 同 from 只保留一次（fx 与其内部对象可能都命中）
    dedup: list[tuple[int, int, int]] = []
    for pos, ch, frm in raw:
        if not any(c == ch and f == frm for _, c, f in dedup):
            dedup.append((pos, ch, frm))

    chapters = timeline.get("chapters", [])
    lines = timeline.get("lines", [])
    by_ch: dict[int, dict] = {int(c["id"]): c for c in chapters}
    rel: dict[int, list[int]] = {}
    for c in chapters:
        cid = int(c["id"])
        rel[cid] = sorted(
            int(l["startFrame"]) - int(c["startFrame"])
            for l in lines if int(l.get("chapter", -1)) == cid
        )

    pages: list[dict] = []
    for idx, (_, ch, frm) in enumerate(dedup):
        arr = rel.get(ch, [])
        cinfo = by_ch.get(ch, {})
        ch_start = int(cinfo.get("startFrame", 0))
        ch_end = int(cinfo.get("endFrame", 0))
        start = ch_start + (arr[frm] if 0 <= frm < len(arr) else 0)
        next_frm = next((f for _, c, f in dedup if c == ch and f > frm), None)
        if next_frm is not None and 0 <= next_frm < len(arr):
            end = ch_start + arr[next_frm]
        else:
            end = ch_end or start + 30
        pages.append({
            "index": idx, "chapter": ch, "from": frm,
            "start": int(start), "end": int(max(start, end)),
        })
    return pages


def merge_ranges(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """合并重叠/相邻帧区间，输出 [lo, hi) 有序不重叠列表。"""
    if not ranges:
        return []
    out: list[list[int]] = []
    for lo, hi in sorted((int(a), int(b)) for a, b in ranges if int(b) > int(a)):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return [(a, b) for a, b in out]


def affected_ranges(pages: list[dict], changed: list[int], pad: int,
                    total_frames: int | None = None) -> list[tuple[int, int]]:
    """改动页 → 受影响帧区间（每页前后各扩 pad 帧覆盖转场）。

    changed 是 0-based 全局页序号。返回合并后的 [lo, hi) 列表。
    """
    idx = {int(p["index"]): p for p in pages}
    ranges: list[tuple[int, int]] = []
    for c in changed:
        p = idx.get(int(c))
        if p is None:
            raise ValueError(f"改动页 {c} 不存在（共 {len(pages)} 页，序号 0~{len(pages)-1}）")
        lo = max(0, int(p["start"]) - pad)
        hi = int(p["end"]) + pad
        if total_frames is not None:
            hi = min(hi, total_frames)
        ranges.append((lo, hi))
    return merge_ranges(ranges)


def parse_pages_spec(spec: str, count: int) -> list[int]:
    """解析 --pages：'6,12' / '3-5' / '0,3-5,9' → 去重有序整数列表。"""
    out: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            lo, hi = int(a), int(b)
            if lo > hi:
                raise ValueError(f"页区间写反了：{part}")
            out.update(range(lo, hi + 1))
        else:
            out.add(int(part))
    for p in out:
        if p < 0 or p >= count:
            raise ValueError(f"页序号 {p} 越界（共 {count} 页，合法 0~{count-1}）")
    return sorted(out)


def fmt_frames(ranges: list[tuple[int, int]]) -> str:
    """供 remotion --frames 使用：'585-695,1200-1280'。"""
    return ",".join(f"{lo}-{hi - 1}" for lo, hi in ranges)


def count_frames(ranges: list[tuple[int, int]]) -> int:
    return sum(hi - lo for lo, hi in ranges)


def read_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"文件不存在：{path}")
    return json.loads(path.read_text(encoding="utf-8"))


def find_remotion(project: Path) -> str:
    """返回可执行的 remotion 命令前缀字符串。"""
    local = project / "node_modules" / ".bin"
    if sys.platform == "win32":
        exe = local / "remotion.cmd"
        if exe.exists():
            return f'"{exe}"'
    else:
        exe = local / "remotion"
        if exe.exists():
            return str(exe)
    return "npx remotion"


def run(cmd: str, cwd: Path, *, capture: bool = False) -> subprocess.CompletedProcess:
    print(f"[run] {cmd}")
    return subprocess.run(
        cmd, cwd=str(cwd), shell=True, check=True,
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )


def frame_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(
        (p for p in directory.iterdir() if FRAME_FILE_RE.match(p.name)),
        key=lambda p: int(FRAME_FILE_RE.match(p.name).group(1)),
    )


def frame_num(path: Path) -> int:
    return int(FRAME_FILE_RE.match(path.name).group(1))


def audio_path(project: Path, explicit: str | None) -> Path | None:
    if explicit:
        p = Path(explicit)
        return p if p.is_absolute() else project / p
    for rel in ("public/voiceover.mp3", "voiceover.mp3", "../source/voiceover.mp3"):
        p = (project / rel).resolve()
        if p.exists():
            return p
    return None


# ---------------------------------------------------------------- 命令实现

def _load(project: Path, args) -> tuple[dict, Path, list[dict], int | None]:
    timeline = read_json(project / "data" / "timeline.json")
    src = Path(args.src) if args.src else project / "src" / "scenes" / "Scenes.tsx"
    pages = find_pages(src, timeline)
    total = int(timeline.get("durationInFrames", 0)) or None
    return timeline, src, pages, total


def cmd_init(args) -> int:
    project = Path(args.project).resolve()
    timeline, src, pages, total = _load(project, args)
    frames_dir = project / args.frames_dir
    frames_dir.mkdir(parents=True, exist_ok=True)
    total = args.frames or total
    if not total:
        print("[error] 无法确定总帧数：检查 data/timeline.json 或传 --frames", file=sys.stderr)
        return 2
    print(f"=== 首次全片渲到帧序列 ===")
    print(f"工程 {project} | composition {args.composition} | {total} 帧 | 缓存 {frames_dir}")
    print(f"预计耗时 ≈ {total * args.sec_per_frame / 60:.1f} 分钟（{args.sec_per_frame}s/帧基准）")
    rem = find_remotion(project)
    run(
        f'{rem} render src/index.ts {args.composition} "{frames_dir}" '
        f'--sequence --image-format=jpeg --image-sequence-pattern={FRAME_SEQ_PATTERN} '
        f'--concurrency={args.concurrency} --log=error',
        cwd=project,
    )
    files = frame_files(frames_dir)
    print(f"[OK] 帧序列就位：{len(files)} 张")
    if len(files) != total:
        print(f"[warn] 帧数 {len(files)} != timeline {total}，以实际帧数为准（可能被 --frames 覆盖）")
    return 0


def cmd_plan(args) -> int:
    project = Path(args.project).resolve()
    timeline, src, pages, total = _load(project, args)
    changed = parse_pages_spec(args.pages, len(pages))
    ranges = affected_ranges(pages, changed, args.pad, total)
    n = count_frames(ranges)
    print(f"=== 局部重渲计划（不实际渲染）===")
    print(f"镜头页 {len(pages)} | 改动页 {changed} | 转场覆盖 ±{args.pad} 帧")
    for i in changed:
        p = pages[i]
        print(f"  页 {i}: chapter {p['chapter']} 行 {p['from']} | 帧 [{p['start']}, {p['end']})")
    print(f"受影响帧区间：{fmt_frames(ranges) if ranges else '(空)'}")
    print(f"需重渲 {n} 帧 / 全片 {total or '?'} 帧 = {100*n/total:.1f}%" if total else f"需重渲 {n} 帧")
    print(f"预计渲染 ≈ {n * args.sec_per_frame / 60:.1f} 分钟（+ 封装固定约 2 分钟）")
    print(f"对比全片 ≈ {(total or 0) * args.sec_per_frame / 60:.1f} 分钟")
    return 0


def cmd_patch(args) -> int:
    project = Path(args.project).resolve()
    timeline, src, pages, total = _load(project, args)
    frames_dir = project / args.frames_dir
    if not frames_dir.exists() or not frame_files(frames_dir):
        print("[error] 帧序列缓存不存在，先跑 init", file=sys.stderr)
        return 2
    changed = parse_pages_spec(args.pages, len(pages))
    ranges = affected_ranges(pages, changed, args.pad, total)
    if not ranges:
        print("[error] 没有需要重渲的帧", file=sys.stderr)
        return 2
    n = count_frames(ranges)
    tmp_dir = frames_dir.parent / f"{frames_dir.name}-patch"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)

    print(f"=== 局部重渲 {n} 帧 ===")
    print(f"改动页 {changed} | 区间 {fmt_frames(ranges)} | 预计 {n * args.sec_per_frame / 60:.1f} 分钟")
    rem = find_remotion(project)
    run(
        f'{rem} render src/index.ts {args.composition} "{tmp_dir}" '
        f'--sequence --image-format=jpeg --image-sequence-pattern={FRAME_SEQ_PATTERN} '
        f'--frames={fmt_frames(ranges)} --concurrency={args.concurrency} --log=error',
        cwd=project,
    )
    # 覆盖同名帧文件：按帧号对齐。Remotion 的 [frame] 不补零，
    # 实际文件名形如 frame-100.jpeg，与主缓存一致。
    moved = 0
    for f in frame_files(tmp_dir):
        num = frame_num(f)
        dst = frames_dir / f"frame-{num}{f.suffix.lower()}"
        shutil.copy2(f, dst)
        moved += 1
    shutil.rmtree(tmp_dir)
    print(f"[OK] 已覆盖 {moved} 帧到缓存")
    if moved != n:
        print(f"[warn] 实际帧文件 {moved} != 请求 {n}，请核对 --frames 范围与 composition 总长")
    if not args.no_pack:
        return cmd_pack(args)
    return 0


def cmd_pack(args) -> int:
    project = Path(args.project).resolve()
    frames_dir = project / args.frames_dir
    files = frame_files(frames_dir)
    if not files:
        print("[error] 帧序列为空，先跑 init", file=sys.stderr)
        return 2
    nums = [frame_num(f) for f in files]
    expected = list(range(nums[0], nums[-1] + 1))
    if nums != expected:
        missing = sorted(set(expected) - set(nums))
        print(f"[error] 帧序列不连续，缺 {len(missing)} 帧（前 10：{missing[:10]}）。"
              "ffmpeg 会在缺口处停止，先补齐缓存再 pack。", file=sys.stderr)
        return 2
    timeline = read_json(project / "data" / "timeline.json")
    fps = float(timeline.get("fps", DEFAULT_FPS) or DEFAULT_FPS)
    ext = files[0].suffix.lower().lstrip(".")
    output = Path(args.output) if args.output else project.parent / "output" / f"{args.composition}-cached.mp4"
    output.parent.mkdir(parents=True, exist_ok=True)

    # 帧序列从 0 连续编号且不补零；用 %d + start_number 0 让 ffmpeg 正确匹配。
    # 若缓存被手工删过中间帧，ffmpeg 会在缺口处停止——这是有意行为，
    # 提示缓存不完整，而不是静默产出错位的片子。
    ap = audio_path(project, args.audio)
    cmd = (
        f'ffmpeg -y -framerate {fps:g} -start_number {frame_num(files[0])} '
        f'-i "{frames_dir / ("frame-%d." + ext)}" '
    )
    if ap:
        cmd += f'-i "{ap}" '
    cmd += (
        f'-c:v libx264 -crf {args.crf} -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k ' + ('-shortest ' if ap else '') + f'"{output}"'
    )
    print(f"=== 封装 {len(files)} 帧 → {output} ===")
    if not ap:
        print("[warn] 没找到 voiceover.mp3，输出为无声片（composition 内 <Audio> 不进图片序列）")
    run(cmd, cwd=project)
    print(f"[OK] 成片 {output}")
    return 0


# ---------------------------------------------------------------- 自检

def selftest() -> int:
    def check(name: str, cond: bool, detail: str = "") -> bool:
        print(f"[{'OK' if cond else 'FAIL'}] {name}" + (f" {detail}" if detail else ""))
        return cond

    ok = True
    pages = [
        {"index": 0, "chapter": 0, "from": 0, "start": 0, "end": 90},
        {"index": 1, "chapter": 0, "from": 1, "start": 90, "end": 180},
        {"index": 2, "chapter": 1, "from": 0, "start": 180, "end": 250},
        {"index": 3, "chapter": 1, "from": 1, "start": 250, "end": 320},
    ]
    ok &= check("parse_pages_spec 逗号与范围", parse_pages_spec("0,2-3", 4) == [0, 2, 3])
    r = affected_ranges(pages, [1], 15, 320)
    ok &= check("单页扩转场覆盖", r == [(75, 195)], str(r))
    r = affected_ranges(pages, [0, 1], 15, 320)
    ok &= check("相邻页区间合并", r == [(0, 195)], str(r))
    ok &= check("总量封顶", affected_ranges(pages, [3], 15, 320) == [(235, 320)])
    ok &= check("帧区间格式化", fmt_frames([(0, 90), (120, 200)]) == "0-89,120-199")
    ok &= check("帧数统计", count_frames([(0, 90), (120, 200)]) == 170)
    ok &= check("重叠合并", merge_ranges([(0, 50), (40, 80), (90, 100)]) == [(0, 80), (90, 100)])
    try:
        parse_pages_spec("9", 4)
        ok &= check("越界页报错", False)
    except ValueError:
        ok &= check("越界页报错", True)
    print("SELFTEST PASS" if ok else "SELFTEST FAIL")
    return 0 if ok else 1


# ---------------------------------------------------------------- CLI

def main() -> int:
    ap = argparse.ArgumentParser(description="帧序列缓存渲染器（v1.15）")
    ap.add_argument("--selftest", action="store_true", help="自检并返回")
    ap.add_argument("--version", action="version", version=f"render_cache {VERSION}")
    sub = ap.add_subparsers(dest="cmd")

    def common(p):
        p.add_argument("--project", required=True, help="remotion 工程根目录")
        p.add_argument("--composition", default="Video", help="composition ID（默认 Video）")
        p.add_argument("--src", help="镜头表 Scenes.tsx（默认 src/scenes/Scenes.tsx）")
        p.add_argument("--frames-dir", default="frames-cache", help="缓存目录（工程内相对路径）")
        p.add_argument("--concurrency", type=int, default=DEFAULT_CONCURRENCY)
        p.add_argument("--sec-per-frame", type=float, default=EST_SEC_PER_FRAME, help="耗时估算基准")

    p_init = sub.add_parser("init", help="全片渲到帧序列")
    common(p_init)
    p_init.add_argument("--frames", type=int, help="覆盖总帧数")
    p_init.set_defaults(func=cmd_init)

    p_plan = sub.add_parser("plan", help="只看影响范围，不渲染")
    common(p_plan)
    p_plan.add_argument("--pages", required=True, help="改动页，如 6 / 3-5 / 0,3-5,9（0-based）")
    p_plan.add_argument("--pad", type=int, default=DEFAULT_PAD, help="转场覆盖帧数（默认 15）")
    p_plan.set_defaults(func=cmd_plan)

    p_patch = sub.add_parser("patch", help="只渲改动页并封装")
    common(p_patch)
    p_patch.add_argument("--pages", required=True)
    p_patch.add_argument("--pad", type=int, default=DEFAULT_PAD)
    p_patch.add_argument("--no-pack", action="store_true", help="只覆盖帧，不封装 MP4")
    p_patch.add_argument("--output", help="成片输出路径")
    p_patch.add_argument("--crf", type=int, default=DEFAULT_CRf)
    p_patch.add_argument("--audio", help="显式音轨路径（默认 public/voiceover.mp3）")
    p_patch.set_defaults(func=cmd_patch)

    p_pack = sub.add_parser("pack", help="从帧序列封装成 MP4")
    common(p_pack)
    p_pack.add_argument("--output", help="成片输出路径")
    p_pack.add_argument("--crf", type=int, default=DEFAULT_CRf)
    p_pack.add_argument("--audio", help="显式音轨路径")
    p_pack.set_defaults(func=cmd_pack)

    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.cmd:
        ap.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
