#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""素材策略与可追溯性静态门禁（v1.14，阶段 4↔5）。

背景：v1.11 把素材获取写成「AI 生成第一通道 → 检索兜底」的串行优先级，
且 `visual_parity.py` 的 `asset_coverage` 只读 `covered_shots` 两个数，
本地渲染预览就能把覆盖率刷满，联网检索通道形同虚设。
v1.14 改为按对象分流（references/12-asset-sourcing.md §3.4），本脚本负责把
素材清单变成可验收的东西：

  1) 可追溯性：source_kind / source / license / file / prompt 逐条校验（HARD）
  2) 三类覆盖率：code / rendered / external，防止本地渲染图冒充外部素材
  3) 题材配额：abstract 允许零外部（须写 reason），其余给 WARN，不硬塞网图

只查 JSON 清单，标准库实现、确定性、不联网、不渲染。判定口径见 `12` §0.1 / §3.3 / §9。

用法：
  python scripts/asset_sourcing_scan.py \
      --manifest analysis/素材清单.json --root remotion-project \
      --check --json analysis/qc/asset-sourcing.json

  # 章节命名/格式不兼容时，也可用 --manifest 直接给清单数组
  python scripts/asset_sourcing_scan.py --selftest

清单格式（v1.14）：
  {
    "total_shots": 21,
    "covered_shots": [0, 1, 3, 8],
    "external_shots": [0, 5],
    "rendered_shots": [1, 3, 8],
    "asset_strategy": {"topic_type": "mixed", "external_target": 2, "reason": "..."},
    "assets": [
      {"file": "assets/agents/claude-code.svg", "type": "official_logo",
       "asset_role": "external", "source_kind": "web",
       "source": "https://cdn.jsdelivr.net/.../claude-code.svg",
       "license": "MIT（图形），商标归 Anthropic", "prompt": null,
       "usedIn": ["ch1 8 Agent 网格"]}
    ]
  }

旧清单（只有 total_shots / covered_shots / assets）不判死，给 `legacy_manifest`
WARN 提示迁移，细分覆盖率也不参与 `visual_parity.py` 判定。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ASSET_ROLES = ("code", "rendered", "external")
SOURCE_KINDS = ("web", "ai_generated", "user", "local_render", "code", "texture")
TOPIC_TYPES = ("abstract", "concrete", "mixed")
DEFAULT_TARGET = {"abstract": 0, "mixed": 1, "concrete": 2}

URL_RE = re.compile(r"^https?://", re.I)
# 不可追溯的占位写法；命中即 HARD（只对显式 external 条目）
VAGUE_SOURCE = ("", "网上找的", "网络", "网图", "百度", "未知", "不详", "none", "n/a", "-", "null")
OWN_SOURCE_RE = re.compile(r"AI\s*generated|自有生成|用户自有|自录|自拍|本 skill 自有|local render", re.I)


# ---------------------------------------------------------------- 工具

def _text(v) -> str:
    return str(v).strip() if v is not None else ""


def _shots(d: dict, key: str) -> list[int]:
    v = d.get(key, [])
    if isinstance(v, int):
        return list(range(max(0, v)))
    if not isinstance(v, list):
        return []
    out = []
    for x in v:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            pass
    return out


def infer_role(a: dict) -> str:
    """旧清单没写 asset_role 时按 source_kind / type 宽松推断，仅用于统计，不用于定罪。"""
    role = _text(a.get("asset_role")).lower()
    if role in ASSET_ROLES:
        return role
    kind = _text(a.get("source_kind")).lower()
    typ = _text(a.get("type")).lower()
    if kind in ("web", "ai_generated", "user"):
        return "external"
    if kind == "texture" or "noise" in typ or typ == "texture":
        return "texture"
    if kind in ("local_render", "code"):
        return "rendered" if kind == "local_render" else "code"
    if any(k in typ for k in ("rendered", "preview", "demo")):
        return "rendered"
    if any(k in typ for k in ("logo", "photo", "screenshot", "screencast", "stock")):
        return "external"
    return "code"


def _declared_external(a: dict) -> bool:
    """只有显式写了 asset_role=external 的条目才做强校验。"""
    return _text(a.get("asset_role")).lower() == "external"


def _resolve(root: Path | None, rel: str) -> bool | None:
    """file 相对 public/ 或工程根；没给 root 返回 None（跳过存在性校验）。"""
    if root is None or not rel:
        return None
    return any(p.is_file() for p in (root / "public" / rel, root / rel))


