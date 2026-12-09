#!/usr/bin/env python3
"""B 线条目的读深量具：数 evidence_track_B.md 里 Q 小节下的条目，
看多少条写明了读到哪一层，没写的里头有多少条能从指南那边查到，
再和本份头块里自己声明的那串数对一遍。第 40 轮新增。

为什么要有这把量具：第 87 条那串数是一次性脚本数出来的，没法复算，
第 40 轮手数一遍发现差了五条。指南头块的数有 check_header_counts.py 看着，
所以同类错误在指南里出不来；B 线的数当时没有量具，于是出来了。

用法：check_B_depth.py [--file evidence_track_B.md] [--list]
退出码 0 相符，1 不符。
"""
import re, sys, os, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 本项目写读深的说法：四档正式说法，加 B 线里实际用过的几种等价写法
FOUR = r"只到摘要|只核到摘要|读了正文的一部分|读完了正文|只到二手|只核到二手"
OTHER = r"读法：|全文读完|读了 PMC 全文|PMC 全文核对|读 PMC 全文|核全文|读到全文末尾"
DEPTH = re.compile(FOUR + "|" + OTHER)
FOUR_RE = re.compile(FOUR)

IDENT = re.compile(
    r"PMID\s*\d{7,8}|PMC\d{6,9}|arXiv:\d{4}\.\d{4,5}|10\.\d{4,9}/[^\s\)\]，。；]+")

DECL = re.compile(
    r"条目\s*(\d+)\s*条[^0-9]{0,24}?(\d+)\s*条写了读到哪一层[^0-9]{0,8}?(\d+)\s*条没写"
    r"[^0-9]{0,40}?(\d+)\s*条已被某份指南引用[^0-9]{0,24}?(\d+)\s*条项目里查不到")


def entries(text):
    """Q 小节里以 '- ' 开头的条目，每条到下一条或小节末。"""
    lines = text.split("\n")
    heads = [i for i, l in enumerate(lines) if l.startswith("## Q")]
    tail = [i for i, l in enumerate(lines) if l.startswith("## B 线总表")]
    if not heads:
        return []
    end = min(tail) if tail else len(lines)
    heads.append(end)
    out = []
    for k in range(len(heads) - 1):
        a, b = heads[k], heads[k + 1]
        idx = [j for j in range(a, b) if lines[j].startswith("- ")]
        idx.append(b)
        for m in range(len(idx) - 1):
            out.append((idx[m] + 1, "\n".join(lines[idx[m]:idx[m + 1]])))
    return out


# 每条条目要在标注后面写出设计（审计第 95 条）。
# 词是自由的（RCT、三波面板、日记研究……），所以只能核
# "标注后面紧跟着一段非空的词"，不能核它选对了哪个词。
# 标明 ⚪ 不入库的条目除外。
TAGGED = re.compile(u'^- ([\U0001F7E2\U0001F7E1\U0001F534])[ \u3000]*([^\n]*)')
EXEMPT = u'\u26aa'


def design_gaps(text):
    out = []
    for ln, body in entries(text):
        first = body.split('\n')[0]
        if EXEMPT in first:
            continue
        m = TAGGED.match(first)
        if not m:
            out.append((ln, u'\u6ca1\u6709\u6807\u6ce8', first[2:40]))
            continue
        rest = m.group(2)
        k = rest.find('**')
        if k >= 0:
            # 格式是「标注 设计 · **引文**」，设计就是两者之间那段。
            head = rest[:k].strip(u' \u3000\u00b7\u3001\uff0c,')
        else:
            head = re.split(u'[\uff08(\u3001\uff0c\u3002\u00b7]', rest,
                            maxsplit=1)[0].replace('*', '').strip()
        if not head:
            out.append((ln, u'\u6807\u6ce8\u540e\u6ca1\u5199\u8bbe\u8ba1', rest[:40]))
    return out


def guide_text():
    return "\n".join(open(p, encoding="utf-8").read()
                     for p in sorted(glob.glob(os.path.join(ROOT, "guidance", "*_zh.md"))))


def tally(text, guides):
    total = withd = four = cited = nowhere = 0
    rows = []
    for ln, body in entries(text):
        total += 1
        if DEPTH.search(body):
            withd += 1
            if FOUR_RE.search(body):
                four += 1
            rows.append((ln, "有读深", ""))
            continue
        ids = {m.group(0).strip(" ,") for m in IDENT.finditer(body)}
        hit = any(re.sub(r"^PMID\s*", "", i) in guides for i in ids if i)
        if hit:
            cited += 1
            rows.append((ln, "无读深·指南里有", ""))
        else:
            nowhere += 1
            rows.append((ln, "无读深·查不到", sorted(ids)[:2]))
    return dict(total=total, withd=withd, four=four, cited=cited,
                nowhere=nowhere, nodepth=total - withd), rows


def main(argv):
    path = os.path.join(ROOT, "evidence_track_B.md")
    if "--file" in argv:
        path = argv[argv.index("--file") + 1]
    text = open(path, encoding="utf-8").read()
    got, rows = tally(text, guide_text())
    if "--list" in argv:
        for ln, k, extra in rows:
            print(f"  L{ln} {k} {extra if extra else ''}")
    m = DECL.search(text)
    print("算出来：条目 {total}，写了读深 {withd}（其中四档正式说法 {four}），"
          "没写 {nodepth}；没写的里指南里有 {cited}，查不到 {nowhere}".format(**got))
    if not m:
        print("头块里找不到可对的声明句（见本文件开头的说明）")
        return 1
    want = [int(x) for x in m.groups()]
    have = [got["total"], got["withd"], got["nodepth"], got["cited"], got["nowhere"]]
    if want != have:
        print("头块声明：", want)
        print("不符：头块和实际对不上")
        return 1
    gaps = design_gaps(text)
    print(u"\u8bbe\u8ba1\u6807\u6ce8\uff1a%d \u6761\u6ca1\u5199" % len(gaps))
    for ln, why, extra in gaps:
        print(u"  L%d %s\uff1a%s" % (ln, why, extra))
    if gaps:
        return 1
    print("头块声明相符")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
