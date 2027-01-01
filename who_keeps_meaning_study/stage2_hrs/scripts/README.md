# Stage-2 HRS 分析脚本（在 Kao 本机跑）

预注册见 `../PREREGISTRATION_DRAFT.md`。这三个脚本是"冻结前待办"第 4 条：
**写分析脚本骨架（只读 codebook 结构，不读结局）**。2027-01-01 写，用合成数据试跑过。

## 为什么要在你本机跑

HRS 的 Conditions of Use 写着 "Not to transfer HRS Public Release data to any third
party other than staff or students"，还写着账号 "for your use only"。云端工作目录和
仓库都不是你的机器，所以**数据一行都不上来**：脚本在你本机读，只往外打印汇总结果。
它不写任何逐行输出。

## 装什么

只要 `pandas`、`numpy`、`pyyaml`。**不用 statsmodels，也不用 scipy**——聚类稳健标准误和
自举都在 `hrsfit.py` 里直接写了，这样你机器上少装两个包，也少两处版本问题。

## 三步

### 1. 填映射

```
cp columns.template.yaml columns.yaml        # 然后对着官方 codebook 填
```

`columns.template.yaml` 里**一个 RAND 变量名都没有预填**。这是故意的：预注册里"题项名、
取值和波次待拿到 codebook 后逐一核对"那句还没销掉，而这个环境联系不了 HRS，凭印象写
变量名正是本项目明令禁的事。填之前先跑一次，它会把缺的项逐条点名：

```
python3 -I analyze_hrs_stage2.py --map columns.yaml      # 没填全会列出缺哪些，退出码 2
```

最要紧的两项：`scales.pil.reverse`（Ryff 7 题里哪几题反向，codebook 里查；
确认无反向题就填 `[]` 并注明），以及两套取值编码 `employment_codes`、`retire_volition_codes`。

### 2. 只数人数（冻结前就做这一步）

```
python3 -I analyze_hrs_stage2.py --map columns.yaml > counts.json
```

默认模式**只打印人数，拒绝打印任何结局估计**，对应预注册那句"冻结前只看 codebook 和转换
人数，不看任何结局分布"。输出里有各暴露组转换人数、分波段人数、退休自评缺失比例、调节项
各格人数、以及按 MDE 估的功效和降级触发情况；还有输入文件和映射文件各自的 SHA-256，
冻结标签就记这两个。

把 `counts.json` 发回来，我按它定 H2 的等效界、确认降级规则，然后冻结。

### 3. 冻结之后再看结局

```
python3 -I analyze_hrs_stage2.py --map columns.yaml --unblind > results.json
```

H1 至 H7、INV-wide 稳健性、四个次结局、H3 中介（自举 2000 次，种子 20261116）、
H4–H6 的 Holm 校正、安慰剂检验、2006–2014 与 2016 起分段、剔除 COVID 波次，都在里面。

## 自检

```
python3 -I analyze_hrs_stage2.py --selftest
```

用 `make_synthetic_hrs.py` 造一份**假数据**（里面没有任何 HRS 内容），跑完整条流水线，
看能不能把写进去的真值捞回来。2027-01-01 这次：真值 β_INV=−0.35 捞回 −0.388，
β_VOL 真值 0 捞回 +0.015，间接效应真值 −0.20 捞回 −0.123，安慰剂 +0.045（应 ≈0）。
**间接效应偏小是意料之中的**：合成数据里中介是用带噪声的条目分算的，经典的衰减，
所以那个点估计别当精确值读。

估计量另外单独验过：一人一簇时聚类 SE 退化成 HC1；户内强相关时，忽略聚类会把 SE
低估约 60%，一个真值为零的系数会显示成 4.2 个标准误。

## 合成数据试跑时冒出来的两件事，真数据到了要在"只数人数"那一步看

1. **退休自评那道题缺失极多。** 合成数据里缺失 94%，和预注册记的"每波只有 128–807 个
   有效回答、Voss 等最后只用上全样本 8%"同量级。所以 INV 主口径会很小——真数据上先看
   `by_exposure.INV` 和 `retvol_missing_share` 再决定 H1 是不是要按降级规则转探索性。
2. **INV-wide 可能比 INV 大一个量级。** 合成数据里 1186 对 163。合成数据的计划退休年龄
   是随机生成的，所以这个倍数本身是假的；但它提醒一件真事：宽口径如果大太多，它量的
   就不是同一件事了。真数据上两个口径的人数一起看，差得太离谱就在冻结版里写清楚宽口径
   只作稳健性、不作主口径。

## 文件

- `columns.template.yaml` — 栏位映射模板，待填
- `analyze_hrs_stage2.py` — 主脚本（只数人数 / `--unblind` / `--selftest`）
- `hrsfit.py` — OLS、聚类稳健 SE、Holm、自举（pandas+numpy）
- `make_synthetic_hrs.py` — 假数据生成器，只为试跑
