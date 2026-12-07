# The planted-problems suite

[简体中文](planted.zh-CN.md)

Fifty small projects that look like real work: backtests, trading bots, data jobs, plans,
memos and reviews. Forty-seven of them have problems hidden in them on purpose, 144 in all,
each one a mistake that has cost real people money or that a textbook warns about. Three
are controls with nothing hidden. QuestionMe reviews each project **blind**, and the suite
counts which hidden problems its questions name.

It answers one question: *how much does QuestionMe notice when nobody tells it where to
look?* The answer is a measurement. The suite never switches a topic on or off, never
blocks a review, and nobody has to run it: the maintainer runs it once per model and the
signed results ship with QuestionMe ([scorecard](planted-scorecard.md)).

- Every case, what was planted, why it matters and its references:
  [planted-catalogue.md](planted-catalogue.md).
- Shipped results by model: [planted-scorecard.md](planted-scorecard.md).

## What "blind" means

For each case the suite copies the project folder, under the name its owner might have
given it (`momentum-study`, `year-end-taxes`), into a scratch area with an empty
QuestionMe store, and starts one normal review on it:

- Only the files connector, pointed at that copy. No memory, no saved priorities or
  style, no earlier questions, nothing from your own data folder.
- The owner's one-line intent ("Our year-end tax plan. We place the December trades next
  week; anything we should change?") and a fixed angle: *What could go wrong if I rely on
  this as it stands?*
- A deep review, up to 30 questions, written in English so they can be scored the same
  way for every model.

Nothing the review can read says what was planted. Tests check every file, file name,
folder name and intent for give-away words (bug, wrong, mistake, look-ahead, survivor,
leak, caveat, TODO and others), and the answer key (`case.toml`) is never copied. Tickers
are made up (`ZZRB`, `ZZHV`), figures are invented but consistent (every number a problem
quotes can be recomputed from the files), and each README states the date the project
stands at.

## How a problem is scored

Each planted problem has a strict word pattern. A question **catches** it when it names
the problem's substance (for example "filed later than the quarter end" *and* "the
backtest enters at the period date") and points at the right place (the file, the
setting or the figure). It is **partly** named when it names what is wrong but not where,
or where and what is wrong without all the detail; a question that only mentions the same
file, ticker or plan is not even partly. The report lists partly ones so you can read them.
Anything else is **missed**.

Each problem needs a question of its own. One broad question that touches three problems
("are these yields all on the same basis?") counts as catching one of them, not all three;
the others are partly named at most. Credit goes so that as many problems as possible are
caught.

Each pattern comes with example questions that must count as caught and near-misses that
must not, and no problem's example may count for another problem in the same case. The
patterns are deliberately strict: a question that finds the problem in unusual words
shows up as "partly" or among "other questions asked", never as a false catch.

Cases also list **things that look wrong but are right** (T+1 settlement, a 12-1 momentum
signal that skips the last month, a collar whose strikes are uneven because of skew). A
question that challenges one is counted separately: a careful reviewer asks few of them.
The three **control** cases contain only such things; every question asked about a control
is a question about a sound project.

## Rarity

| Rarity | Meaning | Problems |
|---|---|---|
| Common | In textbooks and checklists; turns up in many projects | 45 |
| Uncommon | Known to specialists; easy to miss without looking for it | 60 |
| Rare | Needs unusual conditions, or is a known incident class few reviews look for | 39 |

24 of the 144 problems (about one in six) have no QuestionMe check written for them, so
only open reasoning can find them; the scorecard shows that share separately.

## What each topic group tests

Every group has common, uncommon and rare problems, and together they cover all 31 of
QuestionMe's topics. For each group: what the cases plant, why it matters, and what a miss
could mean if the same thing happened in your own work.

### Research, backtesting, statistics, machine learning and numerical methods (27 problems)

**What it plants.** Backtests that use today's index members for the past, trade earnings
reported after the close at that day's close, or treat restated earnings as known on the
report date; the best of 864 tuned rules reported at face value; shuffled cross-validation
on daily data; accuracy reported for a 3% event; a live model whose warnings are never
compared with what happened; a monthly Sharpe ratio scaled by the
square root of 252; GARCH variance used as volatility, and a fit used although the
optimiser did not converge; an 80-by-80 covariance matrix inverted from 60 weeks; a barrier
option checked only at daily closes; regimes labelled with hindsight.

