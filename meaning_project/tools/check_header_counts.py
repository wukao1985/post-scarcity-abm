# -*- coding: utf-8 -*-
u"""Check that each guide's header sentence matches what the instrument counts.

Why this exists: the headers say "本份 N 条外部引文里，a 条只核到摘要，b 条读了
正文的一部分，c 条读完了正文[，d 条只核到二手来源]". Those numbers have gone
wrong four separate ways already -- recounted with a different ad-hoc pattern
(audit entries 27, 28), left stale after a citation was upgraded (entry 51), and
built on a count that could not see six of the entries (entry 53). Every one of
those was caught by hand, late, and two of them had already been committed.

So the comparison is mechanical now: parse the header sentence, run the same
classify() the counting script runs, and fail if they differ. Three things are
checked, because each has failed on its own:
  * the total equals the number of external citation entries;
  * each bucket equals the instrument's bucket;
  * the buckets sum to the total, and no entry is left unclassified.

A header with no 二手 clause is read as zero there, which is only valid while
that bucket is zero -- so a file that gains its first second-hand citation fails
here until the clause is added. That is deliberate: audit entry 53 found a
guide whose header said "只到二手 0 条" when it had one.

Run:  python3 meaning_project/tools/check_header_counts.py
Exits non-zero if any header disagrees, so it can go in a pre-commit check.
"""
import glob
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from count_depth import groups, IDENT, INTERNAL, classify  # noqa: E402

AGG = re.compile(
    u'五份指南合计 (\\d+) 条外部引文：'
    u'(\\d+) 条只核到摘要，'
    u'(\\d+) 条读了正文的一部分，'
    u'(\\d+) 条读完了正文，'
    u'(\\d+) 条只核到二手'
)

HEADER = re.compile(
    u'本份 (\\d+) 条外部引文里，'
    u'(\\d+) 条只核到摘要，'
    u'(\\d+) 条读了正文的一部分，'
    u'(\\d+) 条读完了正文'
    u'(?:，(\\d+) 条只核到二手)?'
)


def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'guidance')
    bad = 0
    totals = []
    for path in sorted(glob.glob(os.path.join(root, '*_zh.md'))):
        name = os.path.basename(path)
        with io.open(path, encoding='utf-8') as fh:
            text = fh.read()
        m = HEADER.search(text)
        if not m:
            print(u'*** %-22s 表头里找不到计数句' % name)
            bad += 1
            continue
        header = [int(m.group(i)) for i in (1, 2, 3, 4)] + [int(m.group(5) or 0)]
        body = u''.join(l for l in text.split('\n') if not l.startswith(u'>'))
        counts = {'abstract': 0, 'part': 0, 'full': 0, 'secondhand': 0, None: 0}
        total = 0
        for _s, _e, group in groups(body):
            if not IDENT.search(group) or INTERNAL in group:
                continue
            total += 1
            counts[classify(group)] += 1
        real = [total, counts['abstract'], counts['part'],
                counts['full'], counts['secondhand']]
        problems = []
        if header != real:
            problems.append(u'表头 %s 对不上量具 %s' % (header, real))
        if counts[None]:
            problems.append(u'%d 条引文没写读法' % counts[None])
        if sum(real[1:]) != total:
            problems.append(u'各桶相加 %d，总数却是 %d'
                            % (sum(real[1:]), total))
        if problems:
            bad += 1
            print(u'*** %-22s %s' % (name, u'；'.join(problems)))
        else:
            print(u'    %-22s OK  %s' % (name, real))
        totals.append(real)
    if bad:
        print(u'%d 份指南的表头和量具对不上' % bad)
    # 审计头块里的合计句（第 92 条）是五份表头的和，所以让量具自己加。
    audit = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                         'CITATION_AUDIT_2026-12.md')
    if os.path.exists(audit):
        with io.open(audit, encoding='utf-8') as fh:
            m = AGG.search(fh.read())
        want = [sum(x) for x in zip(*totals)] if totals else []
        if m is None:
            print(u'*** 审计头块里找不到五份合计句')
            bad += 1
        else:
            got = [int(m.group(i)) for i in (1, 2, 3, 4, 5)]
            if got != want:
                print(u'*** 审计合计句 %s 对不上五份相加 %s'
                      % (got, want))
                bad += 1
            else:
                print(u'    %-22s OK  %s' % (u'审计合计句', want))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
