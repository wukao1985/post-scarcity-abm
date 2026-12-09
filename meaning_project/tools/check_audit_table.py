# -*- coding: utf-8 -*-
u"""\u6838\u5bf9\u5ba1\u8ba1\u5934\u5757\u90a3\u5f20"\u6838\u8fc7\u7684\u6587\u732e \u2192 \u5728\u54ea\u51e0\u4efd\u6307\u5357"\u8868\u3002

\u4e3a\u4f55\u8981\u6709\u8fd9\u628a\u91cf\u5177\uff08\u7b2c 92 \u6761\uff09\uff1a\u90a3\u5f20\u8868\u662f\u8bfb\u8005\u6700\u5148\u770b\u5230\u7684\u4e1c\u897f\uff0c
\u800c\u5b83\u7684\u7528\u5904\u6b63\u662f\u627e\u9519\u8bef\u7c7b \u2467\u2014\u2014\u540c\u4e00\u7bc7\u88ab\u6284\u8fdb\u51e0\u4efd\u6307\u5357\u3001\u5404\u81ea\u5e26\u7740\u540c\u4e00\u4e2a\u504f\u3002
\u8868\u91cc\u5c11\u5199\u4e86\u54ea\u4efd\u6307\u5357\uff0c\u8fd9\u4e2a\u7528\u5904\u5c31\u5e9f\u4e86\u3002\u8868\u662f\u624b\u7ef4\u7684\uff0c\u4e00\u76f4\u6ca1\u4eba\u590d\u7b97\u8fc7\u3002

\u68c0\u4e24\u4ef6\u4e8b\uff1a
  1. \u6bcf\u884c\u58f0\u660e\u7684\u6307\u5357\u96c6\u5408 == \u5b83\u7684\u6807\u8bc6\u5728\u54ea\u51e0\u4efd\u6307\u5357\u91cc\u771f\u7684\u51fa\u73b0\u8fc7\u3002
  2. \u6307\u5357\u91cc\u51fa\u73b0\u7684\u6bcf\u4e2a PMID \u90fd\u5f97\u5728\u8868\u91cc\u6709\u4e00\u884c\u3002

\u6ca1\u6709\u53ef\u7528\u6807\u8bc6\uff08\u65e0 PMID \u4e5f\u65e0 DOI\uff09\u7684\u884c\u6ca1\u6cd5\u5bf9\uff0c\u8ba1\u5165 skipped\uff0c
\u5e76\u8981\u6c42\u8868\u524d\u7684\u8bf4\u660e\u53e5\u628a\u8fd9\u4e2a\u6570\u5199\u51fa\u6765\uff08\u540c B \u7ebf\u5934\u5757\u7684\u505a\u6cd5\uff09\u3002
"""
import os, re, sys, glob

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT = os.path.join(HERE, 'CITATION_AUDIT_2026-12.md')
HEAD = u'| \u6587\u732e | PMID |'
NAMES = {u'\u4e2d\u5e74': 'midlife', u'\u8001\u5e74': 'older_adults',
         u'\u9752\u5e74': 'youth', u'\u5e74\u8f7b\u4eba': 'youth',
         u'\u7a0b\u5e8f\u5458': 'programmers', u'\u7814\u7a76\u8005': 'researchers'}
PMID = re.compile(r'^\d{7,8}$')
DOI = re.compile(r'10\.\d{4,9}/[^\s)\u3001\uff0c]+')
# \u8868\u524d\u8bf4\u660e\u53e5\uff1a\u6ca1\u6709\u53ef\u7528\u6807\u8bc6\u3001\u5bf9\u4e0d\u4e86\u7684\u884c\u6709\u51e0\u884c
DECL = re.compile(u'\u5176\u4e2d (\\d+) \u884c\u65e2\u65e0 PMID \u4e5f\u65e0 DOI')


def guides():
    out = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'guidance', '*_zh.md'))):
        out[os.path.basename(p)[:-6]] = open(p, encoding='utf-8').read()
    return out


def table_rows(text):
    i = text.index(HEAD)
    j = text.index('\n\n', i)
    out = []
    for l in text[i:j].split('\n'):
        if not l.startswith('|') or '---' in l:
            continue
        c = [x.strip() for x in l.strip('|').split('|')]
        if len(c) >= 3 and c[1] != 'PMID':
            out.append(tuple(c[:3]))
    return out


def claimed_set(cell):
    return {NAMES[k] for k in NAMES if k in cell}


def main():
    argv = sys.argv[1:]
    text = open(AUDIT, encoding='utf-8').read()
    gs = guides()
    rows = table_rows(text)
    bad, skipped, checked = [], 0, 0
    seen = set()
    for lit, ident, where in rows:
        claimed = claimed_set(where)
        key = None
        if PMID.match(ident):
            key = ident
            seen.add(ident)
        else:
            m = DOI.search(ident)
            if m:
                key = m.group(0)
        if key is None:
            skipped += 1
            continue
        checked += 1
        actual = {g for g, t in gs.items() if key in t}
        if claimed != actual:
            bad.append((lit, ident, sorted(claimed), sorted(actual)))
    allp = set()
    for g, t in gs.items():
        allp |= set(re.findall(r'PMID[\s:\uff1a]*(\d{7,8})', t))
    missing = sorted(allp - seen)
    m = DECL.search(text[:text.index(HEAD)])
    print(u'\u8868 %d \u884c\uff1a\u5bf9\u4e86 %d\uff0c\u5bf9\u4e0d\u4e86\u7684 %d\uff0c\u65e0\u6807\u8bc6\u8df3\u8fc7 %d\uff1b'
          u'\u6307\u5357\u91cc\u7684 PMID \u672a\u5165\u8868 %d'
          % (len(rows), checked - len(bad), len(bad), skipped, len(missing)))
    if '--list' in argv or bad or missing:
        for lit, ident, cl, ac in bad:
            print(u'  \u6307\u5357\u96c6\u5408\u4e0d\u5bf9\uff1a%s [%s] \u8868\u91cc\u5199 %s\uff0c\u5b9e\u9645 %s'
                  % (lit[:36], ident, cl, ac))
        for p in missing:
            print(u'  \u672a\u5165\u8868\uff1aPMID %s\uff08%s\uff09'
                  % (p, ', '.join(sorted(g for g, t in gs.items() if p in t))))
    if m is None:
        print(u'  \u8868\u524d\u627e\u4e0d\u5230\u8df3\u8fc7\u884c\u6570\u7684\u8bf4\u660e\u53e5')
        return 1
    if int(m.group(1)) != skipped:
        print(u'  \u8bf4\u660e\u53e5\u5199\u7684\u8df3\u8fc7\u884c\u6570 %s\uff0c\u5b9e\u9645 %d' % (m.group(1), skipped))
        return 1
    if bad or missing:
        return 1
    print(u'  \u8868\u4e0e\u6307\u5357\u76f8\u7b26\uff0c\u8bf4\u660e\u53e5\u76f8\u7b26')
    return 0


if __name__ == '__main__':
    sys.exit(main())
