# -*- coding: utf-8 -*-
u"""第十件量具：查一条已被推翻的主张有没有在指南里换个说法活下来。

来由见审计第 150 条。第九十六轮改掉了"全项目唯一一组培训前后数据"这句话，
第九十七轮又在同一份指南里查出三处同义的说法没改——因为它们用的不是同一串字。
所以这件量具按**主张**查，不按字面查：每条主张给一组正则，命中就算，
除非命中处前后 80 字里带着更正标记（那是在引用旧说法、说明它为什么被推翻）。

每条主张都要写清楚：它为什么被推翻、推翻它的证据在哪。
加一条新主张时，先确认它在五份指南里当下是 0 处命中，否则这件量具一加就红。
"""
import os, re, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

FILES = [
    u'guidance/midlife_zh.md',
    u'guidance/older_adults_zh.md',
    u'guidance/programmers_zh.md',
    u'guidance/researchers_zh.md',
    u'guidance/youth_zh.md',
    u'evidence_track_B.md',
]

# 更正标记：命中处附近有这些字，说明那里是在引用旧说法
EXEMPT = re.compile(u'更正|原写|不能再写成|原先写|曾写成')
WINDOW = 80

CLAIMS = [
    {
        'id': u'前后测数据的唯一性',
        'why': (u'本项目第一手读到的培训前后 AI 焦虑数据已有三组（35 名手术室护士、'
                u'34 人的 14 周课、60 名兽医学生），其中两组报了"会被替掉"那一维：'
                u'35 人那组升了，34 人那组 t(33)=0.29、p=0.78、g=0.05 没动。'
                u'所以任何"唯一一组／唯一测过／唯一碰到"的说法都不成立。'
                u'推翻它的记录：审计第 149、150 条。'),
        'instead': (u'写"三组里只有一组动过，动的方向是升"，'
                    u'或"报了这一维的两组里，一组升、一组没动，没有一组降"。'),
        'patterns': [
            u'唯一一[组份][^。]{0,20}培训前后',
            u'全项目唯一一[组份][^。]{0,24}培训',
            u'唯一[^。，、]{0,8}直接碰到',
            u'唯一[^。，、]{0,8}(?:直接)?测过',
            u'唯一一[组份][^。]{0,12}前后测',
        ],
    },
]


def scan(path, text, claim):
    hits = []
    for pat in claim['patterns']:
        for m in re.finditer(pat, text):
            lo = max(0, m.start() - WINDOW)
            hi = min(len(text), m.end() + WINDOW)
            if EXEMPT.search(text[lo:hi]):
                continue
            line_no = text.count(u'\n', 0, m.start()) + 1
            hits.append((line_no, m.group(0), text[max(0, m.start() - 30):m.end() + 40]))
    return hits


def main():
    out = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    bad = 0
    checked = 0
    for claim in CLAIMS:
        for rel in FILES:
            p = os.path.join(ROOT, rel)
            if not os.path.exists(p):
                out.write(u'缺文件：%s\n' % rel)
                bad += 1
                continue
            text = io.open(p, encoding='utf-8').read()
            checked += 1
            for line_no, frag, ctx in scan(p, text, claim):
                bad += 1
                out.write(u'%s 第 %d 行 命中已推翻的主张「%s」：%s\n' % (rel, line_no, claim['id'], frag))
                out.write(u'    上下文：…%s…\n' % ctx.replace(u'\n', u' '))
                out.write(u'    为什么不成立：%s\n' % claim['why'])
                out.write(u'    改成：%s\n' % claim['instead'])
    out.write(u'已推翻的主张 %d 条，扫过 %d 个文件次，命中 %d 处\n'
              % (len(CLAIMS), checked, bad))
    out.flush()
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
