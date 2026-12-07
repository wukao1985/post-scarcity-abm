# -*- coding: utf-8 -*-
"""Count the read-depth annotations in the guidance files.

Why this exists: the guides' header lines report how many of their claims were
checked only to an abstract. Twice now those numbers moved in files I had not
edited, because I recounted with a different ad-hoc pattern each time (audit
entries 27 and 28). A number whose measuring instrument changes between
readings is not a number. So the instrument lives here, in the repo, and the
headers name it.

Rules, stated so they can be argued with:
  * Only the body is counted. Lines starting with ">" are the header block
    itself; counting them makes the header count its own wording.
  * The unit is one DEPTH ANNOTATION -- one place where a citation says how far
    it was read -- not one claim and not one source. A source cited twice is
    counted twice; that is a known limitation, not a bug.
  * Three buckets, because two never fitted: abstract only, part of the body,
    and the whole body. An annotation matching more than one bucket counts as
    PART, since "abstract plus half the body" is neither of the extremes.

Run:  python3 meaning_project/tools/count_depth.py
"""
import glob
import io
import os
import re

ABSTRACT = [
    u'PubMed 摘要逐字核对',
    u'摘要逐字核对',
    u'只核了摘要',
    u'只核了 PubMed 摘要',
    u'只读了摘要',
    u'只读到摘要',
    u'只读到 arXiv 摘要页',
    u'只核到摘要',
    u'摘要页核对',
    u'读了摘要和引言',
    u'读了摘要和方法前半',
]
PART = [
    u'读了部分正文',
    u'正文读了前半',
    u'读了原文前半',
    u'方法和结果两节逐字',
    u'全文的方法和结果两节',
    u'逐字读到',
    u'分三段读了 PDF 正文逐字',
    u'那一条取自全文',
]
FULL = [
    u'读了 PMC 全文',
    u'PDF 全文逐字读完',
    u'整份读完了逐字正文',
    u'整份逐字读完',
    u'PMC 全文核对',
    u'读的是作者网站上的全文',
    u'全读了逐字',
]


def classify(window):
    hit_a = any(p in window for p in ABSTRACT)
    hit_p = any(p in window for p in PART)
    hit_f = any(p in window for p in FULL)
    if hit_p or (hit_a and hit_f):
        return 'part'
    if hit_f:
        return 'full'
    if hit_a:
        return 'abstract'
    return None


def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'guidance')
    for path in sorted(glob.glob(os.path.join(root, '*_zh.md'))):
        with io.open(path, encoding='utf-8') as fh:
            body = u''.join(l for l in fh if not l.startswith(u'>'))
        tags = sum(body.count(c) for c in (u'\U0001F7E2', u'\U0001F7E1', u'\U0001F534'))
        counts = {'abstract': 0, 'part': 0, 'full': 0}
        seen = []
        for m in re.finditer(u'摘要|全文|逐字', body):
            lo, hi = max(0, m.start() - 40), m.end() + 40
            if seen and lo < seen[-1]:
                continue
            kind = classify(body[lo:hi])
            if kind:
                counts[kind] += 1
                seen.append(hi)
        print(u'%-22s 标注=%d  只到摘要=%d  读了部分=%d  读完正文=%d' % (
            os.path.basename(path), tags, counts['abstract'], counts['part'], counts['full']))


if __name__ == '__main__':
    main()
