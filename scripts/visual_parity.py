#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""参考片 / 成片的画面量化对齐门禁（阶段 1 建基线、阶段 6 验收）。

只依赖 ffmpeg + Python 标准库，不需要 numpy / OpenCV / PIL。
v1.11 在原有 6 项亮度/色度/节奏指标之外，新增 4 项「质感与构图」指标：
  composition / texture / dark_ratio / asset_coverage
旧指标量不出「每屏构图一样」「全片平涂」「没有明暗段落」「零图像资产」，
导致一支合规但「平、静、白」的片子也能 PASS。指标口径见 references/15-parity-gate.md。

v1.14 再把 asset_coverage 拆细：external_asset_coverage（外部素材页，下限 0.05）
与 rendered_preview_coverage（本地渲染预览页，只报告）。旧指标把本地渲染示例图
也算作非代码元素，一支片子可以覆盖率 47.6% 却一次联网检索 / AI 生成都没走过。
两个新指标只在清单提供 external_shots / rendered_shots 时参与判定，
旧清单的 11 项判定完全不变。口径见 references/12-asset-sourcing.md §0.1。

用途：
  # 1) 阶段 1：拆完参考片，把量化基线写进工程
  python scripts/visual_parity.py --reference source/reference.mp4 \
      --out analysis/parity-baseline.json

  # 2) 阶段 6：成片验收（FAIL 会以非零退出码结束）
  python scripts/visual_parity.py --render output/final.mp4 \
      --baseline analysis/parity-baseline.json --check \
      --assets analysis/素材清单.json

  # 3) 没有参考片（模式 B）：用内置保守下限验收
  python scripts/visual_parity.py --render output/final.mp4 --check

  # 4) 复盘：直接对比两片，输出差距 + 该改 skill 哪一层
  python scripts/visual_parity.py --reference source/reference.mp4 \
      --render output/final.mp4 --json analysis/qc/parity.json

失败项会直接给出要改的 skill 文件，避免又变成「针对这一条片子手工调一调」。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "1.2.0"
SCENE_THRESHOLD = 0.20
STRONG_THRESHOLD = 0.40
STATIC_MOTION = 3.0          # 1fps 帧间平均亮度差低于此值算「没动」
SAT_SCALE = 180.0            # 8bit YUV 色度矢量模长的近似上限
GRID_W, GRID_H = 192, 108    # 统一采样尺寸
BLOCK_X, BLOCK_Y = 12, 8     # 构图分块（96 维块均值向量）
DARK_Y = 70.0                # YAVG 低于此值算「深场帧」

# 模式 B（没有参考片）的保守下限。v1.11 新增 4 项为保守起步值，
# 有参考片时一律以「参考片 × RELATIVE」为主，见 15-parity-gate.md §2。
DEFAULT_FLOOR = {
    "cuts_per_min": 8.0,
    "motion": 10.0,
    "chroma": 0.025,
    "edge_ratio": 0.010,
    "lum_std": 12.0,
    "max_static_run": 6.0,
    # --- v1.11 ---
    "composition": 4.0,       # 相邻帧 96 维块向量 L1 距离均值 ×100
    # 实测校准：192×108 灰度采样 + 隔 3 像素差分下，纯平涂 ≈0.01，
    # 带噪点/实拍/投影的正常成片 ≈1.3~1.7；原 2.0 会把合格片误判为 FAIL。
    "texture": 1.0,           # 高频差分能量均值 ×100
    "dark_ratio": 0.15,       # 深场帧占比下限
    "lum_switches": 4.0,      # 亮/暗段落切换次数下限
    "asset_coverage": 0.30,   # 有素材清单时才判定（含本地渲染预览）
    # --- v1.14：细分覆盖率。清单没给 external_shots 时 out 里没有这两项，
    #     check() 会跳过，旧片子的 11 项判定完全不变。
    "external_asset_coverage": 0.05,  # 至少 1 页有真正外部获取的素材
}

# 有参考片时，成片至少达到基线的一定比例（不要求 1:1 复刻，那是搬运）
RELATIVE = {
    "cuts_per_min": 0.45,
    "motion": 0.45,
    "chroma": 0.60,
    "edge_ratio": 0.55,
    "lum_std": 0.60,
    # --- v1.11 ---
    "composition": 0.50,
    "texture": 0.60,
    "dark_ratio": 0.55,
    "lum_switches": 0.45,
}

