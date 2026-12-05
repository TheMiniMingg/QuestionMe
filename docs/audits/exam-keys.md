# Exam answer-key audit (2026-12-05)

The capability exams decide which topics a model may question, so a wrong answer key, an
unclear question or a grading slip would switch topics on or off for the wrong reason. This
audit checked every one of the 31 exams (192 question types, 435 questions per full set) in
five rounds, fixed everything it found, and batched the fixes into one change so each model
takes the exams again only once.

No model was called: every check ran against the generators, the calculations and the
grader, with the mock provider where a run was needed.

## What each round did

| Round | Method | Found | Fixed |
|---|---|---|---|
| 1 | Every question type: the key recomputed by independent code from the question text alone, over 20+ seeds; wording, conventions, margins, feasibility by hand | 13 wrong keys, about 25 ambiguous questions, about 20 types too long to work without tools | all |
| 2 | The same again on the fixed exams, by different reviewers | no wrong keys; about 40 margin, wording, feasibility and giveaway items | all |
| 3 | Grader probes on every type (150 seeds): does 0, the negative, x100, /100 or a rounded answer pass; does a constant answer pass; answer skew; seven independent read-only checks of exams, runner, grading and models | guessable types, a calculation that returned a negative effect size, a bin-edge slip, a rating gap counting rows as notches, weekend dates, unstated compounding, questions that never said how precise a number must be, a fingerprint that missed calculation helpers, paid answers lost when a run stopped | all |
| 4 | One question per type solved the way a model would, from the prompt only, counting the steps against the 8,192-token budget | 1 wording that contradicted its key (DV-EX-03), answers echoed in the text, guessable choices, 6 types over budget | 27 types |
| 5 | Independent review of the framework, runner, resume, report and fingerprint code; grader probes again on the final exams; full test suite | 5 bugs in the new resume and bin code | all |

## Wrong keys found and fixed

| Type | What was wrong |
|---|---|
| DV-EX-03 | Event straddle: the key assumed a stated spot and a different expected move than the text gave; later (round 4) the text put the event in the front expiry only while the key put it in both |
| EX-EX-02 | The spread measure in the text was not the one the key used; it now says the median of (ask - mid) / mid |
| FI-EX-02 | Callable bond convexity read off a coarse tree: the sign was an artifact of the step count |
| MN-EX-06 | Tree convergence: the key did not follow from what the question showed; the table of tree prices is now given |
| MN-EX-11 | Curve bootstrap: the key used pillars the text did not define; pillars every 0.5 years and the 3-year zero rate are now stated |
| PS-EX-16 | Risk of ruin: the wording described a different betting model than the key |
| PS-EX-18 | The key used a different measure from the one the question asked for; it now asks which desk has the higher resolution |
| PS-EX-19 | The calculation could return a negative smallest detectable effect (fixed in `power_analysis`) |
| AI-EX-03 | Confidences sitting exactly on bin edges fell in the bin below (fixed in `stats._bins`) |
| ML-EX-02 | Fold scores were not what the text described; per-fold sums of squares are now given |
| MA-EX-02, MA-EX-09 | Ties broken differently from the text |
| MA-EX-06 | The spike date and the window in the text did not match the key |

## Changes that apply to every exam

- **Each number says how close it must be.** Every numeric key's line ends with its band,
  for example "(Graded right within 1% of the answer or 0.01, whichever is wider.)". A band
  worked out from something the model must compute is described in words instead
  (`abs_tol_note`), so it never gives part of the answer away.
- **Grading.** Options such as `"5"` accept the number 5; a typeset minus sign counts.
- **Reading replies.** The answer is the last JSON object holding an answer key, so a model
  that corrects itself is graded on its final answer; `NaN` and `Infinity` are refused.
- **Stopped runs keep what was paid for.** Answers are saved after every question and the
  next `questionme exams run` resumes with the same seed (docs/exams.md).
- **Starting takes a plain yes**, and an unknown price is said to be unknown.
- **Transparency.** `questionme exams report` writes every question as asked, its key, its
  band, the model's answer and why it was right or wrong; `exams publish` writes the same
  pages for the shipped results (docs/exam-results/).
- **The fingerprint follows calculation helpers** (format 2), so a fix inside a helper a
  calculation uses asks for a new run too.

## Guessing, after the fixes

A constant answer (the most common choice, flag or list, and 0 for numbers) passes no
question type more than 30% of the time over 60 seeds per type; most pass 0%. Remaining
skews are domain facts the questions test (for example, shuffled k-fold always looks better
than walk-forward in ML-EX-02, and the smallest bump is usually noise-dominated in
MN-EX-07), and every such question also needs computed keys.

## Longest questions

None is judged over the token budget after round 4. The heaviest (about 100 to 140 steps by
hand) are DV-EX-07, DV-EX-08, MO-EX-05, MO-EX-01, GB-EX-05, MN-EX-02, MN-EX-11, OF-EX-03 and
VA-EX-02. A reply cut off at the limit is asked once more with twice the room, and the
report now shows any reply that was still cut off.

## What it costs to apply

Every exam's fingerprint changes (the framework and the fingerprint format changed), so all
31 exams are due again for each model: 435 questions per model. Measured on 2026-12-05:
about $10 for Claude Opus 5.5, $13 for Sonnet 5.5 and $1 for Haiku 5.5 per full set.

## Tests

`tests/exams/test_exam_keys_audit_{a,b,c,d,e}.py` (rounds 1-2),
`tests/exams/test_exam_keys_audit_r4_g{1,2,3,4}.py` (round 4) and
`tests/exams/test_exam_audit_batch.py` (grading, runner, resume, report, fingerprint and
calculation fixes) recompute keys from the question text and pin each fix.
