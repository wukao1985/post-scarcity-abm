# -*- coding: utf-8 -*-
u"""核一件事：带标记的小节标题（## 二、有证据的做法 🟢 这种），
标题上的那个标记是不是对本节每一条都成立。

判定口径：
- 只看顶层条目（行首 "- " 或 "1. " 这种），不看缩进的子条目。
- 条目行首紧跟着自己的标记（🟢/🟡/🔴/⚪）时，以它自己的为准；
  跟标题的标记不一样的，算一条"例外"。
- 条目行首没有标记的，算由标题的标记管着，不是例外。
- 本节有例外时，节内必须有一句说明句，把总条数和例外条数写出来，
  数字由这个脚本每次复算核对。说明句的格式：
      本节 N 条里有 M 条带着自己的标记
- 一条例外都没有的小节，不需要说明句。

退出码 1：有例外却没写说明句，或说明句的数字和实际不符。
"""
import re, sys, os, glob

TAGS = u'\U0001F7E2\U0001F7E1\U0001F534⚪'
HEAD = re.compile(u'^## .*$', re.M)
ITEM = re.compile(u'^(?:-|\\d+\\.)[ 　]+(.*)$')
FRONT = re.compile(u'^[*　 ]*([' + TAGS + u'])')
DECL = re.compile(u'本节 (\\d+) 条里有 (\\d+) 条带着自己的标记')

def sections(text):
    hs = [(m.start(), m.end(), m.group(0)) for m in HEAD.finditer(text)]
    for i, (a, b, h) in enumerate(hs):
        end = hs[i+1][0] if i + 1 < len(hs) else len(text)
        yield h, text[b:end]

def check(path, verbose=False):
    text = open(path, encoding='utf-8').read()
    bad = []
    for head, body in sections(text):
        ht = [c for c in head if c in TAGS]
        if len(ht) != 1:
            continue
        ht = ht[0]
        total, exc = 0, []
        for line in body.split('\n'):
            m = ITEM.match(line)
            if not m:
                continue
            total += 1
            f = FRONT.match(m.group(1))
            if f and f.group(1) != ht:
                exc.append(f.group(1))
        if verbose:
            print(u'  %s  条目 %d，例外 %d %s'
                  % (head.strip(), total, len(exc), ''.join(exc)))
        d = DECL.search(body)
        if not exc:
            if d:
                bad.append(u'%s %s 没有例外却写了说明句' % (os.path.basename(path), head.strip()))
            continue
        if not d:
            bad.append(u'%s %s 有 %d 条例外（%s）却没写说明句'
                       % (os.path.basename(path), head.strip(), len(exc), ''.join(exc)))
        elif (int(d.group(1)), int(d.group(2))) != (total, len(exc)):
            bad.append(u'%s %s 说明句写 %s/%s，实际 %d/%d'
                       % (os.path.basename(path), head.strip(), d.group(1), d.group(2), total, len(exc)))
    return bad

if __name__ == '__main__':
    verbose = '--list' in sys.argv
    here = os.path.dirname(os.path.abspath(__file__))
    files = sorted(glob.glob(os.path.join(here, '..', 'guidance', '*_zh.md')))
    bad = []
    for f in files:
        if verbose:
            print(os.path.basename(f))
        bad += check(f, verbose)
    for b in bad:
        print(b)
    print(u'小节标记：%d 处对不上' % len(bad))
    sys.exit(1 if bad else 0)
