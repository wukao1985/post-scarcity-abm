# -*- coding: utf-8 -*-
u"""第十一件量具：编号条目里的续段必须带着缩进。

指南的第一节是 `^N. ` 这种编号条目，条目下面的每一段都是它的续段，
靠行首三个空格挂在编号下面。少了那三个空格，Markdown 就在那一行把列表
断掉：渲染出来的第 7 条到那里结束，后面几段变成和条目平级的孤立段落。

这件事十道闸门一道也看不见，因为它不动任何一个数、一个标签、一条引文：
条数不变、读深不变、标签不变、PMID 不变，十道全过。第九十七轮往第 7 条
插了八段，四段带缩进四段没带，就这么过了闸门推上去了；同一轮还顺带查出
`guidance/programmers_zh.md` 第 9 条里有一行引文段从更早就一直顶着行首。

查法：从 `^N. ` 起算进入条目，遇到 `^## ` 出条目（所以 `## 四、自测信号`
底下那种顶格的段落不算，它本来就不在条目里）。条目里的非空行，行首空格
少于三个就报出来。现有五份指南里，条目内的缩进只有 3 和 4 两种，没有别的
花样，所以这个下限是从文件现状里读出来的，不是我定的。审计第 151 条。
"""
from __future__ import print_function

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

FILES = [u'guidance/midlife_zh.md', u'guidance/older_adults_zh.md',
         u'guidance/programmers_zh.md', u'guidance/researchers_zh.md',
         u'guidance/youth_zh.md', u'evidence_track_B.md']

NUM = re.compile(r'^(\d+)\. ')
H2 = re.compile(r'^## ')
MIN_INDENT = 3


def scan(path):
    u"""返回 (条目内非空行数, [(行号, 条目号, 缩进, 行首三十字)])。"""
    with io.open(os.path.join(ROOT, path), encoding='utf-8') as fh:
        lines = fh.read().split(u'\n')
    inside = None
    seen = 0
    bad = []
    for lineno, line in enumerate(lines, 1):
        if H2.match(line):
            inside = None
            continue
        m = NUM.match(line)
        if m:
            inside = m.group(1)
            continue
        if inside is None or not line.strip():
            continue
        seen += 1
        lead = len(line) - len(line.lstrip(u' '))
        if lead < MIN_INDENT:
            bad.append((lineno, inside, lead, line[:30]))
    return seen, bad


def main():
    total_bad = 0
    for path in FILES:
        if not os.path.exists(os.path.join(ROOT, path)):
            print(u'%-34s 文件不在' % path)
            total_bad += 1
            continue
        seen, bad = scan(path)
        if bad:
            total_bad += len(bad)
            print(u'%-34s 条目内 %d 行，缩进不足 %d 处'
                  % (path, seen, len(bad)))
            for lineno, item, lead, head in bad:
                print(u'   第 %d 行（第 %s 条）行首 %d 个空格：%s'
                      % (lineno, item, lead, head))
        else:
            print(u'%-34s 条目内 %d 行，缩进都够' % (path, seen))
    if total_bad:
        print(u'\n共 %d 处顶着行首。补上三个空格，否则渲染出来列表会在那里断掉。'
              % total_bad)
        return 1
    print(u'\n编号条目里的续段都带着缩进。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
