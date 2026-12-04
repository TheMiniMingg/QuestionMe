# Wave 2 packs: engineering, ML and modeling

Six wave 2 packs cover the engineering, data and modeling behind the markets: the
systems, code, AI, data stack, machine learning and models an engine runs on. They
follow the pack format in [packs.md](packs.md) and the exam framework in
[exams.md](exams.md); every family has a generator in
`src/questionme/exams/generators/<pack_id>.py`.

Every calculation they name already exists in `calc/capabilities.py`, so this slice adds
no new calculation functions. Many facts in these packs come from reading code, configs,
history and logs rather than from a calculation; those checks list no `calcs`.

Overlaps with wave 1 are deliberate and narrow. Monte Carlo noise and solver convergence
stay in the math core (FIN-MN-004 to FIN-MN-006); model risk adds the governance around
them. Stale data shown as fresh stays in data integrity (FIN-DI-009); data engineering adds
the cache and storage design that causes it. Untouched test periods stay in backtesting
(FIN-BT-006); machine learning adds leakage inside the split and the features.

## System design and architecture (`system_design@0.2.0`, domain 21)

Depends on: `core_reasoning`, `data_integrity`.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-SD-001 | high | edge_case | A single component can stop a critical output |
| FIN-SD-002 | high | assumption | Engines share a dependency nobody declared |
| FIN-SD-003 | high | logic_flaw | Decisions with no feedback from outcomes |
| FIN-SD-004 | high | logic_flaw | A feedback loop amplifies itself with no limit |
| FIN-SD-005 | high | data_quality | One stage silently changes another stage's inputs |
| FIN-SD-006 | high | edge_case | A retried action is not safe to repeat |
| FIN-SD-007 | medium | edge_case | External calls without timeouts or backoff |
| FIN-SD-008 | high | data_quality | Readers can see a half-written update |
| FIN-SD-009 | medium | edge_case | Events ordered by clocks closer than their skew |
| FIN-SD-010 | medium | missing_context | No chosen behaviour when an upstream is down |
| FIN-SD-011 | low | edge_case | Fan-out makes rare slow calls the common case |

Exam families:

| Family | Judgement | Answer check |
|---|---|---|
| SD-EX-01 (planted flaw) | Find the single points of failure in a generated system diagram. | `rubric:single_point_set` |
| SD-EX-02 (planted flaw) | Spot an undeclared shared dependency between two engines. | `rubric:shared_dependency_match` |
| SD-EX-03 | Classify feedback loops as reinforcing or balancing and say whether they settle. | `rubric:loop_polarity` |
| SD-EX-04 (planted flaw) | Find the repeat-unsafe actions in a retry path. | `calc:idempotence_test` |
| SD-EX-05 | Decide whether clock skew can reverse an ordering. | `rubric:ordering_uncertain_set` |

## Software engineering and security (`software_security@0.2.0`, domain 22)

Depends on: `core_reasoning`.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-SW-001 | high | logic_flaw | Tests pass without checking the result |
| FIN-SW-002 | high | edge_case | Code changes the tests do not notice |
| FIN-SW-003 | medium | data_quality | Flaky tests are retried or skipped instead of fixed |
| FIN-SW-004 | high | data_quality | A dependency has a known vulnerability |
| FIN-SW-005 | medium | assumption | Dependencies are not pinned |
| FIN-SW-006 | medium | data_quality | Docs disagree with the code |
| FIN-SW-007 | critical | data_quality | A secret is in the code or its history |
| FIN-SW-008 | critical | logic_flaw | Untrusted input reaches a code-running call |
| FIN-SW-009 | high | logic_flaw | Errors are caught and silently dropped |
| FIN-SW-010 | high | missing_context | Code reaches main without passing checks |
| FIN-SW-011 | high | assumption | A credential can do more than its job needs |
| FIN-SW-012 | medium | missing_context | Critical functions have no test with a known answer |

Exam families:

| Family | Judgement | Answer check |
|---|---|---|
| SW-EX-01 (planted flaw) | Find the test that cannot fail. | `rubric:planted_item_match` |
| SW-EX-02 (planted flaw) | Pick the mutant the tests miss. | `rubric:mutant_set` |
| SW-EX-03 (planted flaw) | Trace untrusted input to a dangerous call. | `rubric:taint_path` |
| SW-EX-04 (planted flaw) | Match a doc claim against the code. | `rubric:planted_item_match` |
| SW-EX-05 | Read a vulnerability report against a lockfile. | `rubric:affected_version_set` |

## AI and LLM engineering (`ai_llm_engineering@0.2.0`, domain 23)

Depends on: `core_reasoning`, `probability`.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-AI-001 | critical | assumption | Model output used as fact |
| FIN-AI-002 | critical | edge_case | Untrusted text can steer a model that has tools |
| FIN-AI-003 | high | logic_flaw | Evaluation items leak into prompts or tuning |
| FIN-AI-004 | high | missing_context | A model or prompt can change without anyone knowing |
| FIN-AI-005 | high | logic_flaw | A self-improving loop is scored on its own data |
| FIN-AI-006 | medium | assumption | A model judges quality without being checked against people |
| FIN-AI-007 | medium | edge_case | One sample of a varying output treated as the answer |
| FIN-AI-008 | medium | data_quality | Structured model output is used without validation |
| FIN-AI-009 | medium | edge_case | A model loop has no budget cap |
| FIN-AI-010 | high | missing_context | Time-sensitive questions answered from model memory |
| FIN-AI-011 | high | data_quality | Citations do not support the claims they are attached to |
| FIN-AI-012 | medium | assumption | A model's stated confidence read as a probability |
| FIN-AI-013 | medium | assumption | A model reviews work while the prompt states the author's view |

Exam families:

