# Focused audit: the review loop and question pipeline (2026-12-04)

One of five focused audits MiniMe asked for before the first real run on the Mac, each run
twice. This one covers the review loop and the question pipeline only: the iterative
evidence loop, the budget split, the self-answer check, pack checks and their judgement
questions (PR #38), dedup, severity and ranking, the attention budget, question formats,
feedback memory (thumbs up, thumbs down, "!", Dismiss) and resolved questions staying
closed. [Sweeps 1 to 4](sweep-1.md) were read first and are not re-reported. PRs #44
(priorities), #46 (specific questions) and #47 (data alerts), built in parallel by another
thread, were reviewed once merged. Only the mock model and scripted providers were used.

MiniMe's own rules for a good question (from labelling the eval cases) were the yardstick:
name the models, trades and numbers and say what it could cause; questions that clarify
intent are valued; data problems are asked as soon as they are known; severity follows the
user's priorities.

## Pass 1

Baseline: main at `d357010` (after #46). Severity is the impact on a user before the fix.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | When the self-answer gate sent one question back to investigation, the loop investigated it again and then asked about **every** hypothesis again, throwing away the questions the first pass had already written and screened. If that second ask was refused by the budget (likely: the second look spends from the share kept for asking) or the model failed, the review ended with **no questions at all**. Reproduced with three hypotheses, one bounced and the re-ask refused: 0 questions instead of 2. It also paid twice for every other question (ask, self-answer check and any rewrite). | Questions screened in an earlier pass are kept; a later pass asks only about the hypotheses sent back (and any the second look added). A word-for-word repeat across passes is dropped and logged. |
| 2 | High | Questions were not labelled on a real model. The ask prompt never listed the categories, so a model writing "Data integrity" or "data quality" had its labels silently dropped (only exact `data_integrity` survived), and a pack check's own label (its kind: logic flaw, edge case, data quality...) was never used (`Check.categories` had no caller). That breaks "questions come categorized and labeled", a priority recognised by `categories` (the docs' own example), and #47's data alerts for data-quality questions outside the data domain. | The prompt lists the categories; spellings, plurals and a few aliases are forgiven; a pack check's label comes first; when neither gives one, the hypothesis kind does (assumption, logic flaw, missing context, risk; alternative for a constructive question). One to three labels. |
| 3 | Medium | Resolved questions came back reworded. A later review of the same target matches earlier questions by word overlap (60%) and only for the same hypothesis kind; a model rewording the same concern typically scores 20-50%, and the hypothesis step was never told what had been asked and answered. So a thumbs up or a Dismiss on a model-written question did not keep it closed. (Pack-check questions were fine: they match by check id.) | The hypothesis step is shown up to 30 questions the user answered about this target (thumbs up, thumbs down, Dismiss with its reason), marked when what they rest on changed, and told not to raise them again in any wording unless one changed and got worse. Open and deferred ones are left out so they are still carried. |
| 4 | Medium | Open reasoning was crowded out. An iteration takes 8 new hypotheses, sorted by severity with pack checks first on ties, and the pack generator offers up to 8, so the model's own target-specific hypotheses (where intent and design questions come from) lost every tie and were cut each iteration. Pack checks cut by the cap come back next iteration; open reasoning cut is lost. | 3 of the 8 places are kept for open reasoning when it proposes any (not for `info` ones). |
| 5 | Medium | Within one iteration, the model's hypothesis step did not see the pack checks proposed just before it, while being shown the pack checks' digest as "known failure modes". On the first iteration it could re-propose a pack check's concern in its own words: investigated twice, and two near-identical questions in one review (within a review only word-for-word repeats are dropped). | Each generator sees what the ones before it proposed in the same iteration. |
| 6 | Medium | #46 regression: the `sharpen` rewrite is told it may use numbers that are in the evidence, but the numbers gate only accepts figures and source excerpts, not calculation outputs in an evidence summary. A rewrite naming "the 9 grade models" from a calculation was dropped whole, so sharpening could cost a question that had passed as written. Copied fetched text in a rewrite did the same. | A rewrite a later gate would drop is refused and the original kept (logged). A number that is exactly an output of a tested calculation the question cites may now be named in the text (a count such as "47 trades"): code computed it, so the rule "code computes every number" holds. Model-written code's outputs still appear only as labelled figures. The ask and sharpen prompts say so. |
| 7 | Medium | The coverage line called a domain "checked, nothing material" after a budget or iteration-cap stop that left some of its material hypotheses uninvestigated, or its applicable pack checks never proposed (sweep 2 only covered domains nothing was proposed for). With all packs on a $2 budget, stops like that are common. | A domain with a material hypothesis still open, or a pack check that applies but was never proposed, is listed as "not inspected or not finished". The CLI line and the PR comment say so (the PR comment used to blame a missing exam for every one). |
| 8 | Low | A pack check's question could be shown below the check's reviewed severity: the ask step's severity defaulted to `medium` when the model left it out, and the model could lower it. | Severity defaults to the hypothesis's (pack severity, raised by priorities); a pack check's question is never shown below it. The model may still raise it, or lower an open-reasoning one when the evidence says so. |
| 9 | Low | After a `sharpen` rewrite the priority gate was not run again, so a rewrite that now named a priority ("trade sizing") kept its lower severity and did not list the priority. | Priorities are applied again after a rewrite, keeping what the first look found. |
| 10 | Low | The pack checks the model said do not apply were offered to it again every iteration (one more `select_checks` call each time, and it could flip). | Remembered for the review. An empty pick is treated as a slip and asked again, not as "none apply". |
| 11 | Low | Nothing invited the questions MiniMe values most when nothing is broken: why a consequential choice was made. | The hypothesis step is asked to raise an *unknown* when a design change, threshold, sizing, entry or exit rule or data source has no stated reason, and the ask step to name the choice and ask what it was meant to achieve. `PROMPT_VERSION` is `w6.3`. |

### PRs #44, #46 and #47

* **#44 priorities**: sound. The floor never lowers and never raises `info`; hypotheses get
  it too, so they are investigated sooner. Category matching depended on #2 above.
* **#46 specific questions**: the gate and rewrite cap are sound; #6 and #9 above are its
  two gaps, both fixed here.
* **#47 data alerts**: sound (once per question, held through quiet hours, overrides
  respected). It finds data problems by domain or the `data_integrity` label, so #2 above
  is what lets a data-quality pack check in another domain (backtesting, say) reach it.

