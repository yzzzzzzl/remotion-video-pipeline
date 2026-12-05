# -*- coding: utf-8 -*-
"""抖音开放 CLI 薄封装：选题调研 / 对标拆解 / 可选投稿。

只读命令（doctor/search/transcript/comments/teardown/topics/verify）不会写账号；
写入命令（publish）必须同时提供 --yes 与匹配的 --confirm 哈希，且默认先 --dry-run。
本脚本不保存 token，不修改 CLI 配置，不代替平台审核。

用法示例:
    python scripts/douyin_cli.py doctor
    python scripts/douyin_cli.py search --keyword "AI编程" --count 20 --days 7 --out analysis/选题池.json
    python scripts/douyin_cli.py topics --keyword "AI编程" --days 7 --count 20
    python scripts/douyin_cli.py transcript --video-id 123456 --out analysis/对标拆解/123456.txt
    python scripts/douyin_cli.py comments --video-id 123456 --page-size 20
    python scripts/douyin_cli.py teardown --video-id 123456
    python scripts/douyin_cli.py plan --file ../output/成片.mp4 --title "标题 #话题" --out output/douyin-publish-plan.json
    python scripts/douyin_cli.py publish --plan output/douyin-publish-plan.json --dry-run
    python scripts/douyin_cli.py publish --plan output/douyin-publish-plan.json --confirm <哈希> --yes
    python scripts/douyin_cli.py --selftest
"""
import argparse
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

OK, BAD, WARN = "[OK]  ", "[MISS]", "[WARN]"

CLI_ENV = "DOUYIN_OPEN_CLI"
CLI_CANDIDATES = [
    r"F:\dev-env\bin\douyin-open-cli.exe",
    r"F:\dev-env\bin\douyin-open-cli",
    os.path.expandvars(r"%LOCALAPPDATA%\douyin-open-cli\bin\douyin-open-cli.exe"),
    os.path.expanduser("~/.local/bin/douyin-open-cli"),
]

SORT_MAP = {"likes": 1, "new": 2, "general": 0}
DURATION_MAP = {"all": 0, "short": 1, "mid": 2, "long": 3}

STOPWORDS = set("""
的 了 和 是 在 我 你 他 她 它 我们 你们 他们 这 那 有 就 都 也 还 与 及 或 一个 一种
不是 没有 可以 这个 那个 什么 怎么 为什么 如何 因为 所以 但是 如果 已经 还是 只是 就是
啊 呀 哦 嗯 吧 吗 呢 嘛 让 把 被 给 从 到 对 为 以 用 做 说 看 来 去 会 能 要 会
""".split())


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def out_json(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def parse_json_loose(text):
    """CLI 输出通常是 JSON；兼容前面带日志行的情况。"""
    if not text:
        return None
    s = text.strip()
    try:
        return json.loads(s)
    except Exception:
        pass
    starts = [i for i in (s.find("{"), s.find("[")) if i >= 0]
    ends = [i for i in (s.rfind("}"), s.rfind("]")) if i >= 0]
    if not starts or not ends:
        return None
    frag = s[min(starts):max(ends) + 1]
    try:
        return json.loads(frag)
    except Exception:
        return None


def resolve_cli(explicit=None):
    if explicit:
        return explicit
    env = os.environ.get(CLI_ENV)
    if env:
        return env
    which = shutil.which("douyin-open-cli")
    if which:
        return which
    for c in CLI_CANDIDATES:
        if c and Path(c).exists():
            return c
    return None


def run_cli(cli, args, timeout=90):
    cmd = [cli] + [str(a) for a in args]
    rec = {"cmd": cmd}
    try:
        p = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout,
        )
    except FileNotFoundError:
        rec.update(ok=False, error="cli_not_found", stdout="", stderr="", data=None)
        return rec
    except subprocess.TimeoutExpired:
        rec.update(ok=False, error="timeout", stdout="", stderr="", data=None)
        return rec
    stdout = (p.stdout or "").strip()
    rec.update(
        ok=(p.returncode == 0), returncode=p.returncode,
        stdout=stdout, stderr=(p.stderr or "").strip(),
        data=parse_json_loose(stdout),
    )
    return rec