# 失败项 → 该改 skill 的哪一层（这是本脚本存在的意义：映射到 skill，不改单片）
REMEDY = {
    "cuts_per_min": ("镜头节奏：切点密度不足",
                     "references/04-shot-design.md 正片节奏配额 + 15-parity-gate.md §4；"
                     "镜头表加页、拆页，别在成片里补转场"),
    "motion": ("镜头运动：画面整体偏静止",
               "assets/components/ShotEngine.tsx 的 camera 镜头动作 + "
               "16-scene-composition.md §2；把「元素淡入」升级为 dolly-in / crash-zoom / orbit"),
    "max_static_run": ("静止段过长：连续多秒画面不变",
                       "references/08-screen-rules.md 铁律四 + 04 的页内 beat 配额"),
    "chroma": ("色彩能量：整片偏灰、色彩层次不足",
               "style-lib/STYLE-DIRECTOR.md §2.5 + 17-material-light.md §5；"
               "按参考片 chroma 选 high-energy 画风或提高橙/金强调色覆盖"),
    "edge_ratio": ("画面几乎无结构（纯色平铺）",
                   "references/12-asset-sourcing.md 素材覆盖率 + 17 光照/材质层；"
                   "注意此项不能单独证明「缺素材」，须与 lum_std / cuts 合看"),
    "lum_std": ("光影：全片一个亮度平台，缺明暗场景变化",
                "references/05-visual-system.md 光照层 + 12 的明暗配比；"
                "用 LightKit.LIGHT_PRESETS 切 ≥3 种明暗段落"),
    # --- v1.11 ---
    "composition": ("构图：每屏长得一样，全片一套版式",
                    "references/16-scene-composition.md §2 配额 + assets/components/SceneKit.tsx；"
                    "镜头表改用 makeSceneShots()，确认 Video.tsx 没有全局常驻 Chrome 五件套"),
    "texture": ("质感：零纹理 / 零投影 / 零景深，CSS 平涂",
                "references/17-material-light.md §1 质感四件套 + LightKit / DepthKit；"
                "每页套 LightStage + SoftShadow + Specular + Grain"),
    "dark_ratio": ("明暗段落：从头到尾一张暖白纸",
                   "17-material-light.md §3 的 LIGHT_PRESETS 配比；"
                   "dark / black 类占 25~40%，相邻页不重复 preset"),
    "lum_switches": ("明暗切换：有深有浅但没交替，仍是两个大色块",
                     "16-scene-composition.md §2；相邻两页 scene 与 light 都要换"),
    "asset_coverage": ("画面内容：全程文字 + 标签 + 细线，无图像资产",
                       "references/12-asset-sourcing.md §0 两类素材 + §3.4 决策树；"
                       "满屏实拍背景板合法，不许因检索不到就悄悄退回纯代码"),
    "external_asset_coverage": ("画面内容：覆盖率全靠本地渲染预览，一次外部素材都没找过",
                       "references/12-asset-sourcing.md §0.1 三类覆盖率 + §3.4 决策树；"
                       "真实物件走联网检索、虚构氛围走 AI 生成，按题材在清单写 external_shots"),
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
    """跑一遍 ffmpeg，把 metadata=print 写到临时目录下的相对文件名。"""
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


# ---------------- v1.11：构图 / 质感 / 明暗段落 ----------------

def raw_gray_frames(ffmpeg: str, video: Path) -> list[bytes]:
    """1fps 抽取 192×108 灰度原始帧（stdout 读 bytes），供块向量与高频统计。"""
    cmd = [ffmpeg, "-v", "error", "-i", str(video),
           "-vf", f"fps=1,scale={GRID_W}:{GRID_H},format=gray",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise RuntimeError(
            f"ffmpeg rawvideo 失败: {r.stderr.decode('utf-8', 'replace')[-800:]}")
    size = GRID_W * GRID_H
    data = r.stdout
    n = len(data) // size
    return [data[i * size:(i + 1) * size] for i in range(n)]


def block_vector(buf: bytes) -> list[float]:
    """把一帧压成 12×8=96 维块均值向量，描述「这一屏构图长什么样」。"""
    cw = GRID_W // BLOCK_X
    ch = GRID_H // BLOCK_Y
    area = cw * ch
    vec: list[float] = []
    for by in range(BLOCK_Y):
        y0, y1 = by * ch, (by + 1) * ch
        for bx in range(BLOCK_X):
            x0, x1 = bx * cw, (bx + 1) * cw
            total = 0
            for y in range(y0, y1):
                base = y * GRID_W
                total += sum(buf[base + x0:base + x1])
            vec.append(total / area)
    return vec


def l1_norm(a: list[float], b: list[float]) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a)) / 255.0


