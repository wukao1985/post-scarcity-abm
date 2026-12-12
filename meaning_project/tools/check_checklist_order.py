# -*- coding: utf-8 -*-
u"""第十三件量具：入库清单的编号必须从头连号、不重、不乱序。

为什么要有这一件。第一百一十轮往清单末尾加第 206 条，脚本是拿第 205 条那
一行当锚、插在它前面，于是文件里的顺序成了 204、206、205。十二道闸一道也
没拦住：条目总数对、没有重号、最大号是 206、最小号是 0，连号检验如果只看
"号码的集合是不是 0 到 206"也照样过——错的是它们在文件里出现的次序。
是手核的时候看出来的，而手核不是每轮都做同一套。类号那一面早就有
`check_class_refs.py` 看着（类定义必须从 ① 起连号），清单这一面一直空着。

查法：从 `^## 新文献入库前的清单` 进入，到下一个 `^## ` 出来；这一段里每个
`^N. ` 取出它的 N，按文件里出现的先后排成一列，要求这一列正好等于
从第一个号到最后一个号的自然数序列。不重、不漏、不乱序三件由这一个条件
一起管住。清单号只增不改，所以第一个号不写死在这里，而是从文件里读出来
（现在是 0）。审计第 163 条第七节。
"""
from __future__ import print_function

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT = os.path.join(os.path.dirname(HERE), 'CITATION_AUDIT_2026-12.md')
HEAD = u'## 新文献入库前的清单'
ITEM = re.compile(u'^(\\d+)\\. ')


def section(lines):
    u"""清单那一节的行，不含它自己的小标题，也不含下一个 ## 之后的东西。"""
    start = None
    for i, line in enumerate(lines):
        if line.startswith(HEAD):
            start = i + 1
            break
    if start is None:
        return None, u'找不到小标题 %s' % HEAD
    for j in range(start, len(lines)):
        if lines[j].startswith(u'## '):
            return lines[start:j], None
    return lines[start:], None


def main():
    text = io.open(AUDIT, encoding='utf-8').read()
    body, err = section(text.split(u'\n'))
    if err:
        print(err.encode('utf-8') if sys.version_info[0] == 2 else err)
        return 1
    nums = []
    for line in body:
        m = ITEM.match(line)
        if m:
            nums.append(int(m.group(1)))
    if not nums:
        print(u'清单一条也没取到')
        return 1
    want = list(range(nums[0], nums[0] + len(nums)))
    if nums == want:
        print(u'清单 %d 条：第 %d 到第 %d 条，按文件顺序连号、不重、不乱序'
              % (len(nums), nums[0], nums[-1]))
        return 0
    bad = []
    for got, exp in zip(nums, want):
        if got != exp:
            bad.append((exp, got))
    print(u'*** 清单编号对不上：%d 条，第一个号 %d，最大号 %d'
          % (len(nums), nums[0], max(nums)))
    for exp, got in bad[:10]:
        print(u'    第 %d 个位置上应是 %d，实际是 %d' % (exp - nums[0] + 1, exp, got))
    dup = sorted(set(n for n in nums if nums.count(n) > 1))
    if dup:
        print(u'    重号：%s' % u'、'.join(str(n) for n in dup))
    missing = sorted(set(want) - set(nums))
    if missing:
        print(u'    缺号：%s' % u'、'.join(str(n) for n in missing))
    return 1


if __name__ == '__main__':
    sys.exit(main())
