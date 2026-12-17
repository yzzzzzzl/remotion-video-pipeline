#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 从 218 个实录音效库里挑声音，并校验音效清单的引用与许可（v1.19）。
#
# 数据源：assets/sfx-library/音效库记录.json（218 条，逐条量过时长/起音/最响处/响度/峰值/对齐点）
# 用法：
#   python scripts/sfx_pick.py <关键词> [<关键词>…]        # 按「还能当什么用 / 描述 / 分类 / 材质」检索候选
#   python scripts/sfx_pick.py --kind <类别>                # 按 22 类用途列出（见 references/23-sfx-library.md）
#   python scripts/sfx_pick.py --check <音效清单.json|镜头表.md> [--root <skill根>]
#   python scripts/sfx_pick.py --list                       # 全库一览表
#   python scripts/sfx_pick.py --selftest
#
# 许可边界：168 个 Sonniss GDC 2026（免版税、可个人与商用音视频项目、无需署名；
#   不得将声音文件原样单独出售，不得用于训练或开发 AI 模型）+ 50 个 CC0。
#   本脚本只把音效作为「成片音效素材」检索和引用，不导出音效包、不用于任何模型训练。
import json, os, re, sys

KINDS = ['短甩', '运镜', '上升', '下滑', '吸入', '上扬铺垫', '闪光', '落版重击', '轻落定', '轻tick',
         '键盘', '点击', '弹出', '提示音', '故障', '旋转', '电流', '落下', '彩纸', '翻页', '快门', '环境']
KIND_HINT = {
    '短甩': ('20_短甩', '滑入', '刀刃滑切'), '运镜': ('21_运镜', '转场'), '上升': ('气流', '科技'),
    '下滑': ('10_下降', '低音'), '吸入': ('23_吸入',), '上扬铺垫': ('魔法生成', '铺垫'),
    '闪光': ('25_闪光', '升级'), '落版重击': ('26_落版', '重击', '低沉金属'), '轻落定': ('01_纸卡', '短重音', '落定'),
    '轻tick': ('27_轻tick', '计数器'), '键盘': ('03_键盘', '打字机'), '点击': ('05_点击', '按键'),
    '弹出': ('06_清单递进', '弹出', '水泡'), '提示音': ('28_chime', '提示', '确认音'),
    '故障': ('29_故障', '数据损坏'), '旋转': ('30_旋转',), '电流': ('31_电流',),
    '落下': ('32_落下',), '彩纸': ('33_彩纸',), '翻页': ('05_纸张', '翻页'),
    '快门': ('11_快门',), '环境': ('环境',),
}
LICENSE_NOTE = 'Sonniss: 免版税可商用/无需署名/不得原样单独出售/不得用于训练或开发 AI 模型'


def lib_path(root):
    return os.path.join(root, 'assets', 'sfx-library', '音效库记录.json')


def load(root):
    p = lib_path(root)
    if not os.path.exists(p):
        print(f'[FAIL] 找不到音效库记录：{p}')
        return None
    return json.load(open(p, encoding='utf-8'))


def fields(s):
    m = s.get('量出来的', {}) or {}
    al = s.get('对齐', {}) or {}
    uses = s.get('还能当什么用', []) or []
    if isinstance(uses, str):
        uses = [uses]
    return {
        'file': s.get('文件', ''), 'desc': s.get('描述', ''), 'cat': s.get('分类', ''),
        'mat': s.get('材质', ''), 'uses': uses, 'dur': m.get('时长', 0),
        'align': al.get('对在哪', ''), 'point': al.get('对齐点', 0),
        'lu': m.get('响度', 0), 'under': s.get('压在说话下面', ''),
        'lic': s.get('许可', ''), 'verdict': (s.get('你的评价', {}) or {}).get('结论', ''),
        'used': len(s.get('用过的地方', []) or []),
    }


def show(f, root, full=False):
    mark = '★常用' if f['verdict'] == '常用' else ('　　' if not f['verdict'] else f['评价:' + f['verdict']])
    print(f"{mark} {f['file']}")
    print(f"      {f['cat']} · {f['desc'][:70]}")
    print(f"      能当: {'、'.join(f['uses'][:6])} | {f['dur']}s | 对在「{f['align']}」对齐点 {f['point']}s"
          f" | 响度 {f['lu']} LUFS | 说话下面: {f['under']} | {f['lic']}")
    if full and f['used']:
        print(f"      用过 {f['used']} 次")


