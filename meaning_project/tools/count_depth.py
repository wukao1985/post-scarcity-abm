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
  * Before matching, both the text and the patterns are normalised: the four
    interchangeable verbs for "checked/read as far as" -- 核到, 核了, 读到, 读了
    -- collapse to 读. Added 12-07 because I wrote "只读了 arXiv 摘要页" in one
    guide while the list held "只读到 arXiv 摘要页", and the annotation went
    uncounted (audit entry 32). The alternative was to keep adding one variant
    per wording forever, which is how the instrument drifted the first two
    times. 读完 is deliberately NOT normalised: it means the whole body.
  * Added 12-07 (second change that day): besides the literal FULL list, a
    window counts as FULL STRUCTURALLY when it holds an unnegated 读完 and
    also 正文, 全文 or 原文 anywhere in the same window. Reason: the list matched
    "PDF 全文逐字读完" but missed "正文逐字读完" and "逐字读完正文" -- still keyed
    to word order, and it undercounted a full read in the midlife guide.
    前半/部分/一半 in the same context veto the STRUCTURAL route only, so
    "读完正文前半" is not promoted to FULL; whether it counts at all still
    depends on the PART list.

  * Added 12-07 (third change that day): the scanner's trigger was 摘要|全文|逐字,
    so a citation reading 读完了正文 opened no window at all and went uncounted --
    three of them, in the youth guide. 正文 and 原文 are now triggers too. The change
    moved no other file's numbers, with one instructive exception: midlife briefly
    gained a FULL from the guide's own prose (读完正文看，这句只对...), which is the
    false positive checklist item 27 forbids. That sentence was rewritten rather than
    the trigger narrowed, because the instrument should see citation wordings it was
    never told about, and prose should stay out of its vocabulary. Audit entry 44.

  * Added 12-07 (fourth change that day): besides the literal PART list, a window
    counts as PART STRUCTURALLY when an unnegated plain 读 sits beside 正文/全文/原文
    and one of 一部分/前半/一半, and nothing in the window says FULL. Reason: the
    wording this project is required to use for a subagent-relayed read --
    "读了正文的一部分", checklist item 25 -- was never in the PART list, so it
    counted only where 逐字读 happened to share its window. The quantity word must
    carry 一 (or be 前半/一半): a bare 部分 would catch "局限部分", the limitations
    section, which says nothing about depth. This moved numbers in files not
    edited that day, which is a counting fix and not a content change. Audit
    entry 47.

Run:  python3 meaning_project/tools/count_depth.py
"""
import glob
import io
import os
import re

# Patterns are written in the normalised form produced by norm() below.
ABSTRACT = [
    u'PubMed 摘要逐字核对',
    u'摘要逐字核对',
    u'只读摘要',
    u'只读 PubMed 摘要',
    u'只读 arXiv 摘要页',
    u'深度只到摘要',
    u'摘要页核对',
    u'读摘要和引言',
    u'读摘要和方法前半',
]
PART = [
    u'读部分正文',
    u'正文读前半',
    u'读原文前半',
    u'方法和结果两节逐字',
    u'全文的方法和结果两节',
    u'逐字读',
    u'分三段读 PDF 正文逐字',
    u'那一条取自全文',
]
FULL = [
    u'读 PMC 全文',
    u'PDF 全文逐字读完',
    u'整份读完了逐字正文',
    u'整份逐字读完',
    u'PMC 全文核对',
    u'读的是作者网站上的全文',
    u'全读逐字',
]


NORM = (u'核到', u'核了', u'读到', u'读了')
KEEP = u'\u0001'  # stands in for 读完 while the verbs are collapsed


def norm(text):
    """Collapse the interchangeable verbs so one wording per bucket suffices.

    读完 is replaced by a sentinel FIRST and left as the sentinel, so the
    comparison happens in the collapsed space. Both the window and the patterns
    go through this, which is the only way the shield works: if 读完 were
    restored afterwards, PART's 逐字读 (from 逐字读到) would still match FULL's
    逐字读完 and demote every full read to a partial one -- which is exactly
    what the first two attempts at this change did, 12-07.
    """
    text = text.replace(u'读完', KEEP)
    for v in NORM:
        text = text.replace(v, u'读')
    return text


_ABSTRACT = [norm(p) for p in ABSTRACT]
_PART = [norm(p) for p in PART]
_FULL = [norm(p) for p in FULL]

NEGATORS = (u'没', u'未', u'不')
STRUCT_FULL_OBJ = (u'正文', u'全文', u'原文')
STRUCT_FULL_VETO = (u'前半', u'部分', u'一半')
STRUCT_PART_QTY = (u'一部分', u'前半', u'一半')


def has(window, patterns):
    """True if any pattern occurs un-negated.

    A guide sentence can also say how far it did NOT get ("没逐字核到"), and the
    collapsed patterns are short enough to match inside that. Added 12-07: one
    such sentence in the youth guide was being counted as a partial read.
    """
    for pat in patterns:
        start = 0
        while True:
            i = window.find(pat, start)
            if i < 0:
                break
            if i == 0 or window[i - 1] not in NEGATORS:
                return True
            start = i + 1
    return False


def struct_full(window):
    """FULL by structure: 读完 (KEEP here) beside 正文/全文/原文, unnegated."""
    for i, ch in enumerate(window):
        if ch != KEEP:
            continue
        if i and window[i - 1] in NEGATORS:
            continue
        ctx = window  # the whole +-40 window: 正文 and 读完 can sit far apart
        if any(v in ctx for v in STRUCT_FULL_VETO):
            continue
        if any(o in ctx for o in STRUCT_FULL_OBJ):
            return True
    return False


def struct_part(window):
    """PART by structure: a plain 读 beside 正文/全文/原文 and a quantity word.

    Added 12-07 (fourth change that day, audit entry 47). The PART list is
    literal wordings, and the one wording this project standardised on --
    "读了正文的一部分", required by checklist item 25 for every
    subagent-relayed read -- was never in it. It counted in some files only
    because 逐字读 happened to sit in the same window, and went uncounted in the
    researchers guide where it did not. Same disease as the three earlier
    changes: a list keyed to wording, missing the wording actually used.

    The quantity word must be 一部分/前半/一半, not a bare 部分, because "局限部分"
    (the limitations SECTION) sits next to 正文 in several citations and means
    nothing about depth. KEEP (读完) is not a plain 读, so a full read cannot
    fire this rule by itself; and classify() consults this route only when
    nothing in the window says FULL, so "正文、图表、讨论和局限部分全读了逐字"
    stays FULL instead of being demoted.
    """
    if not any(q in window for q in STRUCT_PART_QTY):
        return False
    if not any(o in window for o in STRUCT_FULL_OBJ):
        return False
    for i, ch in enumerate(window):
        if ch != u'读':
            continue
        if i and window[i - 1] in NEGATORS:
            continue
        return True
    return False


def classify(raw_window):
    window = norm(raw_window)
    hit_a = has(window, _ABSTRACT)
    hit_f = has(window, _FULL) or struct_full(window)
    hit_p = has(window, _PART) or (not hit_f and struct_part(window))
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
        for m in re.finditer(u'摘要|全文|正文|原文|逐字', body):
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
