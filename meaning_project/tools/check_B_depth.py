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
# 12-10 第六十一轮：这把量具原先除四档正式说法外，还认 7 种等价写法：
#   OTHER = "读法：|全文读完|读了 PMC 全文|PMC 全文核对|读 PMC 全文|核全文|读到全文末尾"
# 数是对的，词不齐：14 条写了读深的里只有 5 条用正式说法。
# 那一轮把 B 线那 9 条按它们各自写下的读法改成四档，这里就把等价写法全撐掉，
# 只认四档——以后用别的说法写读深，会被算成"没写"，撞上头块那串声明数而失败。
# 所以 DEPTH 和 FOUR_RE 现在是同一套词，下面的 withd == four 断言盯着这一点：
# 谁日后往 DEPTH 里加一种写法而没加进 FOUR_RE，立刻就会响。审计第 110 条。
DEPTH = re.compile(FOUR)
FOUR_RE = re.compile(FOUR)

# 这份 IDENT 比 count_depth.py 那份窄，是有意的，而且两份干的根本不是一件事：
# count_depth 的 IDENT 判「这个括号算不算一条外部引文」，所以它得认各种写法，
# 12-10 第五十七轮还为此放宽到任何 http(s) 地址；这一份要的是**能跨文件对上的键**
# ——拿它去 guidance/*.md 里搜，看这条 B 线条目的读深能不能在指南那边查到。
# 审计第 105 条把两份不统一记成了漂移风险。第 60 轮去量了一遍：
# 43 条 B 线条目里，没写读深的 29 条**每一条都带 DOI 或 PMID**，
# 没有任何一条要靠 URL 才能在指南里命中。所以统一两份 IDENT 今天一行都改不动，
# 属于为整齐而改，不做。改的是让这个差别自己报警——见下面的 no_ident。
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
    noid = []
    for ln, body in entries(text):
        total += 1
        if DEPTH.search(body):
            withd += 1
            if FOUR_RE.search(body):
                four += 1
            rows.append((ln, "有读深", ""))
            continue
        ids = {m.group(0).strip(" ,") for m in IDENT.finditer(body)}
        if not ids:
            # 一条没写读深、又连一个标识符都没有的条目：这把量具只会把它算进
            # "查不到"，而它可能是在指南里引过的、只是用地址引的。
            # 这正是第 57 轮在 count_depth 上踩过的坑（条目从计数里隐形）。
            # 今天是 0 条，所以这条断言现在不改变任何数；留着是为了以后那一条。
            noid.append((ln, body.split("\n")[0][2:46]))
        hit = any(re.sub(r"^PMID\s*", "", i) in guides for i in ids if i)
        if hit:
            cited += 1
            rows.append((ln, "无读深·指南里有", ""))
        else:
            nowhere += 1
            rows.append((ln, "无读深·查不到", sorted(ids)[:2]))
    return dict(total=total, withd=withd, four=four, cited=cited,
                nowhere=nowhere, nodepth=total - withd, noid=noid), rows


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
    if got["withd"] != got["four"]:
        print(u"DEPTH \u548c FOUR_RE \u5bf9\u4e0d\u4e0a\uff1a"
              u"\u5199\u4e86\u8bfb\u6df1 %d \u6761\uff0c"
              u"\u5176\u4e2d\u56db\u6863\u6b63\u5f0f\u8bf4\u6cd5 %d \u6761"
              % (got["withd"], got["four"]))
        return 1
    if got["noid"]:
        print(u"\u6ca1\u6709\u6807\u8bc6\u7b26\u7684\u6761\u76ee"
              u"\uff08\u91cf\u5177\u67e5\u4e0d\u4e86\u5b83\uff09\uff1a%d \u6761"
              % len(got["noid"]))
        for ln, head in got["noid"]:
            print(u"  L%d %s" % (ln, head))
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