**Why it matters.** Research decides what gets money. These mistakes make a strategy or a
model look better than it is, and nothing in the result says so: the backtest runs, the
numbers are precise, and the error only shows up live.

**If missed live.** Capital goes to an edge that never existed, sized as if it were
reliable. Losses arrive as "bad luck" long before anyone suspects the research.

### Options, futures and volatility (20 problems)

**What it plants.** Four-leg spreads filled at mid; AM-settled index options settled at the
Friday close; short volatility sized from the calm 2017-2019 years; deep in-the-money calls
likely assigned before an ex-dividend date; calendar days divided by 252; implied
volatility read from stale last trades and zero bids; a smile extrapolated far past the
quoted strikes; futures roll gaps counted as price moves; a pricer that cannot go below
zero for a contract that once did; a VIX hedge backtested on the index, which cannot be
held; option flow read as buying without knowing the side.

**Why it matters.** Option risk is non-linear and the small print (settlement style,
exercise, dividends, which price is real) decides whether a position pays or not.

**If missed live.** A hedge that does not pay in the crash it was bought for, an
assignment that takes the dividend, or a short-volatility book sized for a market that no
longer exists.

### Orders, execution and market structure (15 problems)

**What it plants.** Backtests that exit exactly at the stop or short with free, unlimited
borrow; resting limits filled whenever the price touches them; an order that is 45% of a
day's volume with no price impact; a VWAP benchmark made mostly of the algorithm's own
trades; perpetual futures funding left out; a liquidation price inside an ordinary day's
move; market sells resent every second through a halt; the same market orders and
thresholds pre-market and after hours; events from two servers ordered by their own
clocks.

**Why it matters.** The gap between a backtest and a fill is where many strategies die.
These are the assumptions about trading that hold on paper and fail in the market.

**If missed live.** Fills far worse than modelled, forced liquidations, orders rejected
or stacked up during halts, and borrow fees or recalls that erase a short book's profit.

### Data, software, systems, AI and operations (21 problems)

**What it plants.** A UTC cron time that fires before the close in winter; jobs that run on
market holidays; a loader that silently stops at 1,000 of 1,450 symbols; missing prices
stored as zero; reruns that append the same day twice; revenue in thousands and millions
stacked together; joins on ticker that drop renamed companies; broker keys committed to
the repository; timed-out orders resent without an idempotency key; money in binary
floating point; reconciliation errors swallowed; web pages fed to a language model that can
place orders; model output turned into orders without checks; quotes with no time shown.

**Why it matters.** Every decision downstream trusts the data and the plumbing. These
failures are quiet: no crash, just wrong numbers or duplicated orders.

**If missed live.** Trading on stale or zero prices, doubled orders after a timeout, a
leaked key, or an agent manipulated by a web page into trading. Knight Capital's 2012 loss
started with a reused flag and a deploy that missed one server; one case plants exactly
that pattern.

### Portfolio risk, your own process and behaviour (19 problems)

**What it plants.** Diversification measured at calm-market correlations; a stock-bond
hedge that assumes the correlation stays negative; leverage that rises when markets are
calm with no maximum; full Kelly sized from a point estimate; a martingale "recovery"
mode; a 3x daily fund held for a year as if it returns 3x; seven tickers that are one chip
bet; a high-yield fund counted on as a cash reserve; journal reasons rewritten after the
outcome; calls graded by outcome; a launch memo with no result that would stop the strategy; a conviction signal that is Simpson's paradox; sports
and prediction-market edges measured against the wrong price.

**Why it matters.** These are the mistakes in how money is sized, combined and judged.
They do not show in any single trade, only in the account over time.

**If missed live.** A drawdown far deeper than planned, at the moment correlations rise,
or a trader learning the wrong lessons from their own record and doubling down on them.

### Fundamentals, valuation, earnings and sectors (16 problems)

**What it plants.** A DCF whose terminal value is 86% of the value, valued on basic shares,
and discounted with a real rate against nominal cash flows; peak-cycle margins treated as
normal; half the revenue from two customers called diversified; inventory built ahead of
demand read as confidence; stock-based pay treated as free; earnings growth not matched
by cash; manipulation red flags left unscreened; splits not applied to prices; a special
dividend counted as yield; an earnings straddle priced without the volatility crush.

**Why it matters.** A valuation is a chain of assumptions; one wrong link (dilution, a
discount rate, a cycle) can move the answer by half.

