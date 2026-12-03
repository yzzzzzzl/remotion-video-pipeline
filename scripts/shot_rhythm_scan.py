#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""镜头节奏静态门禁（v1.13.1）—— 短闪屏结果 + 转场多样化。

背景：一次真实返工中，一句完整台词的 3 行被拆成 3 个镜头页，每页约 1.8 秒且
每个切点都叠 15 帧特效帘幕，成片「一直闪」；用户同时要求「转场不要全部都用
一种方式」。v1.13.0 曾把前者泛化成「一句一屏」硬性配额并禁止按台词行拆页，
用户随即纠正「一行台词一页也不是硬性要求」——v1.13.1 撤销该配额：分屏数量
由内容、信息密度、参考片节奏与观感决定，门禁只卡「闪」的结果指标。

本脚本只查镜头表（源码或 JSON），不需要渲染成片，因此放在阶段 4 出镜头表后
就能跑；`visual_parity.py` 仍是阶段 6 的成片级门禁，两者互补。
`--scenes` 按句末标点还原语义句，只用于给 WARN 补上下文（「这几屏属于同一
句」），不参与 HARD 判定；`--timeline` 用于算页长与 cuts_per_min。

用法：
  # 直接扫工程的镜头表（推荐，零额外产物）
  python scripts/shot_rhythm_scan.py --src src/scenes/Scenes.tsx \
      --scenes data/scenes.json --timeline data/timeline.json \
      --check --require-fx

  # 章节组件不按 HookScene/ChNScene/EndScene 命名时，显式给镜头表 JSON
  python scripts/shot_rhythm_scan.py --shots analysis/shot-plan.json --check

  # 算法自检
  python scripts/shot_rhythm_scan.py --selftest

镜头表 JSON 格式（或直接给数组）：
  {"shots": [{"chapter": 0, "from": 0, "transition": "cut"},
             {"chapter": 0, "from": 1, "transition": "iris"}]}

判定口径见 references/04b-shot-rhythm.md。标准库实现、确定性、无随机数。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CUT_KINDS = ("cut", "fade")
FX_KINDS = ("iris", "wipe", "blinds", "zoom", "flash")
ALL_KINDS = CUT_KINDS + FX_KINDS
KIND_RE = re.compile(r'["\'](' + "|".join(ALL_KINDS) + r')["\']')
CH_DEF_RE = re.compile(r"const\s+(HookScene|EndScene|Ch(\d+)Scene)\b")


# ---------------------------------------------------------------- 解析源码

def _slice_balanced(text: str, start: int, o: str, c: str) -> str:
    """start 指向开括号之后；返回配对括号的内部文本（忽略字符串里的括号）。"""
    depth = 1
    i = start
    quote = None
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        else:
            if ch in ('"', "'", "`"):
                quote = ch
            elif ch == o:
                depth += 1
            elif ch == c:
                depth -= 1
                if depth == 0:
                    return text[start:i]
        i += 1
    return ""


def _chapter_of(name: str, match: re.Match) -> int:
    if name == "HookScene":
        return 0
    if name == "EndScene":
        return 6
    return int(match.group(2))


def extract_shots(text: str, source: str) -> list[dict]:
    """抽取 fx(...) 调用与手写 { from: N, ... } 镜头对象，按源码顺序返回。

    约定：章节组件命名为 HookScene / ChNScene / EndScene（与 Video.example.tsx
    的 SCENE_COMPONENTS 顺序一致）。命名不同时请用 --shots 显式给镜头表。
    """
    defs: list[tuple[int, int]] = []
    for m in CH_DEF_RE.finditer(text):
        defs.append((m.start(), _chapter_of(m.group(1), m)))

    def chapter_at(pos: int) -> int:
        ch = 0
        for p, c in defs:
            if p <= pos:
                ch = c
            else:
                break
        return ch

    shots: list[dict] = []
    fx_ranges: list[tuple[int, int]] = []

    for m in re.finditer(r"\bfx\s*\(", text):
        inner = _slice_balanced(text, m.end(), "(", ")")
        if not inner:
            continue
        fm = re.match(r"\s*(\d+)", inner)
        if not fm:
            continue  # 非行索引起头的 fx 调用不纳入
        kinds = KIND_RE.findall(inner)
        transition = kinds[-1] if kinds else "cut"
        shots.append({
            "_pos": m.start(), "chapter": chapter_at(m.start()),
            "from": int(fm.group(1)), "transition": transition,
            "source": source, "origin": "fx()",
        })
        fx_ranges.append((m.start(), m.end() + len(inner) + 1))

    for m in re.finditer(r"\{\s*from\s*:\s*(\d+)", text):
        pos = m.start()
        if any(a <= pos < b for a, b in fx_ranges):
            continue  # 落在 fx(...) 内部，不是独立镜头对象
        inner = _slice_balanced(text, m.end(), "{", "}")
        tm = re.search(r'transition\s*:\s*["\'](\w+)["\']', inner)
        kinds = KIND_RE.findall(inner)
        raw = tm.group(1) if tm else (kinds[-1] if kinds else "cut")
        transition = raw if raw in ALL_KINDS else "cut"
        shots.append({
            "_pos": pos, "chapter": chapter_at(pos),
            "from": int(m.group(1)), "transition": transition,
            "source": source, "origin": "object",
        })

    shots.sort(key=lambda s: s["_pos"])
    for s in shots:
        s.pop("_pos", None)
    return shots