# ---------------------------------------------------------------- 判定

def analyze(manifest: dict, *, root: Path | None = None) -> dict:
    hard: list[dict] = []
    warn: list[dict] = []

    def add(level: str, code: str, msg: str, idx: int = -1):
        (hard if level == "HARD" else warn).append(
            {"code": code, "assetIndex": idx, "message": msg}
        )

    assets = manifest.get("assets", [])
    if not isinstance(assets, list):
        add("HARD", "bad_manifest", "assets 必须是数组")
        return {"hard": hard, "warn": warn, "stats": {}, "passed": False}

    total = int(manifest.get("total_shots") or manifest.get("total_pages") or 0)
    covered = _shots(manifest, "covered_shots") or _shots(manifest, "covered_pages")
    external_shots = _shots(manifest, "external_shots")
    rendered_shots = _shots(manifest, "rendered_shots")
    strategy = manifest.get("asset_strategy") or {}
    topic = _text(strategy.get("topic_type")).lower() or "mixed"
    if topic not in TOPIC_TYPES:
        topic = "mixed"
    reason = _text(strategy.get("reason"))
    try:
        target = int(strategy.get("external_target", DEFAULT_TARGET[topic]))
    except (TypeError, ValueError):
        target = DEFAULT_TARGET[topic]

    declared = 0
    legacy = not manifest.get("asset_strategy")
    counts = {"external": 0, "rendered": 0, "code": 0, "texture": 0}

    for i, a in enumerate(assets):
        if not isinstance(a, dict):
            add("HARD", "bad_asset", f"第 {i} 条素材不是对象", i)
            continue
        if not a.get("asset_role") or not a.get("source_kind"):
            legacy = True
        role = infer_role(a)
        counts[role] = counts.get(role, 0) + 1

        if not _declared_external(a):
            continue  # 旧清单 / 非外部条目不做强校验
        declared += 1
        f = _text(a.get("file"))
        src = _text(a.get("source"))
        lic = _text(a.get("license"))
        kind = _text(a.get("source_kind")).lower()
        prompt = _text(a.get("prompt"))

        if not f:
            add("HARD", "missing_file", "external 条目缺 file（落地文件）", i)
        else:
            exists = _resolve(root, f)
            if exists is False:
                add("HARD", "file_not_found",
                    f"{f} 在 --root 下找不到（应在 public/assets/）", i)
        if not lic:
            add("HARD", "missing_license", "external 条目缺 license（版权判定唯一依据）", i)
        if kind and kind not in SOURCE_KINDS:
            add("HARD", "invalid_source_kind",
                f"source_kind={kind} 不在 {', '.join(SOURCE_KINDS)}", i)
        if not src or src.lower() in VAGUE_SOURCE:
            add("HARD", "untraceable_source",
                "source 为空或写了「网上找的」这类不可追溯占位；web 类要条目页/文件 URL", i)
        elif kind == "web" and not URL_RE.match(src):
            add("HARD", "web_source_not_url",
                f"source_kind=web 但 source 不是 http(s) URL：{src[:60]}", i)
        elif kind in ("ai_generated", "user", "local_render", "code", "texture") \
                and not OWN_SOURCE_RE.search(src):
            add("HARD", "source_kind_mismatch",
                f"source_kind={kind} 与 source 写法不匹配（应含 AI generated / 自有 / 自录 / demo 路径）", i)
        if kind == "ai_generated" and not prompt:
            add("HARD", "generated_without_prompt",
                "AI 生成图缺完整 prompt，无法复现与追溯", i)

    # 覆盖率索引合法性
    for key, arr in (("covered_shots", covered), ("external_shots", external_shots),
                     ("rendered_shots", rendered_shots)):
        if arr and total and any(x < 0 or x >= total for x in arr):
            add("HARD", "bad_coverage_index", f"{key} 含越界镜头索引（total_shots={total}）")
    if external_shots and covered and not set(external_shots).issubset(set(covered)):
        add("WARN", "external_not_in_covered",
            "external_shots 有不在 covered_shots 里的页；三类覆盖率口径应一致（12 §0.1）")

    # 迁移与配额（一律 WARN，避免为凑数硬塞网图）
    if legacy:
        add("WARN", "legacy_manifest",
            "清单缺 asset_strategy / asset_role / source_kind；按 12 §2 迁移到 v1.14 格式，"
            "旧格式不会判死，但细分覆盖率不参与判定")
    if "external_shots" not in manifest or "rendered_shots" not in manifest:
        add("WARN", "no_breakdown",
            "缺 external_shots / rendered_shots；visual_parity 的两个细分指标本次不参与判定")
    if root is None:
        add("WARN", "no_root_given",
            "未给 --root，已跳过落地文件存在性校验；正式验收请传工程根")
    if topic == "abstract" and not reason:
        add("WARN", "missing_reason",
            "topic_type=abstract 允许零外部素材，但必须在 asset_strategy.reason 写明题材理由")
    ext_assets = counts["external"]
    if topic != "abstract":
        if ext_assets == 0:
            add("WARN", "no_external_asset",
                f"题材 {topic} 但没有任何 external 素材；按 12 §3.4 决策树确认是否有真实物件/氛围需求，"
                f"或在配方卡写明 C 档理由")
        elif ext_assets < target:
            add("WARN", "below_external_target",
                f"external 素材 {ext_assets} 条 < 目标 {target} 条（题材 {topic}）；"
                f"配额是 WARN，不要为一页一图硬凑")
    if ext_assets == 0 and covered:
        add("WARN", "rendered_only_coverage",
            f"asset_coverage={len(covered)}/{total} 全靠本地渲染/代码元素撑起；"
            f"本地预览计入 rendered，不能冒充 external（12 §0.1）")

    def ratio(n: int) -> float | None:
        return round(min(1.0, n / total), 3) if total else None

    stats = {
        "total_shots": total,
        "covered_count": len(covered),
        "asset_coverage": ratio(len(covered)),
        "external_shots_count": len(external_shots),
        "rendered_shots_count": len(rendered_shots),
        "external_asset_coverage": ratio(len(external_shots)),
        "rendered_preview_coverage": ratio(len(rendered_shots)),
        "assets_total": len(assets),
        "declared_external": declared,
        "external_assets": ext_assets,
        "rendered_assets": counts["rendered"],
        "code_assets": counts["code"],
        "texture_assets": counts["texture"],
        "topic_type": topic,
        "external_target": target,
        "hard_count": len(hard),
        "warn_count": len(warn),
    }
    return {"hard": hard, "warn": warn, "stats": stats, "passed": not hard}