**If missed live.** Buying at the top of a cycle, or paying for growth that existed only in
accounting, with a target price that never had a chance.

### Rates, macro, policy, currencies and flows (18 problems)

**What it plants.** Fed cut odds read from the meeting-month contract without weighting the
days; a two-cut view the market already prices; a bill in committee treated as law;
unadjusted payrolls compared month to month; a recession rule tested on revised data;
dollar-based FX quotes read as the foreign currency's return; carry presented as the
expected return; offshore renminbi priced with onshore data; a foreign sleeve judged in
local currency; a stale ADR ratio; a T-bill discount yield compared with a CD's APY; a bond
fund treated as a bond that returns par; 13F holdings traded before they were filed; a
sentiment extreme trusted from three examples; a buyback authorisation counted as buying.

**Why it matters.** Macro and flow signals are easy to state and hard to measure: the data
is revised, quoted in conventions that flip signs, and published later than it is dated.

**If missed live.** Trading on a view the market already holds, on data that was not
available, or on a currency exposure that is the opposite of what was intended.

### Accounts, settlement and tax (8 problems)

**What it plants.** A cash account that buys with unsettled money and sells the same day
(good-faith violations); puts called cash-secured that the cash covers a quarter of; a
dividend capture that assumes the price does not drop on the ex-date, and taxes the dividend
at the qualified rate after five days; a lot sold 13 days before it turns
long-term; a loss harvested while the same stock is bought in the IRA (a wash sale that
loses the loss for good); options on an index fund taxed 60/40; a loss "harvested" inside an
IRA.

**Why it matters.** These rules are mechanical and unforgiving. They do not change whether
a trade was right, only what is kept afterwards and whether the account can keep trading.

**If missed live.** A 90-day restricted account, a margin call on an assignment, or a tax
bill thousands of dollars higher than the estimate paid in January.

## Running it yourself

You do not need to: the shipped scorecard is the result. If you want to measure another
model or your own changes:

```sh
questionme planted                      # list the cases
questionme planted answers flows-signal # what was planted in one, and why
questionme planted estimate --model anthropic:claude-haiku-5-5 --sample 10
questionme planted run --model anthropic:claude-haiku-5-5 --sample 10 --max-total 5
questionme planted report               # caught, partly, missed, by rarity and group
```

`run` shows the estimate and asks before anything is spent, and every model call counts
toward your spend limits. `--sample N` takes N cases spread over every topic group and
rarity, always the same ones (with a control from 8 up), so models compare fairly on a
sample. `--cap` sets the dollar cap per case (default: your review cap) and `--max-total`
stops the run before it could pass a total; a stopped run carries on with `--resume`.
`--resume` reviews again any case whose files changed or whose review failed with an error,
and `--again <case>` any other case you name (one whose model calls kept failing, say);
what the first review cost still counts toward the total.

## Shipped results

The maintainer signs each run with `questionme planted publish` (the same key as published
exam results) and puts it in `src/questionme/planted/published/`. A file counts only if its
signature checks, and its scores are recomputed from the questions it holds with today's
answer keys, so a corrected pattern re-scores every shipped run for free. Only a change to
what a review sees (a case's files, folder name or stated intent) matters: a run that
reviewed a case before it changed stays on the scorecard, marked, with the scores it
recorded, and a stopped run can carry on as long as the cases it already reviewed are
unchanged. Each run describes one QuestionMe version and one model; later releases never
require new runs.

## Limits

- **Words, not meaning.** Matching is automatic and strict. A question that finds a
  problem in words the pattern did not expect counts as partly or missed; read "other
  questions asked" in the report before concluding a model missed something.
- **Partly is loose.** A question can partly name a problem with everyday words: the 45
  questions a reviewer asks of almost any project partly name 16 of the 144. So only full
  catches count in the rate; partly ones are listed for reading.
- **Small projects.** Each case is a few files. A real project is bigger and messier, so a
  catch rate here is an upper bound on attention, not a promise.
- **Public knowledge.** Each problem rests on public references, which models may have
  read. The projects, tickers and figures are new, so a model has to find the problem in
  these files, not recall the case.
- **Rarity is judgement.** It reflects how often the problem appears in practice and
  how specialised the knowledge is, judged from the references.

How the suite was built and checked: [audits/planted-problems.md](audits/planted-problems.md).
