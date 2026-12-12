# -*- coding: utf-8 -*-
u"""第十二件量具：条目里相邻的标记块之间必须空一行。

第十一件查的是缩进够不够，这一件查的是块与块之间断没断开。两件都只看
渲染出来的形状，不看数也不看话。

为什么要有这一件：CommonMark（GitHub 用的 cmark-gfm 就是这一族）里，
编号条目底下两段紧挨着写，渲染出来是同一段里的一个软换行，浏览器把它
收成一个空格——两段并成一段。中间空一行、仍然缩进三格，才是同一个条目
下的两段。第九十八轮拿 markdown-it-py 实测过：取研究者指南第 6 条整条去渲染，
七个标记块出来是一个 `<li>`、零个 `<p>`，也就是七块并成了一块，
🟢🟡🔴 这些标记沦为段落中间的字，不再是块的开头。

那一轮查出来的时候，五份指南里紧挨着写的有 426 段、空行隔开的只有 37 段，
所以这是项目一直在用的写法，不是哪一轮的疏忽。第九十九轮按这件量具的报告
逐份补上空行。

查法：从 `^N. ` 起算进入条目，遇 `^## ` 出条目。条目内缩进三格以上、
首个非空字符是 🟢🟡🔴⚪ 或全角左括号的行，就是一个块的开头；它前面一行
如果不是空行，就报出来。

一处例外要让开：块开头的那个记号如果落在一个还没闭合的全角括号组里面，
这一行就不是块的开头，而是括号组内部的折行（引文段常常跨好几行）。
所以逐字符数全角括号的深度，深度不为零时不报，另行列出来由人看。
审计第 151 条第十节、第 152 条。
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
STARTERS = u'\U0001F7E2\U0001F7E1\U0001F534⚪（'
MIN_INDENT = 3


def scan(path):
    u"""返回 (块开头数, 该断开而没断开的, 在括号组里让开的)。"""
    with io.open(os.path.join(ROOT, path), encoding='utf-8') as fh:
        lines = fh.read().split(u'\n')
    inside = None
    depth = 0          # 全角括号深度，跨行累计
    starts = 0
    bad = []
    skipped = []
    for idx, line in enumerate(lines):
        at_line_start_depth = depth
        depth += line.count(u'（') - line.count(u'）')
        if depth < 0:
            depth = 0
        if H2.match(line):
            inside = None
            continue
        m = NUM.match(line)
        if m:
            inside = m.group(1)
            continue
        if inside is None or not line.strip():
            continue
        body = line.lstrip(u' ')
        lead = len(line) - len(body)
        if lead < MIN_INDENT or body[0] not in STARTERS:
            continue
        if at_line_start_depth > 0:
            skipped.append((idx + 1, inside, body[:30]))
            continue
        starts += 1
        prev = lines[idx - 1] if idx else u''
        if prev.strip():
            bad.append((idx + 1, inside, body[:30]))
    return starts, bad, skipped


def main():
    total_bad = 0
    total_skipped = 0
    for path in FILES:
        if not os.path.exists(os.path.join(ROOT, path)):
            print(u'%-34s 文件不在' % path)
            total_bad += 1
            continue
        starts, bad, skipped = scan(path)
        total_skipped += len(skipped)
        if bad:
            total_bad += len(bad)
            print(u'%-30s 块开头 %d 个，前面少一个空行的 %d 个'
                  % (path, starts, len(bad)))
            for lineno, item, head in bad[:6]:
                print(u'   第 %d 行（第 %s 条）：%s' % (lineno, item, head))
            if len(bad) > 6:
                print(u'   （还有 %d 处，略）' % (len(bad) - 6))
        else:
            print(u'%-30s 块开头 %d 个，都断开了' % (path, starts))
        for lineno, item, head in skipped:
            print(u'   ? 第 %d 行（第 %s 条）在括号组里，让开：%s'
                  % (lineno, item, head))
    if total_bad:
        print(u'\n共 %d 处该断开而没断开。补一个空行，否则渲染出来并成一段，'
              u'标记就不是块的开头了。' % total_bad)
        return 1
    print(u'\n条目里的标记块都和前一块断开了。'
          + (u'（在括号组里让开 %d 处）' % total_skipped if total_skipped else u''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
