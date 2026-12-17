#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 镜头库对照表门禁（v1.19）：检查每一页/每一句都查过 shot-lib/，没查过不许开始做画面。
#
# 来源：用户素材库「镜头零件/口播」的 check_mapping_table.py 思路，改造为
#   ① 指向本仓库 shot-lib/；② 不新增用户确认门（本流水线只有 G1/G2 两道门）；
#   ③ 与 scripts/ 其余脚本一致的 --check / --selftest / HARD·WARN 分级。
#
# 用法：
#   python scripts/check_shot_fit.py <对照表.md> [--root <skill根>] [--check]
#   python scripts/check_shot_fit.py --selftest
#
# 表头要有一栏叫「镜头库」（或「镜头」）。一格算合格，三选一：
#   - 写了现成口播版组件名（koubo-fit.md 加粗的英文名）+ 取哪一段、怎么放；
#   - 写了镜头卡名 + 「照卡现做：取卡里的哪个动作」（脚本列出开做前要读的卡）；
#   - 以「不用：」开头，点名查过库里哪个镜头（至少一个），再写一句为什么不合适。
#     只写「人物满屏」「真素材」「不合适」不算查过。
#
# 通过只说明表填全了、库查过了，不说明画面做得好。
import glob, json, os, re, sys

EMPTY = {'', '—', '-', '待定', 'TBD'}
START = re.compile(r'^不用')


def root_of(explicit=None):
    if explicit:
        return os.path.abspath(explicit)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def shot_names(root):
    """只读文字索引，不翻 TSX：卡片名 + koubo-fit.md 里加粗的口播版组件名。"""
    names = set()
    js = os.path.join(root, 'shot-lib', 'index', 'library-own.json')
    if os.path.exists(js):
        try:
            names |= {c['name'] for c in json.load(open(js, encoding='utf-8'))['cards']}
        except Exception:
            pass
    for d in ('cards', 'groups'):
        for f in glob.glob(os.path.join(root, 'shot-lib', d, '**', '*.md'), recursive=True):
            n = os.path.splitext(os.path.basename(f))[0]
            if n not in ('README', 'TEMPLATE'):
                names.add(n)
    fit = os.path.join(root, 'shot-lib', 'index', 'koubo-fit.md')
    if os.path.exists(fit):
        names |= set(re.findall(r'\*\*([A-Z][A-Za-z]+)\*\*', open(fit, encoding='utf-8').read()))
    return {n for n in names if len(n) > 3 and not n.startswith('_')}


def koubo_names(root):
    fit = os.path.join(root, 'shot-lib', 'index', 'koubo-fit.md')
    if not os.path.exists(fit):
        return set()
    return set(re.findall(r'\*\*([A-Z][A-Za-z]+)\*\*', open(fit, encoding='utf-8').read()))


def card_path(root, n):
    g = glob.glob(os.path.join(root, 'shot-lib', '*', '**', n + '.md'), recursive=True)
    return os.path.relpath(g[0], root).replace('\\', '/') if g else n


def rest(v, named):
    """去掉镜头名和「不用」后还剩多少字（取哪一段 / 为什么不用）。"""
    for n in named:
        v = v.replace(n, '')
    return len(re.sub(r'[\s:：，,、。；;（）()\-—"“”]|^不用', '', v))


def parse_table(text):
    """返回 (rows, bad, has_column)。rows 为 [(行号, 首格, 镜头库格)]。"""
    col = None
    rows, bad = [], []
    has_column = False
    for ln in text.split('\n'):
        s = ln.strip()
        if not s.startswith('|'):
            if not s:
                col = None
            continue
        cells = [c.strip() for c in s.strip('|').split('|')]
        if col is None:
            hit = [i for i, c in enumerate(cells) if '镜头库' in c or c == '镜头']
            if hit:
                col, has_column = hit[0], True
            continue
        if set(''.join(cells)) <= set('-: '):
            continue
        key = cells[0]
        if col >= len(cells):
            bad.append((key, 'HARD', '这一行没有「镜头库」这一格'))
            continue
        rows.append((key, cells[col]))
    return rows, bad, has_column


