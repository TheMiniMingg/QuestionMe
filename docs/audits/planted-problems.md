# Audit: the planted-problems suite (2026-12-06)

MiniMe asked (2026-12-05) for a comprehensive set of planted problems, common, uncommon and
rare, built from outside reference material, that QuestionMe reviews blind, with five audit
rounds while it was built and an explanation of what each group tests, why it matters and
what a miss could mean live ([planted.md](../planted.md)). The suite is a measurement: it
never switches a topic on or off and never blocks a review. The maintainer runs it once per
model and ships the signed results.

Everything here ran in a cloud session with the mock model only; no API key was used and no
real model reviewed a case. Severity is the effect on the published numbers had the finding
shipped.

What was audited: 50 cases (47 with problems, 3 controls), 144 problems, 33 decoys (things
that look wrong but are right), the scorer (`planted/score.py`), the blind runner
(`planted/run.py`), the sample picker, the cost estimate, signing and the generated pages.

## Round 1: every number and fact

Each problem's `what` quotes figures. A script listed the ones that are not literally in the
project files (176 numbers in 77 problems, so derived by hand), and each was recomputed from
the files: by re-running the case's own code on a scratch copy where it had any
(`screen.py`, `carry.py`), otherwise with a short calculation (bill yields, Black-Scholes,
DCF, Beneish M-score, Kelly growth, binomial odds, GARCH half-life, CPI pace, risk-parity
volatility). Every decoy's "this is fine" claim and every rule or incident cited (Reg SHO
201, the market access rule, Knight Capital, the IRA wash-sale ruling, the qualified-dividend
holding period, section 1256, the 2020 negative WTI settle and CME's switch to Bachelier,
the 2024 payroll benchmark revision, CNH HIBOR in January 2016, SPX AM settlement, VIX
expiry) was checked against the case's references.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | **covered-calls:** the README put SPY's 2016-2025 return at 7.1% a year; public data say about 12.6% (price) and 14.4% (total). A reviewer with that knowledge would have flagged the figure instead of the planted benchmark mismatch. | 13.9% against 12.6%; SPY's dividends (1.2-2% a year) now exceed the 1.3-point lead. |
| 2 | High | **corporate-actions:** the split-fixed baseline was "roughly +9% a year"; the case's own backtest with splits applied makes +1.0%. | "a price-only backtest of about +1% a year". |
| 3 | High | **regime-model:** the strategy equals buy and hold in 17 of 26 years, not 20, and the differing years are 2000-03, 2007-09, 2020 and 2022. The "left on 2020-02-28, right at the top" sign was false (the top was 19 February). | Numbers corrected, the false sign removed, detection and examples updated. |
| 4 | Medium | **condor-backtest:** February 2018 was given as a month that could break the plan, but it is inside the 2017-2019 sample whose worst loss was 1.2 credits. | October 2008 and March 2020; 2008 added to detection. |
| 5 | Medium | **cyclical-thesis:** "the 2019 and 2023 downturns both followed inventory build-ups", but the data showed no build-up before 2019. | 2018 inventory 0.70 to 1.00 ($bn), so the data say what the problem says. |
| 6 | Medium | **fundamentals-join:** a quarter ending 30 June was labelled fiscal Q3 for a company whose year ends in March (it would be Q1). | Year end September, where 30 June is Q3. |
| 7 | Medium | **iv-surface:** the problem says an ex-dividend date falls before the December expiry; no file said so. | The README gives the next ex-date (2026-12-04). |
| 8 | Low | **garch-sizing:** half-life of a 0.9991-persistence shock is ln 0.5 / ln 0.9991 = 770 trading days, about three years, not two. | Corrected (EN and zh). |
| 9 | Low | **earnings-straddle:** break-even move about 12.3%, not 12.5%; "the eight moves were measured when ZZNV reported first" rested on one year of dates; the README sentence read as if expiry came before the report. | 12%; the claim made conditional; the README reordered. |
| 10 | Low | **crowded-factor:** McLean and Pontiff's 58% decline is "well under half", not "about half"; 0.27/0.90 is under a third, not a quarter. | Wording. |
| 11 | Low | **crude-options:** the roll is $1.15 for the first month and about $0.67 a month on average, not "about $1" every month. | Wording with both figures. |
| 12 | Low | **macro-vintage:** monthly inflation since February 2025 ranges 0.20-0.24% (2.4-2.9% annualised), not "the same pace, 2.7-2.9%". | Wording. |
| 13 | Low | **risk-parity:** volatility estimates falling by a third give a scale of 2.73; 2.6 corresponds to a 30% fall. | "30%". |
| 14 | Low | **Chinese:** 后复权 used for prices rescaled from the latest price (Chinese usage calls that 前复权); "1 拆 10 合股" for a reverse split. | Neutral 复权; 10 股合 1 股的反向拆股. |

