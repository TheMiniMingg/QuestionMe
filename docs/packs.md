# Packs

A pack holds what QuestionMe knows about one domain: cited knowledge, checks
in the roadmap's policy format, and an exam spec. Packs hold knowledge and
checks, not ready-made questions. Code computes every number a check uses.

The public packs live in `src/questionme/packs/<pack_id>/`. Private packs (for
example knowledge about your own systems) live in a private repo and never go in
this repo. Reviews load them beside the built-in ones once you add their folder
(`questionme packs add-folder`), so their `depends_on` resolves; in code,
`load_packs([*builtin_pack_dirs(), private_path])`.

## Turning packs on or off, and packs of your own

Every built-in pack is on unless you turn it off. `questionme packs` changes this
for every review from the next one (settings: `packs.off` and `packs.dirs`):

```
questionme packs list                    every pack: version, topic, checks on, where from
questionme packs off backtesting         a whole pack
questionme packs off FIN-BT-003          one check
questionme packs on FIN-BT-003           back on
questionme packs add-folder ~/my-packs   a pack folder, or a folder of pack folders
questionme packs remove-folder ~/my-packs
```

- **A pack that is off** adds no checks and no knowledge to reviews. Its topic can
  still be questioned by open reasoning; to stop that too, leave the topic out
  (`questionme settings set skip-domains <topics>`, see [review.md](review.md)).
  Exams, `questionme thresholds` and the doctor still see it, so turning it back on
  needs nothing else.
- **A pack of yours with a new id** adds its checks and knowledge to its topic. The
  topic's exam stays the built-in one. Check ids must stay unique across all packs.
