# Audit: ad hoc math in reviews (2026-12-05)

MiniMe approved "let reviews run small calculations of their own in the safe sandbox
QuestionMe already has. It would only do this when no tested calculation fits, and the
result would be labelled 'computed ad hoc'." The thread that built it (PR #133) audited its
own work in three rounds, the project's norm for a new feature.

Only the mock model was used; no keys. Exam fingerprints were checked after every round:
no file under `calc/`, `exams/` or `packs/` changed, and `tests/exams/test_published.py`
passes, so no exam needs a retake.

## What the PR does

- Reviews could already run code they wrote (`calc_code`, sandboxed, OS isolation only),
  labelled "model-written". Every place a number from such code shows now says
  **computed ad hoc** (Chinese **临时计算**): figures and their charts and tables, worked
  examples, findings (from the model evaluator and from pack checks), the "Already
  checked" line, the run log, PR check comments, and the review preview.
- Tested calculations come first. When a plan writes code and a tested calculation's name
  matches what the code computes (every word of the name in the code or its "why", at
  least one of them not a generic word), the investigator plans once more with up to three
  such calculations and their input schemas in view. The model may keep its code but must
  say why none fits. A failed or empty second plan keeps the first; no second plan when the
  investigation budget is spent or code is off. The run log keeps what was offered and used.
- The evaluator is told code computed ad hoc is untested and may settle a hypothesis only
  when its quoted code plainly computes what the hypothesis needs. The question writer is
  told such numbers go only in figures, where code labels them.
- Settings and docs: `sandbox.model_code` help, docs/calc.md, docs/review.md, README (EN
  and 简体中文).

## Round 1

Read every path a number from code takes to the user and checked each for the label, in
English and Chinese. Eight findings, all fixed with a test.

| # | Severity | Finding | Fix |
|---|----------|---------|-----|
| 1 | High | The numbers gate let a figure's value appear in the question text, so a number computed ad hoc could show unlabelled in the sentence. | `quality._figure_numbers` no longer counts figures computed ad hoc: their values must stay in the labelled figure. |
| 2 | Medium | A worked example drawn from code said "Worked example from the tested calculation model.code_...". | `WorkedSpec.ad_hoc`; it now says "computed ad hoc by code this review wrote" (zh too). |
| 3 | Medium | PR check comments listed figures from code under "Computed by tested code". | Two lists: tested, and "Computed ad hoc (code the review wrote, not a tested function)". |
| 4 | Medium | The tested-first log was only copied into the run report at the ask step, so a review that stopped early lost it. | Copied right after each investigation. |
| 5 | Medium | A pack check whose facts the model read from code output (output names differ from the check's fact names) gave a finding with no "computed ad hoc" note. | Facts read from ad hoc evidence are marked like facts taken from a code result. |
| 6 | Low | The second plan did not show the first, so the model planned from scratch and could drop calls it still needed. | The first plan is quoted in the second prompt; "keep the other calls you still need". |
| 7 | Low | The Chinese run log showed code calls as 代码片段 (the code-excerpt format's name). | Code calls show as 临时计算; logs saved before this change still read "code computed ad hoc". |
| 8 | Low | The new `ad_hoc` flag on a presentation's source was always written. Records refuse unknown fields, so an older local QuestionMe importing a PR check payload from a newer Action would refuse every question with a chart. | The flag is written only when true: questions with only tested numbers are written exactly as before. An older install still refuses a payload with a figure computed ad hoc, which it could not label anyway. |

## Round 2

A whole mock review, in English and in Chinese: the plan writes code for a drawdown, a
tested calculation of a matching name (`risk.drawdown`) is offered, the model keeps its
code and says why, and the question shows a figure and a worked example from that code.
Then every surface that question reaches: the stored question, its picture, the "Already
checked" line, the digest, the run log; plus the Chinese wording of every string this PR
adds, the cost of the second plan, and the in-app Help (merged meanwhile as #132).

| # | Severity | Finding | Fix |
|---|----------|---------|-----|
| 1 | Medium | The digest cut figure labels at 80 characters, so a long label lost its "computed ad hoc" ending. | Labels are shortened before the ending, which is always kept whole. |
| 2 | Low | A label the model ended with "(computed ad hoc)" itself got the ending twice; on a tested figure it would have marked a tested number as ad hoc. | Only code adds the ending: any the model wrote is dropped first. |
| 3 | Low | Chinese: the worked example said 临时算出 rather than the label 临时计算, and two strings said 已测试 where the rest of the app says 经过测试. | Reworded with the house terms. |
| 4 | Low | The second plan is one more model call; neither docs/costs.md nor docs/calc.md said so. | Both say it: at most one per concern, counted against the review's budget. |
| 5 | Low | The in-app Help said such numbers "are marked as such" without naming the label. | Help (EN and zh) names **computed ad hoc** / **临时计算** and where it shows; HelpText.swift regenerated. |

Checked and fine: numbers from code never reach the question text through the evidence it
cites (sandbox sources carry no excerpt, and `_tested_numbers` leaves code results out);
the code tool is described only when it is offered; the monthly spend cap raised during the
second plan keeps the first plan, whose tool calls cost nothing, and the next model call
stops the review as before; places ("where to look") never list a calculation.

## Round 3

Looked at what the user actually sees: drew every picture format that can carry numbers
from code (chart, comparison, table, worked example) as a standalone picture and on the
question page, in English and Chinese, and took screenshots of the page in headless Chrome
(`/mnt/project-files/questionme/ui-screenshots/ad-hoc-math/`). Then the robustness of the
second plan (odd plans, the settings switch off, replays) and the remaining user-facing
wording.

| # | Severity | Finding | Fix |
|---|----------|---------|-----|
| 1 | Medium | A narrow picture (a one-column table is under 3 inches wide) cut its "computed ad hoc" caption off mid-sentence. | The caption breaks into lines that fit, at spaces or between Chinese characters, and the picture grows to hold them. |
| 2 | Low | The question page showed the caption twice: as text above the picture and drawn inside it. | A picture on a page leaves its title and caption to the page; a picture on its own (notifications, files, MCP) still carries both. |

Checked and fine: the second plan is capped like the first (`max_calls`), happens once per
concern, and a concern's later plans show the offered calculations' schemas; with
`sandbox.model_code` off neither the code tool nor the second plan appears; replays build
the same engine; the remaining "model-written" wording is in sandbox errors and code
comments, which the model or a developer reads, not the user; the Mac app shows questions
through the same page, so it carries the label too.

Accepted: the review preview says reviews may write their own calculations whenever the
setting is on, even on a computer whose sandbox cannot run them (it then falls back to
tested calculations only). This predates the PR and is harmless; the run log shows what
actually ran.

## Result

15 findings over three rounds (1 High, 6 Medium, 8 Low), all fixed with a test; round 3
found no High or new class of problem. No exam fingerprint changed.
