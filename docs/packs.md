# Packs

A pack holds what QuestionMe knows about one domain: cited knowledge, checks
in the roadmap's policy format, and an exam spec. Packs hold knowledge and
checks, not ready-made questions. Code computes every number a check uses.

The public packs live in `src/questionme/packs/<pack_id>/`. Private packs (for
example Mingstreet-specific knowledge) live in a private repo and never go in
this repo. Load them beside the built-in ones, so their `depends_on` resolves:
`load_packs([*builtin_pack_dirs(), private_path])`.

## Layout

```
<pack_id>/
  pack.toml          id, name, semver version, domain (0 = core reasoning,
                     1-29 from the roadmap map), wave, check_prefix, depends_on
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
| `[[context_needed]]` | Named facts the trigger uses, each with `type` (`bool`, `int`, `float`, `str`) and `source` |
| `[investigate]` | Steps the tools take, and the calculation capabilities (`calcs`) they need |
| `[trigger]` | `expr`, a boolean expression over the facts, and a plain `text` |
| `[finding]` | What the tools established, stated as a finding, never a question |
| `[question]` | The judgement left for the user, and `why_it_matters` |
| `[resolving_evidence]` | What evidence closes it |
| `[[reopen]]` | How big a change in a fact reopens it (`relative`, `absolute` or `any`) |
| `[[fixtures]]` | Regression fixtures: facts and the expected outcome |
| `knowledge`, `sources` | The knowledge docs and sources the check rests on |

### Never ask what the tools can answer

Every fact has a `source`. A `tool` fact is something QuestionMe establishes
itself (reading code, recomputing in the sandbox, querying free data). A
`user` fact is something only the user can say (intent, a plan, a
judgement). While a `tool` fact is missing, the review keeps investigating; it
never asks the user for it. Only a missing `user` fact may become a context
question. When a check triggers, the tools' result is reported as the
**finding** and only the judgement in **question** is put to the user.
`Check.missing_facts(facts, "tool" | "user")` gives each list.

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

### Fixtures

Every check needs at least one fixture for each outcome. `tests/packs` runs
them all, so a change to a trigger that breaks an expected outcome fails CI.

## Knowledge and citations

Knowledge is paraphrased from public sources (regulators, exchanges, standard
texts and peer-reviewed papers), never copied. Every bullet in a knowledge
file must cite at least one source key, every key must exist in the pack's
`sources.toml` (or a pack it depends on), and every listed source must be
cited somewhere. Papers and books need authors; every source needs a URL or a
venue so it can be found.

## Exams

`exam/spec.toml` lists item families. Each family states the judgement it
tests, how items are generated, what is randomised on every run, the correct
answer, and `answer_check`: `calc:<capability>` (graded by a tested
calculation function) or `rubric:<name>`. Each pack has at least one
`planted_flaw` family. Generators and grading arrive with the calculation
sandbox; held-out items stay in the private repo.

## Calculation capabilities the packs need

Checks and exams name calculation capabilities, not functions. The sandbox
maps each name to a tested function. Wave 1 needs these:

`assignment_scenario`, `availability_timing_test`, `bad_tick_scan`, `binomial_american`, `black_scholes`, `block_bootstrap`, `book_walk_cost`, `breakeven_win_rate`, `brier_score`, `calendar_replay`, `calibration_table`, `carried_value_scan`, `conditional_vs_base_rate`, `contribution_breakdown`, `correlation`, `cost_sensitivity`, `deflated_sharpe_ratio`, `distance_in_expected_moves`, `dividend_schedule`, `duplicate_scan`, `edge_interval`, `effective_sample_size`, `empirical_tail_frequency`, `ex_event_iv`, `expected_move`, `factor_regression`, `fill_gap`, `fill_rule_sensitivity`, `fill_source_breakdown`, `filled_only_record`, `freshness_history`, `greeks`, `halt_replay`, `hedged_pnl_simulation`, `idempotence_test`, `implementation_shortfall`, `implied_event_move`, `implied_volatility`, `intraday_spread_profile`, `iv_bid_ask_range`, `iv_by_strike`, `jump_detection`, `jump_diffusion_price`, `jump_test`, `kelly_fraction`, `lie_factor`, `markouts`, `min_variance_hedge_ratio`, `missing_rate`, `model_vs_quote_gap`, `moments`, `multiple_testing_correction`, `newey_west_tstat`, `option_price`, `payoff_decomposition`, `price_improvement`, `probability_of_backtest_overfitting`, `purged_split_check`, `quote_staleness`, `random_entry_baseline`, `realised_cost`, `rerun_with_missing_preserved`, `results_by_version`, `risk_neutral_probability`, `scenario_grid`, `sharpe_standard_error`, `spread_stats`, `stratified_comparison`, `stress_replay`, `summary_statistics`, `table_recompute`, `theta_projection`, `time_to_expiry`, `time_value`, `unadjusted_filter_rerun`, `unit_range_scan`, `universe_rebuild`, `vintage_comparison`, `vol_clustering_test`, `wilson_interval`, `window_sensitivity`

## Wave 1 packs

### Core reasoning: logic, edge cases and assumptions (`core_reasoning@0.1.0`, domain 0)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-CR-001 | high | assumption | A key assumption carries the conclusion without a source |
| FIN-CR-002 | medium | edge_case | Boundary inputs are not tested |
| FIN-CR-003 | high | logic_flaw | A claim is contradicted by its own cited evidence |
| FIN-CR-004 | medium | alternative | No alternative or do-nothing comparison |
| FIN-CR-005 | high | logic_flaw | Declared intent differs from observed behaviour |
| FIN-CR-006 | medium | assumption | No condition would show the plan is wrong |

### Probability, statistics and data analysis (`probability@0.1.0`, domain 1)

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

### Quantitative finance, research and backtesting (`backtesting@0.1.0`, domain 3)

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

### Data quality, integrity and systems (`data_integrity@0.1.0`, domain 4)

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

### Stochastic calculus, derivatives pricing, financial engineering and trade design (`derivatives@0.1.0`, domain 2)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-DV-001 | high | edge_case | Short call can be assigned early ahead of a dividend |
| FIN-DV-002 | high | edge_case | Short option near the strike into expiry (pin risk) |
| FIN-DV-003 | high | assumption | Long premium through an event without modelling volatility crush |
| FIN-DV-004 | medium | assumption | Calendar versus trading time is unclear across non-trading days |
| FIN-DV-005 | high | logic_flaw | European formula used for an American option where it matters |
| FIN-DV-006 | medium | logic_flaw | Risk-neutral odds presented as a forecast |
| FIN-DV-007 | medium | edge_case | Short gamma near expiry judged from a single point |
| FIN-DV-008 | medium | data_quality | Implied volatility backed out of stale or wide quotes |
| FIN-DV-009 | medium | edge_case | Spread risk assumes the legs stay together |
| FIN-DV-010 | medium | assumption | A hedge assumed to be perfect |
| FIN-DV-011 | medium | missing_context | A packaged payoff not broken into its parts |
| FIN-DV-012 | medium | assumption | Hedge on a different underlying than the risk |
| FIN-DV-013 | medium | assumption | One volatility used for every strike |
| FIN-DV-014 | high | assumption | Model assumptions treated as facts |

### Market structure, microstructure, high-frequency trading and execution (`execution@0.1.0`, domain 17)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-EX-001 | critical | assumption | Paper or model fills on wide option spreads |
| FIN-EX-002 | high | missing_context | Implementation shortfall not measured |
| FIN-EX-003 | high | edge_case | Market orders on wide option quotes |
| FIN-EX-004 | medium | edge_case | Orders placed in the opening minutes |
| FIN-EX-005 | high | edge_case | Automation assumes trading never stops |
| FIN-EX-006 | medium | edge_case | End-of-day work ignores early closes |
| FIN-EX-007 | medium | edge_case | Order size large against displayed liquidity |
| FIN-EX-008 | high | logic_flaw | Unfilled signals counted as trades |
| FIN-EX-009 | medium | missing_context | Nobody knows who fills the order or how well |
| FIN-EX-010 | medium | assumption | Limit fills judged without markouts |
| FIN-EX-011 | high | edge_case | Decisions and orders act on stale quotes |
| FIN-EX-012 | high | assumption | Backtest fills resting orders on touch, ignoring the queue |

