#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""参考片 / 成片的画面量化对齐门禁（阶段 1 建基线、阶段 6 验收）。

只依赖 ffmpeg + Python 标准库，不需要 numpy / OpenCV / PIL。所有指标都由
ffmpeg 的 signalstats / tblend / scene detection 直接产出，两片用同一口径，
因此可以横向比较，也可以跨机器复现。

用途：
  # 1) 阶段 1：拆完参考片，把量化基线写进工程
  python scripts/visual_parity.py --reference source/reference.mp4 \
      --out analysis/parity-baseline.json

  # 2) 阶段 6：成片验收（ FAIL 会以非零退出码结束，可接进自动化流程）
  python scripts/visual_parity.py --render output/final.mp4 \
      --baseline analysis/parity-baseline.json --check

  # 3) 没有参考片（模式 B）：用内置保守下限验收
  python scripts/visual_parity.py --render output/final.mp4 --check

  # 4) 复盘：直接对比两片，输出差距 + 该改 skill 哪一层
  python scripts/visual_parity.py --reference source/reference.mp4 \
      --render output/final.mp4

指标口径见 references/15-parity-gate.md。失败项会直接给出要改的 skill 文件，
避免又变成「针对这一条片子手工调一调」。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "1.0.0"
SCENE_THRESHOLD = 0.20
STRONG_THRESHOLD = 0.40
STATIC_MOTION = 3.0          # 1fps 帧间平均亮度差低于此值算「没动」
SAT_SCALE = 180.0            # 8bit YUV 色度矢量模长的近似上限

# 模式 B（没有参考片）的保守下限。数值来自 v1.10 校准样本的实测区间，
# 题材差异大时可在配方卡里写 parityOverrides 覆盖，见 15-parity-gate.md §3。
DEFAULT_FLOOR = {
    "cuts_per_min": 8.0,
    "motion": 10.0,
    "chroma": 0.025,        # YUV 色度口径，实测两片都在 0.03~0.05，别拿 RGB HSV 的 0.2 套
    "edge_ratio": 0.010,    # 只作「画面不是纯色」的兜底，不能当素材占比看
    "lum_std": 12.0,
    "max_static_run": 6.0,
}

# 有参考片时，成片至少达到基线的一定比例（不要求 1:1 复刻，那是搬运）
RELATIVE = {
    "cuts_per_min": 0.45,
    "motion": 0.45,
    "chroma": 0.60,
    "edge_ratio": 0.55,
    "lum_std": 0.60,
}

# 失败项 → 该改 skill 的哪一层（这是本脚本存在的意义：映射到 skill，不改单片）
REMEDY = {
    "cuts_per_min": ("镜头节奏：切点密度不足",
                     "references/04-shot-design.md 正片节奏配额 + 15-parity-gate.md §4；"
                     "镜头表加页、拆页，别在成片里补转场"),
    "motion": ("镜头运动：画面整体偏静止",
               "assets/components/ShotEngine.tsx 的 camera 镜头动作 + "
               "motion-lib/MOTION-DIRECTOR.md；把「元素淡入」升级为「镜头在动」"),
    "max_static_run": ("静止段过长：连续多秒画面不变",
                       "references/08-screen-rules.md 铁律四 + 04 的页内 beat 配额"),
    "chroma": ("色彩能量：整片偏灰、色彩层次不足",
               "style-lib/STYLE-DIRECTOR.md §2.5 色彩能量二次裁决；"
               "按参考片 chroma 选 high-energy 画风或提高强调色覆盖"),
    "edge_ratio": ("画面几乎无结构（纯色平铺）",
                   "references/12-asset-sourcing.md 素材覆盖率 + 05 光照/材质层；"
                   "注意此项不能单独证明「缺素材」，须与 lum_std / cuts 合看"),
    "lum_std": ("光影：全片一个亮度平台，缺明暗场景变化",
                "references/05-visual-system.md 光照层 + 12 的明暗配比"),
}


def find_bin(name: str, user: str | None = None) -> str:
    if user:
        return user
    found = shutil.which(name)
    if found:
        return found
    for cand in (f"F:/ffmpeg/bin/{name}.exe", f"F:/ffmpeg/bin/{name}",
                 f"F:/dev-env/bin/{name}.exe", f"/usr/bin/{name}"):
        if Path(cand).exists():
            return cand
    return name


