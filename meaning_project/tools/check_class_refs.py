# -*- coding: utf-8 -*-
u"""错误分类的符号表：手写的圈号没有量具复算过，所以写错了也没人知道。

两件事：
一、分类清单（审计那一节）里每条定义的行首符号，必须是从 ① 起连续的圈号。
   12-10 第五十一轮发现第 15、16 条定义的行首分别是 ⓴（U+24F4）和 ⑶（U+2476）。
二、全项目每一处「第 X 类」的 X，必须是圈号表里的字，或者中文数字（叙述里的"第四类是…"）。
   同一轮发现「第 ⑨ 类」被写成「第 Ⅸ 类」（U+2168，罗马数字九）两处、
   以及一处「第 ㌩ 类」（U+3329，是个计量单位方块字）。
圈号两段：U+2460–U+2473 是 ①–⑳，U+3251 起是 ㉑ 以后。两段不连号，所以手搓最容易错。
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CN = u'一二三四五六七八九十'  # 一二三四五六七八九十


def circled(n):
    u"""第 n 类的圈号。1–20 在 U+2460 段，21 起在 U+3251 段。"""
    if 1 <= n <= 20:
        return unichr(0x2460 + n - 1) if sys.version_info[0] == 2 else chr(0x2460 + n - 1)
    if 21 <= n <= 35:
        return chr(0x3251 + n - 21)
    if 36 <= n <= 50:
        # 2027-01-02：立第 36 类时扩到这一段。㉟ 是 U+325F，紧接着的
        # U+3260 起是带圈谚文，不是数字；带圈 36–50 在 U+32B1–U+32BF。
        return chr(0x32B1 + n - 36)
    raise ValueError(n)


NUM = {circled(n): n for n in range(1, 51)}

HEAD_NUM = re.compile(u'([一二三四五六七八九十]+)类错误')


def cn_to_int(mm):
    u"""标题里的中文数字 → 整数：一/十/十七/二十/二十三 → 1/10/17/20/23。

    12-10 第五十八轮改写。原先的写法是「若含十则 10 加十后一字」，
    只对得了十一到十九：把标题改成「二十三类错误」时它算出 13，
    而这个数正是用来和清单条数对账的，所以它算错了暂没人知道。
    原先认到三十五，和 NUM 表的上限一致；超出范围或解不出来返回 None，
    由调用处当成「对不上」报出来，而不是静静跳过。审计第 107 条。
    2027-01-02 立第 36 类，上限跟着 NUM 一起抬到五十：解析本来就算得对
    （三十六 = 3×10+6），卡住它的只是最后那行的上界。审计第 182 条。
    """
    if mm is None:
        return None
    s = mm.group(1)
    d = {c: i + 1 for i, c in enumerate(u'一二三四五六七八九')}
    if u'十' not in s:
        return d.get(s) if len(s) == 1 else None
    j = s.index(u'十')
    head, tail = s[:j], s[j + 1:]
    if head and head not in d:
        return None
    if tail and tail not in d:
        return None
    n = (d[head] if head else 1) * 10 + (d[tail] if tail else 0)
    return n if 1 <= n <= 50 else None

LIST_HEAD = re.compile(u'^## .*类错误', re.M)
DEFLINE = re.compile(r'^(\S) \*\*', re.M)
REF = re.compile(u'第[ 　]?(.)[ 　]?类')
# 2027-01-02：本审计从 ㉙ 起改用了不带「第」的写法——清单第 191 到 202 条的
# 结尾都是「（……审计第 153 条，㉙ 类。）」，正文里也写「新开的 ㉙ 类」「㉞ 这一轮
# 拿到了它的第二个实例」。REF 只认「第 X 类」，所以 ㉙ 到 ㉟ 在它眼里一次都没被引过，
# 而空缺检查只查引用过的最大号以下，max(used) 一直是 28，这一段就一直看不见。
# BARE 补上这种写法；它按构造只吃圈号，所以不会多报「不是圈号」那一类错。
# 改之前把它会新命中的 40 处逐条看过，全是真引用。审计第 183 条。
BARE = re.compile(u'(?<!第)(?<!第 )([\u2460-\u2473\u3251-\u325f\u32b1-\u32bf])[ 　]?类')
CODE = re.compile(r'`[^`\n]*`')  # 代码跨内是在说这个字本身，不是引类号


def md_files():
    out = []
    for pat in ('*.md', 'guidance/*.md', '*/*.md'):
        for p in sorted(glob.glob(os.path.join(ROOT, pat))):
            if p not in out:
                out.append(p)
    return out


def main():
    bad = []

    # 一、分类清单的行首符号
    audit = os.path.join(ROOT, 'CITATION_AUDIT_2026-12.md')
    s = open(audit, encoding='utf-8').read()
    m = LIST_HEAD.search(s)
    if not m:
        bad.append(u'找不到分类清单的标题')
    else:
        start = m.end()
        nxt = s.find('\n## ', start)
        body = s[start:nxt if nxt > 0 else len(s)]
        marks = [c for c in DEFLINE.findall(body) if c != '-']
        want = [circled(i + 1) for i in range(len(marks))]
        for i, (got, exp) in enumerate(zip(marks, want), 1):
            if got != exp:
                bad.append(u'清单第 %d 条定义的行首是 %s (U+%04X)，'
                           u'应为 %s (U+%04X)' % (i, got, ord(got), exp, ord(exp)))
        print(u'分类清单：%d 条定义' % len(marks))
        # 标题上那个数也要复算
        hn = cn_to_int(HEAD_NUM.search(m.group(0)))
        if hn != len(marks):
            bad.append(u'标题写 %s 类，清单里是 %d 条定义' % (hn, len(marks)))

    # 二、全项目的「第 X 类」
    used = set()
    for p in md_files():
        t = open(p, encoding='utf-8').read()
        t = CODE.sub('', t)
        for mm in BARE.finditer(t):
            used.add(NUM[mm.group(1)])
        for mm in REF.finditer(t):
            c = mm.group(1)
            if c in NUM:
                used.add(NUM[c])
            elif c in CN:
                pass  # 叙述里的序数，不是分类号
            else:
                bad.append(u'%s：「第 %s 类」的 %s 不是圈号 (U+%04X)'
                           % (os.path.relpath(p, ROOT), c, c, ord(c)))
    if used:
        hole = [n for n in range(1, max(used) + 1) if n not in used]
        print(u'引到的类号：1-%d，空缺 %s'
              % (max(used), hole if hole else u'无'))
        if hole:
            bad.append(u'类号不连续，空缺 %s（要么字写错了，'
                       u'要么这一类没人引）' % hole)

    print(u'符号表：%d 处对不上' % len(bad))
    for b in bad:
        print('  ' + b)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
