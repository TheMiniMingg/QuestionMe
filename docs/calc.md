# Calculations, the sandbox and free data (W5)

QuestionMe's rule is that **code does the math and the model reasons about it**. A review
never asks the model to compute a Sharpe ratio, a Greek or a p-value. It picks a tested
function, the function runs in an isolated worker, and the result comes back with a
`calc:<run id>` reference that a question can cite.

## Tested functions

`questionme.calc` registers 258 functions in 34 areas, named `area.function`. Each one has a Pydantic
input model and output model, a version, and at least one example that runs in the test
suite. The ones with a published reference value (Hull's Black-Scholes example, statsmodels'
HAC errors, Ledoit-Wolf's formula, and so on) are checked against it in
`tests/calc/test_reference.py`.

| Area | Count | What it covers |
| --- | --- | --- |
| `options` | 25 | Black-Scholes, Black-76, American trees, implied vol, Greeks by closed form and by bumping, put-call parity, no-arbitrage bounds, implied density (Breeden-Litzenberger), tree convergence, finite-difference stability, jump diffusion, event moves, scenario grids, Taylor vs full revaluation |
| `stats` | 35 | Wilson and bootstrap intervals, t and binomial tests, power analysis, multiple testing (Holm, BH), Newey-West, deflated Sharpe, Bayes updates and prior sensitivity, scoring rules and calibration, Simpson's-paradox checks, CLT error, Markov chains, tail dependence, gambler's ruin |
| `linalg` | 8 | Covariance, Ledoit-Wolf shrinkage, Cholesky, PSD check, nearest correlation (Higham), eigen, SVD, solve |
| `regression` | 7 | OLS with robust errors, residual diagnostics, logistic, MLE, factor regression, hedge ratios, cross-validation |
| `timeseries` | 9 | ADF/KPSS stationarity, Engle-Granger cointegration, half-life, ARIMA, GARCH, ARCH-LM, Ljung-Box, jump tests, realised volatility |
| `optimize` | 5 | Mean-variance, QP with shadow prices, resampled weights, Kelly and log growth |
| `numerics` | 10 | Hessian classification, multi-start optimisation, KKT checks, solver audits, interpolation overshoot, extrapolation, density integrals, Decimal vs float, Monte Carlo error and variance reduction |
| `montecarlo` | 4 | European options, hedged P&L, position outcomes, ruin probability |
| `rates` | 8 | Bond price, duration, convexity and shocks, curve bootstrap, rate-convention conversion, time value of money, key-rate durations, callable bonds, carry and roll-down, constant-duration funds |
| `risk` | 6 | VaR and ES, VaR backtests (Kupiec, Christoffersen, Basel zones), EVT peaks-over-threshold, drawdown, stress correlation and replay |
| `backtest` | 9 | Look-ahead timing, cost sensitivity, PBO, purged splits, random-entry baselines, signal lag, survivorship (universe rebuild) |
| `execution` | 14 | Spreads, markouts, implementation shortfall, book walks, fill-rule sensitivity, quote staleness |
| `data` | 12 | Freshness, missing rates, duplicates, stale carried values, bad ticks, unit checks, vintage comparison, idempotence |

Waves 2 and 3 added these areas (see the wave 2 and wave 3 pack docs for what each pack uses):

| Area | Count | Area | Count | Area | Count |
| --- | --- | --- | --- | --- | --- |
| `account` | 5 | `behavior` | 4 | `betting` | 4 |
| `credit` | 6 | `crypto` | 2 | `display` | 7 |
| `events` | 3 | `flow` | 2 | `flows` | 6 |
| `fundamentals` | 7 | `fx` | 7 | `game` | 1 |
| `macro` | 8 | `ops` | 8 | `policy` | 5 |
| `portfolio` | 4 | `process` | 3 | `regimes` | 6 |
| `sector` | 6 | `tax` | 5 | `valuation` | 7 |

```python
from questionme.calc import registry

reg = registry()
out = reg.get("stats.wilson_interval")({"successes": 7, "trials": 12})
out.lower, out.upper  # 0.320, 0.807
```

`questionme.calc.describe()` lists every function with its doc line and input schema.

### Capabilities and fact names

Packs name **capabilities** (`calcs = ["wilson_interval"]`, `answer_check =
"calc:universe_rebuild"`), not functions. `questionme.calc.capabilities.CAPABILITIES` maps
each capability to one or more functions, preferred first; `functions_for(name)` looks one
up. `tests/calc/test_registry.py` holds the 132 capabilities the wave 1 packs name and fails
if one is missing or points at a function that is not registered; `tests/exams/test_pack_exams.py`
does the same for every capability any pack names (the map holds 271 today).

The review loop (W6) turns a result into facts by reading the **top-level keys** of its
outputs and matching them to the `[[context_needed]]` facts a check declares. So outputs
use the pack's fact names where one applies (`events_per_predictor`, `max_strike_offset_pct`,
`subgroups_reversed`...). Some are computed aliases of a more general field; they appear in
`model_dump()` like any other field.

