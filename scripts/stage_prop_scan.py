#!/usr/bin/env python3
"""舞台与物件静态扫描（v1.17）。

场景页不能整片都是居中大字。规范见 references/20-stage-and-props.md。

  python scripts/stage_prop_scan.py --src remotion-project/src --check
  python scripts/stage_prop_scan.py --selftest

--check 命中 HARD 时退出码 1。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_NAMES = {
    "PropKit.tsx",
    "StyleKit.tsx",
    "MotionKit.tsx",
    "SceneKit.tsx",
    "LightKit.tsx",
    "DepthKit.tsx",
    "ShotEngine.tsx",
    "Chrome.tsx",
    "demo.tsx",
}
SKIP_DIRS = {"node_modules", "dist", "build", ".git"}
PROP_MARKERS = (
    "PaperSheet",
    "WaxStamp",
    "Balance",
    "Footpath",
    "SourceTrays",
    "KeptPile",
    "OpenFolder",
    "staticFile(",
    "<Img",
)
HERO_LAYOUT = re.compile(r"""layout\s*:\s*["']hero["']""")
CENTER_TYPE = re.compile(r"""scene\s*:\s*["']center-type["']""")
PAGE_SPLIT = re.compile(r"\bpage\s*\(")
SHOT_SPLIT = re.compile(r"\bfrom\s*:")


def _chunks(text: str) -> list[str]:
    if PAGE_SPLIT.search(text):
        return PAGE_SPLIT.split(text)[1:]
    return SHOT_SPLIT.split(text)[1:]


def _is_poster(chunk: str) -> bool:
    head = chunk[:700]
    if not (HERO_LAYOUT.search(head) or CENTER_TYPE.search(head)):
        return False
    return not any(marker in head for marker in PROP_MARKERS)


def scan_text(name: str, text: str) -> list[tuple[str, str, str]]:
    if name in SKIP_NAMES:
        return []
    findings: list[tuple[str, str, str]] = []
    chunks = _chunks(text)
    if len(chunks) < 3:
        return findings

    posters = [_is_poster(chunk) for chunk in chunks]
    has_prop = any(marker in text for marker in PROP_MARKERS)
    run = 0
    for flag in posters:
        run = run + 1 if flag else 0
        if run >= 3:
            findings.append(
                (
                    "HARD",
                    "keyword_run",
                    "连续 3 页只有居中大字。这句话要落到舞台上的物件，纯字页不能连着出现。",
                )
            )
            break

    if not has_prop:
        findings.append(
            (
                "HARD",
                "no_prop",
                "场景里没有物件，也没有图片。用 PropKit，或把真实画面嵌进物件。",
            )
        )

    if len(chunks) >= 5:
        ratio = sum(1 for flag in posters if flag) / len(chunks)
        if ratio > 0.20:
            findings.append(
                (
                    "HARD",
                    "poster_ratio",
                    f"纯字页占 {ratio:.0%}，超过 20%。标题可以是字，正文必须是物件在动。",
                )
            )
    return findings


def iter_sources(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    files: list[Path] = []
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in {".tsx", ".ts", ".jsx", ".js"}:
            continue
        files.append(path)
    return files


def selftest() -> int:
    poster = "\n".join(
        'page({ from: %d, layout: "hero", keyword: "词" }),' % i for i in range(6)
    )
    mixed = "\n".join(
        [
            'page({ from: 0, layout: "hero", keyword: "标题" }),',
            "<PaperSheet />",
            'page({ from: 1, layout: "steps" }),',
            'page({ from: 2, layout: "duo" }),',
            'page({ from: 3, layout: "hero", keyword: "收" }),',
            'page({ from: 4, layout: "trio" }),',
        ]
    )
    run = "\n".join(
        [
            "<PaperSheet />",
            'page({ from: 0, layout: "hero" }),',
            'page({ from: 1, layout: "hero" }),',
            'page({ from: 2, layout: "hero" }),',
            'page({ from: 3, layout: "steps" }),',
            'page({ from: 4, layout: "duo" }),',
        ]
    )
    photo = "\n".join(
        [
            'staticFile("assets/desk.jpg")',
            'page({ from: 0, scene: "fullbleed" }),',
            'page({ from: 1, scene: "picture-in-picture" }),',
            'page({ from: 2, scene: "fullbleed" }),',
            'page({ from: 3, scene: "diagonal-wall" }),',
            'page({ from: 4, scene: "center-type" }),',
        ]
    )
    cases = [
        ("poster.tsx", poster, {"no_prop", "poster_ratio", "keyword_run"}),
        ("mixed.tsx", mixed, set()),
        ("run.tsx", run, {"keyword_run", "poster_ratio"}),
        ("photo.tsx", photo, set()),
    ]
    failed = False
    for name, text, expect in cases:
        got = {code for _level, code, _msg in scan_text(name, text)}
        if got != expect:
            print(f"FAIL {name}: got {sorted(got)} expect {sorted(expect)}")
            failed = True
        else:
            print(f"OK   {name}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if args.src is None:
        print("需要 --src 或 --selftest")
        return 2
    findings: list[tuple[str, str, str, str]] = []
    for path in iter_sources(args.src):
        text = path.read_text(encoding="utf-8")
        for level, code, msg in scan_text(path.name, text):
            findings.append((level, code, str(path), msg))
    hard = [item for item in findings if item[0] == "HARD"]
    for level, code, path, msg in findings:
        print(f"{level} {code} {path}: {msg}")
    if not findings:
        print("PASS")
    if args.check and hard:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