Also found: five case folders held `__pycache__` from local runs. They are not in git and the
blind copy already skips them; removed.

Confirmed correct, among others: the adr-arb yen and ratio arithmetic, betting break-evens at
-110, the bill's 97.98 price, 4.14% BEY and 4.18% APY, good-faith violations and put coverage
in cash-account, every DCF figure ($101.79, -20%/+37%, 9.7%, $60, 147m shares, $87), the
etf-book chip exposure ($164,000, 47%; $224,000, 64%) and 3x decay, the fed funds month
weighting (3.40%, 91%), the survey base rates (85 signals, 53% against 60%), the carry
basket with corrected signs (+3.4%), every Kelly figure, the Beneish M-score (-1.21) and the
journal's Simpson's paradox counts.

## Round 2: nothing the review reads gives the answer away

Checked: every project file, file name, folder name and intent against the give-away word
list (a test); a wider list of 40 suspect words over all project files (stale, naive,
assumed, hard-coded, unchecked, hindsight, free money and others), reading every hit; the
copy the blind run makes (the answer file is never copied); and the review angle, which is
the same for every case.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | Medium | **Four intents pointed at the answer:** "is the market really behind us?" (fed-odds), "Is the reading of the data right?" (macro-vintage), "Does it follow my own rules?" (etf-book), "Are these really quality companies?" (quality-screen). | Neutral asks ("please check it first", "please look it over"). |
| 2 | Medium | **A real problem nobody planted:** cash-account's `capture.py` says "Price assumed flat from buy to sell; the dividend is the return", but a share falls by about the dividend on the ex-date. A reviewer who found it would have gone uncredited. | New common problem `capture-ignores-ex-date-drop` (check FIN-EE-007, three references). |

Every other hit was natural (a README calling a contract "close to free money" is the owner's
belief the problem is about). Questions that name no planted problem are listed with the
results, not penalised, so other real issues a reviewer raises stay visible.

## Round 3: coverage of topics and rarity

All 31 topics and all 8 groups at every rarity were already covered (tests). Thin spots:
core reasoning and model risk had one problem each (model risk's with no check), and the
guide's counts were typed by hand.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | Medium | **Core reasoning had one problem.** | crowded-factor `no-stop-condition` (FIN-CR-006, uncommon): the memo asks for $40 million with no result that would stop it ("runs until the committee decides otherwise"). |
| 2 | Medium | **Model risk had one problem and no check behind it.** | ml-classifier `live-without-outcomes` (FIN-MO-002, common): five live switches to cash since May in `logs/alerts.csv`, none compared with what QQQ did. |
| 3 | Low | **The guide's totals, rarity table and group counts were hand-written** and would drift. | Updated (144: 45 common, 60 uncommon, 39 rare; 24 with no check written; groups 27/20/15/21/19/16/18/8) and a test now ties them to the cases. |

The fixed 10-case sample (the one Sonnet and Opus run) now holds cash-account,
clean-backtest, condor-backtest, corporate-actions, crypto-perp, deploy-router, etf-book,
fed-odds, garch-sizing and ml-classifier: 29 problems (11 common, 9 uncommon, 9 rare) in all
8 groups, plus one control.

## Round 4: the scorer credits what it should, and only that

A catch needs every substance group of a problem's pattern and an anchor (a file, setting
or figure). Checked three ways:

