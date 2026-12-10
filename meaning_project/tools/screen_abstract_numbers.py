# -*- coding: utf-8 -*-
u"""筛子（不是门）：找出哪些条目里的具体数字可能只有摘要那一层撑着，
列出来给我按摘要核。

为什么重写（审计第 91 条）：上一版按「条目里第一个全角括号」
找来源，于是一条有好几个引文的条目里，所有数字都被记到第一个括号名下，
而那个括号往往还不是引文（可能是一句原文引语）。程序员指南第 2 条的
19% 就是这么误报的。

为什么不按位置给数字定源：本项目的体例是「先断言，紧跟着（出处…读法）」，
但第 66 条已经定下「读法标注之后的文字是评注」，而评注里照样有数字。
所以同一条里数字可能在它的引文前面，也可能在后面，位置定不了源。
筛子于是不替我定源，只把待核的范围缩到最小：

- 条目里没有 abstract 档的引文，或者正文里没数字，跳过。
- 条目里的引文全是 abstract 档：那么每个数字都只能出自摘要，这是「该核」。
- 条目里混着别的档：哪个数字算哪篇的，位置说不了，这是「该分清」，要我自己读。
- 顺手标出 abstract 引文里有没有写「逐字」，没写的排在前面。

总是 exit 0：它给的是要手核的名单，不是对错。
"""
import re, sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from count_depth import groups, classify

NUM = re.compile(u'(?:'
    u'\\d+(?:\\.\\d+)?\\s*%'                      # 19%
    u'|[\u2212\\-]?\\d\\.\\d{2,}'                  # -0.179
    u'|\\d[\\d,]*(?:\\.\\d+)?\\s*(?:\u540d|\u4eba|\u4e07|\u4e07\u4eba)'  # 1.3 万名
    u'|\\d+(?:\\.\\d+)?\\s*\u4e2a\u767e\u5206\u70b9'
    u'|(?:N|n)\\s*=\\s*[\\d,]+'
    u'|(?:\u03b2|OR|\u03b7\xb2|d|g)\\s*=\\s*[\u2212\\-]?\\d+(?:\\.\\d+)?'
    u'|p\\s*[<=>]\\s*0?\\.\\d+'
    u')')
DROP = re.compile(u'(?:\u5e74|\u6708|\u65e5|\u9875|\u6761|\u8f6e|\u8282|\u7bc7|\u7248|\u5c81|\u4f4d|\u6b21)$')
CTX_DROP = re.compile(u'(?:\u7b2c|\u8868|\u56fe|\u811a\u6ce8|Panel)\\s*$')

def items(text):
    u"""\u6309\u9876\u5c42\u6761\u76ee\u5207\uff1a\u884c\u9996 '- ' \u6216 'N. ' \u5f00\u5934\uff0c\u5e26\u4e0a\u5b83\u540e\u9762\u7684\u7f29\u8fdb\u884c\u3002"""
    out, cur, label = [], [], None
    for line in text.split('\n'):
        if line.startswith('>'):
            continue
        m = re.match(r'^(?:-|(\d+)\.)[ \u3000]+', line)
        if m and not line.startswith('  '):
            if cur:
                out.append((label, '\n'.join(cur)))
            label = m.group(1) or '-'
            cur = [line]
        elif cur and (line.startswith('  ') or line.strip() == ''):
            cur.append(line)
        elif cur:
            out.append((label, '\n'.join(cur)))
            cur, label = [], None
    if cur:
        out.append((label, '\n'.join(cur)))
    return out

def figures(seg):
    found = []
    for m in NUM.finditer(seg):
        s = m.group(0)
        before = seg[max(0, m.start() - 3):m.start()]
        after = seg[m.end():m.end() + 1]
        if CTX_DROP.search(before):
            continue
        if after and DROP.search(after):
            continue
        found.append(s.strip())
    return found

# 12-10 第五十九轮：原先只认「逐字」，于是 Kosmyna 那条被误报。
# 它写的是「摘要原话是…」和「两版摘要我逐句比过」——比「逐字」更强的说法，
# 只是用词不同，和 count_depth 早几轮栽的是同一个跟头（一张按措辞写的表，
# 漏掉实际用的措辞）。改动前后在五份指南加 B 线上比过：只移动 Kosmyna 这一条。
VERB = re.compile(u'\u9010\u5b57|\u539f\u8bdd|\u9010\u53e5')

# 摘要档引文的第二种了结方式：明写它在本条里不支撑任何数字。
# Gans 那条是纯理论模型，本条里的每个数都出自同条目里另外两份（都另有读深标注），
# 这件事能从本项目自己的文件里核出来，不需要再读那份摘要。
# 注意分界：这不是「摘要里没有数字」（那要去读摘要才知道），
# 而是「本条里没有一个数出自它」。见审计第 108 条。
NOFIG = re.compile(u'\u4e0d\u652f\u6491\u6570\u5b57')

def scan(path):
    u"""每个条目返回（条号，档次集合，有无逐字，数字，引文头）。"""
    text = open(path, encoding='utf-8').read()
    rows = []
    for label, body in items(text):
        cites = []
        spans = []
        for (a, b, g) in groups(body):
            cl = classify(g)
            if cl:
                cites.append((cl, g, bool(VERB.search(g)), bool(NOFIG.search(g))))
                spans.append((a, b))
        if not any(cl == 'abstract' for cl, _, _, _ in cites):
            continue
        prose, prev = [], 0
        for (a, b) in spans:
            prose.append(body[prev:a])
            prev = b
        prose.append(body[prev:])
        figs = []
        for seg in prose:
            figs += figures(seg)
        if not figs:
            continue
        depths = set(cl for cl, _, _, _ in cites)
        verb = all(v or nf for cl, _, v, nf in cites if cl == 'abstract')
        nofig = all(nf for cl, _, _, nf in cites if cl == 'abstract')
        heads = [g[:46].replace('\n', ' ') for cl, g, _, _ in cites if cl == 'abstract']
        rows.append((label, depths, verb, figs, heads, nofig))
    return rows

if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    files = sorted(glob.glob(os.path.join(here, '..', 'guidance', '*_zh.md')))
    files += [os.path.join(here, '..', 'evidence_track_B.md')]
    buckets = {'sure': [], 'mixed': []}
    for f in files:
        if not os.path.exists(f):
            continue
        for row in scan(f):
            label, depths, verb, figs, heads, nofig = row
            key = 'sure' if depths == set(['abstract']) else 'mixed'
            buckets[key].append((os.path.basename(f),) + row)
    for key, title in (('sure', u'\u8be5\u6838\uff08\u6761\u76ee\u91cc\u7684\u5f15\u6587\u5168\u662f\u6458\u8981\u6863\uff09'),
                       ('mixed', u'\u8be5\u5206\u6e05\uff08\u6761\u76ee\u91cc\u6df7\u7740\u522b\u7684\u6863\uff09')):
        rows = sorted(buckets[key], key=lambda r: (r[3], r[0], r[1]))
        print(u'== %s\uff1a%d \u6761' % (title, len(rows)))
        for fn, label, depths, verb, figs, heads, nofig in rows:
            mark = (u'\u4e0d\u652f\u6491\u6570\u5b57' if nofig
                    else u'\u5df2\u6807\u9010\u5b57' if verb
                    else u'**\u672a\u6807\u9010\u5b57**')
            print(u'  %s \u6761\u76ee %s  %s  \u6570\u5b57 %s'
                  % (fn, label, mark, u'\u3001'.join(figs[:8])))
            for h in heads:
                print(u'      %s' % h)
