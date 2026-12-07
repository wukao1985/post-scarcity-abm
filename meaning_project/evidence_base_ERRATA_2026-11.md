# evidence_base.md 勘误（2026-11-21 起，出处核对；12-07 补充了 Kouchekinia 那一行，并新增 Folk & Dunn 一行）

只列核对后发现与原始来源不符的地方。main 上的 evidence_base.md 未改动；是否合并由 Kao 决定。

| 条目 | evidence_base 原写法 | 核对结果 | 来源 |
|---|---|---|---|
| "Loneliness predicts mortality risk via the erosion of purpose in life" | 作者 "Emile"；*Soc Sci Med* 368 | 作者 O'Súilleabháin PS, Kirwan EM, … McKenna G（10 人）；*Soc Sci Med* 393:119008，2026 年 3 月 | PubMed 41619331，doi:10.1016/j.socscimed.2026.119008 |
| Ranjit et al., "Are We Automating the Joy Out of Work?" | *CHI 2026* | arXiv:2603.14963 摘要页未写会议；CHI 2026 未证实 | arXiv 摘要页 |
| Giuntella, Konig & Stella 2025（guidance 引用处） | "自报在用 AI 的人满意度下滑" | 是职业层面指标（本职业自报使用 AI 的比例），稳健性检验，约 −0.05 SD；作者提醒自报有偏 | PMC12185714 全文 |
| Kouchekinia, Neumark & Bruckner, NBER w35117（guidance 引用处） | "非自愿失业 → 认知衰退，约相当于多老两年"；evidence_base 正文写 "causally accelerates" | 测的是地区就业率（Bartik 工具变量），不是个人失业；就业率 −10pp → 认知 −0.19 SD；"两年"在摘要和 NBER Digest 都找不到。**12-07 读完全文后再加四点**：（1）主回归的观测单位是 3,595 个通勤区—年份格子，因变量是区内平均的个体波间分数变化，不是个人；（2）作者自述即使用了工具变量结果也 "may not be causal"，所以 causally 这词比原文强；（3）"集中在 51–64 岁男性"指的是工具变量只在该组有效（F=31.38），而该组效应反而更小（4.44，即 0.11 SD）；女性组 F=0.04、作者称 "essentially invalid"，65–75 岁组 F=1.16；（4）全样本第一阶段 F=9.36，低于作者自己引的 F≥10 门槛 | NBER 摘要页、NBER Digest 2026-10、NBER WP 35117 PDF 全文（2026 年 4 月版） |

| Folk & Dunn, "AI companionship predicts *subsequent* loneliness (12-month panel)" | "4-wave prospective panel, N>2,000, four English-speaking countries"；"a **bidirectional loop** — loneliness predicts later AI-companion use *and* AI-companion use predicts *higher later* loneliness"；机制写成 "simulated connection meets the immediate craving without building human-relationship skill/habit" | 摘要写的是 two measures 两种量法，两个方向各自只在一种量法下成立：用单题的 emotional isolation，使用 → 之后更孤独；换成更宽更稳定的 social connection 量表，使用对它的预测**不显著**（did not significantly predict decreases in social connection），成立的是反方向（less connected → 后续使用增加）。所以 "bidirectional loop" 少了量法这个条件。摘要写的是 four **Western** countries，不是 English-speaking；没有 4-wave 这个说法（只写 12-month longitudinal）；那句机制摘要里没有，摘要反而明写 "We urge caution... given the exploratory nature of our analyses" | PubMed 41870975，[doi:10.1177/09567976261427747](https://doi.org/10.1177/09567976261427747)，PubMed 摘要逐字核对；PMC13068143 有条目但出版方未给全文，深度只到摘要 |

guidance 五份文件里的对应条目已在 claude/research-2026-11 分支改正。
最后这一行（Folk & Dunn）只写在这份勘误里，**两个勘误分支都没有动**，
以免改变上次请 Kao 过目的那个 diff。是否连它一起改 evidence_base.md，等他定。