### Adding functions

```python
from questionme.calc import CalcInput, CalcOutput
from questionme.calc._framework import calc


class In(CalcInput):
    x: float


class Out(CalcOutput):
    doubled: float


@calc("myarea.double", version="1")  # models are read from the type hints
def double(inputs: In) -> Out:
    """Doubles x."""
    return Out(doubled=2 * inputs.x)
```

Add an example to `tests/calc_examples.py` (the registry test fails without one) and, where a
reference value exists, a test against it. A private package can add functions through the
`questionme.calc` entry-point group; `registry()` loads them.

## The sandbox

`questionme.sandbox.SubprocessSandbox` runs one function per fresh worker process
(`python -I -B -m questionme.sandbox.worker`). For a tested function the worker receives
its **name** and JSON inputs. Model-written code (below) is the one case where it receives
code, and only under OS isolation in strict mode.

Two layers stop a calculation from reaching anything:

1. **The operating system**, strongest available first:
   - macOS: `sandbox-exec` with a profile that denies network, new processes and writes
     outside the scratch folder.
   - Linux: `unshare` into new user, network and mount namespaces; every mount is remounted
     read-only, only scratch is writable, and `setpriv` then drops every capability so the
     worker (root inside its namespace) cannot remount anything writable again. Needs
     unprivileged user namespaces and util-linux's `setpriv`.
   - Docker (either platform): `--network none --read-only --cap-drop ALL`, an unprivileged
     user, scratch bind-mounted. Build the image with
     `docker build -f src/questionme/sandbox/Dockerfile -t questionme-sandbox .`
   - Otherwise a plain process, labelled `sandboxed=False` on every result.
     `SubprocessSandbox(require_isolation=True)` refuses to fall back to it.
2. **An audit hook** in the worker that refuses sockets, DNS, subprocesses, `os.system`,
   `fork`, `kill`, and file writes outside scratch. It cannot be removed once installed.

Also: a wall-clock timeout that kills the whole process group, CPU, file-size and memory
limits, an environment stripped of keys and proxies, a scratch folder in the data directory
(never inside a git working tree) that is deleted after each run, and a per-run nonce on the
response so nothing the calculation prints can pose as the result.

`tests/sandbox/test_runner.py` plants calculations that try to connect to a listener on the
host, resolve DNS, write outside scratch, spawn a process, sleep past the timeout and forge a
response. Each must fail, with the guard on and (for the OS layer) with the guard off.

### Use from the review loop and exams

```python
from questionme.calc import registry
from questionme.sandbox import CalcRequest, default_runner

calc = registry()  # W6: EngineConfig.calc
sandbox = default_runner()  # W6: ToolBox(sandbox=...); W7 exam answer checks
result = sandbox.run(
    CalcRequest(function="stats.wilson_interval", inputs={"successes": 7, "trials": 12})
)
result.ref  # "calc:..." for citations
result.sandboxed  # False only on the plain-process fallback
```

`InProcessRunner` runs the same functions without isolation, for tests and quick scripts.

### Ad hoc calculations: code a review writes itself (roadmap step 6)

