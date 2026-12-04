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

## Pass 2

An independent second look, from different angles: the paths a user takes after the first
review (answering, closing and dismissing questions, then reviewing again), how questions
are shown in the CLI and on the page, and, at MiniMe's request, whether the way the user
answered before shapes how the next questions are written. Baseline: main at `e17a2cd`
(after #49 and #50). The pass-1 fixes were re-read on main and exercised again with a
mock-provider run of the `backtest-repo` example through the CLI.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | When the framer found no intent, the review asked "what is this target for?". The user's answer was stored as a plain fact, but the understanding gate only accepts intent, so **every later review of that target asked the same question again and never started** (only `--intent` got past it). The answered question also stayed open. | An answer to that question is kept as the user's declared intent, so the next review starts. Answering any clarifying question marks it addressed. |
| 2 | High | The question writer never saw how the user answered before. Answers reached only the hypothesis step; "!", thumbs down and Dismiss reasons only fed dedup, reopens and the monthly learning report. So a question could ask again what the user had already said, and nothing taught it the wording the user values. | The steps that write questions (ask, sharpen, clarify) are shown the user's answers about the target, the questions they valued there ("!", `changed_my_decision`, thumbs down), what the questions they valued anywhere have in common (counts only, so nothing from another target's sources reaches the prompt), their Dismiss reasons, and their own `question_style` lines from `settings.json`. Only the user's own taps count; a reopened dismissal does not. `PROMPT_VERSION` is `w6.4`. |
| 3 | Medium | A thumbs up or Dismiss on that intent question without answering it made every later review **stop with no questions at all**: memory dropped the repeat as already resolved, and the review cannot start without it. | Memory no longer drops the clarifying question a review is blocked on: it is asked again, and says why. An open one is still carried, not repeated. |
| 4 | Medium | The user's answers were cut out of the hypothesis prompt for most real targets. The map of the target was cut at 6,000 characters, mid-JSON, and the user's answers were appended last, after every claim the framer wrote. It was also labelled "model-written claims". | The user's own claims (answers, declared intent) come first, only whole claims are shown (up to 12,000 characters, with a count of any left out), and the label says which are the user's. |
| 5 | Medium | Labels were produced (pass 1, #2) but not shown in the CLI, the main way questions are read; the page did not show which of the user's priorities a question touches. | The CLI prints each question's labels; the page shows a chip per priority. |
| 6 | Low | The follow-up opened by thumbs down read "What is the fix for this, and what will show that it worked?", which says nothing in a list of questions. | It names the question it follows up. |

### Audit of the fixes

Read back after writing. The writing notes are fitted to the prompt by whole entries,
dropping the oldest first, so a long history never cuts one in half. A dismissal is read
from the newest Dismiss of each question, and only while the question is still dismissed.
Follow-ups QuestionMe opened itself are not examples. Proposals from an assistant are left
out. The intent rule keys on the gate's own reason listed under what was checked, so a
model-worded clarifying question is recognised too.

### Checked and found sound (pass 2)

* **Pass-1 fixes on main.** Questions screened in an earlier pass are kept and only the
  bounced hypotheses are asked again; labels, severity defaults, open-reasoning places,
  declined checks, the coverage line and the numbers rule for tested calculation outputs
  all behave as their tests describe.
* **Clarifying-first ranking.** Only the understanding gate writes clarifying questions,
  and it writes one alone, so clarifying-first never pushes a severe question out of the
  attention budget.
* **Pack check labels.** Every check kind used in the shipped packs maps to a label.

### Logged, not changed (pass 2)

* Content carried from earlier reviews (resumed evidence, the wording of answered
  questions, answers that quote a question) is sent with only this review's sources
  declared, so a source policy on a connector that only an earlier review read is not
  checked for it. The target's own source is always declared. Pre-existing with resume;
  a later fix would declare the sources of carried content.
* Questions the attention budget holds back are not stored; they are only in the
  transparency log.
* Dismiss reasons are shown for every target: they are the user's own words, not content
  read from a source.
* The labelled eval notes live in the private repository. MiniMe's rules from labelling them
  are already in the prompts; anything more can go in `question_style` there.

## Pass 3

Pass 2 still found two High problems, so a third pass ran whole reviews of the
`backtest-repo` example through everything real except the model: the 31 shipped packs,
the 258 tested calculations, the file connector, memory and the attention budget, with a
scripted mock model answering each step. Two standard reviews ran back to back, then a
quick and a deep one. Baseline: main at `6ca6178` (after #57).

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | Every investigation planning call, and every self-answer check, carried the input schema of all 258 tested calculations: about 270,000 characters (some 65,000 tokens) each time. A standard review made over 20 such calls, so it spent most of its $2 budget re-sending the same list and stopped on budget after four iterations with hypotheses still open. On a priced model (about $0.20 a call at $3 per million input tokens) that leaves room for about eight investigations; on a model with a 64,000-token window, or a local one, the call does not fit at all. | Planning shows the full schema only for a shortlist: the calculations the pack check names, the ones already tried for that hypothesis (so a call that failed on its inputs can be put right), and the 12 closest matches to the hypothesis by words. The rest are listed one per line by name and summary. The self-answer check gets names and summaries only. The same scripted review now costs about a fifth as much (investigation prompts 43,000 characters, self-answer 30,000) and runs until nothing material changes instead of stopping on budget. |

### Checked and found sound (pass 3)

* Real pack checks are proposed, investigated and asked with their own labels first and at
  their check's severity; checks whose facts need tools go back to investigation once and
  are then kept with what was tried. (No check triggered: the scripted model established
  no facts, so the triggered path is covered by the unit tests only.)
* The numbers gate drops a question carrying digits no calculation produced (the scripted
  questions quoted part of an id), and the grounding gate labels unverified premises as
  hypothetical.
* The coverage line lists a framed domain with no proposed check as not inspected or not
  finished after a budget stop.
* Quick reviews show five questions, standard eight, deep eight sorted by domain; open
  questions are carried into the next review, and ones the budget held back come up again
  as new.

## Pass 4

Pass 3 found a High problem, so a fourth pass looked at what a review shows when a model
step fails. The model-layer audit (#60) had just made refusals and full context windows
fail at once instead of retrying, so these paths are now reached faster on a real model.
Each failure was injected into the loop with stub steps and into whole scripted reviews.
Baseline: main at `3142e94` (after #65).

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | A failed step was only logged. When the step that proposes concerns failed (a refusal, a full context window, output that never validated), the review finished "done" and its coverage line read "Checked, nothing material" for every domain: a false all-clear. When the step that writes questions failed, the review finished "done" with no questions and no word why, though it had found concerns, and a scheduled digest then suppressed it as "no new open questions". | Each failed step is recorded (`step_failures` in the review log) and named in the review's `error` ("Incomplete: ... What failed: ..."), with the concerns left without a question listed by severity. A failed concern-proposing step leaves the domains not finished, never checked clear. A review with a failed step and nothing to show is `failed`, so the digest says so, the health line counts it and a failed weekly deep review does not count as that week's. A digest also notes a finished review whose error names a failed step, and the PR check no longer calls such a review "stopped early". |
| 2 | High | Every question is written in one model call, so one refusal, one answer cut off at its length limit or one full context window lost all of them, and a concern the model skipped was dropped silently. | A failed call is tried again in halves and a skipped concern is asked once more on its own, at most 4 extra calls per ask (`ASK_RETRIES`). A scripted review whose model can write only one question per call now gets all of them. What still has no question is recorded (`unwritten`) and named. |
| 3 | High | A question about a concern no tool verified must carry evidence or a hypothetical premise. When investigation found nothing to read and the model left the premise out, building that one question raised a validation error that failed the whole review, losing every other question; a blank question text did the same. | The ask step gives such a question the concern itself as its labelled premise ("If this holds: ..."), the same wording the grounding gate uses. A blank or otherwise invalid question is skipped and asked for again instead of failing the review. |

### Audit of the fixes

* Ten regression tests (`tests/review/test_focused_review_loop_pass4.py`), all failing
  before the fix: a failed generator alone and beside a working one, a refused batch tried
  in halves, a skipped concern re-asked, every ask failing, a budget spent before asking, the
  real engine with a model that can write one question per call, a digest, a missing
  premise and a blank question in whole scripted reviews.
* A failure the retries recover from is not reported (only what is still missing is), so a
  review that got every question stays plain "done". Retries go through the same budget
  meter, so they never spend past the review's cap.
* Full suite, ruff, ruff format and pyright pass.

## Pass 5

Pass 4 found three High problems, all about how a review survives a bad model answer, so a
fifth pass gave every model step (framing, choosing pack checks, proposing, planning an
investigation, extracting facts, evaluating, asking, sharpening, the self-answer check) odd
but schema-valid answers: blank and whitespace text, unknown ids and domains, sources out
of range, unanswerable questions, failing calculation calls, and text far longer than any
field. 19 cases, each a whole scripted review with the shipped packs and calculations.
Baseline: main at `54b6fc2` (after #72).

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | Any model answer longer than the field it goes in failed the whole review with a validation error: a framing summary over 8,000 characters, an evaluation note over 4,000, a hypothesis over 2,000, a question over 1,000. `clean()` cut text to the field's length and then added its " [...cut]" mark, so the result was 9 characters too long for the record. (After pass 4 a long question no longer failed the review, but every such question was lost.) | `clean()` now counts the mark within its limit, so a cut text always fits the field it was cut for. |
| 2 | High | Claude is asked for a calculation's inputs as JSON text (its structured output cannot carry an open map). A fetch or list call, which needs no inputs, sent as empty text or "null" made the whole investigation plan invalid, so every call in it was lost and the investigation of that concern failed. | Empty or "null" inputs text means no inputs. Malformed JSON is still refused, so the model is asked again with the error. |

### Audit of the fixes

* 15 regression tests (`tests/review/test_focused_review_loop_pass5.py`), all failing
  before the fix: `clean()` at limits from 1 to 4,000, long framing, hypothesis, evaluation
  and question answers in whole scripted reviews, and empty inputs text in a plan.
* All 19 odd-answer cases now finish their review; the one with a malformed calculation
  call is reported as incomplete with the step that failed (pass 4), as intended.
* Full suite, ruff, ruff format and pyright pass.

### Checked and found sound (pass 5)

* Blank claims, hypotheses, questions and fact quotes are skipped; unknown hypothesis,
  evidence and check ids are ignored; a source index out of range makes a claim inferred,
  not sourced; "declared intent" from the model becomes inferred intent.
* A "supported" verdict citing no real evidence settles nothing; a fact whose quote or
  number is not in the evidence is refused, including NaN and very large values.
* Figures naming a calculation that does not exist are dropped; when the model marks every
  concern unanswerable, each is recorded as an unknown with its reason.
