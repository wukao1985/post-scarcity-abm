#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十四件量具：查已撤回的写法有没有在活文件里复活。

立这件量具的由来（2027-01-01）：
  错名 "Emile"（实为 O'Súilleabháin PS, Kirwan EM 等 10 人，Soc Sci Med
  393:119008，PMID 41619331）在 evidence_base.md 里活了几个月，还扩散到
  idea_pool.md 两处、concepts.md 一处。勘误表第 4 行点名了 concepts.md 和
  idea_pool.md 共 8 行，而勘误分支只改了 evidence_base.md 一个文件。
  同一条目的加粗标题还留着 "causally accelerates"，和它自己改过的正文
  （地区就业率、Bartik 工具变量、not individual job loss）互相排斥。

  之所以能活这么久：**前十三道闸一个都不看这三个文件。**
  check_bare_cites 的注释里写明 "Deliberately NOT evidence_base.md"，
  它只扫五份指南和 evidence_track_B.md。五份指南里 "Emile" 一次没出现过，
  说明闸管住的地方是干净的——没人看的地方才会烂。

扫谁：meaning_project 下的活文件（*.md）和五份指南。
不扫：
  - research_log/**          历史记录，按第 88 条不回头改
  - evidence_base_ERRATA_*   勘误表本身就要逐字记下"原写法"
  - CITATION_AUDIT_*         审计条目同样按设计引用旧写法
加新词条的规矩（照第 183 条的精神）：先证明它在活文件里是 0 命中，再入表；
入表后反向测一次，确认它真能抓到。
"""
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (已撤回的写法, 正确的说法, 撤回的出处)
RETRACTED = [
    ("Emile",
     "O'Súilleabháin PS, Kirwan EM 等 10 人（Soc Sci Med 393:119008，PMID 41619331）",
     "勘误表第 4 行；2027-01-01 清出三个活文件"),
    ("causally accelerates",
     "测的是地区就业率（Bartik 工具变量），不是个人失业；就业率 −10pp → 认知 −0.19 SD",
     "勘误表 Kouchekinia 那一行；2027-01-01 连加粗标题一并改"),
]

# 一行里有这些字样，就是在记录"曾经写错"，不算复活
EXEMPT = re.compile(
    r"原写|更正|勘误|不能再写成|原先写|曾写成|已撤回|记错|上一版|改掉|退掉"
    # 活文件是英文的，所以豁免词也得有英文的一套（2027-01-01 补；只写中文的那一版
    # 会把 concepts、idea_pool 里用英文写的更正说明当成复活，自己误报）
    r"|correct|errat|retract|earlier wording|previous wording|former wording"
    r"|earlier version|no longer|superseded|was removed",
    re.IGNORECASE,
)

SKIP_FILES = ("evidence_base_ERRATA", "CITATION_AUDIT")


def targets():
    out = []
    for name in sorted(os.listdir(BASE)):
        if not name.endswith(".md"):
            continue
        if any(name.startswith(p) for p in SKIP_FILES):
            continue
        out.append(os.path.join(BASE, name))
    gdir = os.path.join(BASE, "guidance")
    if os.path.isdir(gdir):
        for name in sorted(os.listdir(gdir)):
            if name.endswith(".md"):
                out.append(os.path.join(gdir, name))
    return out


def main():
    bad = []
    scanned = 0
    for path in targets():
        scanned += 1
        rel = os.path.relpath(path, BASE)
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                if EXEMPT.search(line):
                    continue
                low = line.lower()
                for term, correct, source in RETRACTED:
                    if term.lower() in low:
                        bad.append((rel, lineno, term, correct, source))

    if bad:
        print("已撤回的写法又出现在活文件里：")
        for rel, lineno, term, correct, source in bad:
            print(f"  {rel}:{lineno}  “{term}”")
            print(f"      应为：{correct}")
            print(f"      撤回于：{source}")
        print()
        print("若这一处是在记录旧写法，在同一行里写明（原写／更正／勘误／上一版……）。")
        return 1

    print(f"已撤回写法：{len(RETRACTED)} 条词条，扫了 {scanned} 个活文件，0 处复活")
    return 0


if __name__ == "__main__":
    sys.exit(main())