When no tested function fits, a review may write a short calculation of its own. The
review's toolbox offers a `code` tool only when the sandbox can run it under an OS isolation
layer (never the plain-process fallback, and never `InProcessRunner`), and only while
`sandbox.model_code` is on in settings (it is by default):

```json
{"sandbox": {"model_code": false}}
```

The contract: the code defines `compute(inputs)` and returns a dict of named numbers,
booleans, short strings, or lists of them (numpy and pandas values are converted; NaN and
infinity are refused). It runs as `model.code_<first 12 hex of its SHA-256>`, with
`origin=model_written` (the stored value), within the sandbox's limits: 30 seconds, 2 GB of
memory, no network, no new processes, no writes outside scratch.

**Labelled "computed ad hoc" wherever its numbers show** (`review/adhoc.py`): its numbers are
untested, so the reader always knows which ones they are.

| Where | What it says (Chinese: 临时计算) |
| --- | --- |
| A figure on a question | its label ends in "(computed ad hoc)" |
| A chart, table, comparison or other format drawn from it | a caption under it ("Computed ad hoc: these numbers come from code this review wrote, not from a tested calculation."), drawn into the picture too, and "(computed ad hoc)" after the source |
| A finding that rests on it | "(computed ad hoc: <names>)" at its end: the facts a pack check took from it, or the calculations a model's conclusion cites |
| "Already checked" on a question | "Computed ad hoc: code this review wrote, model.code_..." |
| The run log (`reviews <id> --log`, the review page) | the call's kind is "computed ad hoc", its code is kept, and the sources list "code computed ad hoc" |

A question's own text never carries one of its numbers (the numbers gate allows only outputs
of tested calculations there), and the evidence summary quotes the code, so the step that
judges a concern can see what it computed: that step is told an ad hoc result may settle a
concern only when its code plainly computes what the concern needs.

**Tested calculations come first.** The planning step is told so, and code checks it: when
a plan writes code and a tested calculation whose name matches what the code computes
(`risk.drawdown` for a drawdown, `options.black_scholes` for Black-Scholes pricing) was not
shown to the model with its inputs, the concern is planned once more with that calculation's
input schema in view. The model then calls the tested calculation, or keeps its code and
says why none fits. This happens at most once per concern, only while the review's budget
still allows investigating (the second plan is one more model call, about the size of the
first, and counts against the review's budget like any other), and the run log lists what
was offered and what the plan did.
A name made only of common words (`stats.t_test`, `data.missing_rate` for a variable called
`rate`) matches nothing.

Three layers, strongest first:

1. **The OS layer in strict mode.** Everything above, and reads limited to what Python
   needs. macOS: a deny-by-default Seatbelt profile that allows reads only from the Python
   installation, QuestionMe's own code, system libraries and scratch (file metadata stays
   readable), and nothing else: no network, no new processes, no Mach services. Linux:
   before the read-only pass, your home folder, the data folder, temp folders, other
   homes, `/mnt`, `/media`, `/srv`, `/opt`, `/run` and mail spools are replaced by empty
   in-memory mounts, with only the Python installation, QuestionMe's code and scratch
   bound back. Other system folders such as `/etc` and `/usr` stay readable, so keep
   private files out of unusual top-level folders, or use Docker, where the container only
   holds the image. A kept path that would expose a hidden folder (a Python installed
   straight into your home folder, say) is dropped, so the worker fails to start rather
   than run with less isolation.
2. **The audit hook**, as for tested functions.
3. **Static checks** (`sandbox/model_code.py`), run before the worker starts and again
   inside it: imports only from math, statistics, decimal, fractions, itertools,
   functools, collections, heapq, bisect, datetime, random, numpy, scipy, pandas,
   statsmodels and arch (minus their file I/O, foreign-code and formula submodules); no
   `open`, `eval`, `exec`, `getattr` or other dynamic builtins; no private or dunder
   attributes (dunder names are refused even inside strings); and no library calls that read or write files (`read_*`, `to_csv`,
   `np.load` and the like) or evaluate strings (`DataFrame.query`, formulas). These give an
   early, readable refusal; the OS layer is the barrier.