def read_shot_plan(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("shots", []) if isinstance(data, dict) else data
    out = []
    for i, r in enumerate(rows):
        tr = r.get("transition", "cut")
        out.append({
            "chapter": int(r.get("chapter", 0)),
            "from": int(r.get("from", i)),
            "transition": tr if tr in ALL_KINDS else "cut",
            "source": str(path), "origin": "json",
        })
    return out


# ---------------------------------------------------------------- 时长换算

def attach_durations(shots: list[dict], timeline: dict) -> list[dict]:
    """用 timeline.json 算每个镜头页覆盖帧数；开场章与章首短页另标 is_first。"""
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
    fps = float(timeline.get("fps", 30) or 30)

    first_seen: set[int] = set()
    for s in shots:
        cid, frm = s["chapter"], s["from"]
        s["is_first"] = cid not in first_seen
        first_seen.add(cid)
        arr = rel.get(cid, [])
        ch = by_ch.get(cid, {})
        ch_len = int(ch.get("endFrame", 0)) - int(ch.get("startFrame", 0))
        start = arr[frm] if 0 <= frm < len(arr) else 0
        nxt = next(
            (t["from"] for t in shots
             if t["chapter"] == cid and t["from"] > frm),
            None,
        )
        end = arr[nxt] if (nxt is not None and nxt < len(arr)) else (ch_len or start + 30)
        frames = max(0, end - start)
        s["frames"] = frames
        s["seconds"] = round(frames / fps, 3)
        s["is_last"] = nxt is None
    return shots


def total_duration_seconds(timeline: dict) -> float | None:
    """整片时长，用于算 cuts_per_min 软上限。"""
    fps = float(timeline.get("fps", 30) or 30)
    ends = [int(c.get("endFrame", 0)) for c in timeline.get("chapters", [])]
    return max(ends) / fps if ends and max(ends) > 0 else None


# ---------------------------------------------------------------- 语义句分组

# 只有句末标点才算一句话说完；逗号 / 顿号 / 无标点的行属于同一语义句。
SENTENCE_END = "。！？!?；;"


def read_sentence_groups(path: Path) -> list[dict]:
    """把 scenes.json 的台词行按句末标点合并成「语义句」，返回章内行号区间。

    v1.13.1：结果只用于给 WARN 补上下文，不参与任何 HARD 判定。
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    by_ch: dict[int, list[str]] = {}
    for line in data.get("lines", []):
        by_ch.setdefault(int(line.get("c", 0)), []).append(str(line.get("t", "")))
    groups: list[dict] = []
    for cid, rows in by_ch.items():
        start = 0
        for k, t in enumerate(rows):
            if t and t[-1] in SENTENCE_END:
                groups.append({"chapter": cid, "start": start, "end": k})
                start = k + 1
        if start < len(rows):
            groups.append({"chapter": cid, "start": start, "end": len(rows) - 1})
    return groups


def attach_sentence_groups(shots: list[dict], groups: list[dict]) -> list[dict]:
    for s in shots:
        for gi, g in enumerate(groups):
            if g["chapter"] == s["chapter"] and g["start"] <= s["from"] <= g["end"]:
                s["sentence_group"] = gi
                break
    return shots


# ---------------------------------------------------------------- 判定

def analyze(
    shots: list[dict],
    *,
    sentence_groups: list[dict] | None = None,
    min_variety: int = 3,
    max_dominance: float = 0.45,
    min_shot_seconds: float = 1.6,
    max_cuts_per_min: float = 40.0,
    total_seconds: float | None = None,
    require_fx: bool = False,
) -> dict:
    hard: list[dict] = []
    warn: list[dict] = []

    def add(level: str, code: str, msg: str, idx: int = -1):
        (hard if level == "HARD" else warn).append(
            {"code": code, "shotIndex": idx, "message": msg}
        )

    if not shots:
        add("HARD", "no_shots", "没有解析到任何镜头；检查 --src / --shots 路径与命名约定")
        return {"hard": hard, "warn": warn, "stats": {}, "passed": False}

    fx = [s["transition"] for s in shots if s["transition"] in FX_KINDS]
    dist: dict[str, int] = {}
    for k in fx:
        dist[k] = dist.get(k, 0) + 1

    # 1) 相邻镜头不得用同一种转场（cut 豁免：它是节奏基线，不是"转场方式"）
    for i in range(1, len(shots)):
        a, b = shots[i - 1], shots[i]
        if a["transition"] == b["transition"] and a["transition"] != "cut":
            add("HARD", "transition_repeat",
                f'镜头 {i - 1} 与 {i} 连续使用同一转场 "{a["transition"]}"；'
                f'用 pickTransition() 或手写交替表（04b §3）', i)
        if a["chapter"] == b["chapter"] and b["from"] < a["from"]:
            add("HARD", "from_order", f"镜头 {i} 的 from 比前一镜头小，必须递增", i)

    # 2) 逐行切屏 / 同句多屏：只给中性 WARN 上下文，不定罪。
    #    v1.13.1：分屏密度不是配额，一行一页与一句一屏都合法；
    #    真正会「闪」的是短页簇（第 4 项）与全片单一帘幕（第 3 项）。
    run = 1
    max_run = 1
    for i in range(1, len(shots)):
        a, b = shots[i - 1], shots[i]
        run = run + 1 if (a["chapter"] == b["chapter"]
                          and b["from"] == a["from"] + 1) else 1
        max_run = max(max_run, run)
    if sentence_groups is not None:
        counts: dict[int, int] = {}
        for s in shots:
            if s["chapter"] != 0 and "sentence_group" in s:
                gi = s["sentence_group"]
                counts[gi] = counts.get(gi, 0) + 1
        for gi, n in counts.items():
            g = sentence_groups[gi]
            span = f'ch{g["chapter"]} 行 {g["start"]}~{g["end"]}'
            if n >= 4:
                add("WARN", "fragmented_sentence",
                    f"同一语义句（{span}）用了 {n} 个镜头页（中性信息）；"
                    f"分屏密度不是硬性要求，只要页长够、主体完整、帘幕不叠加即可。"
                    f"若抽帧觉得闪，再按 04b §2 合屏")
            elif n >= 2:
                add("WARN", "split_sentence",
                    f"同一语义句（{span}）用了 {n} 个镜头页（中性信息，无需处理）")
    elif max_run >= 3:
        add("WARN", "line_by_line_screens",
            f"连续 {max_run} 个镜头各只扛 1 行台词（中性信息）；"
            f"加 --scenes 可补语义句上下文，真正判据见 04b §1")

    # 3) 转场多样化（HARD：用户明确要求「不要全部都用一种方式」）
    if fx:
        if len(dist) == 1:
            add("HARD", "single_transition",
                f'全片 {len(fx)} 个切点只用 "{fx[0]}" 一种转场；用户明确禁止全片单一')
        if len(dist) < min_variety:
            add("HARD", "transition_variety",
                f"特效转场只有 {len(dist)} 种（{', '.join(dist)}），至少 {min_variety} 种")
        for k, n in dist.items():
            share = n / len(fx)
            if share > max_dominance:
                add("WARN", "transition_dominance",
                    f'"{k}" 占 {share * 100:.0f}%（{n}/{len(fx)}），'
                    f'超过 {max_dominance * 100:.0f}% 软上限', -1)
    else:
        if require_fx:
            add("HARD", "all_hard_cut",
                "本片声明「不要硬切」（--require-fx），但镜头表里没有任何特效转场")
        else:
            add("WARN", "no_fx_transition",
                "镜头表全是 cut/fade（节奏基线档）；若用户要求画面间有过渡，"
                "需启用特效转场并加 --require-fx 复检")

    # 4) 短闪屏：排除开场章与每章首屏（它们本来就快），累计 ≥3 个判硬失败
    short = [
        s for s in shots
        if "seconds" in s and s["seconds"] < min_shot_seconds
        and s["chapter"] != 0 and not s.get("is_first") and not s.get("is_last")
    ]
    if len(short) >= 3:
        add("HARD", "short_flash_cluster",
            f"共 {len(short)} 个正片镜头页不足 {min_shot_seconds}s，"
            f"成片会一直闪；延长页长 / 去掉多余切点 / 按观感合屏（04b §1/§2）")
    elif short:
        add("WARN", "short_screen",
            f"{len(short)} 个镜头页不足 {min_shot_seconds}s："
            + ", ".join(f'ch{s["chapter"]}/from{s["from"]}={s["seconds"]}s' for s in short[:4]))

    # 5) 切点密度软上限（观感结果，不按台词行数定罪）
    cpm = None
    if total_seconds and total_seconds > 0:
        cpm = (len(shots) - 1) / (total_seconds / 60.0)
        if cpm > max_cuts_per_min:
            add("WARN", "high_cut_density",
                f"切点密度 {cpm:.1f} 次/分超过软上限 {max_cuts_per_min:.0f}；"
                f"对照配方卡基线裁决，确认没有短页簇与重复帘幕（04b §1）")

    stats = {
        "total_shots": len(shots),
        "chapters": sorted({s["chapter"] for s in shots}),
        "fx_cutpoints": len(fx),
        "fx_kinds": sorted(dist),
        "fx_distribution": dist,
        "line_by_line_max_run": max_run,
        "cuts_per_min": round(cpm, 2) if cpm is not None else None,
        "hard_count": len(hard),
        "warn_count": len(warn),
    }
    return {"hard": hard, "warn": warn, "stats": stats, "passed": not hard}


# ---------------------------------------------------------------- 自检

def selftest() -> int:
    good = [
        {"chapter": 0, "from": 0, "transition": "cut"},
        {"chapter": 0, "from": 2, "transition": "iris"},
        {"chapter": 0, "from": 4, "transition": "wipe"},
        {"chapter": 1, "from": 0, "transition": "blinds"},
        {"chapter": 1, "from": 2, "transition": "zoom"},
        {"chapter": 1, "from": 4, "transition": "flash"},
    ]
    bad = [
        {"chapter": 1, "from": 0, "transition": "wipe"},
        {"chapter": 1, "from": 1, "transition": "wipe"},
        {"chapter": 1, "from": 2, "transition": "wipe"},
        {"chapter": 1, "from": 3, "transition": "wipe"},
    ]
    good_groups = [
        {"chapter": 0, "start": 0, "end": 5},
        {"chapter": 1, "start": 0, "end": 1},
        {"chapter": 1, "start": 2, "end": 3},
        {"chapter": 1, "start": 4, "end": 5},
    ]
    bad_groups = [{"chapter": 1, "start": 0, "end": 3}]
    good = attach_sentence_groups(good, good_groups)
    bad = attach_sentence_groups(bad, bad_groups)
    r_good = analyze(good, sentence_groups=good_groups)
    r_bad = analyze(bad, sentence_groups=bad_groups, require_fx=True)
    codes_bad = {x["code"] for x in r_bad["hard"]}
    warn_bad = {x["code"] for x in r_bad["warn"]}
    expect = {"transition_repeat", "single_transition", "transition_variety"}
    downgraded = "fragmented_sentence" in warn_bad and "fragmented_sentence" not in codes_bad
    ok = (r_good["passed"] and (not r_bad["passed"])
          and expect.issubset(codes_bad) and downgraded)
    print(f'[{"OK" if r_good["passed"] else "FAIL"}] 合规样例应 PASS：'
          f'hard={r_good["hard"]}')
    print(f'[{"OK" if not r_bad["passed"] else "FAIL"}] 违规样例应 FAIL：'
          f'命中 {sorted(codes_bad)}')
    print(f'[{"OK" if expect.issubset(codes_bad) else "FAIL"}] 三类转场违规全部命中')
    print(f'[{"OK" if downgraded else "FAIL"}] 同句多屏只给 WARN，不进 HARD')
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ---------------------------------------------------------------- CLI

def main() -> int:
    ap = argparse.ArgumentParser(description="镜头节奏门禁：短闪屏结果 + 转场多样化")
    ap.add_argument("--src", action="append", default=[],
                    help="Scenes.tsx 等镜头表源码，可多次给")
    ap.add_argument("--shots", help="显式镜头表 JSON（命名不匹配约定时用）")
    ap.add_argument("--timeline", help="timeline.json，用于算镜头页时长、短闪屏与切点密度")
    ap.add_argument("--scenes", help="scenes.json，按句末标点还原语义句，只给 WARN 补上下文")
    ap.add_argument("--json", help="把报告写成 JSON")
    ap.add_argument("--check", action="store_true", help="做门禁判定，FAIL 时退出码 1")
    ap.add_argument("--require-fx", action="store_true",
                    help="本片要求「画面间不要硬切」，纯 cut 判 FAIL")
    ap.add_argument("--min-variety", type=int, default=3, help="特效转场最少种类数，默认 3")
    ap.add_argument("--max-dominance", type=float, default=0.45,
                    help="单一转场占比软上限，默认 0.45")
    ap.add_argument("--min-shot-seconds", type=float, default=1.6,
                    help="短闪屏判据秒数，默认 1.6")
    ap.add_argument("--max-cuts-per-min", type=float, default=40.0,
                    help="切点密度软上限（WARN），默认 40 次/分；对照配方卡基线裁决")
    ap.add_argument("--selftest", action="store_true", help="跑内建算法自检后退出")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    shots: list[dict] = []
    sources: list[str] = []
    for p in args.src:
        path = Path(p)
        if not path.is_file():
            print(f"[error] 找不到源码：{p}", file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8")
        shots.extend(extract_shots(text, str(path)))
        sources.append(str(path))
    if args.shots:
        path = Path(args.shots)
        if not path.is_file():
            print(f"[error] 找不到镜头表 JSON：{args.shots}", file=sys.stderr)
            return 2
        shots.extend(read_shot_plan(path))
        sources.append(str(path))
    if not shots:
        print("[error] 没有解析到镜头，至少给 --src 或 --shots", file=sys.stderr)
        return 2

    total_seconds = None
    if args.timeline:
        tp = Path(args.timeline)
        if not tp.is_file():
            print(f"[error] 找不到 timeline：{args.timeline}", file=sys.stderr)
            return 2
        tl = json.loads(tp.read_text(encoding="utf-8"))
        shots = attach_durations(shots, tl)
        total_seconds = total_duration_seconds(tl)
        sources.append(str(tp))

    groups = None
    if args.scenes:
        sp = Path(args.scenes)
        if not sp.is_file():
            print(f"[error] 找不到 scenes：{args.scenes}", file=sys.stderr)
            return 2
        groups = read_sentence_groups(sp)
        shots = attach_sentence_groups(shots, groups)
        sources.append(str(sp))

    result = analyze(
        shots, sentence_groups=groups,
        min_variety=args.min_variety, max_dominance=args.max_dominance,
        min_shot_seconds=args.min_shot_seconds,
        max_cuts_per_min=args.max_cuts_per_min, total_seconds=total_seconds,
        require_fx=args.require_fx,
    )
    st = result["stats"]
    print("\n=== 镜头节奏门禁（04b-shot-rhythm v1.13.1）===")
    print(f'镜头 {st.get("total_shots", 0)} 个 / 章节 {st.get("chapters", [])} / '
          f'特效切点 {st.get("fx_cutpoints", 0)} 个')
    print(f'转场分布 {st.get("fx_distribution", {})} / '
          f'种类 {len(st.get("fx_kinds", []))} / '
          f'逐行切屏最长连续 {st.get("line_by_line_max_run", 0)} / '
          f'切点密度 {st.get("cuts_per_min")} 次·分⁻¹')
    for x in result["hard"]:
        print(f'[FAIL] {x["code"]:<24} {x["message"]}')
    for x in result["warn"]:
        print(f'[WARN] {x["code"]:<24} {x["message"]}')
    if not result["hard"] and not result["warn"]:
        print("[PASS] 无违规项")
    print(("PASS" if result["passed"] else "FAIL") +
          "：短闪屏结果 / 转场多样化" +
          ("" if result["passed"] else " —— 按 04b §4 改镜头表后重跑"))

    if args.json:
        out = {
            "version": "1.13.1", "sources": sources, "shots": shots,
            "stats": st, "hard": result["hard"], "warn": result["warn"],
            "passed": result["passed"],
        }
        Path(args.json).write_text(
            json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"报告已写入 {args.json}")

    if args.check and not result["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
