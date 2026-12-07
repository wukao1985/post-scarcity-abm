# evidence_base.md 勘误（2026-11-21 起，出处核对；12-07 补充了 Kouchekinia 那一行）

只列核对后发现与原始来源不符的地方。main 上的 evidence_base.md 未改动；是否合并由 Kao 决定。

| 条目 | evidence_base 原写法 | 核对结果 | 来源 |
|---|---|---|---|
| "Loneliness predicts mortality risk via the erosion of purpose in life" | 作者 "Emile"；*Soc Sci Med* 368 | 作者 O'Súilleabháin PS, Kirwan EM, … McKenna G（10 人）；*Soc Sci Med* 393:119008，2026 年 3 月 | PubMed 41619331，doi:10.1016/j.socscimed.2026.119008 |
| Ranjit et al., "Are We Automating the Joy Out of Work?" | *CHI 2026* | arXiv:2603.14963 摘要页未写会议；CHI 2026 未证实 | arXiv 摘要页 |
| Giuntella, Konig & Stella 2025（guidance 引用处） | "自报在用 AI 的人满意度下滑" | 是职业层面指标（本职业自报使用 AI 的比例），稳健性检验，约 −0.05 SD；作者提醒自报有偏 | PMC12185714 全文 |
| Kouchekinia, Neumark & Bruckner, NBER w35117（guidance 引用处） | "非自愿失业 → 认知衰退，约相当于多老两年"；evidence_base 正文写 "causally accelerates" | 测的是地区就业率（Bartik 工具变量），不是个人失业；就业率 −10pp → 认知 −0.19 SD；"两年"在摘要和 NBER Digest 都找不到。**12-07 读完全文后再加四点**：（1）主回归的观测单位是 3,595 个通勤区—年份格子，因变量是区内平均的个体波间分数变化，不是个人；（2）作者自述即使用了工具变量结果也 "may not be causal"，所以 causally 这词比原文强；（3）"集中在 51–64 岁男性"指的是工具变量只在该组有效（F=31.38），而该组效应反而更小（4.44，即 0.11 SD）；女性组 F=0.04、作者称 "essentially invalid"，65–75 岁组 F=1.16；（4）全样本第一阶段 F=9.36，低于作者自己引的 F≥10 门槛 | NBER 摘要页、NBER Digest 2026-10、NBER WP 35117 PDF 全文（2026 年 4 月版） |

guidance 五份文件里的对应条目已在 claude/research-2026-11 分支改正。
