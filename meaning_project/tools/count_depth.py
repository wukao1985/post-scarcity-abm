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

  * Added 12-07 (SIXTH change that day) -- THE UNIT CHANGED. Up to now the unit
    was one depth ANNOTATION found in a +-40-character window around a trigger
    word, and five of the six changes above were repairs to that scheme: a
    missing wording, a missing trigger, a false positive on prose. The fifth
    change broke it outright. A citation that read only a blog -- "只读了博客" --
    contains none of the trigger words 摘要/正文/全文/原文/逐字, so no window ever
    opens around it and it cannot be counted; while the one in older_adults_zh.md
    IS counted, because it happens to say "原文页打不开". An instrument whose
    coverage depends on an incidental word is not measuring anything.

    So the unit is now one CITATION ENTRY: one outermost full-width parenthetical
    that contains an identifier, as groups() below cuts them. An entry gets
    exactly one classification, from the whole entry's text, with no window and
    no trigger. This is also the unit the guides' headers want: "30 条外部引文，
    其中 6 条只核到摘要" is a sentence a reader can check by counting, which
    "114 条标注" never was.

    Three consequences, stated so they are not mistaken for errors:
      * The numbers drop a long way (midlife 114 -> 30). Nothing was removed from
        any guide; one citation that mentions its depth four times used to count
        four times and now counts once.
      * Entries whose only identifier is our own study (who_keeps_meaning_study)
        are excluded. Read depth is a question about someone else's paper; our
        own results file is not read to a depth.
      * A fourth bucket, 'secondhand', for a citation that reached only a blog or
        a press release and never the paper. It is weaker than abstract-only,
        since nothing the authors wrote was read, and folding it into 摘要 is what
        let two such citations pass as abstract-level reads.
    The old window count is still printed, labelled 标注, because it measures
    something real (how often depth is mentioned) and because keeping it makes
    this change auditable rather than a silent renumbering. Audit entry 50.

  * Added 12-07 (fifth change that day): three gaps found by the new companion
    tool check_depth_gaps.py, which asks the opposite question -- is any citation
    missing an annotation -- and consults this classify(). Running it turned up
    citations that DO state a depth in wordings this file had never been told:
      (a) a read stopped at a named section, "读了正文到 §7.1" -- PART. The old
          struct_part route demanded a quantity word (一部分/前半/一半), and a
          section number is not one.
      (b) a read reported per section or per table, "取自第 4 节逐字", "取自表 4
          的 B 栏" -- PART. The PART list held 逐字读, which needs 读 next to
          逐字; here the verb is 取自.
      (c) a read that never reached the cited work at all, only a blog post or a
          press release about it: "只读了博客", "只核了 Monash 新闻稿的两处转载".
          This is NOT abstract-only -- it is weaker, since nothing the authors
          wrote was read -- so it gets a FOURTH bucket, 'secondhand', rather than
          being folded into 摘要. Two citations were in this state and counted in
          no bucket, which flattered every header that said how far the file had
          been read. Audit entry 50.
    The fourth bucket is why the printed line now has four numbers. A file with no
    second-hand citation prints 0 there and its header needs no new wording.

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
    u'读正文到',          # 读了正文到 §7.1 -- stopped at a named section
]
# Sources that are ABOUT the cited work but are not the cited work. Reading only
# one of these is weaker than reading an abstract, so it is its own bucket.
SECONDHAND_SRC = (u'博客', u'新闻稿', u'转载', u'报道', u'二手')
# The guides describe their own earlier mistakes in fixed words. A sentence that
# opens with one of these reports what a PREVIOUS version of the guide did, not
# how far this citation was read, so it must not count as an annotation. Without
# it, the Masterson retraction paragraph in midlife_zh.md -- "当时只核了二手报道。
# 这一轮去核原文" -- counted as a second-hand read, while the citation it belongs
# to says 全文逐字读完. Audit entry 50.
RETRO_MARK = (u'\u4e0a\u4e00\u7248', u'\u5f53\u65f6', u'\u539f\u6765')
# Section/table markers, for a read reported per section rather than per share.
SECTION_MARK = (u'节', u'表', u'§')
FULL = [
    u'读 PMC 全文',
    u'PDF 全文逐字读完',
    u'整份读完了逐字正文',
    u'整份逐字读完',
    u'PMC 全文核对',
    u'读的是作者网站上的全文',
    u'全读逐字',
]