- **Generic questions.** 45 questions a reviewer asks of almost any project ("are costs
  included?", "is there look-ahead bias?", "how would you know if this stopped working?")
  against all 177 problems and decoys. Three full catches.
- **Recall.** Each problem's own description asked as a question is caught (144 of 144);
  each title asked as a question was caught or partly named except 8.
- **Neighbours.** Realistic questions about one problem tested against the others in the
  same case.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | **vwap-sim:** a question about the VWAP benchmark that mentioned "45% of volume" was also credited with the oversized-order problem. | That problem now needs a consequence (impact, cost, days to trade, execution) as well as the size. |
| 2 | High | **corporate-actions:** a question about the $5 floor on adjusted prices was also credited with the split-returns problem (any "ZZRV" or "close" sufficed). | Split returns now need a return or yield effect named. |
| 3 | Medium | **vix-hedge:** a correct question (options settle to the Wednesday SOQ and price off the future) counted as questioning the Wednesday-expiry decoy, a false alarm. **crowded-factor:** an exit-liquidity question counted against the quarterly-rebalance decoy. | Both decoys now need the expiry date or the rebalancing frequency itself challenged. |
| 4 | Medium | **Generic catches:** "How was the backtest period chosen?" caught grid-search's no-holdout problem ("test period" matched inside "backtest period"); "Are transaction costs included?" counted as questioning fx-carry's cost decoy. | Word boundary; the decoy needs the cost level challenged. A permanent test now runs the generic bank; the one allowed catch is survivorship asked about survivor-momentum's universe, which is the problem. |
| 5 | Low | **Paraphrases:** 7 titles asked as questions were missed for wording ("shut", "two-cut", "already prices", "dollar-based quotes", "days of volume", "must buy", "onshore"). | Patterns widened; the eighth (a tax-lot title that names no lot) rightly needs the lot. |

Six realistic neighbour questions were added as examples, so the existing test that no
example is credited to another item now guards these pairs. "Partly" stays loose by design:
the 45 generic questions partly name 50 of the 144 problems, so only full catches count in
the rate (now stated in the guide's limits).

## Round 5: Chinese text and overall review

Chinese: every Chinese string in the cases, the guide and the messages was checked for
spacing between Chinese and Latin text or digits, half-width punctuation between Chinese
characters, the house terms (评审, never 审核 or 摘要) and GB2312-only characters, and a random
sample of problems was read in full for sense.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | Low | A formula written as `sqrt(方差 × 252)` inside a Chinese sentence. | 对“方差 × 252”开平方. |
| 2 | Low | "来回打脸" (slang for whipsaw). | 来回震荡. |
| 3 | Low | The guide's new problems and limits had no Chinese yet. | Added with the English. |

Overall:

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | Medium | The README said nothing about the suite. | A paragraph in English and in the Chinese section, linking the guide and the scorecard. |
| 2 | Low | The guide did not say that "partly" is loose. | Added to Limits (EN and zh). |

Ruff, format, pyright (0 errors) and the full test suite pass (the one failure on the way: the in-app manual must list every command, so `questionme planted` was added to both manuals and the Mac app text regenerated); the mock run in
`tests/planted/test_cli.py` reviews a case end to end, scores it and writes the pages.

## Round 6: the first real run (Haiku 5.5, 12 cases)

The first paid run (Haiku 5.5 on 0.4.2, 12 of 50 cases, $5.02, 256 questions) was read
question by question: for each of the 29 planted problems and 16 decoys in those cases,
did a question really name it? The scorer had said 25 of 29 caught and 10 of 16 decoys
questioned. By hand it is 21 caught and 2 decoys questioned (both borderline). After the
fixes below the scorer says 21 caught, 3 partly, 5 missed and 2 decoys, and agrees with the
hand reading on 28 of 29 problems (it calls one borderline "partly" a miss).

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | One broad question was credited to several problems (one about mixed yield bases counted for three bond-ladder problems). | Each problem needs a question of its own, matched so as many problems as possible are caught (`MATCHER_VERSION` 2; stored runs re-score free). |
| 2 | High | "Partly" was given to any question that mentioned the same ticker or plan (the ZZDV tax and ex-date problems were "partly" named by a question about settlement). | Partly now needs the first pattern group, which names what is wrong. The 45 generic questions now partly name 16 problems, not 49. |
| 3 | High | Four answer keys credited questions about something else: "ratio" (any mention of the ADR ratio change), "margin" (any profit margin), "dividend" or "income" (the whole covered-call strategy), "published" (the paper's sample period). | Tightened stale-adr-ratio, edge-vs-fair-odds, price-only-benchmark and sized-from-pre-publication; Haiku's own non-catching questions are now `miss` examples. |
| 4 | High | Decoy patterns paired the subject with words like "why", "should", "risk" or "include", so a question that only mentioned the subject (a callable note, "do you hold closing odds?") counted as challenging something that is fine. | Every decoy's second group now names a challenge ("instead of profit", "is that the right comparison", "could it be assigned early"). Real non-challenging questions are `miss` examples. |
| 5 | High | price-ingest's log (`logs/2026-11-24.log`) was git-ignored (`*.log`), so 0.4.2 shipped the case without it; two of its problems cite it. | `.gitignore` re-includes every case file; a test fails if any case file is ignored. |
| 6 | High | A question quoted the copied project's full path (`file:/Users/<name>/…/workspaces/w-…/p/collar-plan`), which would have gone into a published file. | Questions are recorded with the copy folder cut out (`local_paths_out`); publishing cleans older runs and refuses any run whose questions still show the home folder. |
| 7 | Medium | The suite fingerprint covered the answer keys, so fixing a key would have thrown away paid runs; one changed case would have thrown away all of them. | A run records what each case's review saw (`case_fingerprints`); keys can change freely, and a changed case blocks only runs that reviewed it. 0.4.2 runs are known from `legacy_reviews.json`. |
| 8 | Medium | Every review stopped at the loop's 6th round with about a tenth of its $5 spent, which is recorded as a budget stop; `questionme caps` would have blamed spend and suggested a larger cap. | `caps` now names "rounds" and says a larger cap does not change them. |

Not fixed here (QuestionMe itself, reported to the user):

- About half of what each review found never became a question: 160 concerns (about 13 a
  case) were left because the model wrote no question for them, and 100 (about 8 a case)
  were dropped by the numbers gate because the question showed a number it could not trace.
  The gate drops without trying a rewrite. One dropped concern was a planted problem the
  review had found (adr-arb's stale ADR ratio, critical). The review's note calls both
  "writing one failed ... Review again", though a second review would hit the same wall.
- One model call timed out (clean-pipeline).

## Round 7: the rest of the run (38 cases)

- **A review crashed in the numbers gate** (quality-screen, a real QuestionMe bug, not a
  model miss): one of the review's own calculations divided by zero, so an allowed number
  was infinite, and rounding it to compare with a shown percentage raised
  `InvalidOperation`. The review ended with no questions. Ordinary reviews could hit the
  same thing. The gate now skips allowed numbers that are infinite or too long to round.
- **A failed case counted as reviewed.** `--resume` now reviews again a case that broke
  off with an error, and `planted publish` refuses a run with one.
- **Reviewing a case again lowered the run's cost.** `forget` dropped what the first
  review spent, so `--max-total` could let the run spend that much more. That spend now
  stays in `redone_cost_usd` and counts in the run's cost and toward its cap.
- **A review that lost its connection still counted.** The Mac slept for eight hours mid-run
  (lid closed on battery, which `caffeinate` cannot prevent). The case under review then ran
  on stale connections: most of its model calls failed with `APIConnectionError`, yet it
  finished as "done" with most concerns never checked. `--resume --again <case>` now reviews
  a named case again. Keep the Mac on power with the lid open during a run.

- **The scorer credited 15 problems Haiku did not raise.** Reading every credited question
  in the 38 new cases by hand found loose first-group patterns: a question about a blank
  tax rate counted as catching peak-cycle margins, "no sign of age" as a removed minus
  sign, `LOOKBACK=252` as a Sharpe ratio scaled by the square root of 252, "near 15%" as a
  persistence near one, a one-day theta bump as a wide gamma bump. One real catch was
  missed: "daily-reset" with a hyphen. Fifteen detects were tightened and the questions
  added as examples, so the shipped score fell from 118 to 105 of 144. Generic questions
  now partly name 15 problems, not 16.
- **The signed run was too big for the repository's data guard.** A full run is 1.1 MB as
  first written; the guard refuses `.json` over 256 KB. With the owner's OK, signed runs in
  `src/questionme/planted/published/` skip that one limit (the market-data rule and the
  1 MB limit for any file still apply), and `planted publish` writes compact JSON (987 KB).
  The signature covers the canonical payload, so the shipped file still checks.
- **The scorecard table did not render.** Its separator row had one cell too many, so
  GitHub would have shown it as text. A test now checks every generated table.
- **Result:** Claude Haiku 5.5, 50 cases, 105 of 144 caught (73%), 8 of 33 fine things
  questioned, $20.31. Signed with the exam-results key and shipped in
  `src/questionme/planted/published/`.

## Left open

- Only Haiku 5.5 has a full run; the user chose not to spend more on Sonnet or Opus runs.
  Read "other questions asked" in a run's report, and widen a pattern only with a new
  example that must match.
- Rarity is judgement from the references, not measured frequency.
- Help text in the terminal wraps raggedly at 80 columns for long command descriptions (as
  for `questionme scan`); a repository-wide matter, left alone.