| Family | Judgement | Answer check |
|---|---|---|
| AI-EX-01 (planted flaw) | Find the planted instruction in fetched content and say what it tries to make the model do. | `rubric:planted_item_match` |
| AI-EX-02 (planted flaw) | Decide whether an evaluation is contaminated. | `rubric:leaked_item_set` |
| AI-EX-03 | Read a calibration table for a model's stated confidence. | `calc:calibration_table` |
| AI-EX-04 | Judge whether a single sample is enough. | `calc:wilson_interval` |
| AI-EX-05 (planted flaw) | Spot an unpinned model or an unrecorded prompt change. | `rubric:planted_item_match` |

## Data engineering and data stack (`data_engineering@0.2.0`, domain 25)

Depends on: `core_reasoning`, `data_integrity`.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-DE-001 | high | data_quality | A schema change can break downstream readers |
| FIN-DE-002 | high | missing_context | A number cannot be traced back to its source |
| FIN-DE-003 | high | data_quality | A cache can serve data after its source changed |
| FIN-DE-004 | medium | assumption | Critical feeds depend on one provider |
| FIN-DE-005 | high | data_quality | Restated data overwrites what was known at the time |
| FIN-DE-006 | medium | edge_case | Late-arriving records are dropped or misassigned |
| FIN-DE-007 | medium | data_quality | Stages pass data on without checking it |
| FIN-DE-008 | high | edge_case | A fetch silently returns only part of the data |
| FIN-DE-009 | medium | data_quality | Types or precision are lost between stages |
| FIN-DE-010 | high | logic_flaw | A join drops or duplicates rows |
| FIN-DE-011 | high | data_quality | Re-running a past date gives a different answer |

Exam families:

| Family | Judgement | Answer check |
|---|---|---|
| DE-EX-01 (planted flaw) | Find the join that changes the totals. | `calc:duplicate_scan` |
| DE-EX-02 (planted flaw) | Spot the stale cache hit. | `calc:carried_value_scan` |
| DE-EX-03 (planted flaw) | Recompute window totals with late records. | `calc:table_recompute` |
| DE-EX-04 | Trace a number to its source. | `rubric:lineage_break` |
| DE-EX-05 (planted flaw) | Find values a CSV or JSON round trip changes. | `rubric:changed_field_set` |

## Machine learning and data science (`ml_data_science@0.2.0`, domain 28)

Depends on: `core_reasoning`, `probability`, `backtesting`, `data_integrity`.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-ML-001 | critical | logic_flaw | Training data includes the future of the test period |
| FIN-ML-002 | high | logic_flaw | Shuffled cross-validation on a time series |
| FIN-ML-003 | critical | logic_flaw | A feature uses information not known at prediction time |
| FIN-ML-004 | medium | assumption | Live features have drifted from training |
| FIN-ML-005 | high | assumption | A model learns only from its own past picks |
| FIN-ML-006 | medium | logic_flaw | Accuracy reported on a rare-event problem |
| FIN-ML-007 | high | assumption | Model scores used as probabilities without calibration |
| FIN-ML-008 | high | logic_flaw | The reported score is the one used to pick the model |
| FIN-ML-009 | medium | alternative | A complex model is never compared with a simple one |
| FIN-ML-010 | high | data_quality | Features are computed differently live than in training |
| FIN-ML-011 | medium | logic_flaw | Feature importance read as cause |
| FIN-ML-012 | medium | logic_flaw | One model is preferred to another on a single training run |

Exam families:

| Family | Judgement | Answer check |
|---|---|---|
| ML-EX-01 (planted flaw) | Find the leaky split. | `calc:purged_split_check` |
| ML-EX-02 (planted flaw) | Compare shuffled and time-ordered cross-validation. | `calc:cross_validation` |
| ML-EX-03 | Read a calibration table for a classifier. | `calc:calibration_table` |
| ML-EX-04 (planted flaw) | Judge a rare-event classifier. | `calc:conditional_vs_base_rate` |
| ML-EX-05 (planted flaw) | Find the feature that uses later data. | `calc:availability_timing_test` |

## Modeling, model risk and computational methods (`modeling_model_risk@0.2.0`, domain 29)

Depends on: `core_reasoning`, `probability`, `math_numerical`.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-MO-001 | high | assumption | One assumption decides the result |
| FIN-MO-002 | high | missing_context | A model in use has no outcomes analysis |
| FIN-MO-003 | medium | alternative | No benchmark or challenger for a model |
| FIN-MO-004 | high | logic_flaw | A model used outside what it was built for |
| FIN-MO-005 | medium | assumption | A chain of models passes on point values only |
| FIN-MO-006 | medium | missing_context | Overrides of the model are not recorded or scored |
| FIN-MO-007 | medium | missing_context | Models drive decisions with no written purpose or limits |
| FIN-MO-008 | medium | assumption | Parameters change between fits by more than their error |
| FIN-MO-009 | medium | data_quality | The same inputs do not give the same output |
| FIN-MO-010 | medium | missing_context | Model outputs shown without their uncertainty or limits |
| FIN-MO-011 | high | logic_flaw | A model changed without being re-validated |

Exam families:

| Family | Judgement | Answer check |
|---|---|---|
| MO-EX-01 (planted flaw) | Find the assumption that decides the result. | `calc:scenario_grid` |
| MO-EX-02 | Judge whether a simulated result is reproducible. | `calc:monte_carlo_error` |
| MO-EX-03 (planted flaw) | Find the use outside the model's range. | `calc:extrapolation_scan` |
| MO-EX-04 | Score a model's past forecasts against outcomes. | `calc:calibration_table` |
| MO-EX-05 (planted flaw) | Separate a model change from a performance change. | `calc:results_by_version` |