# What counts as a citable identifier, taken from an inventory of what the five
# guides actually use: 83 doi:, 62 PMID, 36 PMC<digits>, 18 arXiv:, 6 RESULTS.md,
# 4 SSRN, 4 NBER. An entry whose only identifier is a bare journal name is not
# matched, which is a known hole -- see audit entry 50.
# What makes a parenthetical an EXTERNAL CITATION ENTRY. Up to 12-07 this was a
# list of identifiers only, and six entries across three guides carried no
# identifier at all -- a DIW discussion paper, a Boston Fed policy brief, a
# Department of Labor report, two copies of a Stanford lab working paper and a
# Gallup report -- so no instrument could see them and the headers built on the
# count understated every one of those files. Added (SEVENTH change of 12-07,
# audit entry 53): a PDF under the publisher's own domain, the three report
# numbering schemes actually used, and the project's fixed wording for a
# citation that reached only news coverage. Each alternative was added because a
# real entry needed it, and the entry list was diffed before and after to check
# that no ordinary parenthetical was swept in. The known limitation: a source
# with no number, no DOI, no public PDF and no 'according to X' wording still
# cannot be recognised. All seven of today's uncounted entries are now counted
# -- the Stanford working paper by its PDF address -- but the next such entry
# will be invisible again unless whoever adds it also adds its pattern here.
# 12-10 (audit entry 105) that prediction came true: a company research report
# cited by title and date -- no DOI, no number, not a PDF, not news coverage --
# dropped out of the count the moment it was upgraded from news coverage to the
# report itself, because the only pattern it had matched was the news wording.
# So the PDF-only alternative is widened to any http(s) address: a citation that
# carries an address a reader can open is an external citation, whatever the file
# type. Diffed before and after across all five guides plus evidence_track_B.md:
# no parenthetical anywhere held an address that the old pattern missed, so this
# widening changes nothing but the one new entry. check_B_depth.py keeps its own,
# stricter IDENT for the B-line table (bare DOIs); the two are deliberately not
# shared, which is a drift risk recorded in audit entry 105.
IDENT = re.compile(
    u'PMID\\s*\\d+'
    u'|doi:'
    u'|arXiv:\\d'
    u'|PMC\\d+'
    u'|NBER\\s+[Ww]'
    u'|SSRN'
    u'|RESULTS\\.md'
    u'|https?://\\S+'               # any address a reader can open (see note above)
    u'|DIW\\s*\u8ba8\u8bba\u7a3f\\s*\\d+'
    u'|CESifo Working Paper\\s*\\d+'
    u'|Current Policy Perspectives\\s*\\d+-\\d+'
    u'|\u636e[^\uff08\uff09]{0,80}\u7684\u62a5\u9053'   # 据 X 的报道: cited through news coverage
)

NORM = (u'核到', u'核了', u'读到', u'读了')
KEEP = u'\u0001'  # stands in for 读完 while the verbs are collapsed


OPEN, CLOSE = u'\uff08', u'\uff09'
# Our own results files. An entry citing only these is not an external read.
INTERNAL = u'who_keeps_meaning_study'


def groups(text):
    """Yield (start, end, body) for each OUTERMOST full-width paren group.

    A citation in these guides is one parenthetical: "（author, journal,
    identifier, how far it was read）". It runs from part of a line to a dozen
    lines, and the next citation often begins on the same line, which is why
    line-distance heuristics kept attributing one citation's annotation to its
    neighbour. Nesting is counted, because a citation carries version markers in
    inner parens, e.g. "arXiv:2609.07243（v3，2026-10-21）".

    A stray close paren at depth 0 is ignored rather than raising: paren balance
    is checked separately, and a crash here would hide every other finding.
    """
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == OPEN:
            if depth == 0:
                start = i
            depth += 1
        elif ch == CLOSE and depth:
            depth -= 1
            if depth == 0:
                yield start, i + 1, text[start:i + 1]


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
# 12-07 (seventh change, audit entry 53): 分之 added, for a read reported as a
# fraction of the body ("读到正文「讨论」章开头，约三分之二"). A statistic written
# 百分之… can sit beside 正文 and is not a depth, but struct_part() is consulted
# only when nothing in the entry says FULL, so the two entries where that happens
# (Chi in midlife, Xiao in youth) keep the classification they already had. The
# entry list was diffed before and after: this moved exactly one entry.
STRUCT_PART_QTY = (u'一部分', u'前半', u'一半', u'分之')


CLAUSE_END = u'\u3002\uff1b\uff0c\uff01\uff1f.;,!?\n'
NEG_LOOKBACK = 8


def negated(window, i):
    """True if a negator governs the pattern starting at index i.

    Added 12-08 (audit entry 58). The first version looked only at the single
    character before the match, which is what "没逐字核到" needs. But the negator
    can sit several characters away and still govern the verb:
    "我没在正文里逐字核到" normalises to "我没在正文里逐字读", where the character
    before 逐字读 is 里. That citation is a sentence saying the body was NOT read
    verbatim, and it was being counted as a partial read -- an annotation that
    says "I did not read this" inflating the file's depth, which is the one
    direction of error this instrument exists to prevent.

    The scan stops at clause punctuation, so a negation in a previous clause
    does not reach across: "正文没读到，摘要逐字核对过" keeps its abstract marker,
    because the comma ends the negator's reach. 、 is deliberately NOT a stop,
    being a list separator inside one clause ("正文、图表都没逐字读").
    """
    j = i - 1
    steps = 0
    while j >= 0 and steps < NEG_LOOKBACK:
        ch = window[j]
        if ch in CLAUSE_END:
            return False
        if ch in NEGATORS:
            return True
        j -= 1
        steps += 1
    return False