# ---------------------------------------------------------------- 自检

def selftest() -> int:
    good = {
        "total_shots": 21,
        "covered_shots": [0, 1, 3, 5, 8],
        "external_shots": [0, 5],
        "rendered_shots": [1, 3, 8],
        "asset_strategy": {"topic_type": "mixed", "external_target": 2, "reason": "展示自有画风库"},
        "assets": [
            {"file": "assets/agents/openai.svg", "type": "official_logo",
             "asset_role": "external", "source_kind": "web",
             "source": "https://cdn.jsdelivr.net/npm/simple-icons/icons/openai.svg",
             "license": "CC0（图形），商标归 OpenAI", "prompt": None},
            {"file": "assets/showroom.jpg", "type": "photo",
             "asset_role": "external", "source_kind": "ai_generated",
             "source": "AI generated", "license": "自有生成",
             "prompt": "Warm-toned photographic interior, no text, 16:9"},
            {"file": "assets/style-gilded-full.jpg", "type": "rendered_style_preview_full_hd",
             "asset_role": "rendered", "source_kind": "local_render",
             "source": "style-lib gilded demo.tsx renderStill", "license": "本 skill 自有"},
        ],
    }
    bad = {
        "total_shots": 10,
        "covered_shots": [0, 1],
        "external_shots": [0],
        "rendered_shots": [1],
        "asset_strategy": {"topic_type": "concrete", "external_target": 2, "reason": "实拍参考片"},
        "assets": [
            {"file": "", "type": "photo", "asset_role": "external",
             "source_kind": "web", "source": "网上找的", "license": ""},
            {"file": "assets/gen.jpg", "type": "photo", "asset_role": "external",
             "source_kind": "ai_generated", "source": "AI generated",
             "license": "自有生成", "prompt": ""},
        ],
    }
    legacy = {
        "total_shots": 21,
        "covered_shots": [0, 1, 3, 5, 6, 7, 8, 18, 19, 20],
        "assets": [
            {"file": "assets/style-amber.jpg", "type": "rendered_style_preview_full_hd",
             "source": "style-lib gilded demo.tsx 渲染", "license": "本 skill 自有"},
            {"file": "assets/agents/openai.svg", "type": "official_logo",
             "source": "theSVG openai/default.svg", "license": "CC0"},
        ],
    }
    r_good = analyze(good)
    r_bad = analyze(bad)
    r_legacy = analyze(legacy)
    codes_bad = {x["code"] for x in r_bad["hard"]}
    codes_legacy = {x["code"] for x in r_legacy["hard"]}
    codes_legacy_warn = {x["code"] for x in r_legacy["warn"]}
    expect = {"missing_file", "missing_license", "untraceable_source", "generated_without_prompt"}
    quota_codes = {"no_external_asset", "below_external_target", "rendered_only_coverage"}
    quota_warn_only = not (quota_codes & codes_legacy)  # 配额只能进 WARN，不判死
    ok = (r_good["passed"] and not r_bad["passed"] and expect.issubset(codes_bad)
          and r_legacy["passed"] and not codes_legacy
          and "legacy_manifest" in codes_legacy_warn
          and quota_warn_only)
    print(f'[{"OK" if r_good["passed"] else "FAIL"}] v1.14 合规清单应 PASS：hard={r_good["hard"]}')
    print(f'[{"OK" if not r_bad["passed"] else "FAIL"}] 不可追溯样例应 FAIL：命中 {sorted(codes_bad)}')
    print(f'[{"OK" if expect.issubset(codes_bad) else "FAIL"}] 四类可追溯违规全部命中')
    print(f'[{"OK" if r_legacy["passed"] and not codes_legacy else "FAIL"}] 旧清单不判死，只给迁移 WARN')
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ---------------------------------------------------------------- CLI