`tests/sandbox/test_model_code.py` checks each layer, including the OS layer alone (audit
hook off, a planted function in strict mode) failing to read a private file under a temp
folder or list your home folder. The macOS strict profile is checked on a Mac only (CI's
macOS runner); this build's cloud session ran the Linux tests.

## Free data: FRED/ALFRED and SEC EDGAR

`questionme.connectors.free_data` has two read-only connectors. Both follow the connector
contract (`connectors/base.py`): GET only, allowlisted hosts (redirects included),
rate-limited across every instance in the process, retries on 429/5xx honouring
`Retry-After`, a response-size cap, and every item cited as untrusted `free_data`.

### FRED and ALFRED

Works without a key. Without one, `fred:GDP` (with `start`, `end` and `limit`) reads the
public CSV behind every FRED graph's Download button (`fred.stlouisfed.org`): today's values
only, with no title or units, cited as of the read. Everything else in the table below
(metadata, `units`/`frequency`/`aggregation`, search, and all ALFRED vintages) needs the
free FRED key (`questionme setup --more-keys`, `FRED_API_KEY` or the keychain), and says
so when it is missing. The key is sent only as the query parameter FRED requires, and is
scrubbed from errors and from httpx's request log; it never appears in a locator or
citation. Limit: 120 requests a minute.

The keyless CSV is a public download, not FRED's API, and it is less steady: since about
mid-2026 FRED has refused keyless downloads of some series (HTTP 403) and has answered
others with a maintenance page. QuestionMe reports either as such, with the fix. If FRED
reads fail on your machine, the free key moves them to the API.

| Locator | Returns |
| --- | --- |
| `fred:GDP` | The series as it is today, with metadata |
| `fred:GDP@2020-04-29` (or `alfred:...`) | The series exactly as published on that date |
| `fred:GDP/revisions?start=2020-01-01` | Every vintage of every observation in the window |
| `fred:GDP/vintages` | The dates the series was revised |
| `fred:GDP/info` | Metadata only |
| `list_items("fred:search?text=unemployment")` | Matching series |

Observation locators take `start`, `end`, `units`, `frequency`, `aggregation` and `limit`.
`limit` keeps the newest rows, as FRED's own `limit` does (`fred:DGS10?limit=30` is the last
30 days), with or without a key. Every read also records the date of its newest value, and
a review sees how old that value was when it was read: a keyless read is cited as of the
read, so that date is what shows a series that stopped updating. BLS and FINRA reads
record it the same way.
The vintage form is what a look-ahead check needs: what a model could have known on a date,
not today's revised number.

### SEC EDGAR

Needs your contact name and email (`questionme setup`): the SEC asks every automated client
to declare one as its User-Agent, and the connector refuses to start without it. Requests are
spaced to at most 10 a second (default 4, so a scheduled run and a review at the same time
stay under the SEC's limit together), and only `www.sec.gov` and `data.sec.gov` are
contacted.

| Locator | Returns |
| --- | --- |
| `edgar:tickers` | Ticker to CIK map |
| `edgar:submissions/AAPL` | Company details and recent filings (`?as_of=`, `?form=10-K`) |
| `edgar:concept/320193/us-gaap/Revenues` | One XBRL concept over time (`?as_of=`, `?form=`) |
| `edgar:facts/320193?concepts=Revenues,NetIncomeLoss` | All or selected XBRL facts (`?as_of=`, `?taxonomy=`) |
| `edgar:frames/us-gaap/Revenues/USD/CY2023` | One concept across companies for a period |
| `edgar:filing/320193/0000320193-24-000123` | A filing's file list |
| `edgar:filing/320193/0000320193-24-000123/doc.htm` | One document as plain text (scripts dropped) |

`?as_of=YYYY-MM-DD` keeps only what was **filed** by that date, so a restated figure shows its
original value as of the original filing. Filing text is untrusted: it is quoted, never
followed.

Tests run against hand-built fixtures in the documented response shapes
(`tests/connectors/free_data/fixtures/`), with invented identifiers only.

The Treasury, BLS, BEA, CFTC, FINRA and Federal Register connectors are in [free-data.md](free-data.md).