def find_records(data):
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for key in ("results", "videos", "list", "items", "data", "aweme_list", "video_list"):
            value = data.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
            if isinstance(value, dict):
                nested = find_records(value)
                if nested:
                    return nested
        for value in data.values():
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
    return []


def field(rec, *names):
    if not isinstance(rec, dict):
        return ""
    for name in names:
        if name in rec and rec[name] not in (None, ""):
            return rec[name]
        inner = rec.get("data")
        if isinstance(inner, dict) and name in inner and inner[name] not in (None, ""):
            return inner[name]
    return ""


def as_int(value, default=0):
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return int(value)
    m = re.search(r"-?\d+", str(value or ""))
    return int(m.group()) if m else default


def first_text(data, *names):
    if isinstance(data, str):
        return data
    for name in names:
        v = field(data, name)
        if v:
            return str(v)
    return ""


def write_text(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return str(p)


def write_json(path, obj):
    return write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def plan_hash(plan):
    body = dict(plan)
    body.pop("confirm_hash", None)
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def normalize_video_id(value):
    """接受视频 ID 或完整链接。"""
    s = str(value or "").strip()
    m = re.search(r"/video/(\d+)", s)
    return m.group(1) if m else s


# --------------------------------------------------------------------------- #
# 关键词聚类与选题评分（确定性，不依赖第三方 NLP）
# --------------------------------------------------------------------------- #
def keywords(text, limit=10):
    parts = re.split(r"[^\w\u4e00-\u9fff#]+", str(text or ""))
    counter = Counter()
    for part in parts:
        for tag in re.findall(r"#([^\s#]+)", part):
            if tag:
                counter[tag] += 2
        clean = part.replace("#", "")
        for token in re.findall(r"[A-Za-z][A-Za-z0-9]{1,}", clean):
            counter[token.lower()] += 2
        for han in re.findall(r"[\u4e00-\u9fff]{2,10}", clean):
            for n in (2, 3, 4):
                for i in range(len(han) - n + 1):
                    gram = han[i:i + n]
                    if gram not in STOPWORDS:
                        counter[gram] += 1
    ranked = sorted(counter.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    picked = []
    for word, cnt in ranked:
        if cnt < 2:
            continue
        if any(word in kept and cnt <= kept_count for kept, kept_count in picked):
            continue
        picked.append((word, cnt))
        if len(picked) >= limit:
            break
    return [w for w, _ in picked]


def score_record(rec):
    likes = as_int(field(rec, "like_count", "digg_count", "likes", "like"))
    comments = as_int(field(rec, "comment_count", "comments", "comment"))
    saves = as_int(field(rec, "collect_count", "favorite_count", "saves", "collect"))
    shares = as_int(field(rec, "share_count", "shares", "share"))
    has_text = bool(field(rec, "high_quality_text", "transcript", "text"))
    score = (
        math.log1p(likes) * 2
        + math.log1p(comments)
        + math.log1p(saves)
        + math.log1p(shares) * 0.5
        + (2.0 if has_text else 0.0)
    )
    return round(score, 2), likes, comments, saves, shares


def pick_top(items, limit=3):
    chosen, used = [], []
    for item in sorted(items, key=lambda x: x["score"], reverse=True):
        kws = item["keywords"] or [item["title"][:6]]
        key = kws[0]
        if any(key == u or key in u or u in key for u in used):
            continue
        chosen.append(item)
        used.append(key)
        if len(chosen) >= limit:
            break
    if len(chosen) < limit:
        seen = {id(x) for x in chosen}
        for item in sorted(items, key=lambda x: x["score"], reverse=True):
            if id(item) not in seen:
                chosen.append(item)
                seen.add(id(item))
            if len(chosen) >= limit:
                break
    return chosen


def record_to_item(rec):
    score, likes, comments, saves, shares = score_record(rec)
    title = str(field(rec, "title", "desc", "text", "high_quality_text") or "").strip()
    author = str(field(rec, "nickname", "author", "author_name", "user_name") or "")
    vid = str(field(rec, "video_id", "aweme_id", "id") or "")
    url = str(field(rec, "share_url", "url", "video_url") or "")
    if not url and vid:
        url = "https://www.douyin.com/video/" + vid
    transcript = str(field(rec, "high_quality_text", "transcript", "text") or "")
    kws = keywords(title + " " + transcript[:600])
    return {
        "title": title[:120] or "（无标题）",
        "author": author,
        "video_id": vid,
        "url": url,
        "published": str(field(rec, "publish_time", "create_time", "time") or ""),
        "likes": likes, "comments": comments, "saves": saves, "shares": shares,
        "has_transcript": bool(transcript),
        "transcript": transcript[:1500],
        "keywords": kws[:6],
        "score": score,
    }


# --------------------------------------------------------------------------- #
# 命令实现
# --------------------------------------------------------------------------- #
def cmd_doctor(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli。设置 DOUYIN_OPEN_CLI 或用 --cli 指定；安装见 19-douyin-cli.md。")
        return 2
    ver = run_cli(cli, ["--version"], timeout=30)
    print((OK if ver["ok"] else BAD) + "CLI: " + (ver["stdout"] or ver.get("error", "")))
    status = run_cli(cli, ["auth", "status"], timeout=30)
    data = status.get("data") or {}
    logged = False
    if isinstance(data, dict):
        inner = data.get("data") if isinstance(data.get("data"), dict) else data
        logged = bool(inner.get("logged_in"))
    if not logged:
        m = re.search(r'"logged_in"\s*:\s*true', status.get("stdout", ""))
        logged = bool(m)
    if logged:
        print(OK + "授权状态：已登录（只读可用；写入仍须 --yes 与用户确认）")
    else:
        print(WARN + "授权状态：未登录或状态未知。执行 auth login 扫码后再做联网命令。")
        if status.get("stderr"):
            print("      " + status["stderr"][:300])
    if args.json:
        out_json({"cli": cli, "version": ver, "auth": status})
    return 0 if ver["ok"] else 1


def cmd_login(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    tail = ["--begin"] if args.begin else ["--complete"] if args.complete else []
    rec = run_cli(cli, ["auth", "login"] + tail, timeout=120)
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    if rec["ok"] and args.begin:
        data = rec.get("data") or {}
        inner = data.get("data") if isinstance(data.get("data"), dict) else data
        qr = inner.get("qr_image_path") or inner.get("qrcode_path") or ""
        if qr:
            print("二维码：" + str(qr) + "（把图片直接给用户扫码）")
    return 0 if rec["ok"] else 1


def cmd_search(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    flags = [
        "search", "video", "--keyword", args.keyword,
        "--count", args.count,
        "--sort-type", SORT_MAP[args.sort],
        "--publish-time", args.days,
        "--duration", DURATION_MAP[args.duration],
    ]
    rec = run_cli(cli, flags)
    if not rec["ok"]:
        print(json.dumps(rec, ensure_ascii=False, indent=2))
        return 1
    records = find_records(rec.get("data"))
    items = [record_to_item(r) for r in records]
    payload = {
        "source": "douyin-open-cli search video",
        "keyword": args.keyword, "days": args.days, "sort": args.sort,
        "count_requested": args.count, "count_returned": len(items),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "limitation": "无播放量/完播率/涨粉数据；互动数据为公开字段快照",
        "items": items,
        "raw": rec.get("data"),
    }
    dest = args.out or ("analysis/选题池-" + datetime.now().strftime("%Y%m%d") + ".json")
    write_json(dest, payload)
    print(OK + "搜索结果 " + str(len(items)) + " 条 -> " + dest)
    for i, item in enumerate(items[:10], 1):
        print("  %2d. [%s] %s" % (i, item["score"], item["title"][:52]))
    return 0


def cmd_transcript(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    vid = normalize_video_id(args.video_id)
    rec = run_cli(cli, ["video", "text", "--video-id", vid])
    if not rec["ok"]:
        print(json.dumps(rec, ensure_ascii=False, indent=2))
        return 1
    text = first_text(rec.get("data"), "text", "content", "transcript", "high_quality_text")
    if not text:
        text = rec["stdout"]
    dest = args.out or ("analysis/对标拆解/" + vid + "-逐字稿.txt")
    write_text(dest, text.strip() + "\n")
    print(OK + "官方逐字稿 -> " + dest + "（" + str(len(text)) + " 字）")
    return 0


def cmd_comments(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    vid = normalize_video_id(args.video_id)
    rec = run_cli(cli, ["comment", "list", "--video-id", vid, "--page-size", args.page_size])
    if not rec["ok"]:
        print(json.dumps(rec, ensure_ascii=False, indent=2))
        return 1
    records = find_records(rec.get("data"))
    items = []
    for r in records:
        items.append({
            "comment_id": str(field(r, "comment_id", "cid", "id") or ""),
            "text": str(field(r, "text", "content", "comment") or ""),
            "likes": as_int(field(r, "like_count", "likes", "digg_count")),
            "created": str(field(r, "create_time", "time", "created_at") or ""),
            "replies": find_records(field(r, "replies", "reply_list", "sub_comments")),
        })
    items.sort(key=lambda x: x["likes"], reverse=True)
    dest = args.out or ("analysis/对标拆解/" + vid + "-评论.json")
    write_json(dest, {"video_id": vid, "count": len(items), "items": items, "raw": rec.get("data")})
    print(OK + "评论 " + str(len(items)) + " 条 -> " + dest)
    for item in items[:5]:
        print("  [%s赞] %s" % (item["likes"], item["text"][:60]))
    return 0


def cmd_topics(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    flags = [
        "search", "video", "--keyword", args.keyword, "--count", args.count,
        "--sort-type", SORT_MAP[args.sort], "--publish-time", args.days,
        "--duration", DURATION_MAP[args.duration],
    ]
    rec = run_cli(cli, flags)
    if not rec["ok"]:
        print(json.dumps(rec, ensure_ascii=False, indent=2))
        return 1
    items = [record_to_item(r) for r in find_records(rec.get("data"))]
    if not items:
        print(BAD + "搜索没有返回可解析的视频记录；检查关键词或授权状态。")
        return 1
    clusters = Counter()
    for item in items:
        for kw in item["keywords"][:3]:
            clusters[kw] += 1
    top = pick_top(items, args.top)
    today = datetime.now().strftime("%Y%m%d")
    md_path = args.out or ("analysis/选题报告-" + today + ".md")
    pool_path = args.pool or ("analysis/选题池-" + today + ".json")
    write_json(pool_path, {
        "source": "douyin-open-cli search video",
        "keyword": args.keyword, "days": args.days, "generated_at": datetime.now().isoformat(timespec="seconds"),
        "limitation": "无播放量/完播率/涨粉数据，只能描述公开互动表现",
        "items": items, "top": top, "clusters": clusters.most_common(15),
    })
    lines = [
        "# 选题调研｜" + args.keyword,
        "",
        "- 数据源：抖音开放 CLI `search video`（公开搜索）",
        "- 时间窗：近 %s 天；样本 %s 条；排序：%s" % (args.days, len(items), args.sort),
        "- 生成时间：" + datetime.now().strftime("%Y-%m-%d %H:%M"),
        "- **边界**：接口不返回播放量、完播率、涨粉；下文只写「公开互动表现」，不写流量数据。",
        "",
        "## 高频题材线索",
        "",
    ]
    for word, cnt in clusters.most_common(12):
        lines.append("- `%s`（%d 条）" % (word, cnt))
    lines += ["", "## 选题推荐 Top %d" % len(top), ""]
    for i, item in enumerate(top, 1):
        angle = "、".join(item["keywords"][:3]) or item["title"][:12]
        lines += [
            "### %d. %s" % (i, item["title"]),
            "",
            "- 作者：%s ｜ 视频 ID：%s" % (item["author"], item["video_id"]),
            "- 公开互动：赞 %s / 评 %s / 藏 %s / 转 %s ｜ 证据分 %.2f" % (
                item["likes"], item["comments"], item["saves"], item["shares"], item["score"]),
            "- 链接：%s" % item["url"],
            "- 建议角度：围绕「%s」做原创表达；不要照搬原片台词。" % angle,
        ]
        if item["transcript"]:
            excerpt = item["transcript"].replace("\n", " ")[:180]
            lines.append("- 文案证据：" + excerpt + "…")
        lines.append("")
    lines += [
        "## 怎么接进流水线",
        "",
        "回复 `1` / `2` / `3` 选一个，或说「直接用1」；也可说「换方向」重搜。",
        "选定后进入 `11-topic-only.md` 的模式 B，配方卡增加「选题依据：CLI 调研 + 视频 ID」。",
        "本调研是用户主动发起的任务，**不是第三道确认门**；G1 / G2 仍按 `09-interaction-gates.md` 执行。",
        "",
        "选题池 JSON：" + pool_path,
        "",
    ]
    write_text(md_path, "\n".join(lines))
    print(OK + "选题报告 -> " + md_path)
    print(OK + "选题池 -> " + pool_path)
    for i, item in enumerate(top, 1):
        print("  Top%d [%.2f] %s" % (i, item["score"], item["title"][:56]))
    return 0


def cmd_teardown(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    vid = normalize_video_id(args.video_id)
    transcript_rec = run_cli(cli, ["video", "text", "--video-id", vid])
    comments_rec = run_cli(cli, ["comment", "list", "--video-id", vid, "--page-size", str(args.page_size)])
    meta_rec = run_cli(cli, ["video", "get", "--video-id", vid])
    transcript = first_text(transcript_rec.get("data"), "text", "content", "transcript", "high_quality_text")
    if not transcript:
        transcript = transcript_rec["stdout"]
    comments = []
    for r in find_records(comments_rec.get("data")):
        comments.append({
            "text": str(field(r, "text", "content", "comment") or ""),
            "likes": as_int(field(r, "like_count", "likes", "digg_count")),
        })
    comments.sort(key=lambda x: x["likes"], reverse=True)
    paras = [p.strip() for p in re.split(r"[\n。！？!?]+", transcript) if p.strip()]
    hook = " / ".join(paras[:3]) if paras else "（官方逐字稿不可用，需回退 Whisper 或抽帧人工拆）"
    md = [
        "# 对标拆解｜" + vid,
        "",
        "- 数据源：抖音开放 CLI（`video text` / `comment list` / `video get`）",
        "- 生成时间：" + datetime.now().strftime("%Y-%m-%d %H:%M"),
        "- **边界**：CLI 不给播放量/完播率，也不下载原片；视觉与节奏仍需 `capture_douyin.js` + 抽帧 + `visual_parity.py`。",
        "",
        "## 基本信息",
        "",
        "```json",
        json.dumps(meta_rec.get("data") if meta_rec.get("data") is not None else meta_rec["stdout"][:1500],
                   ensure_ascii=False, indent=2)[:3000],
        "```",
        "",
        "## 官方逐字稿",
        "",
        transcript.strip()[:8000] or "（未取到）",
        "",
        "## 开头 Hook（前 3 个语义段）",
        "",
        hook,
        "",
        "## 结构段落（按标点切分，共 %d 段）" % len(paras),
        "",
    ]
    for i, p in enumerate(paras[:40], 1):
        md.append("%d. %s" % (i, p[:160]))
    md += ["", "## 评论洞察（按点赞排序，Top %d）" % min(len(comments), 12), ""]
    for c in comments[:12]:
        md.append("- [%s赞] %s" % (c["likes"], c["text"][:180]))
    if not comments:
        md.append("- （未取到评论，或该作品评论未开放）")
    md += [
        "",
        "## 配方卡增量建议（写回 `analysis/配方卡.md`，不新建一套格式）",
        "",
        "- 结构：逐字稿切出 %d 段，我方章节配额按段落密度折算，不照抄措辞。" % len(paras),
        "- 开头：Hook 类型为「%s」，我方用同类型但换观点与例子。" % (hook[:40] or "待人工判断"),
        "- 评论：把高频追问写成我方解释页，不在片中复述他人原话。",
        "- 可迁移：叙事骨架、Hook 类型、信息密度、公开评论反映的痛点。",
        "- 不可迁移：原片台词、作者个人梗、水印片头片尾、未公开的数据。",
        "",
        "命令行原始结果保留在 `analysis/对标拆解/` 下的 JSON/TXT 文件中；逐字稿若失败，回退 `01-reference-teardown.md` §1.3 的 Whisper 路线并标注。",
        "",
    ]
    base = args.dir.rstrip("/\\")
    Path(base).mkdir(parents=True, exist_ok=True)
    md_path = write_text(base + "/" + vid + "-拆解.md", "\n".join(md))
    write_json(base + "/" + vid + "-原始结果.json", {
        "video_id": vid, "transcript": transcript_rec,
        "comments": comments_rec, "meta": meta_rec,
    })
    print(OK + "对标拆解 -> " + md_path)
    print(OK + "逐字稿段落 %d / 评论 %d 条" % (len(paras), len(comments)))
    return 0 if transcript_rec["ok"] else 1


def cmd_plan(args):
    video = Path(args.file)
    if not video.exists():
        print(BAD + "成片不存在：" + str(video))
        return 2
    cover = args.cover
    if cover and not Path(cover).exists():
        print(BAD + "封面不存在：" + str(cover))
        return 2
    plan = {
        "schema": "douyin-publish-plan/v1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "video": str(video.resolve()),
        "cover": str(Path(cover).resolve()) if cover else "",
        "title": args.title,
        "topics": [t.strip() for t in args.topic.split(",") if t.strip()] if args.topic else [],
        "visibility": args.visibility or "",
        "extra_args": args.extra or "",
        "note": "只生成方案，不调用任何写入命令；发布须 --confirm <哈希> --yes。",
    }
    plan["confirm_hash"] = plan_hash(plan)
    dest = args.out or "output/douyin-publish-plan.json"
    write_json(dest, plan)
    print(OK + "发布方案 -> " + dest)
    print("确认哈希：" + plan["confirm_hash"])
    print("预览：python scripts/douyin_cli.py publish --plan " + dest + " --dry-run")
    return 0


def cmd_publish(args):
    plan_path = Path(args.plan)
    if not plan_path.exists():
        print(BAD + "方案不存在：" + str(plan_path))
        return 2
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    expected = plan.get("confirm_hash") or plan_hash(plan)
    if not args.confirm:
        print(BAD + "缺少 --confirm。发布是写入操作，必须显式确认。")
        print("先用 --dry-run 预览，再带 --confirm " + expected + " --yes 执行。")
        return 2
    if args.confirm != expected:
        print(BAD + "确认哈希不匹配：收到 " + args.confirm + "，期望 " + expected)
        return 2
    video = Path(plan.get("video", ""))
    if not video.exists():
        print(BAD + "方案里的成片不存在：" + str(video))
        return 2
    if args.dry_run and args.yes:
        print(BAD + "--dry-run 与 --yes 不能同时使用")
        return 2
    if not args.dry_run and not args.yes:
        print(BAD + "必须二选一：--dry-run 预览，或 --yes 真正发布")
        return 2
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    title = plan.get("title", "")
    topics = plan.get("topics") or []
    if topics:
        title = title.rstrip() + " " + " ".join("#" + t.lstrip("#") for t in topics)
    flags = ["video", "publish", "--file", str(video), "--title", title]
    extra = (plan.get("extra_args") or "").strip()
    if extra:
        flags += shlex.split(extra)
    flags += ["--dry-run"] if args.dry_run else ["--yes"]
    rec = run_cli(cli, flags, timeout=180)
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    if rec["ok"] and args.yes:
        receipt = {
            "published_at": datetime.now().isoformat(timespec="seconds"),
            "plan": str(plan_path.resolve()), "confirm_hash": expected,
            "cli_result": rec,
        }
        dest = args.receipt or "output/douyin-publish-receipt.json"
        write_json(dest, receipt)
        print(OK + "发布回执 -> " + dest + "（请用 video list / verify 再核对主页）")
    return 0 if rec["ok"] else 1


def cmd_verify(args):
    cli = resolve_cli(args.cli)
    if not cli:
        print(BAD + "未找到 douyin-open-cli")
        return 2
    if args.video_id:
        rec = run_cli(cli, ["video", "get", "--video-id", normalize_video_id(args.video_id)])
    else:
        rec = run_cli(cli, ["video", "list", "--count", str(args.count)])
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    if args.out:
        write_json(args.out, rec)
        print(OK + "核验结果 -> " + args.out)
    return 0 if rec["ok"] else 1


def selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    plan = {"schema": "douyin-publish-plan/v1", "video": "x.mp4", "title": "t"}
    h = plan_hash(plan)
    check("plan_hash stable", h == plan_hash(dict(plan)) and len(h) == 16)
    check("plan_hash excludes confirm_hash", h == plan_hash(dict(plan, confirm_hash="other")))
    rec = {"data": {"results": [{"title": "AI编程教程", "like_count": 1200, "high_quality_text": "口播"}]}}
    items = [record_to_item(r) for r in find_records(rec)]
    check("find_records", len(items) == 1)
    check("score with transcript", items[0]["score"] > 5)
    kws = keywords("AI编程教程 用 AI编程 做视频")
    check("keywords", "编程" in kws and "ai" in kws)
    md = cmd_topics if False else None  # noqa: F841
    check("normalize link id", normalize_video_id("https://www.douyin.com/video/123456789") == "123456789")
    check("sort map complete", set(SORT_MAP.values()) == {0, 1, 2})
    check("duration map complete", set(DURATION_MAP.values()) == {0, 1, 2, 3})
    for name, ok in checks:
        print((OK if ok else BAD) + name)
    print("-" * 60)
    print("PASS %d/%d" % (sum(1 for _, ok in checks if ok), len(checks)))
    return 0 if all(ok for _, ok in checks) else 1


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def build_parser():
    ap = argparse.ArgumentParser(description="抖音开放 CLI 薄封装（选题 / 拆解 / 可选投稿）")
    ap.add_argument("--cli", default=None, help="douyin-open-cli 路径；默认读 DOUYIN_OPEN_CLI 或常见位置")
    ap.add_argument("--selftest", action="store_true", help="只跑本地自检，不需要 CLI 或网络")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("doctor", help="只读检查 CLI 与授权状态")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("login", help="扫码登录（--begin / --complete）")
    p.add_argument("--begin", action="store_true")
    p.add_argument("--complete", action="store_true")
    p.set_defaults(func=cmd_login)

    p = sub.add_parser("search", help="搜索公开视频，落 JSON 选题池")
    p.add_argument("--keyword", required=True)
    p.add_argument("--count", type=int, default=20)
    p.add_argument("--days", type=int, choices=[1, 7, 180], default=7)
    p.add_argument("--sort", choices=list(SORT_MAP), default="likes")
    p.add_argument("--duration", choices=list(DURATION_MAP), default="all")
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("transcript", help="取官方逐字稿")
    p.add_argument("--video-id", required=True)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_transcript)

    p = sub.add_parser("comments", help="取评论（按点赞排序）")
    p.add_argument("--video-id", required=True)
    p.add_argument("--page-size", type=int, default=20)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_comments)

    p = sub.add_parser("topics", help="生成选题报告 + 选题池")
    p.add_argument("--keyword", required=True)
    p.add_argument("--count", type=int, default=20)
    p.add_argument("--days", type=int, choices=[1, 7, 180], default=7)
    p.add_argument("--sort", choices=list(SORT_MAP), default="likes")
    p.add_argument("--duration", choices=list(DURATION_MAP), default="all")
    p.add_argument("--top", type=int, default=3)
    p.add_argument("--out", default=None)
    p.add_argument("--pool", default=None)
    p.set_defaults(func=cmd_topics)

    p = sub.add_parser("teardown", help="单条对标拆解（逐字稿 + 评论 + 元数据）")
    p.add_argument("--video-id", required=True)
    p.add_argument("--page-size", type=int, default=20)
    p.add_argument("--dir", default="analysis/对标拆解")
    p.set_defaults(func=cmd_teardown)

    p = sub.add_parser("plan", help="生成发布方案，不发布")
    p.add_argument("--file", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--cover", default=None)
    p.add_argument("--topic", default="", help="逗号分隔话题，不带 #")
    p.add_argument("--visibility", default="")
    p.add_argument("--extra", default="", help="透传给 video publish 的额外参数字符串")
    p.add_argument("--out", default="output/douyin-publish-plan.json")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("publish", help="按确认哈希发布（--dry-run 或 --yes）")
    p.add_argument("--plan", default="output/douyin-publish-plan.json")
    p.add_argument("--confirm", default=None)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--receipt", default=None)
    p.set_defaults(func=cmd_publish)

    p = sub.add_parser("verify", help="发布后核验（video get / video list）")
    p.add_argument("--video-id", default=None)
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_verify)
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not getattr(args, "func", None):
        ap.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