def main() -> int:
    ap = argparse.ArgumentParser(description="素材策略与可追溯性门禁：三类覆盖率 + 按题材配额")
    ap.add_argument("--manifest", help="素材清单 JSON（analysis/素材清单.json）")
    ap.add_argument("--root", help="Remotion 工程根，用于校验 public/assets/ 下文件确实存在")
    ap.add_argument("--check", action="store_true", help="做门禁判定，HARD 命中时退出码 1")
    ap.add_argument("--json", help="把报告写成 JSON")
    ap.add_argument("--selftest", action="store_true", help="跑内建算法自检后退出")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if not args.manifest:
        ap.error("需要 --manifest（或 --selftest）")

    mp = Path(args.manifest)
    if not mp.is_file():
        print(f"[error] 找不到素材清单：{args.manifest}", file=sys.stderr)
        return 2
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"[error] 清单不是合法 JSON：{e}", file=sys.stderr)
        return 2
    if isinstance(manifest, list):
        manifest = {"assets": manifest}

    root = Path(args.root) if args.root else None
    if root and not root.is_dir():
        print(f"[error] --root 不是目录：{args.root}", file=sys.stderr)
        return 2

    result = analyze(manifest, root=root)
    st = result["stats"]
    print("\n=== 素材策略与可追溯性门禁（12-asset-sourcing v1.14）===")
    print(f'镜头 {st.get("total_shots", 0)} / 覆盖 {st.get("covered_count", 0)} '
          f'({st.get("asset_coverage")}) / 外部 {st.get("external_shots_count", 0)} '
          f'({st.get("external_asset_coverage")}) / 本地渲染 {st.get("rendered_shots_count", 0)} '
          f'({st.get("rendered_preview_coverage")})')
    print(f'素材 {st.get("assets_total", 0)} 条：external {st.get("external_assets", 0)} / '
          f'rendered {st.get("rendered_assets", 0)} / code {st.get("code_assets", 0)} / '
          f'texture {st.get("texture_assets", 0)}｜题材 {st.get("topic_type")} '
          f'目标 {st.get("external_target")}')
    for x in result["hard"]:
        print(f'[FAIL] {x["code"]:<24} {x["message"]}')
    for x in result["warn"]:
        print(f'[WARN] {x["code"]:<24} {x["message"]}')
    if not result["hard"] and not result["warn"]:
        print("[PASS] 无违规项")
    print(("PASS" if result["passed"] else "FAIL") +
          "：可追溯性 HARD / 题材配额与迁移 WARN" +
          ("" if result["passed"] else " —— 按 12 §2/§4 补清单后重跑"))

    if args.json:
        out = {"version": "1.14.0", "manifest": str(mp),
               "root": str(root) if root else None,
               "stats": st, "hard": result["hard"], "warn": result["warn"],
               "passed": result["passed"]}
        Path(args.json).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8")
        print(f"报告已写入 {args.json}")

    if args.check and not result["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