def highfreq(buf: bytes) -> float:
    """水平 + 垂直相邻像素差分均值（0~1）：量颗粒、投影边缘、光影厚度。"""
    total, cnt = 0, 0
    for y in range(0, GRID_H - 1, 3):
        base, nxt = y * GRID_W, (y + 1) * GRID_W
        for x in range(0, GRID_W - 1, 3):
            p = buf[base + x]
            total += abs(p - buf[base + x + 1]) + abs(p - buf[nxt + x])
            cnt += 2
    return total / max(1, cnt) / 255.0


def structure_metrics(ffmpeg: str, video: Path) -> dict:
    """composition / texture / scene_variety 三项，一次解码全部算出。"""
    bitmaps = raw_gray_frames(ffmpeg, video)
    if not bitmaps:
        return {"composition": 0.0, "texture": 0.0, "scene_variety": 0.0,
                "sampled_struct_frames": 0}
    vecs = [block_vector(b) for b in bitmaps]
    dists = [l1_norm(vecs[i], vecs[i - 1]) for i in range(1, len(vecs))]
    # 量化签名：不同签名占比越高，说明「屏与屏」越不像
    quant = [tuple(int(v // 24) for v in vv) for vv in vecs]
    return {
        "composition": round(mean(dists) * 100, 2),
        "texture": round(mean([highfreq(b) for b in bitmaps]) * 100, 2),
        "scene_variety": round(len(set(quant)) / len(quant), 3),
        "sampled_struct_frames": len(bitmaps),
    }


def read_asset_coverage(path: Path) -> float | None:
    """从配方卡导出的素材清单 JSON 读覆盖率。

    支持两种格式：
      {"total_shots": 20, "covered_shots": [0, 3, 7, ...]}
      {"total_pages": 20, "covered_pages": 8}
    """
    d = json.loads(path.read_text(encoding="utf-8"))
    total = d.get("total_shots") or d.get("total_pages") or 0
    covered = d.get("covered_shots") if "covered_shots" in d else d.get("covered_pages")
    if not total:
        return None
    n = len(covered) if isinstance(covered, list) else float(covered or 0)
    return round(min(1.0, float(n) / float(total)), 3)


def read_asset_breakdown(path: Path) -> dict:
    """v1.14：从清单读三类细分覆盖率。

    只认显式字段 external_shots / rendered_shots；旧清单缺字段时返回空 dict，
    两个新指标不写进 measured_out，check() 会自动跳过（11 项判定完全不变）。
    """
    d = json.loads(path.read_text(encoding="utf-8"))
    total = d.get("total_shots") or d.get("total_pages") or 0
    if not total:
        return {}

    def ratio(key: str) -> float | None:
        v = d.get(key)
        if v is None:
            return None
        n = len(v) if isinstance(v, list) else float(v or 0)
        return round(min(1.0, float(n) / float(total)), 3)

    out: dict = {}
    ext, ren = ratio("external_shots"), ratio("rendered_shots")
    if ext is not None:
        out["external_asset_coverage"] = ext
    if ren is not None:
        out["rendered_preview_coverage"] = ren
    return out


# -------------------------------------------------------------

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
    motions = values(motion_frames, "lavfi.signalstats.YAVG")[1:]
    edges = values(edge_frames, "lavfi.signalstats.YAVG")
    scores = values(cut_frames, "lavfi.scene_score")

    seconds = float(len(lum)) or 1.0
    cuts = len(cut_frames)
    strong = sum(1 for s in scores if s >= STRONG_THRESHOLD)

    dark = [1 if y < DARK_Y else 0 for y in lum]
    struct = structure_metrics(ffmpeg, video)

    return {
        "file": str(video),
        "seconds": round(seconds, 2),
        "sampled_frames": len(lum),
        "cuts": cuts,
        "strong_cuts": strong,
        "cuts_per_min": round(cuts / seconds * 60, 2),
        "strong_cuts_per_min": round(strong / seconds * 60, 2),
        "motion": round(mean(motions), 2),
        "chroma": round(min(1.0, mean(sat) / SAT_SCALE), 4),
        "edge_ratio": round(min(1.0, mean(edges) / 255.0), 4),
        "lum_mean": round(mean(lum), 2),
        "lum_std": round(statistics.pstdev(lum) if len(lum) > 1 else 0.0, 2),
        "lum_p10": round(mean(p10), 2),
        "lum_p90": round(mean(p90), 2),
        "lum_range": round(mean(p90) - mean(p10), 2),
        "max_static_run": longest_static_run(motions),
        # --- v1.11 ---
        "composition": struct["composition"],
        "texture": struct["texture"],
        "scene_variety": struct["scene_variety"],
        "dark_ratio": round(sum(dark) / max(1, len(dark)), 3),
        "lum_switches": float(sum(1 for i in range(1, len(dark))
                                  if dark[i] != dark[i - 1])),
        "sampled_struct_frames": struct["sampled_struct_frames"],
        "mode": "ffmpeg-signalstats+rawvideo",
        "version": VERSION,
    }


def compare(ref: dict, out: dict) -> list[dict]:
    rows = []
    for k in ("cuts_per_min", "motion", "chroma", "edge_ratio", "lum_std",
              "max_static_run", "lum_range", "composition", "texture",
              "dark_ratio", "lum_switches", "scene_variety", "asset_coverage",
              "external_asset_coverage", "rendered_preview_coverage"):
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
        if k not in out:
            # asset_coverage 只在传了 --assets 时参与判定（见 15 §2）
            continue
        if k == "max_static_run":
            cap = max(minimum, ref[k] * 1.8) if ref else minimum
            item = {"metric": k, "value": out[k], "target": round(cap, 2),
                    "passed": out[k] <= cap,
                    "basis": "参考片基线×1.8（上限）" if ref else "内置上限"}
        else:
            rel = RELATIVE.get(k)
            target = max(minimum, ref[k] * rel) if (ref and rel and k in ref) else minimum
            item = {"metric": k, "value": out[k], "target": round(target, 3),
                    "passed": out[k] >= target,
                    "basis": ("参考片基线×%.2f" % rel
                              if ref and rel and k in ref else "内置下限")}
        if not item["passed"]:
            item["remedy"] = REMEDY.get(k, ("指标未达标", "references/15-parity-gate.md §5"))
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
    ap.add_argument("--assets", help="素材清单 JSON（v1.11，用于 asset_coverage）")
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
            ref = {**(ref or {}), **measured}
            if args.out:
                p = Path(args.out)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(measured, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
                print(f"基线已写入 {p}")
        if args.render:
            measured_out = analyze(ffmpeg, Path(args.render), tmp)
            if args.assets:
                ap_path = Path(args.assets)
                cov = read_asset_coverage(ap_path)
                if cov is not None:
                    measured_out["asset_coverage"] = cov
                else:
                    print("[warn] 素材清单缺 total_shots / covered_shots，"
                          "asset_coverage 本次不参与判定")
                breakdown = read_asset_breakdown(ap_path)
                if breakdown:
                    measured_out.update(breakdown)
                else:
                    print("[warn] 清单缺 external_shots / rendered_shots，"
                          "v1.14 细分覆盖率本次不参与判定（旧清单向后兼容）")
            report["render"] = measured_out

    if ref and "render" in report:
        report["comparison"] = compare(ref, report["render"])
        print("\n=== 画面量化对比（口径见 references/15-parity-gate.md）===")
        print(fmt_table(report["comparison"]))
        print(f"\n参考片 {ref['seconds']}s / 成片 {report['render']['seconds']}s")
        print(f"切点 {ref['cuts']}→{report['render']['cuts']}  "
              f"强切 {ref['strong_cuts']}→{report['render']['strong_cuts']}  "
              f"最长静止段 {ref['max_static_run']}s→{report['render']['max_static_run']}s")
        print(f"构图变化 {report['render']['composition']} / "
              f"高频质感 {report['render']['texture']} / "
              f"深场占比 {report['render']['dark_ratio']} / "
              f"明暗切换 {report['render']['lum_switches']}")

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
            print("\nPASS: 画面量化指标全部达标（仍需完成静帧目检、场景序列校验与可读性检查）")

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