def run_filter(ffmpeg: str, video: Path, vf_template: str, tmp: Path, tag: str) -> str:
    """跑一遍 ffmpeg，把 metadata=print 写到临时目录下的相对文件名。

    vf_template 里的 {meta} 会被替换成 `metadata=print:file=<tag>.txt`；
    写出的文件名必须与这里读取的名字一致，否则会静默地得到空指标。
    """
    out_name = tag + ".txt"
    vf = vf_template.format(meta=f"metadata=print:file={out_name}")
    cmd = [ffmpeg, "-v", "error", "-i", str(video), "-vf", vf,
           "-an", "-f", "null", "-"]
    r = subprocess.run(cmd, cwd=str(tmp), stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg 失败 ({tag}): {r.stderr.decode('utf-8', 'replace')[-800:]}")
    p = tmp / out_name
    text = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
    if not text.strip():
        # 某些构建把 metadata 打到 stderr；合并兜底
        text = r.stderr.decode("utf-8", errors="replace")
    return text


def parse_frames(text: str) -> list[dict]:
    frames: list[dict] = []
    cur = None
    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(r"^frame:(\d+)\s+pts:(\d+)\s+pts_time:([0-9.eE+-]+)", line)
        if m:
            cur = {"frame": int(m.group(1)), "pts": float(m.group(3)), "kv": {}}
            frames.append(cur)
            continue
        if cur is not None and "=" in line:
            k, v = line.split("=", 1)
            cur["kv"][k.strip()] = v.strip()
    return frames


def values(frames: list[dict], key: str) -> list[float]:
    out = []
    for f in frames:
        v = f["kv"].get(key)
        if v is None:
            continue
        try:
            out.append(float(v))
        except ValueError:
            pass
    return out


def mean(xs: list[float]) -> float:
    return statistics.fmean(xs) if xs else 0.0


def longest_static_run(motions: list[float]) -> float:
    run = best = 0
    for m in motions:
        run = run + 1 if m < STATIC_MOTION else 0
        best = max(best, run)
    return float(best)  # 1fps 采样，1 帧 ≈ 1 秒


def analyze(ffmpeg: str, video: Path, tmp: Path) -> dict:
    if not video.is_file():
        raise FileNotFoundError(f"找不到视频：{video}")
    tag = video.stem.replace(" ", "_")[:24]

    stats = parse_frames(run_filter(
        ffmpeg, video,
        "fps=1,scale=192:108,signalstats,{meta}",
        tmp, tag + "_s"))
    motion_frames = parse_frames(run_filter(
        ffmpeg, video,
        "fps=1,scale=192:108,format=gray,tblend=all_mode=difference,"
        "signalstats,{meta}",
        tmp, tag + "_m"))
    edge_frames = parse_frames(run_filter(
        ffmpeg, video,
        "fps=1,scale=192:108,format=gray,edgedetect=low=0.1:high=0.3,"
        "signalstats,{meta}",
        tmp, tag + "_e"))
    cut_frames = parse_frames(run_filter(
        ffmpeg, video,
        f"select='gt(scene,{SCENE_THRESHOLD})',{{meta}}",
        tmp, tag + "_c"))

    lum = values(stats, "lavfi.signalstats.YAVG")
    p10 = values(stats, "lavfi.signalstats.YLOW")
    p90 = values(stats, "lavfi.signalstats.YHIGH")
    sat = values(stats, "lavfi.signalstats.SATAVG")
    motions = values(motion_frames, "lavfi.signalstats.YAVG")[1:]  # 丢掉 tblend 首帧
    edges = values(edge_frames, "lavfi.signalstats.YAVG")
    scores = values(cut_frames, "lavfi.scene_score")

    seconds = float(len(lum)) or 1.0
    cuts = len(cut_frames)
    strong = sum(1 for s in scores if s >= STRONG_THRESHOLD)

    return {
        "file": str(video),
        "seconds": round(seconds, 2),
        "sampled_frames": len(lum),
        "cuts": cuts,
        "strong_cuts": strong,
        "cuts_per_min": round(cuts / seconds * 60, 2),
        "strong_cuts_per_min": round(strong / seconds * 60, 2),
        "motion": round(mean(motions), 2),                 # 帧间平均亮度差 0~255
        "chroma": round(min(1.0, mean(sat) / SAT_SCALE), 4),  # YUV 色度强度 0~1
        "edge_ratio": round(min(1.0, mean(edges) / 255.0), 4),  # 边缘像素占比
        "lum_mean": round(mean(lum), 2),
        "lum_std": round(statistics.pstdev(lum) if len(lum) > 1 else 0.0, 2),
        "lum_p10": round(mean(p10), 2),
        "lum_p90": round(mean(p90), 2),
        "lum_range": round(mean(p90) - mean(p10), 2),
        "max_static_run": longest_static_run(motions),
        "mode": "ffmpeg-signalstats",
        "version": VERSION,
    }


def compare(ref: dict, out: dict) -> list[dict]:
    rows = []
    for k in ("cuts_per_min", "motion", "chroma", "edge_ratio", "lum_std",
              "max_static_run", "lum_range"):
        a, b = ref.get(k, 0), out.get(k, 0)
        ratio = (b / a) if a else 0.0
        rows.append({"metric": k, "reference": a, "render": b,
                     "ratio": round(ratio, 3)})
    return rows


def check(out: dict, ref: dict | None, overrides: dict | None = None) -> list[dict]:
    floor = dict(DEFAULT_FLOOR)
    if overrides:
        floor.update({k: float(v) for k, v in overrides.items() if k in floor})
    results = []
    for k, minimum in floor.items():
        if k == "max_static_run":
            cap = max(minimum, ref[k] * 1.8) if ref else minimum
            item = {"metric": k, "value": out[k], "target": round(cap, 2),
                    "passed": out[k] <= cap,
                    "basis": "参考片基线×1.8（上限）" if ref else "内置上限"}
        else:
            target = max(minimum, ref[k] * RELATIVE[k]) if (ref and k in RELATIVE) else minimum
            item = {"metric": k, "value": out[k], "target": round(target, 3),
                    "passed": out[k] >= target,
                    "basis": ("参考片基线×%.2f" % RELATIVE[k]
                              if ref and k in RELATIVE else "内置下限")}
        if not item["passed"]:
            item["remedy"] = REMEDY[k]
        results.append(item)
    return results


def fmt_table(rows: list[dict]) -> str:
    head = f"{'指标':<18}{'参考片':>10}{'成片':>10}{'成片/参考':>12}"
    lines = [head, "-" * 50]
    for r in rows:
        lines.append(f"{r['metric']:<18}{r['reference']:>10}{r['render']:>10}"
                     f"{r['ratio']:>12}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="参考片 / 成片画面量化对齐门禁")
    ap.add_argument("--reference", help="参考片 MP4（模式 A）")
    ap.add_argument("--render", help="我方成片 MP4")
    ap.add_argument("--baseline", help="已有的基线 JSON（由 --out 生成）")
    ap.add_argument("--out", help="把参考片指标写成基线 JSON")
    ap.add_argument("--json", help="把本次报告写成 JSON")
    ap.add_argument("--check", action="store_true", help="做门禁判定，FAIL 时退出码 1")
    ap.add_argument("--ffmpeg", help="ffmpeg 路径（默认自动查找）")
    ap.add_argument("--overrides", help='覆盖内置下限的 JSON，如 \'{"motion":10}\'')
    args = ap.parse_args()

    if not args.reference and not args.render and not args.baseline:
        ap.error("至少给 --reference 或 --render（或两者都给）")
    ffmpeg = find_bin("ffmpeg", args.ffmpeg)
    overrides = json.loads(args.overrides) if args.overrides else None

    report: dict = {"version": VERSION}
    with tempfile.TemporaryDirectory(prefix="visual-parity-") as td:
        tmp = Path(td)
        ref = None
        if args.baseline:
            ref = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
            report["baseline_source"] = args.baseline
        if args.reference:
            measured = analyze(ffmpeg, Path(args.reference), tmp)
            report["reference"] = measured
            ref = {**(ref or {}), **measured}  # 实测优先于旧基线
            if args.out:
                p = Path(args.out)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(measured, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
                print(f"基线已写入 {p}")
        if args.render:
            report["render"] = analyze(ffmpeg, Path(args.render), tmp)

    if ref and "render" in report:
        report["comparison"] = compare(ref, report["render"])
        print("\n=== 画面量化对比（口径见 references/15-parity-gate.md）===")
        print(fmt_table(report["comparison"]))
        print(f"\n参考片 {ref['seconds']}s / 成片 {report['render']['seconds']}s")
        print(f"切点 {ref['cuts']}→{report['render']['cuts']}  "
              f"强切 {ref['strong_cuts']}→{report['render']['strong_cuts']}  "
              f"最长静止段 {ref['max_static_run']}s→{report['render']['max_static_run']}s")

    if args.check:
        if "render" not in report:
            ap.error("--check 需要 --render")
        results = check(report["render"], ref, overrides)
        report["check"] = results
        print("\n=== 阶段 6 门禁 ===")
        for r in results:
            mark = "PASS" if r["passed"] else "FAIL"
            print(f"[{mark}] {r['metric']:<16} 实测 {r['value']:<9} "
                  f"门槛 {r['target']:<9} ({r['basis']})")
        failed = [r for r in results if not r["passed"]]
        if failed:
            print("\n>>> 不要只改这条片子。按下面改 skill 的对应层，再重走全流程：")
            for r in failed:
                title, where = r["remedy"]
                print(f"  - {r['metric']}：{title}\n      → {where}")
        else:
            print("\nPASS: 画面量化指标全部达标（仍需完成静帧目检与可读性检查）")

    if args.json:
        p = Path(args.json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                     encoding="utf-8")
        print(f"\n报告已写入 {p}")

    if args.check and any(not r["passed"] for r in report.get("check", [])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