def evaluate(rows, bad, names, koubo, root, text):
    hard = list(bad)
    warn, to_read, ok_k, ok_c, ok_n = [], [], [], [], []
    for key, v in rows:
        named = [n for n in names if n in v]
        if named and not START.match(v):
            if any(n in koubo for n in named):
                if rest(v, named) >= 4:
                    ok_k.append(key)
                else:
                    hard.append((key, 'HARD', f'写了镜头名，没写取哪一段、怎么放：「{v[:30]}」'))
                continue
            if ('照卡现做' in v or '现做' in v) and rest(v, named) >= 8:
                to_read += [n for n in named if n not in to_read]
                ok_c.append(key)
                continue
            hard.append((key, 'HARD',
                         f'「{named[0]}」没有现成口播版组件：先读卡（{card_path(root, named[0])}），'
                         f'这一格写「照卡现做：取卡里的哪个动作、怎么放」；只借意思就写「不用」并说明：「{v[:30]}」'))
            continue
        if START.match(v) and named and rest(v, named) >= 8:
            ok_n.append(key)
            continue
        if START.match(v) and named:
            hard.append((key, 'HARD', f'写了不用、点了名，但没说为什么不合适（至少一句话）：「{v[:30]}」'))
            continue
        why = '空着' if v in EMPTY else (
            '写了不用，但没点名查过库里的哪个镜头' if START.match(v) or '人物满屏' in v or '真素材' in v
            else '看不出查过库')
        hard.append((key, 'HARD', f'{why}：「{v[:30]}」'))
    used = ok_k + ok_c
    if rows and len(used) * 2 < len(rows) and '为什么这么少' not in text:
        warn.append(('全片', 'WARN',
                     f'用了镜头的行不到一半（{len(used)}/{len(rows)}）。在对照表末尾加一节「## 为什么这么少」，'
                     '说明是这条片子讲道理的话多、库里确实没有，还是别的原因'))
    return hard, warn, to_read, ok_k, ok_c, ok_n


def check(path, root):
    names, koubo = shot_names(root), koubo_names(root)
    if not names:
        print(f'[FAIL] 在 {root}/shot-lib 下没找到镜头索引（index/library-own.json 或 cards/）。')
        return 1
    text = open(path, encoding='utf-8').read()
    rows, bad, has_column = parse_table(text)
    if not has_column and not rows:
        print('不通过：没找到带「镜头库」一栏的表。表头里要有一栏叫「镜头库」。')
        return 1
    hard, warn, to_read, ok_k, ok_c, ok_n = evaluate(rows, bad, names, koubo, root, text)
    print(f'镜头库对照表：{len(rows)} 行，{len(ok_k)} 行用现成口播版组件、{len(ok_c)} 行照卡现做、'
          f'{len(ok_n)} 行写了「不用」并点名查过、{len(hard)} 项 HARD、{len(warn)} 项 WARN。')
    for k, lv, why in hard:
        print(f'  {lv} · {k}：{why}')
    for k, lv, why in warn:
        print(f'  {lv} · {k}：{why}')
    if to_read:
        print('照卡现做的，开做前先读这几张卡（动效核心、参数表、已知坑），动作和参数照卡来：')
        for n in to_read:
            print('  - ' + card_path(root, n))
    print('注意：本门禁是自动检查，不新增用户确认门；本流水线仍然只有 G1 / G2 两道门。')
    return 1 if hard else 0


def selftest():
    root = root_of()
    names, koubo = shot_names(root), koubo_names(root)
    assert names, 'selftest: 镜头索引没读到'
    assert koubo, 'selftest: koubo-fit.md 里的口播版组件名没读到'
    cases = [
        ('正例·口播版', '| 3 | c | **QuestionWall**：发牌段，人物满屏卡片在身后 |', 0, 0),
        ('正例·照卡现做', '| 4 | d | 照卡现做：取 card-tunnel-tagline 的整段，四周照片卡往镜头飞 |', 0, 0),
        ('正例·不用', '| 5 | e | 不用：人物满屏。查过 DMWall、PickWall，这句在讲道理没有东西可摆 |', 0, 0),
        ('反例·空着', '| 6 | f |  |', 1, 0),
        ('反例·只写人物满屏', '| 7 | g | 不用：人物满屏 |', 1, 0),
        ('反例·卡名无照卡现做', '| 8 | h | card-tunnel-tagline |', 1, 0),
    ]
    for label, line, eh, ew in cases:
        text = ('| 行 | 台词 | 镜头库 |\n|---|---|---|\n'
                '| 1 | a | **QuestionWall**：发牌段，人物满屏卡片在身后 |\n'
                + line + '\n## 为什么这么少\n讲道理的话多。\n')
        rows, bad, _ = parse_table(text)
        hard, warn, *_ = evaluate(rows, bad, names, koubo, root, text)
        assert len(hard) == eh, f'selftest [{label}] HARD 期望 {eh} 实得 {len(hard)}: {hard}'
        assert len(warn) == ew, f'selftest [{label}] WARN 期望 {ew} 实得 {len(warn)}'
    # 真实索引可解析 + 卡片路径能对上
    assert 'complaint-wall-pick' in names, 'selftest: 卡片名缺失'
    assert card_path(root, 'complaint-wall-pick').startswith('shot-lib/'), 'selftest: 卡片路径没指向 shot-lib'
    print(f'[OK] selftest 通过：{len(names)} 个镜头名、{len(koubo)} 个口播版组件、6 个正反例。')
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a:
        sys.exit(selftest())
    if not a or a[0].startswith('--'):
        print(__doc__ or '用法见文件开头')
        sys.exit(2)
    root = None
    if '--root' in a:
        i = a.index('--root')
        root = a[i + 1] if i + 1 < len(a) else None
    sys.exit(check(a[0], root_of(root)))
