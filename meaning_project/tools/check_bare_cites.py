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
  * Scanned: the five guides, plus evidence_track_B.md, added 12-09 because
    nothing checked that file at all. Deliberately NOT evidence_base.md: it is
    English working notes in a different genre (prose with VERIFIED tags, not
    citation parens), it lives on main where this branch does not rewrite
    content, and a trial run there reported 140 of its 173 mentions -- a check
    that reports most of a file reports nothing.
  * Only the body is scanned. Lines starting with ">" are the header block.
    In evidence_track_B.md, table rows are skipped as well: its summary table
    is an index of entries that stand in full above it, so a cell naming a
    paper is a pointer by construction. Guides' tables are NOT skipped.
  * A MENTION is a capitalised Latin surname, optionally "et al." and a second
    surname, then a year (2015-2029, or ’ 25-style). What may sit between the
    name and the year is restricted to punctuation, spaces, Latin letters and
    和/与 -- no digits, no other Chinese. Without that restriction the pattern
    matched a dataset name next to an unrelated number ("HILDA（2008–2019",
    "Panel A 用 2025 年那版"), which was most of the 23 first-run findings being the
    instrument's own bug rather than the file's.
  * Pointers differ by file, because the files are numbered differently. A
    guide's entries are numbered, so only 第 N 条 counts there. B has no
    numbered entries, so 见下 / 见上 count there too -- demanding 第 N 条 in a
    file that has no N would just force a fake number.
  * Coverage is judged inside the mention's own LIST ITEM, not in a character
    window. An item runs from its "- " or "N. " line to the next one or the next
    "## " heading, and a table row counts as an item of its own: without that,
    a row inherits the coverage of the item above it, so a bare name in a table
    would pass because the paragraph before it happened to carry a DOI. Adding
    the boundary changed no guide's result (all five still clean), which is the
    only reason to believe it is not just stricter but right.
    A mention is COVERED when its item holds an identifier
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
import io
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
POINTER_B = re.compile(u'\u7b2c\\s*\\d+\\s*\u6761|\u89c1\u4e0b|\u89c1\u4e0a')
EXTRA = ('evidence_track_B.md',)
ITEM = re.compile(u'^(?:\\s*-\\s|\\s*\\d+\\.\\s|##\\s|\\s*\\|)', re.M)


def body(path, drop_tables=False):
    """Return the file's text with skipped lines blanked, offsets preserved."""
    out = []
    for line in io.open(path, encoding='utf-8').read().split('\n'):
        skip = line.startswith('>') or (drop_tables and line.lstrip().startswith('|'))
        out.append(u' ' * len(line) if skip else line)
    return '\n'.join(out)


def item_bounds(text):
    """Return the (start, end) of every list item / heading block."""
    marks = [m.start() for m in ITEM.finditer(text)] + [len(text)]
    return [(marks[i], marks[i + 1]) for i in range(len(marks) - 1)]


def covered(text, pos, items, pointer=POINTER):
    for s, e in items:
        if s <= pos < e:
            chunk = text[s:e]
            return bool(IDENT.search(chunk) or pointer.search(chunk))
    return False


def main():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    paths = sorted(glob.glob(os.path.join(base, 'guidance', '*_zh.md')))
    paths += [os.path.join(base, f) for f in EXTRA]
    bad = 0
    for path in paths:
        is_b = os.path.basename(path) in EXTRA
        text = body(path, drop_tables=is_b)
        items = item_bounds(text)
        hits = []
        for m in MENTION.finditer(text):
            if not covered(text, m.start(), items,
                            POINTER_B if is_b else POINTER):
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
