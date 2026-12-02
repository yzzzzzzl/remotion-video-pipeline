#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""口播稿去 AI 味：确定性文本扫描（阶段 2 门禁的客观部分）。

规范见 references/02b-script-deai.md。本脚本只查能用正则判定的形式特征，
不改稿、不判语义。语义层（空泛、拔高、指代含糊、论断强度）仍须由 Agent
按 02b §3/§4 逐句通读判断。

用法：
    python scripts/script_deai_scan.py --script analysis/口播稿-纯文本.md --check
    python scripts/script_deai_scan.py --scenes data/scenes.json --check --json out.json

--check 时任一 HARD 项命中即退出码 1；不加 --check 只报告、始终退出 0。
"""

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------- 规则表 ----
# HARD：命中即判 FAIL（形式特征，口播里几乎无条件有害）
HARD_RULES = [
    ("dash", "破折号", r"——|—", None),
    ("parenthesis", "括号", r"[（）()]", None),
    ("semicolon", "分号", r"[；;]", None),
    ("flip", "翻案腔/说到底",
     r"说到底|真正的问题是|本质上讲|看似.{0,18}实则|不仅是?.{0,18}更是|不是.{0,18}而是|与其说.{0,18}不如说",
     None),
    ("opener", "空转起手式",
     r"说白了|说穿了|先说结论|让我们来看看|让我们来|接下来我们来看|下面来看|值得注意的是|需要注意的是|众所周知",
     "start"),
    ("cue", "结构引导句",
     r"接下来.{0,6}(看|讲|说)|下面.{0,6}(看|讲|说)|我们来看第|以上就是|以上是",
     None),
    ("service", "客服腔/聊天残留",
     r"希望对你有帮助|好问题|感谢观看|点赞关注|欢迎留言|以下是", None),
    ("closer", "空升华/段末金句",
     r"彻底翻篇|未来可期|拭目以待|这才是真正的|这才是真正|具有重要意义|里程碑意义|"
     r"值得期待|划上(了)?句号|翻开了新篇章|让我们.{0,4}(一起|共同)|彰显了|标志着", None),
    ("time_hat", "时代帽子开场", r"随着.{0,20}的(快速)?发展|在当今.{0,12}时代", "start"),
]

# 分句里顿号 >=3（即串了 4 项以上名词），口播里听众记不住
ENUM_THRESHOLD = 3

# WARN：只提示，不判 FAIL。删掉后信息量没减少才改（02b §3 B 组 / §3 C 组）
WARN_PATTERNS = [
    ("sales", "宣传腔/黑话大词",
     r"赋能|抓手|闭环|底层逻辑|打造|助力|极致|堪称|匠心|自带分量|彻底换了个打法|"
     r"全方位|多维度|全链条|显著提升|大幅优化"),
    ("hedge", "限定词堆叠", r"也许可能|在一定程度上或许|可能也许|或许大概"),
    ("vague", "模糊归因", r"研究表明|专家认为|有数据显示"),
    ("cue_soft", "序号提示词", r"^首先|^其次|^最后我们|^再者"),
    ("apostrophe", "格言公式/戏剧碎句",
     r"是.{1,8}的语言|是.{1,8}的货币|没有.{0,6}。只有.{0,6}。"),
]

# 语气词（口播适用 A13/C7，只报密度不判定）
PARTICLES = re.compile(r"[吧呢嘛啊呀]")


def load_lines(args):
    """返回 [(行号, 台词)]，行号用于定位。"""
    if args.scenes:
        data = json.loads(Path(args.scenes).read_text(encoding="utf-8"))
        return [(i + 1, str(x.get("t", ""))) for i, x in enumerate(data.get("lines", []))]

    raw = Path(args.script).read_text(encoding="utf-8").splitlines()
    out, in_code = [], False
    for no, line in enumerate(raw, 1):
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not s:
            continue
        if s.startswith(("#", ">", "|", "-", "---")):
            continue
        # 口播稿常见「1. 台词」编号，或纯台词行
        m = re.match(r"^\d+[.、)]\s*(.+)$", s)
        out.append((no, m.group(1).strip() if m else s))
    return out


def clause_has_enum(text):
    """按句读切分句（保留顿号本身），任一分句顿号 >= ENUM_THRESHOLD 即命中。"""
    for clause in re.split(r"[，。！？；,.;!?\n]", text):
        if clause.count("、") >= ENUM_THRESHOLD:
            return clause.strip()
    return None


def scan(lines):
    result = {"hard": [], "warn": [], "info": {}}
    all_text = "\n".join(t for _, t in lines)

    for key, label, pattern, mode in HARD_RULES:
        rx = re.compile(pattern)
        hits = []
        for no, text in lines:
            target = text if mode != "start" else text[:14]
            if rx.search(target):
                hits.append((no, text.strip()[:40]))
        result["hard"].append({
            "key": key, "label": label, "count": len(hits),
            "pass": len(hits) == 0, "hits": hits[:8],
        })

    enum_hits = []
    for no, text in lines:
        clause = clause_has_enum(text)
        if clause:
            enum_hits.append((no, clause[:40]))
    result["hard"].append({
        "key": "enum", "label": "名词串（分句 >=4 项顿号）", "count": len(enum_hits),
        "pass": len(enum_hits) == 0, "hits": enum_hits[:8],
    })

    for key, label, pattern in WARN_PATTERNS:
        rx = re.compile(pattern)
        hits = []
        for no, text in lines:
            if rx.search(text):
                hits.append((no, text.strip()[:40]))
        result["warn"].append({
            "key": key, "label": label, "count": len(hits),
            "hits": hits[:6],
        })

    # 连续 >=3 行同 2 字开头（A6 相邻整句套同一骨架）
    repeats = []
    run, prev = 0, None
    for no, text in lines:
        head = text.strip()[:2]
        if len(head) == 2 and head == prev:
            run += 1
            if run >= 2:
                repeats.append((no, text.strip()[:40]))
        else:
            run = 0
        prev = head
    result["warn"].append({
        "key": "same_frame", "label": "相邻句同骨架（连续 3 行同 2 字开头）",
        "count": len(repeats), "hits": repeats[:6],
    })

    # 每行字数：对接 02 §2.2 的 12~25 字
    odd = []
    for no, text in lines:
        n = len(re.sub(r"[，。！？、；：\s,.!?;:]", "", text))
        if n and (n < 12 or n > 25):
            odd.append((no, n, text.strip()[:30]))
    result["warn"].append({
        "key": "line_len", "label": "行字数超出 12~25（拆句规则）",
        "count": len(odd), "hits": [(a, f"{b}字 {c}") for a, b, c in odd[:8]],
    })

    chars = len(re.sub(r"\s", "", all_text))
    particle = len(PARTICLES.findall(all_text))
    numbers = sorted(set(re.findall(r"\d+(?:\.\d+)?%?", all_text)))
    latin = sorted(set(re.findall(r"[A-Za-z][A-Za-z0-9_.-]{2,}", all_text)))
    result["info"] = {
        "lines": len(lines), "chars": chars,
        "tts_seconds_240cpm": round(chars / 240 * 60, 1),
        "particles": particle,
        "particles_per_100": round(particle / max(chars, 1) * 100, 2),
        "numbers": numbers[:30], "latin_tokens": latin[:30],
    }
    return result


def report(result, source):
    info = result["info"]
    print("=== 口播稿去 AI 味扫描 ===")
    print(f"来源: {source}")
    print(f"行数 {info['lines']} / 字数 {info['chars']} / TTS 估算 {info['tts_seconds_240cpm']}s "
          f"(240字/分) / 语气词 {info['particles']} ({info['particles_per_100']}/百字)")
    print(f"数字锚点(守恒核对): {', '.join(info['numbers']) or '无'}")
    print(f"英文专名(保持原样): {', '.join(info['latin_tokens']) or '无'}")
    print("\n-- HARD（命中即门禁不通过）--")
    for r in result["hard"]:
        flag = "PASS" if r["pass"] else "FAIL"
        print(f"[{flag}] {r['label']}: {r['count']} 处")
        for no, snippet in r["hits"][:4]:
            print(f"         L{no}: {snippet}")
    print("\n-- WARN（命中且空泛才改，语义层仍须逐句通读）--")
    for r in result["warn"]:
        if r["count"]:
            print(f"[WARN] {r['label']}: {r['count']} 处")
            for no, snippet in r["hits"][:3]:
                print(f"         L{no}: {snippet}")
        else:
            print(f"[ ok ] {r['label']}: 0 处")

    failed = [r for r in result["hard"] if not r["pass"]]
    print(f"\nHARD {len(result['hard']) - len(failed)}/{len(result['hard'])} PASS"
          + ("，门禁未通过" if failed else "，门禁通过（形式层）"))
    print("提醒：本脚本只查形式特征。空泛拔高、指代含糊、论断强度、声线是否贴合用户样稿，"
          "仍须按 02b §3/§4 逐句通读与双向核查。")
    return len(failed)


def main():
    ap = argparse.ArgumentParser(description="口播稿去 AI 味确定性扫描")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--script", help="口播稿 .md / 纯文本")
    src.add_argument("--scenes", help="data/scenes.json")
    ap.add_argument("--check", action="store_true", help="有 HARD FAIL 时退出码 1")
    ap.add_argument("--json", dest="json_out", help="把结构化结果写到指定路径")
    args = ap.parse_args()

    source = args.scenes or args.script
    if not Path(source).exists():
        print(f"文件不存在: {source}", file=sys.stderr)
        return 2
    result = scan(load_lines(args))
    failed = report(result, source)
    if args.json_out:
        payload = {**result, "source": source, "hard_failed": failed}
        Path(args.json_out).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if (args.check and failed) else 0


if __name__ == "__main__":
    sys.exit(main())
