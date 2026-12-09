# -*- coding: utf-8 -*-
"""Flag author-year mentions that carry no identifier and no pointer to one.

Why this exists: the other four instruments only ever look INSIDE a full-width
paren group that already contains an identifier. A sentence that names a source
in running prose -- "Bastani 2025 的 GPT Tutor 组" -- is invisible to all four.
It is counted in no bucket, so it cannot be reported as 无标注 either. That is
the blind spot every one of them shares, and it is exactly where a claim can
sit with nothing a reader could check it against.

The house pattern is deliberate: when a paper is already cited in full earlier
in the same file, the second mention must NOT repeat the citation -- two copies
of one paper's depth annotation in one file is how they drift (audit entry 69).
So the rule this instrument enforces is not "every mention needs a citation",
it is: a mention must either carry an identifier itself, or point at where the
identifier is (第 N 条 / 见某份指南第 N 条).

Rules, stated so they can be argued with:
  * Only the body is scanned. Lines starting with ">" are the header block.
  * A MENTION is a capitalised Latin surname, optionally "et al." and a second
    surname, then a year (2015-2029, or ’ 25-style). What may sit between the
    name and the year is restricted to punctuation, spaces, Latin letters and
    和/与 -- no digits, no other Chinese. Without that restriction the pattern
    matched a dataset name next to an unrelated number ("HILDA（2008–2019",
    "Panel A 用 2025 年那版"), which was most of the 23 first-run findings being the
    instrument's own bug rather than the file's.
  * Coverage is judged inside the mention's own LIST ITEM, not in a character
    window. An item runs from its "- " or "N. " line to the next one or the next
    "## " heading. A mention is COVERED when its item holds an identifier
    (count_depth.IDENT) or a pointer (第 N 条). Window-based coverage leaked
    both ways on the first run: it swallowed a bare mention whose neighbour
    item happened to carry a pointer 150 characters away, and it flagged
    mentions whose own citation paren stood right after them.
  * What it CANNOT do: tell whether the identifier in an item belongs to the
    paper the mention names. An item that cites paper A and mentions paper B in
    passing reads as covered. So this is a floor -- a reader always has
    something in the same item to pull on -- not a guarantee that every name
    has its own identifier. The first run surfaced one such passing mention in
    the youth guide (a published comment letter named by author and year); it
    was checked by hand, not by this instrument.
  * Exit 1 lists the uncovered mentions. A finding is not automatically a
    defect: read the item first.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from count_depth import IDENT  # noqa: E402

NAME = u'[A-Z][A-Za-z\u00c0-\u024f\u2019\'-]{1,}'
GAP = u'(?:[,\uff0c\u3001&.\\s\u2019\'-]|\u548c|\u4e0e|et al|[A-Z][a-z]+){0,16}'
YEAR = u'(?:20(?:1[5-9]|2[0-9])|\u2019\\s?2[0-9])'
MENTION = re.compile(NAME + GAP + YEAR)
POINTER = re.compile(u'\u7b2c\\s*\\d+\\s*\u6761')
ITEM = re.compile(u'^(?:\\s*-\\s|\\s*\\d+\\.\\s|##\\s)', re.M)


def body(path):
    """Return the file's text with header lines blanked, offsets preserved."""
    out = []
    for line in open(path).read().split('\n'):
        out.append(u' ' * len(line) if line.startswith('>') else line)
    return '\n'.join(out)


def item_bounds(text):
    """Return the (start, end) of every list item / heading block."""
    marks = [m.start() for m in ITEM.finditer(text)] + [len(text)]
    return [(marks[i], marks[i + 1]) for i in range(len(marks) - 1)]


def covered(text, pos, items):
    for s, e in items:
        if s <= pos < e:
            chunk = text[s:e]
            return bool(IDENT.search(chunk) or POINTER.search(chunk))
    return False


def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'guidance')
    bad = 0
    for path in sorted(glob.glob(os.path.join(root, '*_zh.md'))):
        text = body(path)
        items = item_bounds(text)
        hits = []
        for m in MENTION.finditer(text):
            if not covered(text, m.start(), items):
                hits.append(m)
        name = os.path.basename(path)
        if hits:
            bad += len(hits)
            print(u'%-24s 指不到出处的提及 %d 处' % (name, len(hits)))
            for m in hits:
                a = max(0, m.start() - 60)
                print(u'    ...%s...' % text[a:m.end() + 60].replace('\n', ' '))
        else:
            print(u'%-24s OK' % name)
    if bad:
        print(u'\n共 %d 处要看。' % bad)
        return 1
    print(u'\n没有指不到出处的提及。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
