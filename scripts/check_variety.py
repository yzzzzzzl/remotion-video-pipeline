#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 查对照表里「一个调调」的地方（v1.19，自动检查，不新增确认门）。
# 道理见 references/25-picture-and-words.md《主题不变，变奏不停》。
#
# 用法：python scripts/check_variety.py <对照表.md> [--check] [--selftest]
#
# 对照表要有两栏：
#   旋钮：这一拍和上一拍比拧了哪几个，从六个里写：主体、大小、来法、节奏、人、声
#         （可加说明，如「大小：只拿起一条」）。一个都没拧写「无」。
#         换了一张同类截图不算拧「主体」——主体指种类（截图/数字/清单/对比/人脸/物件）。
#   高点：是高点的行写「★ 现做：<为这条片子新做的是什么>」；不是高点空着。
#
# 只把要看的地方列出来，不替人判断好不好看。下面三种算不通过（是流程没走，不是审美）：
#   没有「旋钮」或「高点」栏；一个高点都没标；标了高点但没写现做什么。
import re, sys

KNOBS = ['主体', '大小', '来法', '节奏', '人', '声']
EMPTY = {'', '无', '—', '-', '没', '没有', '不变'}


def knobs_of(v):
    v = re.sub(r'人物|人脸', '人', v)
    return [k for k in KNOBS if k in v]


def parse(text):
    lines = text.split('\n')
    hdr = None
    rows, tables = [], 0
    for ln in lines:
        s = ln.strip()
        if not s.startswith('|'):
            if not s:
                hdr = None   # 空行结束一张表
            continue
        cells = [c.strip() for c in s.strip('|').split('|')]
        if hdr is None:
            if any('旋钮' in c for c in cells) or any('高点' in c for c in cells):
                hdr = {'knob': next((i for i, c in enumerate(cells) if '旋钮' in c), None),
                       'peak': next((i for i, c in enumerate(cells) if '高点' in c), None)}
                tables += 1
                first = True
            continue
        if set(''.join(cells)) <= set('-: '):
            continue
        g = lambda k: cells[hdr[k]] if hdr[k] is not None and hdr[k] < len(cells) else None
        rows.append({'key': cells[0], 'words': cells[1] if len(cells) > 1 else '',
                     'knob': g('knob'), 'peak': g('peak'), 'first': first, 'tab': tables})
        first = False
    return rows, tables


def evaluate(rows, tables):
    fail, look = [], []
    if not tables:
        fail.append('没找到带「旋钮」和「高点」两栏的表。对照表加这两栏，写法见本脚本开头。')
        return fail, look, 0
    if any(r['knob'] is None for r in rows):
        fail.append('有的表没有「旋钮」这一栏')
    if any(r['peak'] is None for r in rows):
        fail.append('有的表没有「高点」这一栏')
    # 1. 没拧的
    still = [r for r in rows if r['knob'] is not None and not r['first']
             and (r['knob'] in EMPTY or not knobs_of(r['knob']))]
    for r in still:
        look.append(f'没拧 · {r["key"]}「{r["words"][:16]}」：和上一拍一样，观众会觉得「又是这样」。'
                    '是故意停住（写「节奏：停住」）还是忘了变？')
    # 2. 连着三拍以上只拧同一个
    run, runs = [], []
    def flush():
        if len(run) >= 3:
            runs.append(f'连着 {len(run)} 拍只拧了「{run[0][1]}」 · {run[0][0]} → {run[-1][0]}：'
                        '其余五个都没动，整体还是一个调调。')
    for r in rows:
        ks = knobs_of(r['knob'] or '')
        sig = '、'.join(ks) if len(ks) == 1 else None
        if sig and run and run[-1][1] == sig:
            run.append((r['key'], sig))
        else:
            flush()
            run[:] = [(r['key'], sig)] if sig else []
    flush()
    look += runs
    # 3. 高点
    peaks = [r for r in rows if r['peak'] and r['peak'] not in EMPTY]
    if rows and not peaks:
        fail.append('一个高点都没标。先找出结论、反转、最大的数字、情绪最满的话，在「高点」栏写「★ 现做：…」')
    for r in peaks:
        if '现做' not in r['peak'] or len(re.sub(r'[★\s:：]|现做', '', r['peak'])) < 4:
            fail.append(f'高点 {r["key"]}「{r["words"][:16]}」没写现做什么（要写清为这条片子新做的场 / 物件 / 动作）')
    return fail, look, len(peaks)


def check(path):
    text = open(path, encoding='utf-8').read()
    rows, tables = parse(text)
    fail, look, np = evaluate(rows, tables)
    print(f'{len(rows)} 拍，{np} 个高点，{sum(1 for x in look if x.startswith("没拧"))} 拍没拧，'
          f'{len(fail)} 项 HARD。')
    for x in look:
        print('  要看 · ' + x)
    for x in fail:
        print('  HARD · ' + x)
    print('这个脚本只看表填得对不对、哪里可能重复；好不好看、惊不惊艳，看关键帧、给用户看。')
    print('注意：自动检查，不新增用户确认门。')
    return 1 if fail else 0


def selftest():
    head = '| 行 | 台词 | 镜头库 | 旋钮 | 高点 |\n|---|---|---|---|---|\n'
    good = head + (
        '| 1 | a | b | 主体 |  |\n'
        '| 2 | b | c | 大小 | ★ 现做：后台数字一位位翻上来 |\n'
        '| 3 | c | d | 来法 |  |\n')
    rows, t = parse(good)
    fail, _, np = evaluate(rows, t)
    assert not fail, f'selftest 正例不该 FAIL: {fail}'
    assert np == 1, 'selftest 高点数不对'
    bad = head + '| 1 | a | b | 无 |  |\n| 2 | b | c | 无 |  |\n'
    rows, t = parse(bad)
    fail, _, _ = evaluate(rows, t)
    assert any('高点都没标' in x for x in fail), 'selftest 应报没标高点'
    nobar = '| 行 | 台词 |\n|---|---|\n| 1 | a |\n'
    rows, t = parse(nobar)
    fail, _, _ = evaluate(rows, t)
    assert fail and '没找到带' in fail[0], 'selftest 应报缺两栏'
    peak_no_desc = head + '| 1 | a | b | 主体 | ★ 现做 |\n'
    rows, t = parse(peak_no_desc)
    fail, _, _ = evaluate(rows, t)
    assert any('没写现做什么' in x for x in fail), 'selftest 应报高点没写现做什么'
    run3 = head + '| 1 | a | b | 主体 | ★ 现做：新做一张证据跳出卡 |\n' \
                  '| 2 | b | c | 大小 |  |\n| 3 | c | d | 大小 |  |\n| 4 | d | e | 大小 |  |\n'
    rows, t = parse(run3)
    _, look, _ = evaluate(rows, t)
    assert any('连着 3 拍只拧' in x for x in look), 'selftest 应报连续同旋钮'
    print('[OK] selftest 通过：正例、缺栏、无高点、高点无描述、连续同旋钮 5 例。')
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a:
        sys.exit(selftest())
    if not a or a[0].startswith('--'):
        print(__doc__ or '用法见文件开头')
        sys.exit(2)
    sys.exit(check(a[0]))
