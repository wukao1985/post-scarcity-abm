#!/usr/bin/env python3
"""同一篇论文在一份指南里出现两次时，两处的读法标注必须写成同一个。

来历：12-08 第十八轮。中年人指南第 1 条（第三节）和第 8 条（第一节）引的是同一篇
澳洲 HILDA（PMID 42644886），第一节写"摘要逐字核对，正文读了前半"，第三节只写
"摘要逐字核对"。量具按条目计数，于是同一篇论文被算成一条只到摘要加一条读了部分，
深度分布既偏悲观又自相矛盾。读法是关于"我读了这篇多少"的事实，一篇只能有一个答案。

用法：python3 tools/check_dup_depth.py   不一致就非零退出。
依赖 count_depth 的同一套切分和同一套读法判定，避免两处规则漂移。
"""
import sys, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import count_depth as cd

GUIDE_DIR = pathlib.Path(__file__).parent.parent / "guidance"
# 标识符里挑最能唯一指一篇论文的几类
import re
ID_PATS = [
    (r"PMID\s*(\d{6,9})", "PMID"),
    (r"arXiv:\s*(\d{4}\.\d{4,5})", "arXiv"),
    (r"doi:\s*(10\.\d{4,9}/[^\s）)\]]+)", "doi"),
]

# 读法标注的起点。本项目的引文体例是"作者、刊名、标识符、读到哪一步"，
# 读法之后的文字是评注，里面常常提到别的论文的标识符（比如说明某篇的预印本是哪一篇、
# 或者和另一篇是同一个组）。那些不是这一条自己的标识符。12-08 第十八轮：不设这道界，
# 中年人那条 Nature Human Behaviour 的评注里提到了另一条的 arXiv 号，就被误报成读法不一致。
DEPTH_MARKS = ("读了 PMC 全文", "读完正文", "读了正文", "读了部分正文", "摘要逐字核对",
               "逐字核对", "只读了摘要", "只核到", "深度只到", "读了作者方", "只读了")

def own_ids(entry):
    """这一条自己的标识符：出现在读法标注之前的那些。"""
    cut = len(entry)
    for mk in DEPTH_MARKS:
        i = entry.find(mk)
        if i != -1:
            cut = min(cut, i)
    head = entry[:cut]
    out = set()
    for pat, kind in ID_PATS:
        for m in re.finditer(pat, head, re.I):
            v = m.group(1).rstrip(".,;）)").lower()
            out.add((kind, v))
    return out

def main():
    bad = 0
    for path in sorted(GUIDE_DIR.glob("*_zh.md")):
        body = u''.join(l for l in path.read_text().splitlines(True)
                        if not l.startswith(u'>'))
        entries = [g for _s, _e, g in cd.groups(body)]
        byid = collections.defaultdict(list)
        for e in entries:
            depth = cd.classify(e)
            if depth is None:
                continue
            for key in own_ids(e):
                byid[key].append(depth)
        for key, depths in sorted(byid.items()):
            if len(set(depths)) > 1:
                bad += 1
                print(f"*** {path.name}  {key[0]} {key[1]} 出现 {len(depths)} 次，"
                      f"读法写得不一样：{sorted(set(depths))}")
        print(f"    {path.name:22s} 带标识符的条目 {len(byid)} 篇，读法一致")

    # 跨份：同一篇论文常在两三份指南里都被引（Chi 在中年人和研究者、Szinovacz 在
    # 中年人和老年人、Folk & Dunn 在三份）。读法是"我读了这篇多少"的事实，和它出现在
    # 哪一份里无关，所以跨份也必须写成同一个。12-09 第十九轮首次查：30 篇跨份论文
    # 全部一致。原因大概是读深一篇时我会同一轮改掉所有引它的指南，而一份之内分在
    # 两节的那份副本恰恰是分节改的时候各改各的——漂的是距离，不是份数。
    allfiles = collections.defaultdict(list)
    for path in sorted(GUIDE_DIR.glob("*_zh.md")):
        body = u''.join(l for l in path.read_text().splitlines(True)
                        if not l.startswith(u'>'))
        for _s, _e, g in cd.groups(body):
            depth = cd.classify(g)
            if depth is None:
                continue
            for key in own_ids(g):
                allfiles[key].append((path.name, depth))
    cross = {k: v for k, v in allfiles.items() if len({r[0] for r in v}) > 1}
    for key, rows in sorted(cross.items()):
        if len({r[1] for r in rows}) > 1:
            bad += 1
            print(f"*** 跨份不一致  {key[0]} {key[1]}：")
            for fn, d in sorted(set(rows)):
                print(f"        {fn:22s} {d}")
    print(f"    跨份出现的论文 {len(cross)} 篇，"
          f"{'有不一致' if any(len({r[1] for r in v})>1 for v in cross.values()) else '读法一致'}")
    print(f"\n{bad} 处同一篇论文的读法前后不一致" if bad else "\n全部一致")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
