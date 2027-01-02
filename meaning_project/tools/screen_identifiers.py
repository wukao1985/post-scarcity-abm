# -*- coding: utf-8 -*-
u"""筛子（不是门）：找出标识符可能没查全的条目，列出来给我过一遍转换器。

为什么要它（审计第 181、184 条）：`check_bare_cites` 只问「有没有**一个**标识符」，
所以一条只有 PMID、其实 DOI 和 PMC 都在的条目，它看不出来。这已经撞过两次：
- Lindo 那条原先只有 PMID，DOI（10.2196/84661）和 PMC13418793 都在（第 181 条）。
- Wen 那条原先只有 DOI，PMID 41594985 和 PMC12837688 也都在（第 184 条）。
两次都不是「本来就没有」，只是没去查。第 212 条那句「量具只管有没有标识符，
管不了有没有用上手边更好的那个」说的就是这件事，这个筛子把它机械化。

只扫 `evidence_track_B.md`，用它自己的条目切法（`check_B_depth.entries`）。
不扫 `evidence_base.md`：那份文件的体例不同（ASCII 括号、VERIFIED 写法），
条目边界也不一样——按清单第 213 条，一件量具只用在它为之写的那份文件上。

它不联网、不判对错，只给一份待查名单：
- 有 DOI 没 PMID → 拿 DOI 去换 PMID。
- 有 PMID 没 PMC → 拿 PMID 去问有没有 PMC 全文（可能真没有，但值得问一次）。
  这一摞按读深分三截。读深的说法不在这里另抄一份：从 `check_B_depth.FOUR` 拆出来，
  按每种说法里有没有「正文」两个字分档（审计第 110 条说的就是同一套词抄两处迟早对不上，
  第 213 条说的是拿自己假设的写法当量具——这个筛子头一次跑就在 Harknett 那条上栽了，
  它写的是「只核到摘要」，我自己手写的「只到摘要」匹配不上，于是被归进了「正文已读」）：
  没写读深的排最前——那一摞里连读没读过都不知道；
  再是「只到摘要」「只核到摘要」「只到二手」「只核到二手」——那里一份全文能改变结论；
  已经「读完了正文」「读了正文的一部分」的只是补编号，不急。
  有一种情况会被反复打报：PMC 建了条目、出版方却没把全文交给 PMC（转换器返回 live:false）。
  这种条目本就不该写 PMC 编号，Folk & Dunn 就是一例，条目里已经写明原因。
- 只有 arXiv 的跳过：PubMed 不收预印本。
已经问过、确认取不到的，记在 `evidence_track_B.md` 的头块注里，别重复问。

总是 exit 0。
"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_B_depth import entries, FOUR

# 读深说法只有 check_B_depth.FOUR 一处，这里只是按「正文」二字把它拆成两档。
_WORDS = FOUR.split(u'|')
DEEP = re.compile(u'|'.join(w for w in _WORDS if u'正文' in w))
THIN = re.compile(u'|'.join(w for w in _WORDS if u'正文' not in w))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PMID = re.compile(u'PMID[ 　]?(\\d{6,9})')
PMC = re.compile(u'PMC(\\d{6,9})')
DOI = re.compile(u'10\\.\\d{4,9}/[^\\s）)\\]]+')
ARXIV = re.compile(u'arXiv[:：]?[ 　]?\\d{4}\\.\\d{4,5}', re.I)


def head(body):
    u"""条目的头一行，去掉加粗和行首的记号，用来在名单里认人。"""
    first = body.split('\n')[0]
    return re.sub(u'[*`]', '', first).lstrip(u'- ').strip()[:70]


def main():
    path = os.path.join(ROOT, 'evidence_track_B.md')
    text = open(path, encoding='utf-8').read()
    want_pmid, want_pmc, thin_pmc, no_depth, bare = [], [], [], [], []
    total = 0
    for ln, body in entries(text):
        total += 1
        has_pmid = bool(PMID.search(body))
        has_pmc = bool(PMC.search(body))
        has_doi = bool(DOI.search(body))
        has_arxiv = bool(ARXIV.search(body))
        if has_arxiv and not (has_pmid or has_doi):
            continue
        if has_doi and not has_pmid:
            want_pmid.append((ln, head(body)))
        if has_pmid and not has_pmc:
            row = (ln, head(body))
            if THIN.search(body):
                thin_pmc.append(row)
            elif DEEP.search(body):
                want_pmc.append(row)
            else:
                no_depth.append(row)
        if not (has_pmid or has_doi or has_arxiv):
            bare.append((ln, head(body)))
    print(u'条目 %d' % total)
    for rows, title in ((want_pmid, u'有 DOI 没 PMID：拿 DOI 去换'),
                        (no_depth, u'有 PMID 没 PMC，读深也没写：最该先问'),
                        (thin_pmc, u'有 PMID 没 PMC，而读深还浅：其次问'),
                        (want_pmc, u'有 PMID 没 PMC，正文已读：只是补编号'),
                        (bare, u'一个标识符都没有')):
        print(u'== %s：%d 条' % (title, len(rows)))
        for ln, h in rows:
            print(u'   行%-5s %s' % (ln, h))
    return 0


if __name__ == '__main__':
    sys.exit(main())