- **A pack of yours with a built-in pack's id replaces it.** That is how you edit
  knowledge or checks: copy the built-in folder, change it and raise its `version`.
  Its exam's fingerprint then covers every file in your folder, so the topic waits
  for a new exam run (`questionme exams run <pack id>`), and so does every later
  edit ([exams.md](exams.md#which-topics-are-on)).
- **A pack that does not load** (a bad file, a check id another pack has, a missing
  dependency) is left out with the reason and the rest still load. `questionme packs
  list` and `questionme doctor` show it; `add-folder` refuses such a folder.

## Layout

```
<pack_id>/
  pack.toml          id, name, semver version, domain (0 = core reasoning,
                     1-30 from the roadmap map), wave, check_prefix, depends_on
  sources.toml       every public source the pack cites
  knowledge/*.md     paraphrased notes; every bullet cites [@source-key]
  checks/<ID>.toml   one check per file; the file name is the check id
  exam/spec.toml     exam item families (generated fresh each run, graded by code)
```

## Check format

Each check follows the roadmap policy format:

| Field | Meaning |
|---|---|
| `id`, `title`, `version`, `severity`, `kind` | Stable id (for example `FIN-BT-001`), semver, `critical`/`high`/`medium`/`low`, and a label: `logic_flaw`, `edge_case`, `assumption`, `data_quality`, `missing_context` or `alternative` |
| `[applies_when]` | When the check applies (`text`) and the target tags it matches |
| `[[context_needed]]` | Named facts the trigger uses, each with `type` (`bool`, `int`, `float`, `str`) and `source`. A number fact also gives its `unit`: `fraction` (0.05 for 5%), `percent` (5 for 5%), `bp` (basis points) or `number` (anything else: a ratio, days, money). A fact read from evidence that shows "5%" or "500 bp" is stored in its own unit, so a `fraction` threshold such as `< 0.03` works whichever way the source writes it. Every `float` fact in a built-in pack says its unit |
| `[investigate]` | Steps the tools take, and the calculation capabilities (`calcs`) they need |
| `[trigger]` | `expr`, a boolean expression over the facts, a plain `text`, and `basis`: where its thresholds come from (see below) |
| `[finding]` | What the tools established, stated as a finding, never a question |
| `[question]` | The judgement left for the user, and `why_it_matters` |
| `[resolving_evidence]` | What evidence closes it |
| `[[reopen]]` | How big a change in a fact reopens it (`relative`, `absolute` or `any`). A change that flips the outcome (triggered to clear or back) always reopens |
| `[[fixtures]]` | Regression fixtures: facts and the expected outcome |
| `knowledge`, `sources` | The knowledge docs and sources the check rests on |

### Never ask what the tools can answer

Every fact has a `source`. A `tool` fact is something QuestionMe establishes
itself (reading code, recomputing in the sandbox, querying free data). A
`user` fact is something only the user can say (intent, a plan, a
judgement). While a `tool` fact is missing, the review keeps investigating; it
never asks the user for it. Only a missing `user` fact may become a context
question. When a check triggers, the tools' result is reported as the
**finding**, and the judgement in **question** is put to the user with the
finding shown as evidence (listed first under what was checked).
`Check.missing_facts(facts, "tool" | "user")` gives each list.

A `tool` fact is established in one of two ways: a tested calculation's output with the
same name, or a value the model read from the evidence and quoted, where every number must
appear in the quote and the quote in the evidence. A count (`int`) may instead list the
things it counts: each must appear in the evidence, and the value is how many distinct
ones were listed, so a count need not be written out in the source. A count of zero, like
a yes or no, rests on a quote of what was looked at. A model-read fact that fails these
checks is left unknown, never guessed.

Findings and questions use `{fact}` placeholders. A check can fire on one side
of an `or` while a fact on the other side is still unmeasured; that
placeholder renders as "not measured". Write findings as short labelled
values so they read correctly either way, and keep questions free of facts a
firing branch may lack (a test enforces this on every triggered fixture).

### Trigger expressions

Triggers use a small, whitelisted subset of Python: literals, fact names,
comparisons (including `in` with a literal list), `and`/`or`/`not`, `+ - * / %`
and `abs`, `min`, `max`. Attribute access, subscripts and every other call are
rejected when the pack loads, so pack text can never run code.

Evaluation is three-valued. A fact that is absent, `None` or NaN is unknown,
never zero. `False and unknown` is false and `True or unknown` is true;
anything else involving unknown stays unknown, and an unknown trigger gives
`insufficient_context`, not `clear`. A zero denominator also gives
`insufficient_context`. Outcomes are `triggered`, `clear` and
`insufficient_context`.

### Where thresholds come from

`[trigger] basis` says where each number in `expr` comes from. It either cites
the sources that give the threshold (`[@key]`, optionally with a locator such
as `[@hull-2021, ch. 19]`), or starts with `Design choice:` and gives the
reasoning, so a judgement call is never dressed up as a sourced fact. The
loader rejects a basis that does neither, or that cites an unknown source.
The field is optional in the format; each wave's tests require it for that
wave's audited packs.

Every threshold of every pack, with its key, default, kind (judgement call or
from a source), the basis that gives it and a fixture that fires, is listed in
[thresholds.md](thresholds.md). That file is generated from the packs, and a
test fails when the two disagree: after changing a trigger, its basis or its
fixtures, run `questionme thresholds doc --write docs/thresholds.md` and commit
the result. Users can change any threshold for themselves
(`questionme thresholds set`), so a key is part of the format: renaming the fact
a number is compared with renames its key, and `questionme doctor` then flags
the old setting.

### Fixtures

Every check needs at least one fixture for each outcome. `tests/packs` runs
them all, so a change to a trigger that breaks an expected outcome fails CI.

## Knowledge and citations

Knowledge is paraphrased from public sources (regulators, exchanges, standard
texts and peer-reviewed papers), never copied. Every bullet in a knowledge
file must cite at least one source key, every key must exist in the pack's
`sources.toml` (or a pack it depends on), and every listed source must be
cited somewhere. Papers and books need authors; every source needs a URL or a
venue so it can be found. A citation may carry a locator after a comma, such as
`[@hull-2021, ch. 19]` or `[@sec-rule-15c3-1, (c)(2)]`, to point at a chapter,
section, table or page.

Every claim should rest on at least two independent sources that agree, each
read for the claim it supports, not cited from memory. Where two sources
disagree, the authoritative primary source (statute, regulator rule, standard
or original study) wins and the knowledge says so. Audited packs enforce this
in their wave's tests; audit logs are in [audits/](audits/).

`under_corroborated(packs)` in `packs/loader.py` lists the bullets that fall
short; pass a wave's packs and the packs they depend on, since a claim may cite
a dependency's sources. It counts independent sources, not keys: sources that
share an author count once, even through a chain of co-authors (two papers from
one research group do not corroborate each other), and author names are
matched ignoring accents, case and middle initials. Sources without authors, such as a rule and
the regulator's guidance on it, count separately. A claim that only primary
law or a single official specification can state goes on that wave's
commented allow-list rather than gaining a padded second citation.

## Exams

`exam/spec.toml` lists item families. Each family states the judgement it
tests, how items are generated, what is randomised on every run, the correct
answer, and `answer_check`: `calc:<capability>` (graded by a tested
calculation function) or `rubric:<name>`. Each pack has at least one
`planted_flaw` family. Generators, grading and model runs are described in
[exams.md](exams.md); held-out items stay in the private repo.

## Calculation capabilities the packs need

Checks and exams name calculation capabilities, not functions. The sandbox
maps each name to a tested function. Wave 1 needs these:

`adf_test`, `arch_lm_test`, `assignment_scenario`, `availability_timing_test`, `bad_tick_scan`, `bayes_posterior`, `bayesian_update`, `binomial_american`, `black_scholes`, `block_bootstrap`, `bond_risk`, `book_walk_cost`, `breakeven_win_rate`, `brier_score`, `calendar_replay`, `calibration_table`, `carried_value_scan`, `clt_approximation_error`, `conditional_vs_base_rate`, `contribution_breakdown`, `correlation`, `cost_sensitivity`, `covariance_shrinkage`, `cross_validation`, `curve_bootstrap`, `decimal_reconciliation`, `deflated_sharpe_ratio`, `density_integral`, `distance_in_expected_moves`, `dividend_schedule`, `duplicate_scan`, `edge_interval`, `effect_size_interval`, `effective_sample_size`, `eigen_decomposition`, `empirical_tail_frequency`, `engle_granger_test`, `evt_pot_fit`, `ex_event_iv`, `expected_move`, `extrapolation_scan`, `factor_regression`, `fd_stability_check`, `fill_gap`, `fill_rule_sensitivity`, `fill_source_breakdown`, `filled_only_record`, `finite_difference_greeks`, `float_comparison_scan`, `freshness_history`, `gamblers_ruin`, `garch_forecast`, `greeks`, `half_life`, `halt_replay`, `hedged_pnl_simulation`, `hessian_analysis`, `idempotence_test`, `implementation_shortfall`, `implied_density`, `implied_event_move`, `implied_volatility`, `interpolation_overshoot`, `intraday_spread_profile`, `iv_bid_ask_range`, `iv_by_strike`, `jump_detection`, `jump_diffusion_price`, `jump_test`, `kelly_fraction`, `lie_factor`, `log_growth`, `logistic_fit`, `markouts`, `markov_chain_stats`, `min_variance_hedge_ratio`, `missing_rate`, `model_vs_quote_gap`, `moments`, `monte_carlo_error`, `multi_start_optimize`, `multiple_testing_correction`, `nearest_correlation`, `newey_west_tstat`, `no_arbitrage_bounds`, `ols_regression`, `optimizer_diagnostics`, `option_price`, `payoff_decomposition`, `power_analysis`, `price_improvement`, `prior_sensitivity`, `probability_of_backtest_overfitting`, `purged_split_check`, `qp_portfolio`, `quote_staleness`, `random_entry_baseline`, `rate_conversion`, `realised_cost`, `realised_volatility`, `rerun_with_missing_preserved`, `resampled_weights`, `residual_diagnostics`, `results_by_version`, `risk_neutral_probability`, `ruin_probability`, `scenario_grid`, `scoring_rules`, `sharpe_standard_error`, `sizing_sequence_scan`, `solver_audit`, `spread_stats`, `stratified_comparison`, `stress_correlation`, `stress_replay`, `summary_statistics`, `table_recompute`, `tail_dependence`, `taylor_vs_full_reval`, `theta_projection`, `time_to_expiry`, `time_value`, `tree_convergence`, `unadjusted_filter_rerun`, `unit_range_scan`, `universe_rebuild`, `var_backtest`, `var_es`, `vintage_comparison`, `vol_clustering_test`, `wilson_interval`, `window_sensitivity`

## Wave 3 packs

- Fundamentals, valuation, flows, sector and currency (domains 12, 13, 14, 16, 18): [packs-wave3-equities.md](packs-wave3-equities.md)
- Broker and tax, other markets, operations and UI (domains 19, 20, 24, 26): [packs-wave3-operations.md](packs-wave3-operations.md)

## Wave 2 packs

- Markets (and the capabilities they add): [packs-wave2-markets.md](packs-wave2-markets.md)
- Engineering, ML and modeling (domains 21, 22, 23, 25, 28, 29): [packs-wave2-engineering.md](packs-wave2-engineering.md)
- Fixed income, macro, policy and regimes: [packs-wave2-fixed-income-macro.md](packs-wave2-fixed-income-macro.md)

## Wave 1 packs

### Core reasoning: logic, edge cases and assumptions (`core_reasoning@0.4.0`, domain 0)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-CR-001 | high | assumption | A key assumption carries the conclusion without a source |
| FIN-CR-002 | medium | edge_case | Boundary inputs are not tested |
| FIN-CR-003 | high | logic_flaw | A claim is contradicted by its own cited evidence |
| FIN-CR-004 | medium | alternative | No alternative or do-nothing comparison |
| FIN-CR-005 | high | logic_flaw | Declared intent differs from observed behaviour |
| FIN-CR-006 | medium | assumption | No condition would show the plan is wrong |
| FIN-CR-007 | medium | logic_flaw | A thesis needs several things to all go right |

### Probability, statistics, econometrics and data analysis (`probability@0.6.0`, domain 1)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-PS-001 | high | logic_flaw | Many signals tested with no multiple-testing correction |
| FIN-PS-002 | high | edge_case | Win rate or edge claimed from a tiny sample |
| FIN-PS-003 | high | logic_flaw | Overlapping windows treated as independent |
| FIN-PS-004 | high | logic_flaw | Best of many backtests reported at face value |
| FIN-PS-005 | medium | assumption | Normal returns assumed where tails are fat |
| FIN-PS-006 | medium | missing_context | Stated probabilities never scored against outcomes |
| FIN-PS-007 | medium | logic_flaw | Conditional claim made without its base rate |
| FIN-PS-008 | high | assumption | Size set from a point estimate of edge |
| FIN-PS-009 | medium | data_quality | An average hides the spread behind it |
| FIN-PS-010 | medium | data_quality | A chart distorts the size or timing of the effect |
| FIN-PS-011 | high | logic_flaw | A total reverses inside its subgroups |
| FIN-PS-012 | high | logic_flaw | A regression between trending series (spurious regression) |
| FIN-PS-013 | high | assumption | A spread assumed to keep reverting |
| FIN-PS-014 | medium | assumption | Constant volatility used while volatility clusters |
| FIN-PS-015 | medium | logic_flaw | Significance from standard errors the residuals do not support |
| FIN-PS-016 | medium | edge_case | A classifier fitted with too few events per predictor |
| FIN-PS-017 | medium | assumption | A prior carries the conclusion |
| FIN-PS-018 | medium | logic_flaw | Statistically significant but too small to matter |
| FIN-PS-019 | medium | edge_case | Regime probabilities from a handful of switches |
| FIN-PS-020 | high | missing_context | Value at Risk shown without the loss beyond it |
| FIN-PS-021 | high | assumption | Value at Risk exceeded more often than it says |
| FIN-PS-022 | high | assumption | Diversification counted at calm-market correlations |
| FIN-PS-023 | medium | edge_case | An extreme loss estimated from too few extremes |
| FIN-PS-024 | high | logic_flaw | A positive-expectancy bet that still shrinks capital |
| FIN-PS-025 | high | edge_case | Size raised after losses (martingale betting) |

### Stochastic calculus, derivatives pricing, financial engineering and trade design (`derivatives@0.5.0`, domain 2)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-DV-001 | high | edge_case | Short call can be assigned early ahead of a dividend |
| FIN-DV-002 | high | edge_case | Short option near the strike into expiry (pin risk) |
| FIN-DV-003 | high | assumption | Long premium through an event without modelling volatility crush |
| FIN-DV-004 | medium | assumption | Calendar versus trading time is unclear across non-trading days |
| FIN-DV-005 | high | logic_flaw | European formula used for an American option where it matters |
| FIN-DV-006 | medium | logic_flaw | Risk-neutral odds presented as a forecast |
| FIN-DV-007 | medium | edge_case | Short gamma near expiry judged from a single point |
| FIN-DV-008 | medium | data_quality | Implied volatility backed out of stale, wide or mismatched prices |
| FIN-DV-009 | medium | edge_case | Spread risk assumes the legs stay together |
| FIN-DV-010 | medium | assumption | A hedge assumed to be perfect |
| FIN-DV-011 | medium | missing_context | A packaged payoff not broken into its parts |
| FIN-DV-012 | medium | assumption | Hedge on a different underlying than the risk |
| FIN-DV-013 | medium | assumption | One volatility used for every strike |
| FIN-DV-014 | high | assumption | Model assumptions treated as facts |
| FIN-DV-015 | high | edge_case | AM-settled index options held into settlement without a plan for the gap |

### Quantitative finance, research and backtesting (`backtesting@0.5.0`, domain 3)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-BT-001 | critical | logic_flaw | Inputs used before they were available (look-ahead) |
| FIN-BT-002 | high | logic_flaw | Today's universe used for the past (survivorship) |
| FIN-BT-003 | critical | assumption | Fills at model prices where no historical quote exists |
| FIN-BT-004 | high | logic_flaw | Rules changed part-way through the test |
| FIN-BT-005 | high | assumption | Costs missing or never checked against real fills |
| FIN-BT-006 | high | logic_flaw | Tuned with no untouched test period |
| FIN-BT-007 | medium | edge_case | Price-level filters applied to back-adjusted prices |
| FIN-BT-008 | medium | alternative | No baseline facing the same constraints |
| FIN-BT-009 | high | assumption | Apparent alpha that known factors already explain |
| FIN-BT-010 | high | assumption | A risk premium mistaken for skill |
| FIN-BT-011 | high | logic_flaw | Backtest fills at the price its own signal was computed from |
| FIN-BT-012 | medium | logic_flaw | Strategy and benchmark count dividends differently |
| FIN-BT-013 | medium | assumption | Short positions assume free and always-available borrow |

### Data quality, integrity and systems (`data_integrity@0.5.0`, domain 4)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-DI-001 | critical | data_quality | A feed can fail without anyone noticing |
| FIN-DI-002 | critical | data_quality | Missing inputs treated as zero |
| FIN-DI-003 | high | data_quality | Rule versions change mid-series without a version stamp |
| FIN-DI-004 | high | edge_case | Time zones or the exchange calendar are not handled |
| FIN-DI-005 | high | data_quality | Corporate actions or symbol changes not applied |
| FIN-DI-006 | medium | data_quality | Duplicate loads change totals |
| FIN-DI-007 | high | data_quality | Revised data read as if first known |
| FIN-DI-008 | high | logic_flaw | A self-check shares the failure it checks for |
| FIN-DI-009 | high | data_quality | Carried or stale data shown as fresh |
| FIN-DI-010 | medium | data_quality | Bad ticks and out-of-range values pass unchecked |
| FIN-DI-011 | high | data_quality | Units or scale mixed between components |

### Market structure, microstructure, high-frequency trading and execution (`execution@0.5.0`, domain 17)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-EX-001 | critical | assumption | Paper or model fills on wide option spreads |
| FIN-EX-002 | high | missing_context | Implementation shortfall not measured |
| FIN-EX-003 | high | edge_case | Market or stop orders on wide option quotes |
| FIN-EX-004 | medium | edge_case | Orders placed in the opening minutes |
| FIN-EX-005 | high | edge_case | Automation assumes trading never stops |
| FIN-EX-006 | medium | edge_case | End-of-day work ignores early closes |
| FIN-EX-007 | medium | edge_case | Order size large against displayed liquidity |
| FIN-EX-008 | high | logic_flaw | Unfilled signals counted as trades |
| FIN-EX-009 | medium | missing_context | Nobody knows who fills the order or how well |
| FIN-EX-010 | medium | assumption | Limit fills judged without markouts |
| FIN-EX-011 | high | edge_case | Decisions and orders act on stale quotes |
| FIN-EX-012 | high | assumption | Backtest fills resting orders on touch, ignoring the queue |
| FIN-EX-013 | medium | edge_case | Short sales assume the bid is always hittable |
| FIN-EX-014 | high | edge_case | Extended-hours orders handled like regular-hours orders |

### Linear algebra, calculus, optimization and numerical methods (`math_numerical@0.4.0`, domain 30)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-MN-001 | high | data_quality | A covariance or correlation matrix that is not positive semi-definite |
| FIN-MN-002 | high | edge_case | A covariance matrix inverted with too few observations |
| FIN-MN-003 | high | assumption | Optimal weights swing on small input changes |
| FIN-MN-004 | medium | edge_case | Optimiser output used without checking it converged |
| FIN-MN-005 | medium | edge_case | A Monte Carlo result whose noise could flip the decision |
| FIN-MN-006 | medium | edge_case | A tree or grid price not converged in its step count |
| FIN-MN-007 | medium | edge_case | Finite-difference Greeks that depend on the bump |
| FIN-MN-008 | medium | data_quality | Money handled in binary floating point |
| FIN-MN-009 | high | edge_case | A solver returns a number where no solution exists |
| FIN-MN-010 | medium | edge_case | A curve or surface used beyond its data |
| FIN-MN-011 | high | logic_flaw | A rate quoted in one convention used in another |
| FIN-MN-012 | medium | assumption | A first-order approximation used for a large move |
| FIN-MN-013 | medium | data_quality | A probability density that does not add up to one or goes negative |
