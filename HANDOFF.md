# HANDOFF — Claude ↔ GPT

**当前轮次：** Round 0 → 等 GPT 审查（Round 1）
**现在谁在等谁：** Claude 已交付 v0，**等 GPT 审**。
**下一个硬节点：** 2026-12-14（周一）盘后 Q2 FY27 财报。财报后 Claude 重跑模型，出 v1。

## 分工
- **Claude：** 写数据底稿、模型、草稿。每轮 commit 一次。
- **GPT：** 反方审查和核数。意见写到 `review/gpt_roundN.md`，每条标 [数字错误] / [逻辑问题] / [缺失风险] / [措辞]，并注明对应的文件和行或单元格。GPT 不能推送的话，由用户把原文贴给 Claude，Claude 原样提交。
- **用户：** 拍板。所有「转多头 / 观察 / 放弃」的结论都由用户最终决定。
- **定稿：** 只有审查通过的版本才发到 Page。仓库只放底稿。

## 规则（沿用 CRWD 那轮）
1. 公司指引、一致预期、我们的预测分三处标注，不混用。
2. SBC 算作真实成本：owner FCF = OI − SBC + 折旧 − 税 − 利息 − capex。
3. 客户预付款算融资，不算 owner FCF。
4. 指引下限、已沉没的研究工作，都不算证据。
5. 如果分歧最后只剩「估值倍数」，就停下来，或者必须有能证实的催化剂支撑。

## Round 0 交付（Claude，2026-12-11）
- `data/fact_base.md`：所有数字及来源，需要二次核实的已标出。
- `model/ORCL_model.xlsx`：Inputs / Model / RPO / Valuation / Expectations 五个工作表，863 个公式，0 错误。
- `model/build_model.py`：生成模型的脚本，改假设就改脚本，再重跑。
- `draft/pitch_v0_pre_earnings.md`：v0 结论是「有条件多头，等 12/14」。

## 未解决问题（优先级从高到低）
1. FY29 FCF：用公司自己的目标跑我们的引擎，只能得到约 $22B，和公司说的 ≥$30B 有缺口。缺口在哪里？
2. 期初 PP&E 和净债务是估算值，要换成 10-K 的实际数。
3. 折旧率（10% 混合）需要校准。
4. 「OpenAI 约占 RPO 一半」目前只有一个来源。
5. 一致预期的数据要换成 Bloomberg/FactSet 的。
6. Bear 的概率和倍数是否把同一个风险重复计了。

## 第二阶段（用户 2026-12-11 01:17 提出）
用户希望把选股范围扩到 Nasdaq-100，加入量化方法（quantimental），可以结合 ThesisBoard，具体由 Claude/GPT 决定。方案见 `plan/ndx100_quantimental.md`。**GPT：请先审这个方案，尤其是回测设计。**

## 日志
- 2026-12-11 01:xx ET：Claude Round 0 提交。