def has(window, patterns):
    """True if any pattern occurs un-negated.

    A guide sentence can also say how far it did NOT get ("没逐字核到"), and the
    collapsed patterns are short enough to match inside that. Added 12-07: one
    such sentence in the youth guide was being counted as a partial read.
    12-08: the negation test moved into negated(), which looks back a short span
    instead of one character; see that docstring.
    """
    for pat in patterns:
        start = 0
        while True:
            i = window.find(pat, start)
            if i < 0:
                break
            if not negated(window, i):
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


def struct_verbatim_section(window):
    """PART by structure: an unnegated 逐字 reported against a section or table.

    Added 12-07 (fifth change, audit entry 50). The PART list's 逐字读 requires
    the verb next to 逐字; the Jacobs citation in programmers_zh.md writes
    "取自第 4 节逐字" and "取自表 4 的 B 栏", where the verb is 取自 and the
    annotation is still a perfectly clear partial read. Requiring a section or
    table marker keeps this from firing on 逐字核对 of an abstract, which the
    ABSTRACT list already owns and which would otherwise be demoted to PART.

    classify() additionally consults this route only when the window says
    nothing about an abstract. The first version did not, and it demoted a
    genuine abstract-only citation in midlife_zh.md to PART: that window reads
    "PubMed 摘要逐字核对；Nature 页面抓取被拒，正文和限度一节一个字没读到", where
    the 逐字 belongs to the abstract check and the 节 comes from a sentence saying
    the body was NOT read. The negation guard cannot see that, because the
    negated verb sits twenty characters away from 逐字. Audit entry 50.
    """
    if u'\u9010\u5b57' not in window:
        return False
    if not any(k in window for k in SECTION_MARK):
        return False
    for i in range(len(window) - 1):
        if window[i:i + 2] != u'\u9010\u5b57':
            continue
        if i and window[i - 1] in NEGATORS:
            continue
        return True
    return False


def struct_secondhand(window):
    """SECONDHAND: only a blog, press release or news report was read.

    Added 12-07 (fifth change, audit entry 50). Two citations said plainly that
    the cited paper was never opened -- "只读了博客", "只核了 Monash 新闻稿的两处
    转载" -- and landed in no bucket, so both the per-file counts and the headers
    built on them described the file as better-read than it was.

    Deliberately NOT folded into 摘要: an abstract is the authors' own words, a
    press release is someone else's summary of them, and the project's rule that
    a citation must say how far it was read exists precisely to keep those apart.
    classify() reaches this route only when nothing says abstract, part or full,
    so a citation that read the abstract AND a blog still counts as 摘要.
    """
    if not any(k in window for k in SECONDHAND_SRC):
        return False
    if any(k in window for k in RETRO_MARK):
        return False
    i = window.find(u'\u53ea\u8bfb')          # 只读 (also 只核了/只读了 after norm)
    while i >= 0:
        if i == 0 or window[i - 1] not in NEGATORS:
            return True
        i = window.find(u'\u53ea\u8bfb', i + 1)
    return False


def classify(raw_window):
    window = norm(raw_window)
    hit_a = has(window, _ABSTRACT)
    hit_f = has(window, _FULL) or struct_full(window)
    hit_p = (has(window, _PART)
             or (not hit_f and struct_part(window))
             or (not hit_f and not hit_a and struct_verbatim_section(window)))
    if hit_p or (hit_a and hit_f):
        return 'part'
    if hit_f:
        return 'full'
    if hit_a:
        return 'abstract'
    if struct_secondhand(window):
        return 'secondhand'
    return None


def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'guidance')
    for path in sorted(glob.glob(os.path.join(root, '*_zh.md'))):
        with io.open(path, encoding='utf-8') as fh:
            body = u''.join(l for l in fh if not l.startswith(u'>'))
        tags = sum(body.count(c) for c in (u'\U0001F7E2', u'\U0001F7E1', u'\U0001F534'))
        counts = {'abstract': 0, 'part': 0, 'full': 0, 'secondhand': 0}
        entries = {'abstract': 0, 'part': 0, 'full': 0, 'secondhand': 0, None: 0}
        total = 0
        for _s, _e, g in groups(body):
            if not IDENT.search(g) or INTERNAL in g:
                continue
            total += 1
            entries[classify(g)] += 1
        seen = []
        for m in re.finditer(u'摘要|全文|正文|原文|逐字', body):
            lo, hi = max(0, m.start() - 40), m.end() + 40
            if seen and lo < seen[-1]:
                continue
            kind = classify(body[lo:hi])
            if kind:
                counts[kind] += 1
                seen.append(hi)
        print(u'%-22s 外部引文=%d  只到摘要=%d  读了部分=%d  读完正文=%d  只到二手=%d  无标注=%d'
              % (os.path.basename(path), total, entries['abstract'],
                 entries['part'], entries['full'], entries['secondhand'],
                 entries[None]))
        print(u'%-22s   （旧口径，按窗口数标注：标注=%d  摘要=%d  部分=%d  读完=%d）' % (
            u'', tags, counts['abstract'], counts['part'], counts['full']))


if __name__ == '__main__':
    main()
