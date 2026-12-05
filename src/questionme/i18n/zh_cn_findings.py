"""Chinese versions of the topic packs' finding patterns (see :mod:`questionme.i18n.findings`).

Keyed by the English ``[finding] pattern`` exactly as the check's TOML gives it, so a change
to the English wording leaves its translation unused until it is written again
(``tests/i18n/test_findings.py`` fails). Each translation keeps the same ``{fact}``
placeholders, and the house terms of ``zh_cn.py`` apply. A comment names each check.
"""

from __future__ import annotations

FINDINGS: dict[str, str] = {
    # FIN-CR-001
    (
        "{key_assumptions_sourced} of {key_assumptions} assumptions that would flip the "
        "conclusion are backed by a source, test or measurement; the tools could not verify "
        "the rest (listed in the evidence)."
    ): (
        "会推翻结论的 {key_assumptions} 个假设中，有 {key_assumptions_sourced} 个有来源、测试或"
        "测量支持；其余的工具无法核实（列在证据中）。"
    ),
    # FIN-CR-002
    (
        "{boundary_cases_tested} of {boundary_cases_identified} boundary cases are covered by "
        "a test or recorded run; sandbox results for the others are in the evidence."
    ): (
        "已识别的 {boundary_cases_identified} 个边界情况中，有 {boundary_cases_tested} 个有测试"
        "或运行记录覆盖；其余情况的沙箱结果在证据中。"
    ),
    # FIN-CR-003
    (
        "{claims_contradicted} of {claims_checked} checked claims say something their own "
        "cited evidence does not show (each listed with what the evidence says)."
    ): (
        "核查的 {claims_checked} 条主张中，有 {claims_contradicted} 条的说法与其引用的证据不符"
        "（每条都列出了证据实际说的内容）。"
    ),
    # FIN-CR-004
    (
        "The decision is compared with {alternatives_considered} alternatives. Outside-view "
        "base rate checked: {reference_class_checked}."
    ): (
        "这个决定与 {alternatives_considered} 个备选方案做了比较。是否核查了外部视角的基础比率"
        "：{reference_class_checked}。"
    ),
    # FIN-CR-005
    (
        "{intent_mismatches} of {intent_statements_compared} documented behaviours do not "
        "match what the target is observed doing (each listed with both sides)."
    ): (
        "对比的 {intent_statements_compared} 项文档描述的行为中，有 {intent_mismatches} 项与观"
        "察到的实际行为不符（每项都列出了两边）。"
    ),
    # FIN-CR-006
    (
        "Written invalidation condition found: {has_invalidation_condition}. Time frame found: "
        "{has_time_frame}."
    ): (
        "是否找到书面的失效条件：{has_invalidation_condition}。是否找到时间范围：{has_time_frame}。"
    ),
    # FIN-CR-007
    (
        "The thesis needs {required_conditions} conditions to hold together and states no "
        "probability for the whole chain."
    ): ("这个论点需要 {required_conditions} 个条件同时成立，却没有给出整条链成立的概率。"),
    # FIN-PS-001
    (
        "The result was selected from {hypotheses_tested} tests with no multiple-testing "
        "correction; Holm and Benjamini-Hochberg adjusted p-values are in the evidence."
    ): (
        "这个结果是从 {hypotheses_tested} 次检验中挑出来的，没有做多重检验校正；Holm 和 "
        "Benjamini-Hochberg 校正后的 p 值在证据中。"
    ),
    # FIN-PS-002
    (
        "The rate rests on {n_outcomes} resolved outcomes. Its 95% Wilson interval includes "
        "breakeven: {interval_includes_breakeven}."
    ): (
        "这个比率只基于 {n_outcomes} 个已有结果的样本。其 95% Wilson 区间是否包含盈亏平衡点："
        "{interval_includes_breakeven}。"
    ),
    # FIN-PS-003
    (
        "Outcomes span {horizon_bars} bars but are sampled every {step_bars}, and the "
        "statistics treat them as independent; Newey-West and block-bootstrap results are in "
        "the evidence."
    ): (
        "每个结果跨越 {horizon_bars} 根 K 线，却每 {step_bars} 根就采样一次，而统计把它们当作相"
        "互独立；Newey-West 和分块自助法的结果在证据中。"
    ),
    # FIN-PS-004
    (
        "The reported figure is the best of {variants_tried} variants with no selection "
        "adjustment; the deflated Sharpe ratio is in the evidence."
    ): (
        "报告的数字是 {variants_tried} 个变体中最好的一个，没有做选择偏差调整；紧缩夏普比率（"
        "deflated Sharpe ratio）在证据中。"
    ),
    # FIN-PS-005
    (
        "The figure assumes normal returns, but the returns show excess kurtosis "
        "{excess_kurtosis} and skew {skewness}; the historical tail frequency is in the "
        "evidence."
    ): (
        "这个数字假设收益服从正态分布，但收益的超额峰度为 {excess_kurtosis}、偏度为 {skewness}"
        "；历史尾部发生频率在证据中。"
    ),
    # FIN-PS-006
    (
        "{resolved_forecasts} probability calls have resolved and were never scored; a Brier "
        "score and calibration table are in the evidence."
    ): ("已有 {resolved_forecasts} 个概率判断有了结果，却从未评分；Brier 分数和校准表在证据中。"),
    # FIN-PS-007
    (
        "The claim is conditional and states no base rate; the base rate and the lift from the "
        "same data are in the evidence."
    ): ("这个说法是有条件的，却没有给出基础比率；同一数据的基础比率和提升幅度在证据中。"),
    # FIN-PS-008
    (
        "Size comes from the point estimate of edge, while the edge's 95% interval reaches "
        "{edge_lower_bound}."
    ): ("仓位规模按优势的点估计来定，而优势的 95% 区间下限低至 {edge_lower_bound}。"),
    # FIN-PS-009
    (
        "The average is {mean_value} but the median is {median_value}, and the largest single "
        "result is {top_share_of_total} of the total; only the average is shown."
    ): (
        "平均值是 {mean_value}，但中位数是 {median_value}，最大的单个结果占总数的 "
        "{top_share_of_total}；却只展示了平均值。"
    ),
    # FIN-PS-010
    (
        "The chart draws the effect at {lie_factor} times its size in the data. Same result "
        "over the full history: {window_matches_full_history}."
    ): (
        "图表把效应画成了数据中实际大小的 {lie_factor} 倍。用全部历史数据是否得到同样结果："
        "{window_matches_full_history}。"
    ),
    # FIN-PS-011
    (
        "The pooled result points the other way from {subgroups_reversed} of "
        "{subgroups_checked} subgroups, because the two sides are spread differently across "
        "those groups (table in the evidence)."
    ): (
        "合并后的结果与 {subgroups_checked} 个子组中 {subgroups_reversed} 个子组的方向相反，因"
        "为两边在这些组中的分布不同（表格在证据中）。"
    ),
    # FIN-PS-012
    (
        "The regression is in levels with R-squared {r_squared}, but its residuals fail a "
        "cointegration test (p = {residual_adf_pvalue}), so nothing shows the series are tied "
        "together."
    ): (
        "这个回归用的是水平值，R² 为 {r_squared}，但其残差未通过协整检验（p = "
        "{residual_adf_pvalue}），所以没有证据表明这些序列是联动的。"
    ),
    # FIN-PS-013
    (
        "Recent-window cointegration p-value: {coint_pvalue_recent}. Half-life of reversion "
        "(trading days): {half_life_days}; holding limit (trading days): {max_holding_days}."
    ): (
        "最近窗口的协整检验 p 值：{coint_pvalue_recent}。均值回归的半衰期（交易日）："
        "{half_life_days}；持有上限（交易日）：{max_holding_days}。"
    ),
    # FIN-PS-014
    (
        "Volatility clusters in this series (ARCH test p = {arch_lm_pvalue}) and recent "
        "volatility is {recent_to_longrun_vol} times the fixed long-run figure the target uses."
    ): (
        "这个序列存在波动率聚集（ARCH 检验 p = {arch_lm_pvalue}），而近期波动率是评审对象所用的"
        "固定长期数值的 {recent_to_longrun_vol} 倍。"
    ),
    # FIN-PS-015
    (
        "The t-statistic falls from {naive_tstat} to {robust_tstat} once errors allow for the "
        "autocorrelation or uneven variance the residual tests find (Ljung-Box p = "
        "{ljung_box_pvalue}, Breusch-Pagan p = {breusch_pagan_pvalue})."
    ): (
        "考虑到残差检验发现的自相关或异方差后，t 统计量从 {naive_tstat} 降到 {robust_tstat}（"
        "Ljung-Box p = {ljung_box_pvalue}，Breusch-Pagan p = {breusch_pagan_pvalue}）。"
    ),
    # FIN-PS-016
    (
        "The model fits {predictors} parameters on {events} events, under ten events per "
        "parameter, and its accuracy is reported only on the fitting data."
    ): (
        "这个模型用 {events} 个事件拟合了 {predictors} 个参数，每个参数不到 10 个事件，而且准确"
        "率只在拟合数据上报告。"
    ),
    # FIN-PS-017
    (
        "The prior supplies {prior_share_of_posterior} of the posterior's weight, the decision "
        "reverses under a weak prior, and the prior's origin is not recorded."
    ): (
        "先验提供了后验 {prior_share_of_posterior} 的权重；换成弱先验后决定会反转，而先验的来源"
        "没有记录。"
    ),
    # FIN-PS-018
    (
        "The effect is significant (p = {p_value}) but its size, {effect_per_trade} per trade, "
        "does not exceed the {cost_per_trade} round-trip cost."
    ): (
        "这个效应是显著的（p = {p_value}），但其大小为每笔交易 {effect_per_trade}，没有超过 "
        "{cost_per_trade} 的往返成本。"
    ),
    # FIN-PS-019
    (
        "Fewest exits from any state in the data: {min_transitions_observed}. Widest 95% "
        "interval on a transition probability: {transition_ci_width}."
    ): (
        "数据中离开任一状态的最少次数：{min_transitions_observed}。转移概率最宽的 95% 区间："
        "{transition_ci_width}。"
    ),
    # FIN-PS-020
    (
        "Only VaR is shown; the average loss on days beyond it is {es_to_var_ratio} times the "
        "VaR figure."
    ): ("只展示了 VaR；超出 VaR 的那些天的平均亏损是 VaR 数值的 {es_to_var_ratio} 倍。"),
    # FIN-PS-021
    (
        "The loss exceeded VaR {exceedances} times against {expected_exceedances} expected "
        "(Kupiec p = {kupiec_pvalue})."
    ): (
        "亏损超过 VaR 的次数为 {exceedances}，而预期次数为 {expected_exceedances}（Kupiec p = "
        "{kupiec_pvalue}）。"
    ),
    # FIN-PS-022
    (
        "Average correlation is {full_sample_corr} over the full sample but {stress_corr} on "
        "the market's worst 5% of days."
    ): ("全样本的平均相关性为 {full_sample_corr}，但在市场最差的 5% 交易日里为 {stress_corr}。"),
    # FIN-PS-023
    (
        "Observations beyond the tail estimate: {tail_observations}. Upper end of its "
        "bootstrap interval over the point estimate: {tail_estimate_ci_ratio}."
    ): (
        "超出尾部估计的观测数：{tail_observations}。自助法区间上限与点估计之比："
        "{tail_estimate_ci_ratio}。"
    ),
    # FIN-PS-024
    (
        "Expected value per bet at this size: {expected_value}. Expected log growth per bet: "
        "{expected_log_growth}. An outcome wipes out capital: {wipes_out_capital}. Chance of "
        "breaching the loss limit within a year: {prob_breach_loss_limit}."
    ): (
        "按这个规模，每次下注的期望值：{expected_value}。每次下注的期望对数增长："
        "{expected_log_growth}。是否存在会亏光本金的结果：{wipes_out_capital}。一年内突破亏损上"
        "限的概率：{prob_breach_loss_limit}。"
    ),
    # FIN-PS-025
    (
        "Size increases after losses, and following the rule through the longest losing streak "
        "seen plus two more losses would need {max_loss_streak_cost} of equity."
    ): (
        "亏损后会加大仓位；按这个规则走完已出现过的最长连亏再加两次亏损，需要 "
        "{max_loss_streak_cost} 的资金。"
    ),
    # FIN-AI-001
    (
        "Model outputs traced: {model_outputs_traced}. Used without verification: "
        "{unverified_outputs_used}, each with what it feeds."
    ): (
        "追踪的模型输出：{model_outputs_traced}。未经核实就使用的：{unverified_outputs_used}，"
        "每项都列出了它影响什么。"
    ),
    # FIN-AI-002
    (
        "Untrusted text paths: {untrusted_text_paths}. Paths reaching tools or actions "
        "unguarded: {paths_reaching_actions_unguarded}, each with the tools exposed and the "
        "planted-instruction result."
    ): (
        "不可信文本的路径：{untrusted_text_paths}。没有防护就能到达工具或操作的路径："
        "{paths_reaching_actions_unguarded}，每条都列出了暴露的工具和植入指令测试的结果。"
    ),
    # FIN-AI-003
    (
        "Evaluation items: {eval_items}. Leaked through prompts, tuning data, retrieval or the "
        "public web: {eval_items_leaked}; the score on the clean subset is reported beside the "
        "full score."
    ): (
        "评测题目：{eval_items}。通过提示词、调优数据、检索或公开网络泄露的："
        "{eval_items_leaked}；干净子集上的分数与完整分数并列报告。"
    ),
    # FIN-AI-004
    (
        "Model references: {model_references}. Using a moving alias: "
        "{unpinned_model_references}. Prompt changes not recorded on outputs: "
        "{unversioned_prompt_changes}."
    ): (
        "模型引用：{model_references}。使用会变动的别名的：{unpinned_model_references}。没有记"
        "录在输出上的提示词改动：{unversioned_prompt_changes}。"
    ),
    # FIN-AI-005
    (
        "Self-tuning loops: {self_tuning_loops}. Judged on held-out data: "
        "{loops_judged_on_held_out_data}."
    ): (
        "自我调优的循环：{self_tuning_loops}。在留出数据上评判的：{loops_judged_on_held_out_data}。"
    ),
    # FIN-AI-006
    (
        "Judge decisions acted on: {judge_decisions_used}. Judge verdicts compared with a "
        "person's label: {judge_items_checked_by_people}."
    ): (
        "据以行动的评判模型决定：{judge_decisions_used}。与人工标注比对过的评判结果："
        "{judge_items_checked_by_people}。"
    ),
    # FIN-AI-007
    (
        "Decisions from one sample: {single_sample_decisions}. Decisions that change on a "
        "re-run: {measured_disagreement_rate} of inputs."
    ): (
        "只靠一次采样做出的决定：{single_sample_decisions}。重新运行后会改变的决定：占输入的 "
        "{measured_disagreement_rate}。"
    ),
    # FIN-AI-008
    (
        "Structured output sites: {structured_output_sites}. Without validation: "
        "{sites_without_schema_validation}."
    ): (
        "结构化输出的位置：{structured_output_sites}。没有校验的："
        "{sites_without_schema_validation}。"
    ),
    # FIN-AI-009
    (
        "Repeated model call sites: {model_loops}. Without an iteration, token or spend cap: "
        "{loops_without_cap}."
    ): (
        "重复调用模型的位置：{model_loops}。没有迭代次数、token 或花费上限的：{loops_without_cap}。"
    ),
    # FIN-AI-010
    (
        "Time-sensitive prompts: {time_sensitive_queries}. Without a dated source: "
        "{queries_without_dated_source}."
    ): (
        "对时间敏感的提示词：{time_sensitive_queries}。没有带日期来源的："
        "{queries_without_dated_source}。"
    ),
    # FIN-AI-011
    (
        "Citations checked: {citations_checked}. Unsupported or missing sources: "
        "{unsupported_citations}, each with the claim."
    ): (
        "核查的引用：{citations_checked}。来源不支持或缺失的：{unsupported_citations}，每条都列"
        "出了对应的主张。"
    ),
    # FIN-AI-012
    (
        "Decision points using stated confidence: {stated_confidences_used}. Outcomes scored: "
        "{n}. Calibration error: {expected_calibration_error}."
    ): (
        "使用模型自述置信度的决策点：{stated_confidences_used}。已评分的结果：{n}。校准误差："
        "{expected_calibration_error}。"
    ),
    # FIN-AI-013
    (
        "Model reviews acted on: {model_reviews_used}. Prompt states the author's view: "
        "{review_prompt_states_author_view}. Re-run with the view removed or reversed: "
        "{tested_with_view_reversed}."
    ): (
        "据以行动的模型评审：{model_reviews_used}。提示词是否表明了作者的观点："
        "{review_prompt_states_author_view}。去掉或反转观点后是否重新运行过："
        "{tested_with_view_reversed}。"
    ),
    # FIN-BT-001
    (
        "Of {inputs_checked} inputs, {inputs_available_after_decision} became available after "
        "the decisions that used them and {inputs_without_availability_time} have no "
        "availability time; the rerun with availability-shifted inputs is in the evidence."
    ): (
        "在 {inputs_checked} 个输入中，有 {inputs_available_after_decision} 个在使用它们的决策"
        "之后才可获得，有 {inputs_without_availability_time} 个没有可获得时间；按可获得时间平移"
        "输入后重新运行的结果在证据中。"
    ),
    # FIN-BT-002
    (
        "The universe is point-in-time: {universe_point_in_time}. Later-delisted names "
        "included: {delisted_included}."
    ): (
        "股票池是否按时点构建：{universe_point_in_time}。是否包含后来退市的股票："
        "{delisted_included}。"
    ),
    # FIN-BT-003
    (
        "{model_priced_fill_share} of simulated fills use model prices, mixed into the "
        "headline result; results on quote-priced fills only and the model-to-quote gap are in "
        "the evidence."
    ): (
        "模拟成交中有 {model_priced_fill_share} 使用模型价格，并混入了主要结果；只用报价成交的"
        "结果，以及模型价与报价的差距，在证据中。"
    ),
    # FIN-BT-004
    (
        "{rule_versions_in_period} rule versions produced these results, reported as one "
        "record; the split by version is in the evidence."
    ): (
        "这些结果由 {rule_versions_in_period} 个规则版本产生，却作为一份记录报告；按版本拆分的"
        "结果在证据中。"
    ),
    # FIN-BT-005
    (
        "Costs modelled: {costs_modelled}. Real fills available: {real_fills_available}. "
        "Checked against them: {cost_model_checked_against_fills}. Results under realised "
        "costs are in the evidence where fills exist."
    ): (
        "是否建模了成本：{costs_modelled}。是否有实际成交记录：{real_fills_available}。是否与实"
        "际成交核对过：{cost_model_checked_against_fills}。有成交记录的地方，按实际成本计算的结"
        "果在证据中。"
    ),
    # FIN-BT-006
    (
        "Parameters were tuned. Untouched test period: {untouched_test_period}. Embargo "
        "{embargo_bars} bars against a {label_horizon_bars}-bar label window. The overfitting "
        "estimate is in the evidence."
    ): (
        "参数经过了调优。是否有未动用的测试期：{untouched_test_period}。隔离期（embargo）为 "
        "{embargo_bars} 根 K 线，而标签窗口为 {label_horizon_bars} 根 K 线。过拟合估计在证据中"
        "。"
    ),
    # FIN-BT-007
    (
        "Price-level rules run on back-adjusted prices; the names and dates that change on "
        "unadjusted prices are in the evidence."
    ): ("价格水平规则运行在后复权价格上；改用未复权价格后会变化的股票和日期在证据中。"),
    # FIN-BT-008
    (
        "No matched baseline was found; the strategy's rank within simulated random entries "
        "with the same constraints is in the evidence."
    ): ("没有找到条件匹配的基准；策略在同样约束下的模拟随机入场中的排名在证据中。"),
    # FIN-BT-009
    (
        "After regressing on public factor returns, the intercept's t-statistic is "
        "{alpha_t_stat}; the loadings are in the evidence."
    ): ("对公开因子收益做回归后，截距的 t 统计量为 {alpha_t_stat}；因子载荷在证据中。"),
    # FIN-BT-010
    (
        "The strategy is short a tail, its returns are presented as edge, and its record has "
        "no stress episode; a replay through a historical stress window is in the evidence."
    ): (
        "这个策略在做空尾部风险，其收益却被当作优势展示，而它的记录中没有经历过压力时期；在一段"
        "历史压力窗口中的回放结果在证据中。"
    ),
    # FIN-BT-011
    "Signals read the bar's close and fills are priced on the same bar.": (
        "信号读取的是这根 K 线的收盘价，而成交也按同一根 K 线定价。"
    ),
    # FIN-BT-012
    (
        "Strategy returns are on a {strategy_return_basis} basis and the benchmark on a "
        "{benchmark_return_basis} basis."
    ): (
        "策略收益按 {strategy_return_basis} 口径计算，而基准按 {benchmark_return_basis} 口径计算。"
    ),
    # FIN-BT-013
    "Short stock positions are held and no borrowing fee, availability or recall is modelled.": (
        "持有股票空头，却没有对融券费用、可借性或券被召回建模。"
    ),
    # FIN-DV-001
    (
        "At today's price the holder of this short call is better off exercising just before "
        "the ex-dividend date than holding: the dividend is larger than the time value the "
        "call keeps after the stock goes ex, so early assignment is likely. The call's value "
        "after ex, its intrinsic value before ex and the dividend are in the evidence."
    ): (
        "按今天的价格，这份卖出看涨期权的持有方在除息日前行权比继续持有更划算：股息大于股票除息"
        "后期权剩余的时间价值，所以很可能被提前指派。期权除息后的价值、除息前的内在价值和股息在"
        "证据中。"
    ),
    # FIN-DV-002
    (
        "A short option is open on expiration day {distance_in_expected_moves} expected moves "
        "from its strike. Holders can decide to exercise until the cut-off after the close, so "
        "assignment cannot be known at the close."
    ): (
        "到期日当天还有一份卖出的期权未平仓，距离行权价 {distance_in_expected_moves} 个预期波动"
        "幅度。持有方在收盘后的截止时间前都可以决定行权，所以收盘时无法知道是否会被指派。"
    ),
    # FIN-DV-003
    (
        "This position is long premium through a scheduled event, and its expected P/L keeps "
        "today's implied volatility; the move needed to break even after the volatility drop "
        "is in the evidence."
    ): (
        "这个仓位在一个预定事件前后持有多头权利金，而其预期盈亏沿用了今天的隐含波动率；波动率回"
        "落后保本所需的价格变动在证据中。"
    ),
    # FIN-DV-004
    (
        "The holding period includes {non_trading_days_in_hold} non-trading days, and pricing "
        "and projection use different or unstated time conventions; the repriced decay under "
        "each convention is in the evidence."
    ): (
        "持有期包含 {non_trading_days_in_hold} 个非交易日，而定价与预测使用的时间惯例不同或未说"
        "明；按每种惯例重新计算的时间损耗在证据中。"
    ),
    # FIN-DV-005
    (
        "A European formula ({model_used}) prices an American contract where early exercise "
        "has value; the binomial American price and the gap are in the evidence."
    ): (
        "一个欧式公式（{model_used}）被用来给提前行权有价值的美式合约定价；二叉树美式价格及两者"
        "的差距在证据中。"
    ),
    # FIN-DV-006
    (
        "The probability shown comes from option prices (a risk-neutral measure) and is used "
        "as a real-world forecast."
    ): ("显示的概率来自期权价格（风险中性测度），却被当作真实世界的预测使用。"),
    # FIN-DV-007
    (
        "The position is short gamma with {days_to_expiry} days to expiry; the price by date "
        "P/L grid is in the evidence."
    ): ("这个仓位是空头 Gamma，距到期还有 {days_to_expiry} 天；按价格和日期列出的盈亏表在证据中。"),
    # FIN-DV-008
    (
        "The quote behind this implied volatility is {quote_age_seconds} seconds old with a "
        "spread of {spread_pct_of_mid} of mid, and the underlying price is "
        "{underlying_time_gap_seconds} seconds away from it; IV at the bid and at the ask is "
        "in the evidence."
    ): (
        "这个隐含波动率背后的报价已有 {quote_age_seconds} 秒，价差为中间价的 "
        "{spread_pct_of_mid}，标的价格与它相隔 {underlying_time_gap_seconds} 秒；按买价和卖价算"
        "出的隐含波动率在证据中。"
    ),
    # FIN-DV-009
    (
        "A short leg of this spread is in the money; the position after single-leg assignment "
        "(stock, remaining options and margin) is in the evidence."
    ): ("这个价差组合的一条空头腿处于实值；单腿被指派后的仓位（股票、剩余期权和保证金）在证据中。"),
    # FIN-DV-010
    (
        "Expected P/L assumes a frictionless continuous hedge; the simulated hedged P/L with "
        "the actual rebalancing rule, costs and gaps is in the evidence."
    ): ("预期盈亏假设可以无摩擦地连续对冲；按实际再平衡规则、成本和跳空模拟的对冲后盈亏在证据中。"),
    # FIN-DV-011
    (
        "This payoff contains {legs_or_embedded_options} option parts, "
        "{short_option_components} of them short; the decomposition with each part's risk is "
        "in the evidence."
    ): (
        "这个收益结构包含 {legs_or_embedded_options} 个期权部分，其中 {short_option_components}"
        " 个是空头；拆分后每个部分的风险在证据中。"
    ),
    # FIN-DV-012
    (
        "The hedge uses another instrument with return correlation {return_correlation} to the "
        "exposure; the minimum-variance ratio and the variance it removes are in the evidence."
    ): (
        "对冲使用的是另一种工具，它与被对冲敞口的收益相关性为 {return_correlation}；最小方差对"
        "冲比率及其能消除的方差在证据中。"
    ),
    # FIN-DV-013
    (
        "One volatility prices strikes up to {max_strike_offset_pct} from spot, where the "
        "chain's implied volatility differs by {skew_iv_gap}; repriced values and deltas are "
        "in the evidence."
    ): (
        "距现价最远 {max_strike_offset_pct} 的行权价都用同一个波动率定价，而期权链在这些行权价"
        "上的隐含波动率相差 {skew_iv_gap}；重新定价后的价值和 Delta 在证据中。"
    ),
    # FIN-DV-014
    (
        "The model assumes constant volatility and no jumps, but the underlying shows gaps or "
        "volatility clustering; outputs under a jump-diffusion model or empirical paths are in "
        "the evidence."
    ): (
        "模型假设波动率不变且没有跳跃，但标的存在跳空或波动率聚集；在跳跃扩散模型或实际路径下的"
        "结果在证据中。"
    ),
    # FIN-DV-015
    (
        "AM-settled index options are held past their last trading day and no plan for the "
        "settlement gap was found."
    ): ("上午结算（AM-settled）的指数期权被持有到最后交易日之后，而且没有找到应对结算跳空的计划。"),
    # FIN-EX-001
    (
        "The record fills at {fill_assumption} on contracts whose median spread is "
        "{median_spread_pct_of_mid} of mid, and assumed fills were never compared with real "
        "ones; the measured gap is in the evidence where real fills exist."
    ): (
        "记录按 {fill_assumption} 成交，而这些合约的价差中位数为中间价的 "
        "{median_spread_pct_of_mid}，假设的成交价从未与真实成交对比；有真实成交时，测得的差距在"
        "证据中。"
    ),
    # FIN-EX-002
    (
        "Decision prices stored: {decision_price_recorded}. {real_fills} real fills exist and "
        "shortfall measured: {shortfall_measured}. The computed shortfall per fill is in the "
        "evidence."
    ): (
        "是否保存了决策价格：{decision_price_recorded}。有 {real_fills} 笔真实成交，是否测量了"
        "执行落差：{shortfall_measured}。每笔成交算出的执行落差在证据中。"
    ),
    # FIN-EX-003
    (
        "Option orders are sent at market, or as stop orders that become market orders; the "
        "fill range implied by the quotes at the time is in the evidence."
    ): (
        "期权订单以市价单发出，或以触发后变成市价单的止损单发出；按当时报价推算的成交价范围在证"
        "据中。"
    ),
    # FIN-EX-004
    (
        "Orders go in {minutes_after_open} minutes after the open, when spreads are "
        "{opening_vs_rest_ratio} times their width over the rest of the session."
    ): (
        "订单在开盘后 {minutes_after_open} 分钟发出，此时价差是当天其余时段的 "
        "{opening_vs_rest_ratio} 倍。"
    ),
    # FIN-EX-005
    (
        "Stops or automated orders are used and nothing defines behaviour during a pause or "
        "halt; the replay of a five-minute pause and a market-wide halt is in the evidence."
    ): (
        "使用了止损单或自动订单，却没有规定暂停交易或停牌期间的处理方式；五分钟暂停和全市场熔断"
        "的重放结果在证据中。"
    ),
    # FIN-EX-006
    (
        "{jobs_after_early_close_time} afternoon jobs or order windows assume a full session; "
        "on the next early-close day they run after the close."
    ): (
        "有 {jobs_after_early_close_time} 个下午的任务或下单时段按完整交易日安排；到下一个提前"
        "收盘日，它们会在收盘后才运行。"
    ),
    # FIN-EX-007
    (
        "Orders are {size_vs_displayed} times the displayed size at the touch and "
        "{size_vs_open_interest} of open interest; the estimated book-walk cost is in the "
        "evidence."
    ): (
        "订单规模是最优价位挂单量的 {size_vs_displayed} 倍，占未平仓合约的 "
        "{size_vs_open_interest}；估算的逐档吃单成本在证据中。"
    ),
    # FIN-EX-008
    (
        "{signals_never_filled} of {signals_in_record} signals in the record never filled at "
        "the recorded price; the filled-only record is in the evidence."
    ): (
        "记录中的 {signals_in_record} 个信号里，有 {signals_never_filled} 个从未按记录价格成交"
        "；只计已成交信号的记录在证据中。"
    ),
    # FIN-EX-009
    (
        "Routing report read: {routing_reviewed}. Fills compared with quotes: "
        "{execution_quality_compared}. The routing venues, payments and measured price "
        "improvement are in the evidence."
    ): (
        "是否读过订单路由报告：{routing_reviewed}。是否把成交与报价做过对比："
        "{execution_quality_compared}。路由场所、订单流付费和测得的价格改善在证据中。"
    ),
    # FIN-EX-010
    (
        "{passive_fills} passive fills exist and markouts were not measured; the average move "
        "after each fill is in the evidence."
    ): (
        "有 {passive_fills} 笔被动成交，却没有测量成交后的价格走势（markout）；每笔成交后的平均"
        "价格变动在证据中。"
    ),
    # FIN-EX-011
    (
        "Orders are priced from quotes about {quote_to_order_seconds} seconds old with no "
        "check before sending; the price drift between quote and send is in the evidence."
    ): (
        "订单按大约 {quote_to_order_seconds} 秒前的报价定价，发出前没有核查；报价到发单之间的价"
        "格漂移在证据中。"
    ),
    # FIN-EX-012
    (
        "The simulator fills resting orders on touch with no queue; results with fills only on "
        "trade-through are in the evidence."
    ): ("模拟器在价格触及时就让挂单成交，不考虑排队；只在价格穿过时才成交的结果在证据中。"),
    # FIN-EX-013
    "Short sales are planned and no handling of the short-sale price test was found.": (
        "计划做空，却没有找到对卖空价格限制规则（short-sale price test）的处理。"
    ),
    # FIN-EX-014
    (
        "Orders can be sent outside regular hours and no separate rules for those sessions "
        "were found."
    ): ("订单可以在常规交易时段之外发出，却没有找到针对这些时段的单独规则。"),
    # FIN-TX-001
    "Loss counted: {loss_counted_in_plan}. Share disallowed: {disallowed_share}.": (
        "亏损是否计入：{loss_counted_in_plan}。不允许抵扣的比例：{disallowed_share}。"
    ),
    # FIN-TX-002
    (
        "Days to long-term: {days_to_long_term}. Gain drop that waiting can absorb: "
        "{breakeven_gain_drop_share}."
    ): (
        "距转为长期持有的天数：{days_to_long_term}。等待期间能承受的收益回落比例："
        "{breakeven_gain_drop_share}。"
    ),
    # FIN-TX-003
    (
        "Default method: {uses_default_method}. Saving from choosing lots: {tax_saved_vs_fifo} "
        "on tax of {sale_tax_fifo}."
    ): (
        "是否使用默认方法：{uses_default_method}。自选批次能省下的税：{tax_saved_vs_fifo}（先进"
        "先出法下的税为 {sale_tax_fifo}）。"
    ),
    # FIN-TX-004
    "Assumes qualified rate: {plan_assumes_qualified_rate}. Holding qualifies: {qualifies}.": (
        "是否假设适用合格股息税率：{plan_assumes_qualified_rate}。持有期是否符合条件：{qualifies}。"
    ),
    # FIN-TX-005
    (
        "60/40 assumed: {assumes_1256}. Narrow underlying: "
        "{underlying_is_single_stock_or_narrow_index}. Tax understated by: {difference}."
    ): (
        "是否假设 60/40 税务处理：{assumes_1256}。标的是否为单只股票或窄基指数："
        "{underlying_is_single_stock_or_narrow_index}。少算的税：{difference}。"
    ),
    # FIN-TX-006
    "Drop to call: {drop_to_call}. Monthly volatility: {monthly_volatility}.": (
        "触发追加保证金的跌幅：{drop_to_call}。月度波动率：{monthly_volatility}。"
    ),
    # FIN-TX-007
    "Most day trades in five days: {max_in_five_days}. Equity: {account_equity}.": (
        "五天内最多的日内交易次数：{max_in_five_days}。账户权益：{account_equity}。"
    ),
    # FIN-TX-008
    (
        "Violations in 12 months: {violations_in_last_12_months}. Plan uses unsettled money: "
        "{planned_rotation_uses_unsettled}."
    ): (
        "12 个月内的违规次数：{violations_in_last_12_months}。计划是否使用未交收资金："
        "{planned_rotation_uses_unsettled}。"
    ),
    # FIN-TX-009
    "Called cash-secured: {described_as_cash_secured}. Coverage if all assigned: {coverage}.": (
        "是否称为现金担保：{described_as_cash_secured}。全部被指派时的覆盖率：{coverage}。"
    ),
    # FIN-TX-010
    "Capital assumed: {capital_assumed}. Margin required: {total_requirement}.": (
        "假设的资金：{capital_assumed}。所需保证金：{total_requirement}。"
    ),
    # FIN-DI-001
    (
        "Freshness check exists: {freshness_check_exists}. The newest record is "
        "{data_age_minutes} minutes old against a {freshness_limit_minutes}-minute limit; past "
        "silent gaps are listed in the evidence."
    ): (
        "是否有数据新鲜度检查：{freshness_check_exists}。最新记录已有 {data_age_minutes} 分钟，"
        "上限为 {freshness_limit_minutes} 分钟；过去无提示的数据中断列在证据中。"
    ),
    # FIN-DI-002
    (
        "The code turns missing values into zero, and {missing_rate} of recent inputs are "
        "missing; the outputs that change when missing is kept as missing are in the evidence."
    ): (
        "代码把缺失值变成了零，而最近的输入中有 {missing_rate} 是缺失的；把缺失值保留为缺失后会"
        "变化的输出在证据中。"
    ),
    # FIN-DI-003
    (
        "The producer changed {rule_changes_in_window} times in this window and records carry "
        "no version; inferred versions and ambiguous records are in the evidence."
    ): (
        "数据生产方在这段时间内修改了 {rule_changes_in_window} 次规则，而记录没有版本号；推断出"
        "的版本和无法判定的记录在证据中。"
    ),
    # FIN-DI-004
    (
        "Time-zone-aware timestamps: {timestamps_tz_aware}. Exchange calendar used: "
        "{uses_exchange_calendar}. Replays across a daylight-saving change, a holiday and an "
        "early close are in the evidence."
    ): (
        "时间戳是否带时区：{timestamps_tz_aware}。是否使用交易所日历：{uses_exchange_calendar}"
        "。跨越夏令时切换、假日和提前收盘的重放结果在证据中。"
    ),
    # FIN-DI-005
    (
        "{corporate_actions_handled} of {corporate_actions_in_window} corporate actions in the "
        "window are reflected; the unhandled ones and the jumps they cause are in the evidence."
    ): (
        "这段时间内的 {corporate_actions_in_window} 个公司行动中，有 "
        "{corporate_actions_handled} 个得到了反映；未处理的公司行动及其造成的跳变在证据中。"
    ),
    # FIN-DI-006
    (
        "Share of records that share a natural key with another: {duplicate_key_rate}. Loading "
        "the same input twice leaves the store unchanged (idempotent): {ingest_idempotent}. "
        "The duplicates and the diff from a repeated load are in the evidence."
    ): (
        "与其他记录共用同一自然键的记录比例：{duplicate_key_rate}。同一输入加载两次后存储是否不"
        "变（幂等）：{ingest_idempotent}。重复记录和重复加载造成的差异在证据中。"
    ),
    # FIN-DI-007
    (
        "The series is revised after release and past dates hold today's revised values; the "
        "first-release values and typical revision are in the evidence."
    ): (
        "这个序列在发布后会被修订，而过去日期存的是今天修订后的数值；首次发布的数值和通常的修订"
        "幅度在证据中。"
    ),
    # FIN-DI-008
    (
        "{checks_sharing_source} of {checks_reviewed} checks read the same source or code path "
        "as the output they check; each is listed with an independent source where one exists."
    ): (
        "核查的 {checks_reviewed} 项检查中，有 {checks_sharing_source} 项读取的数据源或代码路径"
        "与被检查的输出相同；每项都已列出，有独立来源的也一并列出。"
    ),
    # FIN-DI-009
    (
        "{carried_value_share} of displayed values are carried from earlier runs while the "
        "page shows only the latest fetch time; each stale value and its real as-of time are "
        "in the evidence."
    ): (
        "显示的数值中有 {carried_value_share} 是沿用之前运行的结果，而页面只显示最近一次获取的"
        "时间；每个过期数值及其真实的数据时间在证据中。"
    ),
    # FIN-DI-010
    (
        "{outliers_found} likely bad values found in recent data, and no range check runs "
        "before use; each is listed with the signals it touched."
    ): (
        "在近期数据中发现了 {outliers_found} 个可能有误的数值，而使用前没有做范围检查；每个都列"
        "出了它影响到的信号。"
    ),
    # FIN-DI-011
    (
        "{unit_mismatches_found} interfaces pass values in different units, and "
        "{ambiguous_undeclared_fields} fields with no declared unit could be read two ways; "
        "each is listed with sample values."
    ): (
        "有 {unit_mismatches_found} 个接口传递的数值单位不同，还有 "
        "{ambiguous_undeclared_fields} 个没有声明单位的字段可能有两种理解；每个都列出了样本数值"
        "。"
    ),
    # FIN-DE-001
    (
        "Schema changes reviewed: {schema_changes_reviewed}. Without a compatibility check or "
        "consumer update: {changes_without_consumer_check}, each with the affected readers."
    ): (
        "核查的数据结构变更：{schema_changes_reviewed}。没有兼容性检查或下游更新的："
        "{changes_without_consumer_check}，每项都列出了受影响的读取方。"
    ),
    # FIN-DE-002
    (
        "Numbers sampled: {numbers_sampled}. Without traceable lineage: "
        "{numbers_without_lineage}, each with where the trail breaks."
    ): (
        "抽查的数字：{numbers_sampled}。无法追溯来源的：{numbers_without_lineage}，每个都列出了"
        "追溯在哪里中断。"
    ),
    # FIN-DE-003
    (
        "Caches reviewed: {caches_reviewed}. Without invalidation or age on hits: "
        "{caches_without_invalidation}, each with its longest observed staleness."
    ): (
        "核查的缓存：{caches_reviewed}。没有失效机制、命中时也不标明数据时间的："
        "{caches_without_invalidation}，每个都列出了观察到的最长过期时间。"
    ),
    # FIN-DE-004
    (
        "Critical feeds: {critical_feeds}. From the same upstream provider: "
        "{critical_feeds_on_top_provider}."
    ): ("关键数据源：{critical_feeds}。来自同一上游提供方的：{critical_feeds_on_top_provider}。"),
    # FIN-DE-005
    "Revisable tables: {revisable_tables}. Overwritten in place: {tables_overwritten_in_place}.": (
        "会被修订的表：{revisable_tables}。被原地覆盖的：{tables_overwritten_in_place}。"
    ),
    # FIN-DE-006
    (
        "Windowed jobs: {windowed_jobs}. Late records dropped or misassigned in the replay: "
        "{late_records_lost}."
    ): (
        "按时间窗口运行的任务：{windowed_jobs}。重放中被丢弃或归错窗口的迟到记录："
        "{late_records_lost}。"
    ),
    # FIN-DE-007
    "Stages: {pipeline_stages}. With input checks: {stages_with_input_checks}.": (
        "处理环节：{pipeline_stages}。有输入检查的：{stages_with_input_checks}。"
    ),
    # FIN-DE-008
    (
        "Paged or limited fetches: {paged_fetches}. Able to truncate silently: "
        "{fetches_that_can_truncate}."
    ): (
        "分页或有数量限制的获取：{paged_fetches}。可能无提示地截断的：{fetches_that_can_truncate}。"
    ),
    # FIN-DE-009
    (
        "Boundaries: {serialization_boundaries}. Changing values on a round trip: "
        "{boundaries_losing_information}, each with an example."
    ): (
        "序列化边界：{serialization_boundaries}。往返转换后数值会改变的："
        "{boundaries_losing_information}，每个都附有示例。"
    ),
    # FIN-DE-010
    (
        "Joins reviewed: {joins_reviewed}. Changing row counts unexpectedly: "
        "{joins_changing_row_counts}, each with the duplicated or missing keys."
    ): (
        "核查的表连接：{joins_reviewed}。行数意外变化的：{joins_changing_row_counts}，每个都列"
        "出了重复或缺失的键。"
    ),
    # FIN-DE-011
    (
        "Past dates re-run: {reruns_tested}. Different from the original: "
        "{reruns_with_different_output}, each with the cause found."
    ): (
        "重新运行的过去日期：{reruns_tested}。结果与原来不同的：{reruns_with_different_output}"
        "，每个都列出了找到的原因。"
    ),
    # FIN-EE-001
    (
        "Scheduled events before exit: {events_before_exit}; not mentioned in the plan: "
        "{unacknowledged_events}."
    ): ("退出前的预定事件：{events_before_exit}；计划中没有提到的：{unacknowledged_events}。"),
    # FIN-EE-002
    "Event dates inside holding periods that are estimates: {unconfirmed_events_relied_on}.": (
        "持有期内仍是估计日期的事件：{unconfirmed_events_relied_on}。"
    ),
    # FIN-EE-003
    (
        "Premium side: {premium_side}; implied event move is {implied_to_historical_ratio} "
        "times the mean of {n} past event-day moves."
    ): (
        "权利金方向：{premium_side}；隐含的事件波动是过去 {n} 次事件日平均波动的 "
        "{implied_to_historical_ratio} 倍。"
    ),
    # FIN-EE-004
    (
        "Loss at the largest past event-day move: {loss_at_largest_past_move} of equity; "
        "per-position limit: {position_loss_limit}."
    ): (
        "按过去最大的事件日波动计算的亏损：权益的 {loss_at_largest_past_move}；单个仓位的亏损上"
        "限：{position_loss_limit}。"
    ),
    # FIN-EE-005
    (
        "Index change pending: {index_change_pending}; required index trading: {days_of_volume}"
        " days of volume."
    ): (
        "是否有待生效的指数调整：{index_change_pending}；指数调仓需要的交易量：{days_of_volume}"
        " 天的成交量。"
    ),
    # FIN-EE-006
    (
        "Lockup expiry before exit: {lockup_before_exit}; shares freed: {shock_share_of_float} "
        "of float."
    ): (
        "退出前是否有锁定期到期：{lockup_before_exit}；解禁的股份：流通股的 "
        "{shock_share_of_float}。"
    ),
    # FIN-EE-007
    (
        "Ex-dividend date before exit: {dividend_before_exit}; dividend in targets and "
        "pricing: {dividend_in_model}."
    ): (
        "退出前是否有除息日：{dividend_before_exit}；目标价和定价是否计入了股息："
        "{dividend_in_model}。"
    ),
    # FIN-EE-008
    (
        "Days to monthly expiry: {days_to_monthly_expiry}; distance to the largest "
        "open-interest strike: {distance_to_max_oi_strike}; that strike's share of open "
        "interest: {max_oi_strike_share}."
    ): (
        "距月度到期的天数：{days_to_monthly_expiry}；距未平仓量最大的行权价："
        "{distance_to_max_oi_strike}；该行权价占未平仓量的比例：{max_oi_strike_share}。"
    ),
    # FIN-EE-009
    (
        "Related-company announcements before exit: {peer_events_before_exit}; considered in "
        "the plan: {peer_events_considered}."
    ): (
        "退出前相关公司的公告：{peer_events_before_exit}；计划中是否考虑了："
        "{peer_events_considered}。"
    ),
    # FIN-EE-010
    (
        "Drift rule used: {drift_signal_used}; tested on recent data after costs: "
        "{drift_tested_after_costs}."
    ): (
        "是否使用公告后漂移规则：{drift_signal_used}；是否在近期数据上扣除成本后做过测试："
        "{drift_tested_after_costs}。"
    ),
    # FIN-MN-001
    (
        "The matrix has a negative eigenvalue ({min_eigenvalue}) and is used without repair, "
        "so some portfolio has negative variance under it."
    ): (
        "这个矩阵有一个负特征值（{min_eigenvalue}），却未经修复就被使用，所以按它计算，某些投资"
        "组合的方差会是负数。"
    ),
    # FIN-MN-002
    (
        "Assets: {n_assets}. Observations: {n_observations}. Condition number: "
        "{condition_number}. The raw sample matrix is used without shrinkage."
    ): (
        "资产数：{n_assets}。观测数：{n_observations}。条件数：{condition_number}。直接使用了原"
        "始样本矩阵，没有做收缩。"
    ),
    # FIN-MN-003
    (
        "Perturbing expected returns by one standard error moves the weights by "
        "{weight_change_under_noise} on average, and no constraint or regularisation limits "
        "that."
    ): (
        "预期收益扰动一个标准误，权重平均会变动 {weight_change_under_noise}，而没有任何约束或正"
        "则化来限制这一点。"
    ),
    # FIN-MN-004
    (
        "Solver reported success: {converged}. Largest constraint violation: "
        "{max_constraint_violation}. Spread of the best objective across starting points: "
        "{objective_spread_across_starts}."
    ): (
        "求解器是否报告成功：{converged}。最大的约束违反量：{max_constraint_violation}。不同起"
        "点得到的最优目标值的离散程度：{objective_spread_across_starts}。"
    ),
    # FIN-MN-005
    (
        "The simulated value {mc_estimate} has a standard error of {mc_standard_error}, so the "
        "threshold {decision_threshold} lies inside its 95% band."
    ): (
        "模拟值 {mc_estimate} 的标准误为 {mc_standard_error}，所以阈值 {decision_threshold} 落"
        "在它的 95% 区间之内。"
    ),
    # FIN-MN-006
    (
        "Price change when the steps double: {price_change_on_doubling} (tolerance {tolerance}"
        "). Explicit scheme breaks its stability condition: {explicit_scheme_unstable}."
    ): (
        "步数加倍后价格的变化：{price_change_on_doubling}（容差 {tolerance}）。显式格式是否违反"
        "了稳定性条件：{explicit_scheme_unstable}。"
    ),
    # FIN-MN-007
    (
        "Relative spread of the Greek across bump sizes: {greek_bump_spread}. Bumped Monte "
        "Carlo reprices reuse the base run's random numbers: {same_random_numbers}."
    ): (
        "不同扰动步长下该希腊值的相对差异：{greek_bump_spread}。扰动后的蒙特卡洛重新定价是否沿"
        "用了基准运行的随机数：{same_random_numbers}。"
    ),
    # FIN-MN-008
    (
        "Equality tests on computed floats: {float_equality_comparisons}. Largest gap between "
        "float and exact decimal totals (cents): {reconciliation_error_cents}."
    ): (
        "对计算出的浮点数做相等比较的次数：{float_equality_comparisons}。浮点总额与精确十进制总"
        "额之间的最大差距（美分）：{reconciliation_error_cents}。"
    ),
    # FIN-MN-009
    (
        "Values returned for inputs outside their no-arbitrage bounds: {inputs_outside_bounds}"
        ". Values returned by solves that did not converge: {nonconverged_returned}."
    ): (
        "输入超出无套利边界时仍返回的数值：{inputs_outside_bounds}。求解未收敛时仍返回的数值："
        "{nonconverged_returned}。"
    ),
    # FIN-MN-010
    (
        "Evaluations outside the quoted data: {points_outside_range} (extrapolation rule "
        "stated: {extrapolation_rule_stated}). Largest overshoot between data points, as a "
        "share of the data range: {fit_overshoot}."
    ): (
        "在报价数据范围之外的取值：{points_outside_range}（是否说明了外推规则："
        "{extrapolation_rule_stated}）。数据点之间的最大过冲（占数据范围的比例）："
        "{fit_overshoot}。"
    ),
    # FIN-MN-011
    (
        "The rate is quoted as {quoted_convention} but used as {formula_convention}; "
        "converting it correctly changes the value by {value_gap_bps} basis points."
    ): (
        "这个利率按 {quoted_convention} 报价，却按 {formula_convention} 使用；正确换算后数值会"
        "变化 {value_gap_bps} 个基点。"
    ),
    # FIN-MN-012
    (
        "At the largest move used, the first-order estimate misses full revaluation by "
        "{approximation_error_share} of the result, and no second-order term is included."
    ): (
        "在所用的最大变动下，一阶估计与完整重新估值相差结果的 {approximation_error_share}，而且"
        "没有加入二阶项。"
    ),
    # FIN-MN-013
    (
        "Integral of the density: {density_integral}. Lowest density relative to the peak: "
        "{min_density_ratio}."
    ): ("密度函数的积分：{density_integral}。最低密度与峰值之比：{min_density_ratio}。"),
    # FIN-FI-001
    (
        "Non-parallel scenarios tested: {nonparallel_scenarios_tested}. Worst twist loss as a "
        "share of the gross 100bp parallel loss: {worst_twist_loss_share}."
    ): (
        "测试过的非平行情景：{nonparallel_scenarios_tested}。最差的扭曲情景亏损占 100 个基点平"
        "行移动总亏损的比例：{worst_twist_loss_share}。"
    ),
    # FIN-FI-002
    (
        "Embedded option: {has_embedded_option}. Duration used: {duration_measure}. Effective "
        "convexity: {effective_convexity}."
    ): (
        "是否有内嵌期权：{has_embedded_option}。使用的久期：{duration_measure}。有效凸性："
        "{effective_convexity}。"
    ),
    # FIN-FI-003
    (
        "Default probability from the spread: {pd_from_spread}. Used as a forecast: "
        "{presented_as_forecast}. Implied over historical default rate: "
        "{implied_to_historical_ratio}x."
    ): (
        "由利差推出的违约概率：{pd_from_spread}。是否被当作预测使用：{presented_as_forecast}。"
        "隐含违约率是历史违约率的 {implied_to_historical_ratio} 倍。"
    ),
    # FIN-FI-004
    (
        "Evaluated or carried price share: {evaluated_price_share}. Median days since last "
        "trade: {median_days_since_trade}. Signal horizon in days: {signal_horizon_days}."
    ): (
        "估值价格或沿用价格的比例：{evaluated_price_share}。距上次成交天数的中位数："
        "{median_days_since_trade}。信号周期（天）：{signal_horizon_days}。"
    ),
    # FIN-FI-005
    (
        "Debt due in 24 months: {debt_due_24m}. Cash, committed lines and expected free cash "
        "flow: {liquidity_sources_24m}. Refinancing addressed: {refinancing_considered}."
    ): (
        "24 个月内到期的债务：{debt_due_24m}。现金、已承诺的信贷额度和预期自由现金流："
        "{liquidity_sources_24m}。是否考虑了再融资：{refinancing_considered}。"
    ),
    # FIN-FI-006
    (
        "Refinancing at market yields modelled: {refinancing_modelled}. Market yield minus "
        "maturing coupon: {coupon_gap_bp}bp. Interest coverage after refinancing: "
        "{coverage_after_refinancing}x."
    ): (
        "是否按市场收益率模拟了再融资：{refinancing_modelled}。市场收益率减去到期债券票息："
        "{coupon_gap_bp} 个基点。再融资后的利息覆盖倍数：{coverage_after_refinancing} 倍。"
    ),
    # FIN-FI-007
    (
        "EBITDA fall that breaches the tightest covenant: {ebitda_decline_to_breach}. Stress "
        "fall seen in a recent downturn: {stress_ebitda_decline}."
    ): (
        "触发最严格契约条款的 EBITDA 降幅：{ebitda_decline_to_breach}。最近一次下行期的压力降幅"
        "：{stress_ebitda_decline}。"
    ),
    # FIN-FI-008
    (
        "Pledged shares as a share of float: {pledged_share_of_float}. Days of volume to sell "
        "them: {days_of_volume_to_sell}. Pledging addressed: {pledging_considered}."
    ): (
        "质押股份占流通股的比例：{pledged_share_of_float}。卖出这些股份需要的成交量天数："
        "{days_of_volume_to_sell}。是否考虑了股份质押：{pledging_considered}。"
    ),
    # FIN-FI-009
    (
        "Widest senior bond spread: {bond_spread_bp}bp. Distance to default: "
        "{distance_to_default}. Credit view addressed: {credit_view_considered}."
    ): (
        "最宽的优先级债券利差：{bond_spread_bp} 个基点。违约距离：{distance_to_default}。是否考"
        "虑了信用面的看法：{credit_view_considered}。"
    ),
    # FIN-FI-010
    (
        "Rate basis: {rate_basis}. Cash flow basis: {cash_flow_basis}. Value change after "
        "converting: {value_error_share}."
    ): (
        "利率口径：{rate_basis}。现金流口径：{cash_flow_basis}。换算后价值的变化："
        "{value_error_share}。"
    ),
    # FIN-FI-011
    (
        "Yield rise that wipes out carry and roll-down: {breakeven_yield_rise_bp}bp. "
        "One-standard-deviation yield move over the period: {yield_move_1sd_bp}bp. Rate "
        "scenarios shown: {rate_scenarios_shown}."
    ): (
        "抵消持有收益和骑乘收益所需的收益率上升：{breakeven_yield_rise_bp} 个基点。期间收益率一"
        "个标准差的变动：{yield_move_1sd_bp} 个基点。是否展示了利率情景：{rate_scenarios_shown}"
        "。"
    ),
    # FIN-FI-012
    (
        "Instrument: {instrument_type}. Plan assumes a return to par on a date: "
        "{assumes_pull_to_par}."
    ): ("工具类型：{instrument_type}。计划是否假设在某个日期回到面值：{assumes_pull_to_par}。"),
    # FIN-FI-013
    (
        "Exit valued at NAV: {exit_at_nav_assumed}. Worst historical discount to NAV: "
        "{worst_discount_to_nav}."
    ): (
        "是否假设按资产净值退出：{exit_at_nav_assumed}。历史上相对资产净值的最大折价："
        "{worst_discount_to_nav}。"
    ),
    # FIN-FI-014
    (
        "Rating used without a market signal: {rating_only}. Market-implied rating is "
        "{implied_rating_gap_notches} notches below the agency rating."
    ): (
        "是否只用评级而没有市场信号：{rating_only}。市场隐含评级比机构评级低 "
        "{implied_rating_gap_notches} 级。"
    ),
    # FIN-FI-015
    (
        "Assumed recovery: {recovery_assumed}. Historical recovery for this seniority: "
        "{historical_recovery_for_seniority}. Change in expected loss at the historical "
        "figure: {loss_change_share}."
    ): (
        "假设的回收率：{recovery_assumed}。该清偿顺序的历史回收率："
        "{historical_recovery_for_seniority}。按历史数字计算的预期损失变化：{loss_change_share}"
        "。"
    ),
    # FIN-FS-001
    (
        "Realised volatility ratio: {recent_to_longrun_vol}. Estimated forced selling in days "
        "of volume: {days_of_volume}."
    ): (
        "已实现波动率之比：{recent_to_longrun_vol}。估计的被动抛售量（以成交量天数计）："
        "{days_of_volume}。"
    ),
    # FIN-FS-002
    (
        "Position: {position_direction}. Net trend signal: {net_signal}. Distance to the "
        "nearest flip: {nearest_flip_distance}."
    ): (
        "仓位：{position_direction}。净趋势信号：{net_signal}。距最近的信号反转："
        "{nearest_flip_distance}。"
    ),
    # FIN-FS-003
    (
        "Days to period end: {days_to_period_end}. Flow against the position: "
        "{rebalance_flow_against_position}. Flow in days of volume: {days_of_volume}."
    ): (
        "距期末的天数：{days_to_period_end}。与仓位方向相反的资金流："
        "{rebalance_flow_against_position}。资金流相当于几天的成交量：{days_of_volume}。"
    ),
    # FIN-FS-004
    (
        "Thesis relies on buybacks: {relies_on_buybacks}. In blackout: {in_blackout}. Pre-set "
        "plan: {has_preset_plan}."
    ): (
        "论点是否依赖回购：{relies_on_buybacks}。是否处于静默期：{in_blackout}。是否有预设的回"
        "购计划：{has_preset_plan}。"
    ),
    # FIN-FS-005
    (
        "Trades near the close: {trades_near_close}. Leveraged ETF flow on a large-move day, "
        "days of volume: {days_of_volume}."
    ): (
        "是否在收盘前后交易：{trades_near_close}。大幅波动日杠杆 ETF 的资金流（以成交量天数计）"
        "：{days_of_volume}。"
    ),
    # FIN-FS-006
    "Reports used before publication: {used_before_published}. Stale reports: {stale}.": (
        "报告在发布前就被使用：{used_before_published}。过期的报告：{stale}。"
    ),
    # FIN-FS-007
    (
        "Past extremes tested: {n_condition}. Lower bound of the hit rate after extremes minus "
        "the rate at other times: {difference_lower}."
    ): (
        "测试过的历史极端情况：{n_condition}。极端情况之后的命中率减去其他时候的命中率，其下限"
        "为：{difference_lower}。"
    ),
    # FIN-FS-008
    "Move on a flow date: {move_on_flow_date}. Mechanical flow / volume: {flow_share_of_volume}.": (
        "资金流日期当天的价格变动：{move_on_flow_date}。机械性资金流占成交量的比例："
        "{flow_share_of_volume}。"
    ),
    # FIN-FS-009
    (
        "Thesis counts the authorisation as demand: {counts_authorisation_as_demand}. Share of "
        "past authorisations executed: {executed_share}."
    ): (
        "论点是否把回购授权当作需求：{counts_authorisation_as_demand}。过去的回购授权中实际执行"
        "的比例：{executed_share}。"
    ),
    # FIN-FA-001
    (
        "Thesis metric adds back stock-based pay: {metric_adds_back_sbc}. Stock-based pay / "
        "free cash flow: {sbc_share_of_fcf}. Net dilution per year: {net_dilution_per_year}."
    ): (
        "论点所用指标是否加回了股权激励：{metric_adds_back_sbc}。股权激励占自由现金流的比例："
        "{sbc_share_of_fcf}。每年的净稀释：{net_dilution_per_year}。"
    ),
    # FIN-FA-002
    (
        "Buybacks / free cash flow: {buyback_share_of_fcf}. Change in diluted shares over the "
        "window: {share_count_change}. Buybacks: {buyback_total} against stock pay: {sbc_total}"
        "."
    ): (
        "回购占自由现金流的比例：{buyback_share_of_fcf}。这段时间内稀释后股数的变化："
        "{share_count_change}。回购 {buyback_total}，股权激励 {sbc_total}。"
    ),
    # FIN-FA-003
    (
        "Thesis uses adjusted figures: {uses_adjusted_figures}. Share of adjusted earnings "
        "made by adjustments: {gap_share_total}."
    ): (
        "论点是否使用调整后数字：{uses_adjusted_figures}。调整项在调整后盈利中的占比："
        "{gap_share_total}。"
    ),
    # FIN-FA-004
    (
        "Excluded categories that recur in three or more periods: {recurring_category_count}. "
        "Their share of upward adjustments: {recurring_adjustment_share}."
    ): (
        "在三个或更多期间反复出现的剔除类别：{recurring_category_count}。它们在向上调整中的占比"
        "：{recurring_adjustment_share}。"
    ),
    # FIN-FA-005
    "Accruals ratio: {latest_accruals_ratio}. Cash conversion: {latest_cash_conversion}.": (
        "应计比率：{latest_accruals_ratio}。现金转化率：{latest_cash_conversion}。"
    ),
    # FIN-FA-006
    (
        "Receivables growth minus revenue growth: {receivables_minus_revenue_growth}. "
        "Inventory growth minus cost-of-sales growth: {inventory_minus_cogs_growth}."
    ): (
        "应收账款增速减去营收增速：{receivables_minus_revenue_growth}。存货增速减去销售成本增速"
        "：{inventory_minus_cogs_growth}。"
    ),
    # FIN-FA-007
    (
        "Thesis quotes reported growth: {cites_reported_growth}. Reported growth: "
        "{reported_growth}. Organic growth: {organic_growth}. Organic share of reported "
        "growth: {organic_share_of_growth}."
    ): (
        "论点是否引用报告增长：{cites_reported_growth}。报告增长：{reported_growth}。内生增长："
        "{organic_growth}。内生增长占报告增长的比例：{organic_share_of_growth}。"
    ),
    # FIN-FA-008
    "Beneish M-score: {m_score} (cut-off -1.78).": "Beneish M 分数：{m_score}（临界值 -1.78）。",
    # FIN-FA-009
    (
        "Months of runway at the recent burn (the higher of the average and the latest "
        "month): {months_of_runway}. Intended holding period: {holding_horizon_months} months."
    ): (
        "按近期消耗速度（平均值与最近一个月中较高者）计算的资金可用月数：{months_of_runway}。"
        "计划持有期：{holding_horizon_months} 个月。"
    ),
    # FIN-FA-010
    (
        "Definition changes in the window: {definition_changes}. Earlier periods restated: "
        "{prior_periods_restated}."
    ): (
        "这段时间内的口径变化：{definition_changes}。是否重述了以前的期间："
        "{prior_periods_restated}。"
    ),
    # FIN-PR-001
    (
        "Same-direction bets across engines: {same_bet_underlyings} underlyings; largest "
        "underlying: {largest_underlying_share} of the book's absolute delta."
    ): (
        "不同引擎之间同方向的押注：{same_bet_underlyings} 个标的；最大的标的占整个账户绝对 "
        "Delta 的 {largest_underlying_share}。"
    ),
    # FIN-PR-002
    (
        "Book time decay: {book_decay_share_per_day} of equity per day; total decay limit or "
        "report: {decay_limit_defined}."
    ): (
        "账户的时间损耗：每天权益的 {book_decay_share_per_day}；是否有总损耗上限或报告："
        "{decay_limit_defined}。"
    ),
    # FIN-PR-003
    (
        "Leveraged or inverse ETF positions: {leveraged_etf_positions}; longest hold: "
        "{longest_holding_days} trading days; replayed gap from the multiple: {decay_vs_target}"
        "."
    ): (
        "杠杆或反向 ETF 仓位：{leveraged_etf_positions}；最长持有：{longest_holding_days} 个交"
        "易日；重放得出的与目标倍数的差距：{decay_vs_target}。"
    ),
    # FIN-PR-004
    (
        "Of {positions_checked} positions, {positions_without_max_loss} have no defined "
        "maximum loss; the largest plausible single-position loss is "
        "{largest_position_loss_share} of equity."
    ): (
        "在 {positions_checked} 个仓位中，有 {positions_without_max_loss} 个没有规定最大亏损；"
        "单个仓位可能的最大亏损为权益的 {largest_position_loss_share}。"
    ),
    # FIN-PR-005
    (
        "Drawdown limit: {drawdown_limit}; replayed maximum drawdown at current sizing: "
        "{max_drawdown}."
    ): ("回撤上限：{drawdown_limit}；按当前仓位规模重放的最大回撤：{max_drawdown}。"),
    # FIN-PR-006
    (
        "Drawdown limit defined: {drawdown_limit_defined}; action at the limit defined: "
        "{drawdown_action_defined}."
    ): (
        "是否规定了回撤上限：{drawdown_limit_defined}；是否规定了达到上限时的行动："
        "{drawdown_action_defined}。"
    ),
    # FIN-PR-007
    (
        "Short premium share of risk: {short_premium_share_of_risk}; replayed crash P&L: "
        "{worst_pnl}; average monthly profit: {average_monthly_profit}."
    ): (
        "卖出权利金在风险中的占比：{short_premium_share_of_risk}；重放的崩盘盈亏：{worst_pnl}；"
        "平均月利润：{average_monthly_profit}。"
    ),
    # FIN-PR-008
    (
        "Largest risk contribution: {max_risk_share} of portfolio volatility from a position "
        "with {capital_share_of_max_risk} of capital."
    ): (
        "最大的风险贡献：组合波动率的 {max_risk_share} 来自一个只占资金 "
        "{capital_share_of_max_risk} 的仓位。"
    ),
    # FIN-PR-009
    "Least liquid position: {max_days_to_exit} days to exit at 10% of average daily volume.": (
        "流动性最差的仓位：按日均成交量的 10% 卖出需要 {max_days_to_exit} 天。"
    ),
    # FIN-PR-010
    (
        "Gross exposure: {gross_exposure_multiple}x equity; beta-adjusted net: "
        "{beta_adjusted_net_share} of equity; exposure limits defined: "
        "{exposure_limits_defined}."
    ): (
        "总敞口：权益的 {gross_exposure_multiple} 倍；经 Beta 调整的净敞口：权益的 "
        "{beta_adjusted_net_share}；是否规定了敞口上限：{exposure_limits_defined}。"
    ),
    # FIN-PR-011
    "Underlyings held long by one engine and short by another: {opposite_bet_underlyings}.": (
        "一个引擎做多、另一个引擎做空的标的：{opposite_bet_underlyings}。"
    ),
    # FIN-OP-001
    (
        "Overrides: {overrides_total}; override rate after losses vs after wins: "
        "{override_rate_ratio}x; overrides only after losses: {overrides_only_after_losses}."
    ): (
        "人为改动：{overrides_total} 次；亏损后与盈利后的改动频率之比：{override_rate_ratio} 倍"
        "；是否只在亏损后改动：{overrides_only_after_losses}。"
    ),
    # FIN-OP-002
    (
        "Overrides: {overrides_total}; with the rule's counterfactual result recorded: "
        "{overrides_with_counterfactual}."
    ): (
        "人为改动：{overrides_total} 次；记录了按规则操作会得到什么结果的："
        "{overrides_with_counterfactual} 次。"
    ),
    # FIN-OP-003
    (
        "Scored overrides: {overrides_with_counterfactual}; upper 95% bound on value added per "
        "override: {value_added_upper}."
    ): (
        "可评分的人为改动：{overrides_with_counterfactual} 次；每次改动增加价值的 95% 上限："
        "{value_added_upper}。"
    ),
    # FIN-OP-004
    (
        "Reviews where outcome and process disagree: {reviews_disagreeing}; share of those "
        "graded by the outcome: {reviews_following_outcome_share}."
    ): (
        "结果与过程不一致的复盘：{reviews_disagreeing} 次；其中按结果打分的比例："
        "{reviews_following_outcome_share}。"
    ),
    # FIN-OP-005
    (
        "Decisions: {decisions_total}; with a forecast written before entry: "
        "{decisions_with_prior_forecast}."
    ): ("决定：{decisions_total} 个；入场前写下了预测的：{decisions_with_prior_forecast} 个。"),
    # FIN-OP-006
    (
        "Entries checked: {entries_checked}; created or edited after the outcome: "
        "{entries_edited_after_outcome}."
    ): (
        "核查的记录：{entries_checked} 条；在结果出来后才创建或修改的："
        "{entries_edited_after_outcome} 条。"
    ),
    # FIN-OP-007
    (
        "Positions checked: {positions_checked}; without an exit condition at entry: "
        "{positions_without_exit_condition}."
    ): (
        "核查的仓位：{positions_checked} 个；入场时没有退出条件的："
        "{positions_without_exit_condition} 个。"
    ),
    # FIN-OP-008
    (
        "Size raised after a streak: {size_raised_after_streak}; scored calls behind it: "
        "{calls_scored}; needed to detect the claimed edge: {n_needed}."
    ): (
        "连胜后是否加大了仓位：{size_raised_after_streak}；背后已评分的判断：{calls_scored} 个"
        "；要检验所声称的优势需要：{n_needed} 个。"
    ),
    # FIN-OP-009
    (
        "Recent turnover is {turnover_change_ratio} times earlier turnover; costs take "
        "{cost_share_of_gross} of gross profit."
    ): (
        "近期换手率是之前的 {turnover_change_ratio} 倍；成本吃掉了毛利润的 {cost_share_of_gross}。"
    ),
    # FIN-OP-010
    (
        "Rule changes: {rule_changes_total}; made within three days of a single loss: "
        "{rule_changes_after_single_loss}."
    ): (
        "规则修改：{rule_changes_total} 次；在单笔亏损后三天内做出的："
        "{rule_changes_after_single_loss} 次。"
    ),
    # FIN-OP-011
    (
        "Scored calls: {n}; average stated probability: {mean_stated_probability}; hit rate: "
        "{base_rate} (95% interval up to {upper})."
    ): (
        "已评分的判断：{n} 个；声称的平均概率：{mean_stated_probability}；命中率：{base_rate}（"
        "95% 区间上限为 {upper}）。"
    ),
    # FIN-GB-001
    "Edge claimed: {edge_claimed}; reason the other side trades: {counterparty_reason_stated}.": (
        "声称的优势：{edge_claimed}；对手方为什么愿意交易：{counterparty_reason_stated}。"
    ),
    # FIN-GB-002
    "Days to cover: {days_to_cover}.": "空头回补天数：{days_to_cover}。",
    # FIN-GB-003
    "Disposition z-statistic: {disposition_z} over {realizations_counted} sales.": (
        "处置效应 z 统计量：{disposition_z}，基于 {realizations_counted} 笔卖出。"
    ),
    # FIN-GB-004
    "Share of exit levels at the entry price: {share_at_entry} of {levels_total}.": (
        "退出价位设在入场价的比例：{levels_total} 个中的 {share_at_entry}。"
    ),
    # FIN-GB-005
    "Confirmations cited: {confirmations_cited}; independent: {independent_confirmations}.": (
        "引用的佐证：{confirmations_cited}；其中相互独立的：{independent_confirmations}。"
    ),
    # FIN-GB-006
    (
        "Risk in drawdown vs at the peak: {risk_ratio_in_drawdown}x over {trades_in_drawdown} "
        "trades."
    ): (
        "回撤期间与高点时的风险之比：{risk_ratio_in_drawdown} 倍，基于 {trades_in_drawdown} 笔"
        "交易。"
    ),
    # FIN-GB-007
    "Published: {signal_is_published}; tested after publication: {tested_after_publication}.": (
        "是否已公开发表：{signal_is_published}；发表后是否测试过：{tested_after_publication}。"
    ),
    # FIN-GB-008
    "Risk after wins vs after losses: {risk_ratio_after_gains}x over {trades_counted} trades.": (
        "盈利后与亏损后的风险之比：{risk_ratio_after_gains} 倍，基于 {trades_counted} 笔交易。"
    ),
    # FIN-GB-009
    (
        "Share of stops at round numbers: {share_at_round_numbers}; expected by chance: "
        "{expected_share_by_chance}."
    ): (
        "止损设在整数价位的比例：{share_at_round_numbers}；纯属偶然时的预期比例："
        "{expected_share_by_chance}。"
    ),
    # FIN-GB-010
    (
        "Depends on others: {depends_on_others}; their incentives considered: "
        "{others_incentives_considered}."
    ): (
        "是否依赖他人：{depends_on_others}；是否考虑了他们的动机：{others_incentives_considered}。"
    ),
    # FIN-GB-011
    (
        "Payoff probability: {payoff_probability}; expected value per dollar: "
        "{expected_value_per_dollar}."
    ): (
        "获得回报的概率：{payoff_probability}；每投入一美元的期望值：{expected_value_per_dollar}。"
    ),
    # FIN-SD-001
    (
        "Critical outputs traced: {critical_outputs_traced}. Components that can stop one "
        "alone, with no fallback or alert: {single_points_of_failure}. Each is listed with "
        "what it stops."
    ): (
        "追溯的关键输出：{critical_outputs_traced}。单独就能让输出停止、又没有后备或警报的组件"
        "：{single_points_of_failure}。每个都列出了它会让什么停止。"
    ),
    # FIN-SD-002
    (
        "Engines compared: {engines_reviewed}. Undeclared shared dependencies: "
        "{undeclared_shared_dependencies}, each listed with the engines that use it."
    ): (
        "比较的引擎：{engines_reviewed}。未声明的共享依赖：{undeclared_shared_dependencies}，每"
        "个都列出了使用它的引擎。"
    ),
    # FIN-SD-003
    (
        "Repeated decision types: {decision_types}. Types whose outcomes are measured against "
        "expectations: {decision_types_with_outcome_feedback}."
    ): (
        "反复出现的决定类型：{decision_types}。结果会与预期对比衡量的类型："
        "{decision_types_with_outcome_feedback}。"
    ),
    # FIN-SD-004
    (
        "Reinforcing loops: {reinforcing_loops}. Loops with a deliberate cap, damping or "
        "delay: {loops_with_limit}."
    ): (
        "自我强化的循环：{reinforcing_loops}。有刻意设置的上限、阻尼或延迟的循环："
        "{loops_with_limit}。"
    ),
    # FIN-SD-005
    (
        "Interfaces reviewed: {interfaces_reviewed}. Silent changes found: "
        "{silent_transformations}, each with the producer change and the consumer assumption "
        "it breaks."
    ): (
        "核查的接口：{interfaces_reviewed}。发现的无提示变化：{silent_transformations}，每项都"
        "列出了生产方的改动和它破坏的使用方假设。"
    ),
    # FIN-SD-006
    (
        "Actions that can repeat: {retried_actions}. Actions not safe to repeat: "
        "{non_idempotent_retried_actions}, each with what doubles."
    ): (
        "可能重复执行的操作：{retried_actions}。重复执行不安全的操作："
        "{non_idempotent_retried_actions}，每个都列出了会被重复的内容。"
    ),
    # FIN-SD-007
    (
        "External call sites: {external_calls}. Without a timeout: {calls_without_timeout}. "
        "Retry loops without limit or backoff: {retry_loops_without_backoff}."
    ): (
        "外部调用点：{external_calls}。没有超时设置的：{calls_without_timeout}。没有次数上限或"
        "退避的重试循环：{retry_loops_without_backoff}。"
    ),
    # FIN-SD-008
    (
        "Outputs written in several steps: {multi_step_publishes}. Without an atomic switch: "
        "{publishes_not_atomic}."
    ): ("分多步写出的输出：{multi_step_publishes}。没有原子切换的：{publishes_not_atomic}。"),
    # FIN-SD-009
    (
        "Cross-source orderings: {cross_source_orderings}. Clock skew up to "
        "{max_clock_skew_seconds}s against a smallest relied-on gap of "
        "{smallest_ordering_gap_seconds}s."
    ): (
        "跨数据源的排序：{cross_source_orderings}。时钟偏差最多 {max_clock_skew_seconds} 秒，而"
        "所依赖的最小时间间隔为 {smallest_ordering_gap_seconds} 秒。"
    ),
    # FIN-SD-010
    (
        "Upstream dependencies: {upstream_dependencies}. With a chosen and tested outage "
        "behaviour: {dependencies_with_defined_degraded_mode}. What each of the others does "
        "now is listed."
    ): (
        "上游依赖：{upstream_dependencies}。选定并测试过中断时行为的："
        "{dependencies_with_defined_degraded_mode}。其余每个依赖目前的行为都已列出。"
    ),
    # FIN-SD-011
    (
        "Calls per run: {fan_out}. Runs finishing after the deadline: "
        "{share_of_runs_over_deadline} of runs."
    ): (
        "每次运行的调用数：{fan_out}。超过截止时间才完成的运行：占全部运行的 "
        "{share_of_runs_over_deadline}。"
    ),
    # FIN-IO-001
    "Runs before data is ready: {runs_before_data_ready}.": (
        "数据就绪前就运行的次数：{runs_before_data_ready}。"
    ),
    # FIN-IO-002
    "Runs on closed days: {runs_on_closed_days}. Calendar check: {job_checks_calendar}.": (
        "休市日运行的次数：{runs_on_closed_days}。是否检查交易日历：{job_checks_calendar}。"
    ),
    # FIN-IO-003
    "Missed runs in 30 days: {missed_runs}. Alert on a missed run: {alerts_on_missed_run}.": (
        "30 天内错过的运行：{missed_runs}。错过运行时是否发出警报：{alerts_on_missed_run}。"
    ),
    # FIN-IO-004
    "Duplicate runs: {duplicate_runs}. Idempotent: {idempotent}.": (
        "重复运行：{duplicate_runs}。是否幂等：{idempotent}。"
    ),
    # FIN-IO-005
    (
        "First month over budget: {month_over_budget_or_beyond}. Months projected: "
        "{months_projected}."
    ): ("第一个超出预算的月份：{month_over_budget_or_beyond}。预测的月数：{months_projected}。"),
    # FIN-IO-006
    "Minute utilisation: {minute_utilization}. Daily utilisation: {day_utilization}.": (
        "每分钟额度使用率：{minute_utilization}。每日额度使用率：{day_utilization}。"
    ),
    # FIN-IO-007
    (
        "Worst-case attempts per call: {worst_case_multiplier}. Backoff with jitter: "
        "{has_backoff_and_jitter}."
    ): (
        "每次调用最坏情况下的尝试次数：{worst_case_multiplier}。是否有带随机抖动的退避："
        "{has_backoff_and_jitter}。"
    ),
    # FIN-IO-008
    "Availability of the chain: {availability}. Target: {target_availability}.": (
        "整条链路的可用性：{availability}。目标：{target_availability}。"
    ),
    # FIN-IO-009
    "95th percentile run: {p95} minutes. Deadline: {deadline_minutes} minutes.": (
        "运行时间的第 95 百分位：{p95} 分钟。截止时间：{deadline_minutes} 分钟。"
    ),
    # FIN-IO-010
    (
        "Expired: {expired}. Expiring within 30 days: {expiring_soon}. Automatic renewal: "
        "{renewal_automated}. Automatic renewals overdue: {overdue_renewals}."
    ): (
        "已过期：{expired}。30 天内到期：{expiring_soon}。是否自动续期：{renewal_automated}。逾"
        "期未完成的自动续期：{overdue_renewals}。"
    ),
    # FIN-IC-001
    (
        "Tracked in local currency: {judged_in_local_currency}. Currency contribution: "
        "{currency_contribution}."
    ): ("是否按当地货币跟踪：{judged_in_local_currency}。汇率的贡献：{currency_contribution}。"),
    # FIN-IC-002
    (
        "Plan leaves out the hedge carry: {plan_ignores_hedge_cost}. Annualised hedge return: "
        "{hedge_return_annualized}."
    ): (
        "计划是否忽略了对冲的持有成本：{plan_ignores_hedge_cost}。对冲的年化收益："
        "{hedge_return_annualized}。"
    ),
    # FIN-IC-003
    "Receipt premium to parity: {premium}. Ratio verified: {ratio_verified}.": (
        "存托凭证相对平价的溢价：{premium}。是否核实了兑换比例：{ratio_verified}。"
    ),
    # FIN-IC-004
    (
        "Operating income change for a 10% stronger reporting currency: "
        "{operating_income_change}. Thesis mentions currency: {thesis_mentions_currency}."
    ): (
        "报告货币升值 10% 时营业利润的变化：{operating_income_change}。论点是否提到汇率："
        "{thesis_mentions_currency}。"
    ),
    # FIN-IC-005
    (
        "Revenue through contractual arrangements: {contract_revenue_share}. Thesis mentions "
        "the structure: {thesis_mentions_structure}."
    ): (
        "通过合约安排取得的营收占比：{contract_revenue_share}。论点是否提到这种结构："
        "{thesis_mentions_structure}。"
    ),
    # FIN-IC-006
    "Insiders control: {insiders_control}. Voting minus economic share: {control_wedge}.": (
        "内部人是否拥有控制权：{insiders_control}。投票权比例减去经济权益比例：{control_wedge}。"
    ),
    # FIN-IC-007
    (
        "Mixes prices across markets: {uses_cross_market_prices}. Share of the US session with "
        "the company's home market closed: {share_of_home_session_with_foreign_closed}."
    ): (
        "是否混用不同市场的价格：{uses_cross_market_prices}。美股交易时段中公司本土市场休市的比"
        "例：{share_of_home_session_with_foreign_closed}。"
    ),
    # FIN-IC-008
    (
        "Plan assumes the peg holds: {plan_treats_rate_as_fixed}. Forward-implied depreciation "
        "a year: {implied_foreign_depreciation}."
    ): (
        "计划是否假设汇率挂钩维持不变：{plan_treats_rate_as_fixed}。远期汇率隐含的每年贬值幅度"
        "：{implied_foreign_depreciation}。"
    ),
    # FIN-IC-009
    (
        "Gross yield quoted: {yield_quoted_gross}. Share of the yield lost after any credit: "
        "{share_of_yield_lost_after_credit}."
    ): (
        "引用的是否为税前收益率：{yield_quoted_gross}。扣除可抵免部分后损失的收益率比例："
        "{share_of_yield_lost_after_credit}。"
    ),
    # FIN-MA-001
    (
        "Uses point-in-time vintages: {uses_vintage_data}. Share of signal dates that flip on "
        "first-release data: {sign_change_share}."
    ): (
        "是否使用当时可得的数据版本：{uses_vintage_data}。改用首次发布数据后信号会翻转的日期比"
        "例：{sign_change_share}。"
    ),
    # FIN-MA-002
    (
        "Move attributed to the release: {move_attributed_to_release}. Compared with "
        "consensus: {consensus_compared}. Standardised surprise: {standardized_surprise}."
    ): (
        "归因于这次数据发布的价格变动：{move_attributed_to_release}。是否与市场预期对比："
        "{consensus_compared}。标准化的意外幅度：{standardized_surprise}。"
    ),
    # FIN-MA-003
    (
        "Headline surprise: {headline_surprise}. Net revision to prior months: "
        "{net_prior_revision}. Revisions addressed: {revisions_considered}."
    ): (
        "头条数字的意外幅度：{headline_surprise}。之前月份的净修订：{net_prior_revision}。是否"
        "考虑了修订：{revisions_considered}。"
    ),
    # FIN-MA-004
    (
        "Projected change in reserves over the horizon: {reserve_change_share}. Liquidity "
        "addressed: {liquidity_considered}."
    ): (
        "预计期间内准备金的变化：{reserve_change_share}。是否考虑了流动性：{liquidity_considered}。"
    ),
    # FIN-MA-005
    (
        "Recession signal used: {curve_signal_used}. Lead-time spread allowed for: "
        "{lead_range_considered}. Position horizon: {position_horizon_months} months."
    ): (
        "是否使用收益率曲线的衰退信号：{curve_signal_used}。是否考虑了领先时间的波动范围："
        "{lead_range_considered}。仓位期限：{position_horizon_months} 个月。"
    ),
    # FIN-MA-006
    (
        "Payoff depends on the policy path: {depends_on_policy_path}. Compared with market "
        "pricing: {market_pricing_compared}. View minus market-implied rate: "
        "{view_vs_market_bp}bp."
    ): (
        "收益是否取决于政策路径：{depends_on_policy_path}。是否与市场定价对比："
        "{market_pricing_compared}。自己的看法减去市场隐含利率：{view_vs_market_bp} 个基点。"
    ),
    # FIN-MA-007
    (
        "Share of the change from the month dropping out: {base_effect_share}. Recent "
        "annualised rate used: {momentum_measure_used}."
    ): (
        "变化中来自基期月份移出的比例：{base_effect_share}。是否使用近期年化增速："
        "{momentum_measure_used}。"
    ),
    # FIN-MA-008
    (
        "Seasonally adjusted: {seasonally_adjusted}. Comparison: {comparison_period}. Share of "
        "the change matching the usual seasonal move: {seasonal_share_of_change}."
    ): (
        "是否经过季节调整：{seasonally_adjusted}。对比期：{comparison_period}。变化中与通常季节"
        "性变动一致的比例：{seasonal_share_of_change}。"
    ),
    # FIN-MA-009
    (
        "Series basis: {series_basis}. Read as real growth: {read_as_real}. Inflation over the "
        "period: {inflation}."
    ): (
        "序列口径：{series_basis}。是否被当作实际增长解读：{read_as_real}。期间通胀：{inflation}。"
    ),
    # FIN-MA-010
    "Independent episodes: {n_independent_episodes}. Uncertainty shown: {uncertainty_shown}.": (
        "独立的历史时段：{n_independent_episodes}。是否展示了不确定性：{uncertainty_shown}。"
    ),
    # FIN-MA-011
    (
        "Breakeven used as expected inflation: {breakeven_used_as_forecast}. Premia addressed: "
        "{premia_adjusted}."
    ): (
        "是否把盈亏平衡通胀率当作通胀预期：{breakeven_used_as_forecast}。是否考虑了风险溢价："
        "{premia_adjusted}。"
    ),
    # FIN-MA-012
    (
        "Range of prescriptions across plausible inputs: {prescription_range_bp}bp. Input "
        "uncertainty shown: {input_uncertainty_shown}."
    ): (
        "在合理输入范围内得出的政策利率区间：{prescription_range_bp} 个基点。是否展示了输入的不"
        "确定性：{input_uncertainty_shown}。"
    ),
    # FIN-MA-013
    (
        "Assumed lag before the policy works: {assumed_effect_lag_months} months. Position "
        "horizon: {position_horizon_months} months."
    ): (
        "假设政策生效前的时滞：{assumed_effect_lag_months} 个月。仓位期限："
        "{position_horizon_months} 个月。"
    ),
    # FIN-MR-001
    (
        "Regimes in the fitting window: {regimes_in_sample}. Today's regime seen in fitting: "
        "{current_regime_in_sample}."
    ): (
        "拟合时段内的市场状态：{regimes_in_sample}。当前状态是否在拟合数据中出现过："
        "{current_regime_in_sample}。"
    ),
    # FIN-MR-002
    (
        "Share of profit from the best regime: {top_regime_pnl_share}. Split by regime shown: "
        "{regime_split_shown}."
    ): (
        "利润中来自表现最好的状态的比例：{top_regime_pnl_share}。是否展示了按状态拆分的结果："
        "{regime_split_shown}。"
    ),
    # FIN-MR-003
    (
        "Relies on bonds offsetting stocks: {relies_on_negative_stock_bond_correlation}. "
        "Highest rolling one-year correlation in history: {max_rolling_correlation}. "
        "Joint-loss scenario tested: {positive_correlation_tested}."
    ): (
        "是否依赖债券抵消股票下跌：{relies_on_negative_stock_bond_correlation}。历史上滚动一年"
        "相关性的最高值：{max_rolling_correlation}。是否测试过股债同跌的情景："
        "{positive_correlation_tested}。"
    ),
    # FIN-MR-004
    (
        "Exit liquidity assumed: {exit_liquidity_assumption}. Days to exit at stressed volume: "
        "{days_to_exit_stressed}."
    ): (
        "假设的退出流动性：{exit_liquidity_assumption}。按压力情况下的成交量退出所需天数："
        "{days_to_exit_stressed}。"
    ),
    # FIN-MR-005
    (
        "Size updated for volatility: {sizing_vol_adjusted}. Current volatility over the "
        "volatility used for sizing: {recent_to_longrun_vol}."
    ): (
        "仓位规模是否随波动率调整：{sizing_vol_adjusted}。当前波动率与定仓所用波动率之比："
        "{recent_to_longrun_vol}。"
    ),
    # FIN-MR-006
    (
        "Break date fixed in advance: {break_date_fixed}. Chow p-value at that date: "
        "{break_p_value}. Searched-date (sup-F) p-value: {sup_f_p_value}. Break handled in the "
        "model: {break_handled}."
    ): (
        "断点日期是否事先确定：{break_date_fixed}。该日期的 Chow 检验 p 值：{break_p_value}。搜"
        "索断点日期（sup-F）的 p 值：{sup_f_p_value}。模型是否处理了结构断点：{break_handled}。"
    ),
    # FIN-MR-007
    (
        "Backtest decisions use regime labels: {regime_labels_in_backtest}. Labels use only "
        "past data: {labels_real_time}. Dates where real-time and full-sample labels differ: "
        "{label_disagreement_share}."
    ): (
        "回测中的决策是否使用了市场状态标签：{regime_labels_in_backtest}。标签是否只用了当时之"
        "前的数据：{labels_real_time}。实时标签与全样本标签不一致的日期比例："
        "{label_disagreement_share}。"
    ),
    # FIN-MR-008
    (
        "Momentum exposure: {momentum_exposure}. Market return over 24 months: "
        "{market_return_24m}. Market volatility: {market_vol_annual}."
    ): (
        "动量敞口：{momentum_exposure}。过去 24 个月的市场收益：{market_return_24m}。市场波动率"
        "：{market_vol_annual}。"
    ),
    # FIN-MR-009
    (
        "Sized from the full-history edge: {sized_from_full_history}. Edge after publication "
        "over edge before: {post_publication_edge_ratio}."
    ): (
        "是否按全部历史的优势来定仓位：{sized_from_full_history}。发表后与发表前的优势之比："
        "{post_publication_edge_ratio}。"
    ),
    # FIN-MR-010
    (
        "Short volatility: {short_volatility_exposure}. Sizing history includes a volatility "
        "spike: {history_includes_vol_spike}."
    ): (
        "是否做空波动率：{short_volatility_exposure}。定仓所用的历史是否包含波动率飙升："
        "{history_includes_vol_spike}。"
    ),
    # FIN-MR-011
    (
        "Uses stop orders: {uses_stop_orders}. Gap fills modelled: {gap_fills_modelled}. Worst "
        "historical fill beyond the stop: {worst_gap_through_stop}."
    ): (
        "是否使用止损单：{uses_stop_orders}。是否模拟了跳空成交：{gap_fills_modelled}。历史上越"
        "过止损价最远的成交：{worst_gap_through_stop}。"
    ),
    # FIN-ML-001
    (
        "Splits reviewed: {splits_reviewed}. With future data in training: "
        "{splits_with_future_in_train}; the purged walk-forward score is reported beside the "
        "original."
    ): (
        "核查的数据划分：{splits_reviewed}。训练集中含有未来数据的："
        "{splits_with_future_in_train}；清除重叠后的滚动前推得分与原得分并列报告。"
    ),
    # FIN-ML-002
    (
        "Time-series models: {time_series_models}. Scored with shuffled k-fold: "
        "{models_scored_with_shuffled_cv}; time-ordered scores are listed beside them."
    ): (
        "时间序列模型：{time_series_models}。用打乱顺序的 k 折交叉验证打分的："
        "{models_scored_with_shuffled_cv}；按时间顺序的得分与之并列。"
    ),
    # FIN-ML-003
    (
        "Features traced: {features_reviewed}. Using later data: {features_using_later_data}. "
        "Preprocessing fitted on all data: {preprocessing_fitted_on_all_data}."
    ): (
        "追溯的特征：{features_reviewed}。用到了之后才有的数据的：{features_using_later_data}。"
        "预处理是否在全部数据上拟合：{preprocessing_fitted_on_all_data}。"
    ),
    # FIN-ML-004
    (
        "Features compared: {features_monitored}. Drifted materially: {features_drifted}, each "
        "with its shift and the change in live error."
    ): (
        "对比的特征：{features_monitored}。发生明显漂移的：{features_drifted}，每个都列出了偏移"
        "幅度和实盘误差的变化。"
    ),
    # FIN-ML-005
    (
        "Training rows: {training_rows}. From the model's own picks: {rows_from_own_picks}. "
        "From random or independent selection: {exploration_rows}."
    ): (
        "训练数据行数：{training_rows}。来自模型自己挑选的：{rows_from_own_picks}。来自随机或独"
        "立选择的：{exploration_rows}。"
    ),
    # FIN-ML-006
    (
        "Event rate: {positive_rate}. Headline metric: {headline_metric}; precision, recall "
        "and the majority-class baseline are listed beside it."
    ): (
        "事件发生率：{positive_rate}。主要指标：{headline_metric}；精确率、召回率和多数类基准与"
        "之并列。"
    ),
    # FIN-ML-007
    (
        "Scores used as probabilities: {scores_used_as_probabilities}. Calibration error on {n}"
        " held-out outcomes: {expected_calibration_error}."
    ): (
        "是否把得分当作概率使用：{scores_used_as_probabilities}。在 {n} 个留出结果上的校准误差"
        "：{expected_calibration_error}。"
    ),
    # FIN-ML-008
    (
        "Configurations tried: {configurations_tried}. Reported score measured on the "
        "selection data: {reported_on_selection_data}; the untouched-data score is listed "
        "beside it."
    ): (
        "尝试过的配置：{configurations_tried}。报告的得分是否在用于挑选的数据上测得："
        "{reported_on_selection_data}；未使用过的数据上的得分与之并列。"
    ),
    # FIN-ML-009
    (
        "Complex models: {complex_models}. Compared with a simple baseline out of sample: "
        "{models_compared_with_simple_baseline}."
    ): (
        "复杂模型：{complex_models}。在样本外与简单基准做过对比的："
        "{models_compared_with_simple_baseline}。"
    ),
    # FIN-ML-010
    (
        "Features compared: {features_compared}. Mismatched between training and live: "
        "{features_mismatched}, each with an example row."
    ): (
        "对比的特征：{features_compared}。训练与实盘不一致的：{features_mismatched}，每个都附有"
        "一行示例。"
    ),
    # FIN-ML-011
    (
        "Claims from feature importance: {importance_claims}. Tested by ablation or an "
        "independent check: {claims_tested_by_ablation}."
    ): (
        "基于特征重要性的结论：{importance_claims}。经过消融或独立检验的："
        "{claims_tested_by_ablation}。"
    ),
    # FIN-ML-012
    (
        "Models compared: {models_compared}. Training runs per model: {training_runs_per_model}"
        ". Lead of the chosen model: {score_gap}; spread of its score across runs: {run_spread}"
        "."
    ): (
        "对比的模型：{models_compared}。每个模型的训练次数：{training_runs_per_model}。所选模型"
        "的领先幅度：{score_gap}；它在不同训练中的得分波动：{run_spread}。"
    ),
    # FIN-MO-001
    (
        "Assumptions tested: {assumptions_tested}. Assumptions that alone reverse the decision "
        "within a plausible range: {assumptions_that_flip_decision}, each with the value where "
        "it flips."
    ): (
        "测试的假设：{assumptions_tested}。在合理范围内单独就能反转决定的假设："
        "{assumptions_that_flip_decision}，每个都列出了导致反转的数值。"
    ),
    # FIN-MO-002
    (
        "Models in use: {models_in_use}. With scheduled outcomes analysis: "
        "{models_with_outcomes_analysis}."
    ): ("在用的模型：{models_in_use}。定期做结果分析的：{models_with_outcomes_analysis}。"),
    # FIN-MO-003
    (
        "Models in use: {models_in_use}. Compared with a challenger: {models_with_challenger}; "
        "where a challenger was run, disagreements that change the decision are listed."
    ): (
        "在用的模型：{models_in_use}。与挑战者模型对比过的：{models_with_challenger}；运行过挑"
        "战者模型的，会改变决定的分歧都已列出。"
    ),
    # FIN-MO-004
    (
        "Uses reviewed: {uses_reviewed}. Outside the fitted or validated range: "
        "{uses_outside_scope}, each with the input that is out of range."
    ): (
        "核查的使用场景：{uses_reviewed}。超出拟合或验证范围的：{uses_outside_scope}，每个都列"
        "出了超出范围的输入。"
    ),
    # FIN-MO-005
    (
        "Model-to-model links: {chain_links}. Passing on uncertainty: "
        "{links_passing_uncertainty}; the propagated spread of the final output is reported."
    ): (
        "模型之间的衔接：{chain_links}。传递了不确定性的：{links_passing_uncertainty}；最终输出"
        "经传递后的波动范围已报告。"
    ),
    # FIN-MO-006
    "Overrides found: {overrides}. Recorded and scored against the outcome: {overrides_scored}.": (
        "发现的人为改动：{overrides}。有记录并按结果评分的：{overrides_scored}。"
    ),
    # FIN-MO-007
    (
        "Models on decision paths: {models_found}. Documented with purpose, inputs, "
        "assumptions and limits: {models_documented}. Drafts for the rest are attached."
    ): (
        "决策路径上的模型：{models_found}。写明了用途、输入、假设和限制的：{models_documented}"
        "。其余模型的草稿已附上。"
    ),
    # FIN-MO-008
    (
        "Fits compared: {refits_compared}. Parameters tested: {parameters_tested}. Parameters "
        "whose change exceeds twice its standard error, or that fail a stability test: "
        "{unstable_parameters}."
    ): (
        "对比的拟合结果：{refits_compared}。测试的参数：{parameters_tested}。变化超过两倍标准误"
        "或未通过稳定性检验的参数：{unstable_parameters}。"
    ),
    # FIN-MO-009
    "Re-runs: {reruns}. Outside tolerance: {reruns_outside_tolerance}, each with its cause.": (
        "重新运行：{reruns}。超出容差的：{reruns_outside_tolerance}，每个都列出了原因。"
    ),
    # FIN-MO-010
    (
        "Model outputs shown: {outputs_displayed}. Shown with uncertainty or limits: "
        "{outputs_with_uncertainty}; computed intervals for the others are attached."
    ): (
        "显示的模型输出：{outputs_displayed}。附有不确定性或限制说明的："
        "{outputs_with_uncertainty}；其余输出算出的区间已附上。"
    ),
    # FIN-MO-011
    (
        "Material model changes: {material_model_changes}. Followed by validation: "
        "{changes_revalidated}."
    ): ("重大的模型修改：{material_model_changes}。之后做过验证的：{changes_revalidated}。"),
    # FIN-OF-001
    "Share of the cited volume with a known side: {share_classified}.": (
        "引用的成交量中能确定买卖方向的比例：{share_classified}。"
    ),
    # FIN-OF-002
    (
        "Read as new positions: {flow_read_as_new_positions}; open interest did not rise, so "
        "all of it could be closing: {could_all_be_closing}."
    ): (
        "是否被解读为新开仓：{flow_read_as_new_positions}；未平仓量没有增加，所以可能全部是平仓"
        "：{could_all_be_closing}。"
    ),
    # FIN-OF-003
    "Prints matching the cited trade in time and size: {matching_leg_prints}.": (
        "时间和数量都与引用交易相符的成交记录：{matching_leg_prints}。"
    ),
    # FIN-OF-004
    "Flow is totalled by {flow_measure}, not delta.": (
        "资金流按 {flow_measure} 加总，而不是按 Delta。"
    ),
    # FIN-OF-005
    (
        "Gamma sign used in the decision: {gamma_sign_used}; positioning data supporting the "
        "dealer side: {positioning_evidence}."
    ): (
        "决策中使用的 Gamma 方向：{gamma_sign_used}；支持做市商一方仓位判断的持仓数据："
        "{positioning_evidence}。"
    ),
    # FIN-OF-006
    "Today's volume as a share of this morning's open interest: {volume_to_open_interest}.": (
        "今天的成交量占今早未平仓量的比例：{volume_to_open_interest}。"
    ),
    # FIN-OF-007
    "Baseline length: {baseline_days} trading days.": "基准期长度：{baseline_days} 个交易日。",
    # FIN-OF-008
    "Put/call ratio used: {put_call_ratio_used}; pools index options: {includes_index_options}.": (
        "使用的看跌/看涨比率：{put_call_ratio_used}；是否混入了指数期权：{includes_index_options}。"
    ),
    # FIN-OF-009
    "Past alerts with outcomes: {tested_events}.": "有结果的过往提醒：{tested_events}。",
    # FIN-OM-001
    "Claimed edge: {claimed_edge}. Expected value at offered odds: {ev_at_offered_odds}.": (
        "声称的优势：{claimed_edge}。按提供的赔率计算的期望值：{ev_at_offered_odds}。"
    ),
    # FIN-OM-002
    "Uses parlays: {uses_parlays}. House edge on the parlay: {house_edge}.": (
        "是否使用串关：{uses_parlays}。串关的庄家优势：{house_edge}。"
    ),
    # FIN-OM-003
    (
        "Same game: {legs_from_same_game}. Correlation: {pearson}. Independence assumed: "
        "{model_assumes_independence}."
    ): (
        "是否同一场比赛：{legs_from_same_game}。相关性：{pearson}。是否假设相互独立："
        "{model_assumes_independence}。"
    ),
    # FIN-OM-004
    "Annualised expected return: {annualized_return}. Cash rate: {cash_rate}.": (
        "年化预期收益：{annualized_return}。现金利率：{cash_rate}。"
    ),
    # FIN-OM-005
    "Claims edge: {claims_edge}. Mean closing line value: {mean_clv} over {n} bets.": (
        "是否声称有优势：{claims_edge}。{n} 次投注的平均收盘赔率价值（CLV）：{mean_clv}。"
    ),
    # FIN-OM-006
    (
        "Raising stakes: {raising_stakes}. Lower bound of win rate: {observed_lower}. "
        "Break-even: {breakeven_win_rate}."
    ): (
        "是否在加大注额：{raising_stakes}。胜率的下限：{observed_lower}。盈亏平衡胜率："
        "{breakeven_win_rate}。"
    ),
    # FIN-OM-007
    "Stake: {stake_fraction}. Kelly fraction: {full_kelly}.": (
        "注额：{stake_fraction}。凯利比例：{full_kelly}。"
    ),
    # FIN-OM-008
    (
        "Funding left out: {plan_ignores_funding}. Annualised funding cost: "
        "{annualized_cost_to_side}."
    ): ("是否忽略了资金费率：{plan_ignores_funding}。年化资金成本：{annualized_cost_to_side}。"),
    # FIN-OM-009
    "Chance of touching liquidation: {touch_probability}.": (
        "触及强平价的概率：{touch_probability}。"
    ),
    # FIN-PP-001
    (
        "Revenue exposed to the policy: {policy_exposed_revenue_share}. Effect measured: "
        "{exposure_measured}."
    ): (
        "受政策影响的营收占比：{policy_exposed_revenue_share}。是否测量了影响："
        "{exposure_measured}。"
    ),
    # FIN-PP-002
    (
        "Probability of the needed outcome: {outcome_probability}. Plan has no case for the "
        "other outcome: {position_assumes_outcome}. Loss if wrong, share of account: "
        "{loss_if_wrong_share}."
    ): (
        "所需结果出现的概率：{outcome_probability}。计划没有应对另一种结果的方案："
        "{position_assumes_outcome}。判断错误时的亏损（占账户比例）：{loss_if_wrong_share}。"
    ),
    # FIN-PP-003
    "Stage of the measure: {rule_stage}. Treated as in force: {treated_as_in_force}.": (
        "这项措施所处的阶段：{rule_stage}。是否被当作已生效：{treated_as_in_force}。"
    ),
    # FIN-PP-004
    (
        "Entered after the announcement: {entry_after_announcement}. Share of the move before "
        "the announcement: {pre_announcement_move_share}. Typical abnormal return after this "
        "entry time: {post_entry_abnormal_return}."
    ): (
        "是否在公告后才入场：{entry_after_announcement}。公告前已完成的涨跌幅占比："
        "{pre_announcement_move_share}。在这个入场时间之后通常的超额收益："
        "{post_entry_abnormal_return}。"
    ),
    # FIN-PP-005
    (
        "Imported share of costs under the tariff: {affected_import_share_of_cogs}. Tariff "
        "rate: {tariff_rate}. Incidence backed by evidence: {incidence_sourced}."
    ): (
        "受关税影响的进口在成本中的占比：{affected_import_share_of_cogs}。关税税率："
        "{tariff_rate}。成本由谁承担是否有证据支持：{incidence_sourced}。"
    ),
    # FIN-PP-006
    (
        "Key supplier or customer in the policy's scope: {key_counterparty_in_scope}. Knock-on "
        "effect measured: {counterparty_exposure_measured}."
    ): (
        "关键供应商或客户是否在政策范围内：{key_counterparty_in_scope}。是否测量了连带影响："
        "{counterparty_exposure_measured}。"
    ),
    # FIN-PP-007
    (
        "Second request issued: {second_request_issued}. Assumed days to close: "
        "{assumed_days_to_close}. Completion probability implied by the price: "
        "{implied_completion_probability}."
    ): (
        "是否收到第二次信息要求：{second_request_issued}。假设的完成交易天数："
        "{assumed_days_to_close}。价格隐含的完成概率：{implied_completion_probability}。"
    ),
    # FIN-PP-008
    (
        "Relevant policy dates before the position closes: {scheduled_policy_events_in_horizon}"
        ". Dates addressed in the plan: {events_considered}."
    ): (
        "平仓前相关的政策日期：{scheduled_policy_events_in_horizon}。计划中考虑了的日期："
        "{events_considered}。"
    ),
    # FIN-PP-009
    (
        "Political event before expiry: {event_in_option_life}. Event premium separated out: "
        "{event_premium_measured}."
    ): (
        "到期前是否有政治事件：{event_in_option_life}。是否单独算出了事件溢价："
        "{event_premium_measured}。"
    ),
    # FIN-PP-010
    "Evidence for the link: {mapping_evidence}. Comparable episodes: {n_historical_episodes}.": (
        "这种关联的证据：{mapping_evidence}。可比的历史时段：{n_historical_episodes}。"
    ),
    # FIN-PP-011
    (
        "Acts on policy headlines: {acts_on_headlines}. Confirms against the primary source: "
        "{primary_source_check}."
    ): (
        "是否根据政策新闻标题操作：{acts_on_headlines}。是否与原始来源核对："
        "{primary_source_check}。"
    ),
    # FIN-PP-012
    (
        "Ends or is reviewed within the horizon: {sunset_within_horizon}. Model keeps it "
        "throughout: {model_assumes_permanent}."
    ): (
        "是否在期限内到期或接受复审：{sunset_within_horizon}。模型是否一直假设它有效："
        "{model_assumes_permanent}。"
    ),
    # FIN-SI-001
    (
        "Largest customer's share of revenue: {top1_share}. Customers at or above 10%: "
        "{above_threshold}."
    ): ("最大客户的营收占比：{top1_share}。占比达到或超过 10% 的客户：{above_threshold}。"),
    # FIN-SI-002
    (
        "Sole-source critical inputs: {sole_source_inputs}. Months to qualify an alternative: "
        "{months_to_qualify_alternative}."
    ): (
        "只有单一来源的关键投入：{sole_source_inputs}。认证替代来源所需月数："
        "{months_to_qualify_alternative}。"
    ),
    # FIN-SI-003
    (
        "Margin held constant in the forecast: {margin_held_constant}. Degree of operating "
        "leverage: {degree_of_operating_leverage}."
    ): (
        "预测中利润率是否保持不变：{margin_held_constant}。经营杠杆系数："
        "{degree_of_operating_leverage}。"
    ),
    # FIN-SI-004
    (
        "Cyclical: {is_cyclical}. Current margin percentile in its history: {percentile}. "
        "Valued on current earnings: {values_on_current_earnings}."
    ): (
        "是否周期性行业：{is_cyclical}。当前利润率在其历史中的百分位：{percentile}。是否按当前"
        "盈利估值：{values_on_current_earnings}。"
    ),
    # FIN-SI-005
    (
        "Operating income change for a 20% input price rise: {operating_income_change_share}. "
        "Thesis mentions input costs: {thesis_mentions_input_costs}."
    ): (
        "投入价格上涨 20% 时营业利润的变化：{operating_income_change_share}。论点是否提到投入成"
        "本：{thesis_mentions_input_costs}。"
    ),
    # FIN-SI-006
    (
        "Average revenue-mix overlap with peers: {mean_overlap}. Peers sharing less than half: "
        "{peers_below_threshold}."
    ): ("与同行营收结构的平均重叠：{mean_overlap}。重叠不到一半的同行：{peers_below_threshold}。"),
    # FIN-SI-007
    (
        "Variance explained by the sector: {r_squared}. Thesis is company-specific: "
        "{thesis_is_company_specific}."
    ): ("行业能解释的方差：{r_squared}。论点是否针对公司自身：{thesis_is_company_specific}。"),
    # FIN-SI-008
    (
        "Inventory growth minus cost-of-sales growth: {inventory_minus_cogs_growth}. Change in "
        "industry inventory days: {industry_inventory_days_change}."
    ): (
        "存货增速减去销售成本增速：{inventory_minus_cogs_growth}。行业存货天数的变化："
        "{industry_inventory_days_change}。"
    ),
    # FIN-SI-009
    (
        "Operating income change if the largest customer is lost: {operating_income_change}. "
        "Downside case includes it: {downside_includes_customer_loss}."
    ): (
        "失去最大客户时营业利润的变化：{operating_income_change}。下行情景是否包含这种情况："
        "{downside_includes_customer_loss}。"
    ),
    # FIN-SW-001
    (
        "Tests reviewed: {tests_reviewed}. Tests that cannot fail on a wrong result: "
        "{tests_without_meaningful_assertion}, each listed with the code it claims to cover."
    ): (
        "核查的测试：{tests_reviewed}。结果错误时也不会失败的测试："
        "{tests_without_meaningful_assertion}，每个都列出了它声称覆盖的代码。"
    ),
    # FIN-SW-002
    "Mutants run: {mutants_run}. Survived: {mutants_survived}, each with the changed line.": (
        "运行的变异体：{mutants_run}。存活的：{mutants_survived}，每个都列出了被改动的行。"
    ),
    # FIN-SW-003
    (
        "CI runs read: {runs_reviewed}. Flaky tests retried, skipped or quarantined without a "
        "fix: {flaky_tests_unresolved}, each with its likely cause."
    ): (
        "读取的 CI 运行：{runs_reviewed}。不稳定却只被重试、跳过或隔离而没有修复的测试："
        "{flaky_tests_unresolved}，每个都列出了可能的原因。"
    ),
    # FIN-SW-004
    (
        "Dependencies scanned: {dependencies_scanned}. With a known vulnerability in the "
        "installed version: {vulnerable_dependencies}, each with the advisory, reachability "
        "and fixed version."
    ): (
        "扫描的依赖：{dependencies_scanned}。已安装版本存在已知漏洞的："
        "{vulnerable_dependencies}，每个都列出了安全公告、是否可被触及和修复版本。"
    ),
    # FIN-SW-005
    (
        "Lockfile used by installs: {lockfile_present}. Direct dependencies installed "
        "unpinned: {unpinned_direct_dependencies}."
    ): (
        "安装时是否使用锁定文件：{lockfile_present}。未固定版本安装的直接依赖："
        "{unpinned_direct_dependencies}。"
    ),
    # FIN-SW-006
    (
        "Claims checked: {documented_claims_checked}. Contradicted by the code: "
        "{claims_contradicted}, each with the doc line, the code line and which changed last."
    ): (
        "核查的文档说法：{documented_claims_checked}。与代码矛盾的：{claims_contradicted}，每个"
        "都列出了文档行、代码行以及哪一方最后修改。"
    ),
    # FIN-SW-007
    "Secrets found: {secrets_found}, each with its location and type (values withheld).": (
        "发现的密钥：{secrets_found}，每个都列出了位置和类型（不显示其值）。"
    ),
    # FIN-SW-008
    (
        "Code-running calls: {dangerous_sinks}. Reachable by untrusted input: "
        "{sinks_reachable_by_untrusted_input}, each with the input path."
    ): (
        "会执行代码的调用：{dangerous_sinks}。不可信输入能到达的："
        "{sinks_reachable_by_untrusted_input}，每个都列出了输入路径。"
    ),
    # FIN-SW-009
    (
        "Handlers reviewed: {error_handlers_reviewed}. Handlers that swallow the error: "
        "{handlers_that_swallow}, each with what the output looks like after."
    ): (
        "核查的错误处理：{error_handlers_reviewed}。吞掉错误的：{handlers_that_swallow}，每个都"
        "列出了之后的输出是什么样子。"
    ),
    # FIN-SW-010
    (
        "Merges reviewed: {merges_reviewed}. Without passing checks: "
        "{merges_without_passing_checks}."
    ): ("核查的合并：{merges_reviewed}。检查未通过就合并的：{merges_without_passing_checks}。"),
    # FIN-SW-011
    (
        "Credentials reviewed: {credentials_reviewed}. Broader than their use: "
        "{credentials_broader_than_used}, each with the unused scopes."
    ): (
        "核查的凭据：{credentials_reviewed}。权限超出实际用途的："
        "{credentials_broader_than_used}，每个都列出了未使用的权限范围。"
    ),
    # FIN-SW-012
    (
        "Critical functions: {critical_functions}. With a known-answer test: "
        "{critical_functions_with_known_answer_tests}."
    ): (
        "关键函数：{critical_functions}。有已知答案测试的："
        "{critical_functions_with_known_answer_tests}。"
    ),
    # FIN-UI-001
    "Bar chart: {chart_is_bar}. Lie factor: {lie_factor}.": (
        "是否为柱状图：{chart_is_bar}。失真系数：{lie_factor}。"
    ),
    # FIN-UI-002
    "Most excess decimals: {max_excess_decimals}.": "多余小数位最多的：{max_excess_decimals}。",
    # FIN-UI-003
    "Lowest text contrast: {min_text_contrast}.": "最低的文字对比度：{min_text_contrast}。",
    # FIN-UI-004
    "Colour only: {status_by_colour_only}. Contrast between status colours: {ratio}.": (
        "是否只用颜色表示状态：{status_by_colour_only}。状态颜色之间的对比度：{ratio}。"
    ),
    # FIN-UI-005
    "Labels in collisions: {labels_in_collisions}.": "相互重叠的标签：{labels_in_collisions}。",
    # FIN-UI-006
    "Time to act: {seconds_to_act} seconds. Time available: {seconds_available} seconds.": (
        "做出反应需要的时间：{seconds_to_act} 秒。可用的时间：{seconds_available} 秒。"
    ),
    # FIN-UI-007
    (
        "Labelled relative: {labelled_as_relative}. Shown: {shown_change}. Relative change: "
        "{relative_change}."
    ): (
        "是否标注为相对变化：{labelled_as_relative}。显示的变化：{shown_change}。相对变化："
        "{relative_change}。"
    ),
    # FIN-UI-008
    "Displayed total off by: {off_by} points.": "显示的合计偏差：{off_by} 个百分点。",
    # FIN-UI-009
    (
        "Shows a timestamp: {shows_timestamp}. Oldest data: {data_age_minutes} minutes. "
        "Refresh interval: {refresh_interval_minutes} minutes."
    ): (
        "是否显示时间戳：{shows_timestamp}。最旧的数据：{data_age_minutes} 分钟前。刷新间隔："
        "{refresh_interval_minutes} 分钟。"
    ),
    # FIN-VA-001
    "Share of value from the terminal value: {terminal_share}.": (
        "终值在估值中的占比：{terminal_share}。"
    ),
    # FIN-VA-002
    (
        "Terminal growth: {terminal_growth}. Discount rate: {discount_rate}. Risk-free rate in "
        "the same currency and basis: {risk_free_rate}."
    ): (
        "永续增长率：{terminal_growth}。折现率：{discount_rate}。同一货币和口径下的无风险利率："
        "{risk_free_rate}。"
    ),
    # FIN-VA-003
    (
        "Value change for a one-point rise in the discount rate: {change_rate_up}. Thesis "
        "mentions rates: {thesis_mentions_rates}."
    ): (
        "折现率上升一个百分点时估值的变化：{change_rate_up}。论点是否提到利率："
        "{thesis_mentions_rates}。"
    ),
    # FIN-VA-004
    (
        "Cash flows: {cash_flow_basis}, {cash_flow_currency}. Discount rate: "
        "{discount_rate_basis}, {discount_rate_currency}."
    ): (
        "现金流：{cash_flow_basis}，{cash_flow_currency}。折现率：{discount_rate_basis}，"
        "{discount_rate_currency}。"
    ),
    # FIN-VA-005
    "Omitted claims as a share of reported equity value: {omitted_claims_share}.": (
        "遗漏的索偿权占报告股权价值的比例：{omitted_claims_share}。"
    ),
    # FIN-VA-006
    (
        "Model uses basic shares: {uses_basic_shares}. Effect of dilution on value per share: "
        "{dilution_effect}."
    ): ("模型是否使用基本股数：{uses_basic_shares}。稀释对每股价值的影响：{dilution_effect}。"),
    # FIN-VA-007
    "Growth implied by the price: {implied_growth}. Historical growth: {historical_growth}.": (
        "股价隐含的增长率：{implied_growth}。历史增长率：{historical_growth}。"
    ),
    # FIN-VA-008
    (
        "Comparison uses raw multiples: {compares_raw_multiples}. Cheapest peer changes after "
        "adjusting: {cheapest_changes_after_adjusting}."
    ): (
        "对比是否使用未调整的估值倍数：{compares_raw_multiples}。调整后最便宜的同行是否改变："
        "{cheapest_changes_after_adjusting}。"
    ),
    # FIN-VA-009
    (
        "WACC on book minus market weights: {book_minus_market}. Beta standard error: "
        "{beta_standard_error}."
    ): (
        "按账面权重与按市值权重计算的 WACC 之差：{book_minus_market}。Beta 的标准误："
        "{beta_standard_error}。"
    ),
    # FIN-VA-010
    "Scenarios in the thesis: {scenario_count}. Upside to the target: {target_upside}.": (
        "论点中的情景数：{scenario_count}。距目标价的上涨空间：{target_upside}。"
    ),
    # FIN-VA-011
    (
        "Terminal growth: {terminal_growth}. Growth the reinvestment pays for (reinvestment "
        "rate x return on new capital): {growth_paid_for}."
    ): (
        "永续增长率：{terminal_growth}。再投资能支撑的增长率（再投资率 × 新资本回报率）："
        "{growth_paid_for}。"
    ),
}
