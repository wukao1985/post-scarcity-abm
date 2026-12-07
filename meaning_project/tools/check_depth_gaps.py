# -*- coding: utf-8 -*-
u"""Find citations in the guidance files that never say how far they were read.

Why this exists, and why it is a separate file from count_depth.py: that tool
answers "how many annotations are there"; this one answers "is any citation
missing one". The second question was asked twice with throwaway code, and both
times the throwaway code was wrong in opposite directions:

  * First version (audit entry 48): any depth word anywhere in a +-6-line
    window counted. It reported clean files that were not clean -- FALSE
    NEGATIVES -- and also flagged prose, FALSE POSITIVES.
  * Second version (audit entry 49): the window was tightened to +-2 lines,
    which cut the false positives and made the false negatives worse.

Both were the same mistake: approximating "belongs to this citation" by
counting lines. A citation in these guides is not a line and not a fixed number
of lines -- it is one full-width parenthetical, "（author, journal, identifier,
how far it was read）", which runs anywhere from part of a line to a dozen
lines, and sits immediately next to other citations that have their own
annotations. A neighbour's annotation inside the window is read as this
citation's. That is how the Kosmyna citation in researchers_zh.md -- which has
no annotation at all -- passed both scans: the Ma et al. citation ends on the
same line it begins on, with "读了 PMC 全文" in it.

So this tool does not use line distance at all. It splits the body into
outermost full-width parenthetical groups and treats each group as one entry.
An identifier and an annotation belong together if and only if they are in the
same group. Nesting is handled by a depth counter, because a citation can carry
a version marker in its own inner parens, e.g.
"arXiv:2609.07243（v3，2026-10-21）" inside the outer citation group.

The verdict for each group comes from count_depth.classify(), not from a
pattern list of this file's own. That is deliberate: two instruments with two
vocabularies is what let the numbers drift in the first place (audit entries 27
and 28). If classify() learns a new wording, this scan learns it the same day.

Identifiers found OUTSIDE every group are reported too, under their own
heading, rather than ignored: a citation written without parentheses is a real
thing to know about, and silently skipping it is the failure this tool exists
to stop.

Run:  python3 meaning_project/tools/check_depth_gaps.py
Exit code 1 only if a citation is found with NO annotation at all. The two other
things it prints -- a citation annotated as second-hand-only, and an identifier
sitting in prose outside any entry -- are for eyeballing, not failures, so the
exit code stays usable as a commit gate.
"""
import glob
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# One instrument, not two: the entry cutter, the identifier pattern and the
# verdict all come from count_depth, which this file originally duplicated.
# count_depth now counts by entry as well, so if the two files disagreed about
# where an entry begins, the gap list and the header numbers would disagree too.
from count_depth import (classify, groups, IDENT,  # noqa: E402
                         INTERNAL)

def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'guidance')
    bad = 0
    for path in sorted(glob.glob(os.path.join(root, '*_zh.md'))):
        name = os.path.basename(path)
        with io.open(path, encoding='utf-8') as fh:
            # Keep the line numbers of the real file: blank out header lines
            # instead of dropping them, so a reported line number can be opened.
            lines = [u'' if l.startswith(u'>') else l.rstrip(u'\n')
                     for l in fh]
        body = u'\n'.join(lines)
        starts = []
        pos = 0
        for l in lines:
            starts.append(pos)
            pos += len(l) + 1

        def lineno(off):
            lo, hi = 0, len(starts) - 1
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if starts[mid] <= off:
                    lo = mid
                else:
                    hi = mid - 1
            return lo + 1

        covered = []
        gaps = []
        second = []
        internal = 0
        for s, e, g in groups(body):
            covered.append((s, e))
            if not IDENT.search(g):
                continue
            if INTERNAL in g:
                # Our own results file. "How far was it read" is a question
                # about someone else's paper; the first run of this scan flagged
                # five of these as gaps, which is a category error, not a
                # finding. Counted, not listed.
                internal += 1
                continue
            kind = classify(g)
            if kind is None:
                gaps.append((lineno(s), g))
            elif kind == 'secondhand':
                # Annotated, and annotated as never having reached the paper.
                # Not a gap, but not to be left unlisted either.
                second.append((lineno(s), g))

        loose = []
        for m in IDENT.finditer(body):
            if not any(s <= m.start() < e for s, e in covered):
                loose.append((lineno(m.start()), m.group(0)))

        print(u'=== %s  括号条目=%d  内部数据=%d  缺读法=%d  只到二手=%d  括号外标识符=%d'
              % (name, len(covered), internal, len(gaps), len(second), len(loose)))
        for ln, g in gaps:
            flat = re.sub(u'\\s+', u' ', g)
            print(u'    *** 第 %d 行 无读法标注: %s' % (ln, flat[:150]))
            bad += 1   # only this is a failure; see the exit-code note in main
        for ln, g in second:
            flat = re.sub(u'\\s+', u' ', g)
            print(u'    !   第 %d 行 只核到二手来源（博客／新闻稿），没读原文: %s'
                  % (ln, flat[:120]))
        for ln, ident in loose:
            # Informational, not a failure. A guide legitimately names an
            # identifier in running prose when it narrates a correction -- the
            # Masterson retraction paragraph in midlife_zh.md does -- and making
            # that fail the scan would mean the exit code is always 1 and gates
            # nothing. Listed so it can be eyeballed, not counted.
            print(u'    ?   第 %d 行 标识符不在括号条目里: %s' % (ln, ident))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