def pick(words, root, limit=12, kind=None):
    d = load(root)
    if d is None:
        return 1
    allf = [fields(s) for s in d['音效']]
    scored = []
    for f in allf:
        hay = ' '.join([f['file'], f['desc'], f['cat'], f['mat'], ' '.join(f['uses'])])
        score, hit = 0, []
        for w in words:
            if w in hay:
                score += 3 if any(w in u for u in f['uses']) else 1
                hit.append(w)
        if kind and any(h in f['file'] or h in f['cat'] or any(h in u for u in f['uses']) for h in KIND_HINT.get(kind, ())):
            score += 2
        if score:
            scored.append((score + (1 if f['verdict'] == '常用' else 0) + (0.5 if f['used'] else 0), f, hit))
    scored.sort(key=lambda x: (-x[0], x[1]['file']))
    q = ('类别 ' + kind) if kind else ('、'.join(words) if words else '全库')
    print(f"检索「{q}」：{len(scored)} 个候选（库内共 {len(allf)} 个），显示前 {min(limit, len(scored))} 个。")
    for _, f, _ in scored[:limit]:
        show(f, root)
    if scored:
        print(f"\n对齐：开始播放时间 = 画面那一刻 − 对齐点（秒）。{LICENSE_NOTE}")
    return 0


def extract_refs(path):
    """从音效清单 JSON 或含 sfx 的镜头表 / 对照表里抽出引用到的音效文件名。"""
    txt = open(path, encoding='utf-8').read()
    if path.lower().endswith('.json'):
        try:
            d = json.loads(txt)
        except Exception as e:
            print(f'[FAIL] JSON 解析失败：{e}')
            return None
        out = []
        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k in ('文件', 'file', 'sfx') and isinstance(v, str):
                        out.append(v)
                    else:
                        walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(d)
        return out
    return [m for m in re.findall(r'[\w\-./\u4e00-\u9fff（）()]+\.wav', txt)]


def check(path, root):
    d = load(root)
    if d is None:
        return 1
    refs = extract_refs(path)
    if refs is None:
        return 1
    libdir = os.path.join(root, 'assets', 'sfx-library')
    known = {s['文件'] for s in d['音效']}
    lic = {s['文件']: s.get('许可', '') for s in d['音效']}
    hard, warn = [], []
    for r in refs:
        key = r.replace('\\', '/').lstrip('./')
        if key in known:
            continue
        base = os.path.basename(key)
        cand = [k for k in known if k.endswith('/' + base) or k == base]
        if cand:
            hard.append(f'引用路径与库内不一致：{r} → 应写 {cand[0]}')
        else:
            hard.append(f'音效不在库里：{r}（库内共 {len(known)} 个；换一个或按 23-sfx-library.md 补缺）')
    sonniss = [r for r in refs if lic.get(r.replace('\\', '/').lstrip('./'), '') == 'Sonniss']
    if sonniss:
        warn.append(f'含 {len(sonniss)} 条 Sonniss 音效：可作成片素材，不得原样单独出售、不得用于训练或开发 AI 模型')
    print(f'音效清单校验：{len(refs)} 条引用，{len(hard)} 项 HARD，{len(warn)} 项 WARN。')
    for h in hard:
        print('  HARD · ' + h)
    for w in warn:
        print('  WARN · ' + w)
    if not hard:
        print(f'  库目录：{libdir}；落地时把用到的文件拷进 <工程>/public/sfx/。')
    return 1 if hard else 0


def selftest():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    d = load(root)
    assert d is not None, 'selftest: 音效库记录.json 没读到'
    a = d['音效']
    assert len(a) == 218, f'selftest: 期望 218 条，实得 {len(a)}'
    lic = {}
    for s in a:
        lic[s.get('许可', '')] = lic.get(s.get('许可', ''), 0) + 1
        f = fields(s)
        assert f['file'] and f['dur'] >= 0 and f['align'], f'selftest: 记录字段缺失 {f["file"]}'
        assert os.path.exists(os.path.join(root, 'assets', 'sfx-library', f['file'])), \
            f'selftest: 记录里的文件不存在 {f["file"]}'
    assert 'Sonniss' in lic and sum(lic.values()) == 218, f'selftest: 许可分布异常 {lic}'
    assert sum(1 for s in a if (s.get('对齐', {}) or {}).get('对齐点') is not None) == 218, \
        'selftest: 有音效缺对齐点'
    print(f'[OK] selftest 通过：{len(a)} 条记录齐全、文件全部存在、对齐点齐全；许可分布 {lic}。')
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if '--root' in a:
        i = a.index('--root')
        root = os.path.abspath(a[i + 1]) if i + 1 < len(a) else root
        a = a[:i] + a[i + 2:]
    if '--selftest' in a:
        sys.exit(selftest())
    if '--list' in a:
        sys.exit(pick([], root, limit=300))
    if '--check' in a:
        i = a.index('--check')
        if i + 1 >= len(a):
            print('用法：--check <音效清单.json|镜头表.md>')
            sys.exit(2)
        sys.exit(check(a[i + 1], root))
    if '--kind' in a:
        i = a.index('--kind')
        k = a[i + 1] if i + 1 < len(a) else ''
        if k not in KINDS:
            print(f'类别要是这 22 类之一：{"、".join(KINDS)}')
            sys.exit(2)
        sys.exit(pick([], root, kind=k))
    words = [x for x in a if not x.startswith('--')]
    if not words:
        print(__doc__ or '用法见文件开头')
        sys.exit(2)
    sys.exit(pick(words, root))
