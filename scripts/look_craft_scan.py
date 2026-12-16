#!/usr/bin/env python3
"""观感工艺静态扫描（v1.16）。

查场景源码有没有掉回「角落几何壁纸 / 通用淡入 / 白卡片当主体」。
规范见 references/19-look-craft.md。不渲染、不读时间轴。

  python scripts/look_craft_scan.py --src remotion-project/src --check
  python scripts/look_craft_scan.py --selftest

--check 命中 HARD 时退出码 1。WARN 不失败，但要在质检说明里逐条裁决。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_NAMES = {"StyleKit.tsx", "MotionKit.tsx", "demo.tsx"}
SKIP_DIRS = {"node_modules", "dist", "build", ".git"}


def scan_text(name: str, text: str) -> list[tuple[str, str, str]]:
    """返回 (level, code, message)。name 只用于跳过库自身与演示卡。"""
    if name in SKIP_NAMES:
        return []
    findings: list[tuple[str, str, str]] = []

    has_circle = re.search(r"\b(?:const|function)\s+Circle\b", text) is not None
    has_tri = re.search(r"\b(?:const|function)\s+Triangle\b", text) is not None
    has_sq = re.search(r"\b(?:const|function)\s+Square\b", text) is not None
    has_bg = re.search(r"\b(?:const|function)\s+Background\b", text) is not None
    if has_circle and has_tri and has_sq and has_bg:
        findings.append(
            (
                "HARD",
                "wallpaper_kit",
                "同一文件定义了 Circle / Triangle / Square，又有常驻 Background。母题不能当每帧壁纸。",
            )
        )

    uses_style = ("getStyle(" in text) or ("StyleStage" in text)
    uses_pop = re.search(r"\bpopStyle\s*\(", text) is not None
    uses_feel = ("feelOf(" in text) or ("enterStyle(" in text)
    if uses_style and uses_pop and not uses_feel:
        findings.append(
            (
                "HARD",
                "generic_pop",
                "用了画风，入场却调用不带质感的 popStyle。场景页改用 feelOf + enterStyle。",
            )
        )

    if "StyleCard" in text and "StyleHero" not in text:
        findings.append(
            (
                "HARD",
                "card_without_hero",
                "StyleCard 不能单独当主体。主动作放进 StyleHero，卡片只做宽度 ≤42% 的证据条。",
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
    cases = [
        (
            "Chrome.tsx",
            "export const Circle = () => null;\nexport const Triangle = () => null;\n"
            "export const Square = () => null;\nexport const Background = () => null;\n",
            {"wallpaper_kit"},
        ),
        (
            "Shot.tsx",
            'getStyle("bauhaus"); popStyle(local, delay);',
            {"generic_pop"},
        ),
        (
            "Shot.tsx",
            'const feel = feelOf(t.motion.easing, t.motion.feel);\n'
            "getStyle('bauhaus');\nenterStyle(local, at(1), feel);",
            set(),
        ),
        (
            "Shot.tsx",
            "<StyleCard slug={SLUG}>示意图</StyleCard>",
            {"card_without_hero"},
        ),
        (
            "Shot.tsx",
            "<StyleHero slug={SLUG}/><StyleCard slug={SLUG}>证据</StyleCard>",
            set(),
        ),
        ("demo.tsx", "export const Circle = () => null; export const Background = () => null;", set()),
        ("StyleKit.tsx", "<StyleCard />", set()),
    ]
    failed = 0
    for name, text, expect in cases:
        got = {code for _lvl, code, _msg in scan_text(name, text)}
        if got != expect:
            print(f"[FAIL] {name}: expect {sorted(expect)} got {sorted(got)}")
            failed += 1
        else:
            print(f"[OK] {name}: {sorted(got) or 'clean'}")
    if failed:
        print(f"selftest FAILED {failed}")
        return 1
    print("selftest PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="观感工艺静态扫描（v1.16）")
    parser.add_argument("--src", help="场景目录或单个源文件")
    parser.add_argument("--check", action="store_true", help="有 HARD 时退出码 1")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()
    if not args.src:
        parser.error("需要 --src，或只跑 --selftest")

    root = Path(args.src)
    if not root.exists():
        print(f"[HARD] missing_src: {root} 不存在")
        return 1 if args.check else 0

    hard = 0
    warn = 0
    files = iter_sources(root)
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        for level, code, message in scan_text(path.name, text):
            print(f"[{level}] {path}: {code}: {message}")
            if level == "HARD":
                hard += 1
            else:
                warn += 1

    print(f"scanned {len(files)} file(s); HARD {hard}; WARN {warn}")
    if args.check and hard:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