### Audit of the fixes

Read back after writing, with these corrections before the PR: the open-reasoning share
first counted `info` hypotheses (now left out, since they are never asked); and a rewrite's
second priority pass replaced the priorities the first pass had listed (now merged).

### Checked and found sound

* **Settled only by tools.** A verdict without cited verified evidence never becomes a
  finding; a failed tool call is never "new evidence"; the evaluator cannot mark evidence
  supported itself.
* **Budget split.** Investigation stops at 80% of seconds and dollars; tool-call limits do
  not block writing questions; the second look after a bounce is skipped once the share
  kept for asking is reached.
* **Pack checks.** Three-valued triggers; a pack authoring bug costs one check, not the
  review; tool facts must be quoted from verified evidence (numbers must be in the quote);
  a triggered check's judgement question skips the self-answer gate and keeps its finding.
* **Feedback.** Only the user's own taps change a question; thumbs down opens one follow-up
  (never more); an answer or note becomes a user-confirmed claim for the next review;
  Dismiss cannot silence a critical, evidence-backed question; "!" sets the quality signal
  and leaves the question open.
* **Reopen rules.** Same version never reopens; a change reopens only when a check's
  thresholds are crossed, or the concern got worse on verified evidence; a dismissed one
  only when critical and backed; a held reopen stays resolved.
* **Attention budget.** Clarifying first, then severity, then evidence; critical and backed
  always shows; one constructive slot; overrides never hide a critical, backed question.

### Logged, not changed

* Within one review, two differently worded questions about the same concern are both
  shown (only word-for-word repeats are dropped). #5 above removes the main source.
* In memory dedup, a second question resembling an earlier one that a closer match already
  claimed is asked as new.
* An open question whose concern a later review refutes stays open: only the user's tap
  changes a question, and nothing tells them the tools now say it is fine.
* Questions are stored when the review finishes, so a data problem found in its first
  iteration waits for the whole review (then the next scheduler tick) before #47 pushes it.
* The `sharpen` call runs before the self-answer check, so a question sent back to
  investigation may have paid for a rewrite it then discards.
* Everything in the sweeps' "Logged, not changed" lists about the review loop still stands.
