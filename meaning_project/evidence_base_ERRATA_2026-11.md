# evidence_base.md 勘误（2026-11-21 起，出处核对；12-07 补充了 Kouchekinia 那一行，新增 Folk & Dunn、OpenResearch、Jacobs 三行）

只列核对后发现与原始来源不符的地方。main 上的 evidence_base.md 未改动；是否合并由 Kao 决定。

| 条目 | evidence_base 原写法 | 核对结果 | 来源 |
|---|---|---|---|
| "Loneliness predicts mortality risk via the erosion of purpose in life" | 作者 "Emile"；*Soc Sci Med* 368 | 作者 O'Súilleabháin PS, Kirwan EM, … McKenna G（10 人）；*Soc Sci Med* 393:119008，2026 年 3 月 | PubMed 41619331，doi:10.1016/j.socscimed.2026.119008 |
| Ranjit et al., "Are We Automating the Joy Out of Work?" | *CHI 2026* | arXiv:2603.14963 摘要页未写会议；CHI 2026 未证实 | arXiv 摘要页 |
| Giuntella, Konig & Stella 2025（guidance 引用处） | "自报在用 AI 的人满意度下滑" | 是职业层面指标（本职业自报使用 AI 的比例），稳健性检验，约 −0.05 SD；作者提醒自报有偏 | PMC12185714 全文 |
| Kouchekinia, Neumark & Bruckner, NBER w35117（guidance 引用处） | "非自愿失业 → 认知衰退，约相当于多老两年"；evidence_base 正文写 "causally accelerates" | 测的是地区就业率（Bartik 工具变量），不是个人失业；就业率 −10pp → 认知 −0.19 SD；"两年"在摘要和 NBER Digest 都找不到。**12-07 读完全文后再加四点**：（1）主回归的观测单位是 3,595 个通勤区—年份格子，因变量是区内平均的个体波间分数变化，不是个人；（2）作者自述即使用了工具变量结果也 "may not be causal"，所以 causally 这词比原文强；（3）"集中在 51–64 岁男性"指的是工具变量只在该组有效（F=31.38），而该组效应反而更小（4.44，即 0.11 SD）；女性组 F=0.04、作者称 "essentially invalid"，65–75 岁组 F=1.16；（4）全样本第一阶段 F=9.36，低于作者自己引的 F≥10 门槛 | NBER 摘要页、NBER Digest 2026-10、NBER WP 35117 PDF 全文（2026 年 4 月版） |

| Folk & Dunn, "AI companionship predicts *subsequent* loneliness (12-month panel)" | "4-wave prospective panel, N>2,000, four English-speaking countries"；"a **bidirectional loop** — loneliness predicts later AI-companion use *and* AI-companion use predicts *higher later* loneliness"；机制写成 "simulated connection meets the immediate craving without building human-relationship skill/habit" | 摘要写的是 two measures 两种量法，两个方向各自只在一种量法下成立：用单题的 emotional isolation，使用 → 之后更孤独；换成更宽更稳定的 social connection 量表，使用对它的预测**不显著**（did not significantly predict decreases in social connection），成立的是反方向（less connected → 后续使用增加）。所以 "bidirectional loop" 少了量法这个条件。摘要写的是 four **Western** countries，不是 English-speaking；没有 4-wave 这个说法（只写 12-month longitudinal）；那句机制摘要里没有，摘要反而明写 "We urge caution... given the exploratory nature of our analyses" | PubMed 41870975，[doi:10.1177/09567976261427747](https://doi.org/10.1177/09567976261427747)，PubMed 摘要逐字核对；PMC13068143 有条目但出版方未给全文，深度只到摘要 |

| OpenResearch／Altman 美国保障收入试验（$1k/mo、3 年）| “stress & mental distress improved in **year 1** but **faded by year 2**”；消退的归因写的是“第一年与疫情救助重叠、通胀磨掉了固定的 1,000 美元”；劳动供给写的是 “slight drop in work hours”；标注 VERIFIED 2026-05（多个二手来源）| 第一年改善、第二年消退，对得上。但**消退的归因不是作者的说法**：健康那篇正文里作者列的候选解释是消费／负债／储蓄的动态、把钱分给别人的压力、以及对转移支付即将结束的预期，没有疫情救助和通胀这两条。另外 “slight drop in work hours” 偏轻：就业那篇的主结果是**劳动参与降 4.2 个百分点**（SE 1.7，FDR q=0.030），每周工时降 1.3（SE 0.6），本人加伴侣降 2.1（SE 0.8）。还有一处可以补：就业那篇已于 2026 年发表在 *QJE* 141(4):2675–2734（doi:10.1093/qje/qjag042），条目里只写到工作论文阶段| 就业篇作者站点 PDF（封面逐字读到结论连表 I 至 VI）；健康篇 NBER w32711 PDF（封面逐字读到 7.1 节开头）|

| Jacobs, “What is Work For?”（evidence_base 与 concepts.md 两处）| “the **intrinsically-motivated disproportionately refuse a basic income at *any* substitution level**”；版本写的是 v1、submitted 29 Oct 2026；标注 VERIFIED 2026-W44（arXiv 摘要与元数据，full PDF pending）| “disproportionately refuse” 站得住（120% 还不走：内在型 23% vs 交易型 14%，差 9.14 个百分点，SE 1.27，z=7.00，p<0.01），但 “at any substitution level” 只对那 23% 成立，对内在型整体不成立——内在型里接受报价的人，保留工资中位数是现薪的 80%（交易型 70%），多数人在某个价位会走。另外现在是 v2（2026-11-10）| arXiv PDF，约 12 万字符里逐字读了前 7.98 万（摘要、第 1 至 4 节连表 1 至 3、第 5 节到 holdout 分析）；附录未读 |

guidance 五份文件里的对应条目已在 claude/research-2026-11 分支改正。
最后三行（Folk & Dunn、OpenResearch、Jacobs）只写在这份勘误里，**两个勘误分支都没有动**，
以免改变上次请 Kao 过目的那个 diff。是否连它们一起改 evidence_base.md，等他定。
