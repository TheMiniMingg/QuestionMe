# Your trades against your plans

QuestionMe can read the trades you actually made at your broker and compare each one with
the plan it was meant to follow: a pick, a signal, a line in your trading plan or a journal
note. When a trade differs from its plan, it asks you about that trade, with the numbers.

> You bought 2 contracts of the FAKE 2027-01-15 $35.00 put on 2026-12-01 09:45 ET at $1.62,
> 4.5% above the top of the plan's range at $1.55: what made it worth paying that price
> instead of waiting?

It is **off until you turn it on**, and it is **read-only**: it never places, changes or
cancels an order, whichever broker you use.

## Turn it on (and off)

Nothing about your trades is read until you turn a source on. `enable` shows what the source
lets QuestionMe read and asks before it changes anything:

```sh
questionme trades enable mybroker --path ~/Downloads/broker-exports   # export files
questionme trades plans add myplans --path ~/trading/plans.toml       # what to compare with
questionme trades sync        # read new trades
questionme trades check       # compare and ask
```

- `questionme trades status` (and `questionme doctor`) shows whether trade reading is on,
  each source, and how much is stored.
- `questionme trades disable [NAME]` turns all trade reading (or one source) off. Nothing
  is read while it is off: `sync`, `check` and `list` refuse, and the scheduled job is
  skipped without opening anything.
- `questionme trades forget [--source NAME]` deletes the trades QuestionMe stored (and the
  Webull sign-in token), and the fill lists, calculation inputs and figures it kept as
  evidence for the questions it asked. The questions stay, with the figures they quote.
- `questionme trades import FILE --dry-run` reads one export and shows what QuestionMe
  understood, without storing anything. It is the one command that works while trade
  reading is off, because you run it on a file you name.

## Where your trades come from

### Export files (any broker)

Download your trade history from your broker and point a file source at the file, or at a
folder you save exports into (new or changed files are read on each `sync`). The format is
recognised from the file; `questionme trades formats` lists every format with the steps to
export it.

| Broker | Export | Notes |
| --- | --- | --- |
| Webull | Orders Records CSV | No fees and no open/close flag; opening and closing are worked out from the order of fills. |
| Interactive Brokers | Activity Flex Query (XML or CSV), Activity Statement CSV | Flex Query: Trades section at Execution level. |
| Charles Schwab (and TD Ameritrade accounts moved to Schwab) | Transaction history CSV or JSON | Exports stop at 1,500 rows: split long ranges. "as of" dates use the as-of date. |
| Fidelity | Account history CSV | |
| Robinhood | Account activity report CSV | |
| E*TRADE | Transaction history CSV | |
| tastytrade | Transaction history CSV | Prices come from the Value column (per share). |
| Alpaca | Account activities JSON | Or the read-only API source below. |
| Most US brokers | OFX, QFX or QBO ("Download for Quicken") | Investment transactions and the security list. |
| Anything else | CSV with a mapping file | `questionme trades mapping` prints a mapping to fill in. |

The column layouts for Webull, Schwab, Fidelity, Robinhood, E*TRADE and tastytrade come from
public descriptions of their exports, since those brokers publish no specification. Check
your first file with `--dry-run`; if a column is read wrongly, a mapping file reads it your
way (`questionme trades enable NAME --path FILE --mapping mapping.toml`).

Account numbers are masked to their last 4 digits when a file is read; `--account NAME`
replaces them with a name you choose.

### Read-only connections

| Kind | What it reads | What keeps it read-only |
| --- | --- | --- |
| `webull_mcp` | Order history through Webull's official MCP server (`webull-openapi-mcp`), started on your computer | Only six read tools can be called (`get_account_list`, `get_account_balance`, `get_account_positions`, `get_order_history`, `get_open_orders`, `get_order_detail`); every other tool is refused before the call and again by the MCP connector. The server is also started with a symbol whitelist no symbol matches and zero order limits, so its own checks would refuse an order. |
| `alpaca_api` | `GET /v2/account/activities` (fills, expirations, assignments, exercises), paper by default (`--live` for the live account) | Only GET requests, only to that path on Alpaca's API host, no redirects. |
| `ibkr_flex` | A saved Activity Flex Query, through IBKR's Flex Web Service | The Flex token can only run reports. Only GET requests to `*.interactivebrokers.com`; the token never appears in an error. |

Keys are read from the environment or the keychain, by name. The defaults are the brokers'
own variable names (`WEBULL_APP_KEY` and `WEBULL_APP_SECRET`, `APCA_API_KEY_ID` and
`APCA_API_SECRET_KEY`, `IBKR_FLEX_TOKEN`); `enable` asks for a missing one and stores it in
the keychain, or name your own with `--key-secret` and `--secret-secret` (names like
`MY_WEBULL_KEY`; a key pasted there is refused, so it never lands in settings.json).

**Webull.** Create an OpenAPI app key in Webull (Webull's OpenAPI pages describe how), then:

```sh
questionme trades enable webull --kind webull_mcp
questionme trades webull-signin webull   # approve the request in the Webull app
questionme trades sync
```

Or all in the Mac app, no terminal: Settings, Trade reading, **Where trades come from**: add
one named `webull` of kind `webull_mcp`. **Webull app key** and **Webull app secret** then
appear right below it: paste each (they go to the keychain and are never shown again), turn
on **Read my trades**, then press **Sign in to Webull** and **Read trades now**.

To type the key and secret again (a mistake, or a new key after **Reset Key**), paste them
there again, or run `questionme trades keys webull`.

**Paper trading keys.** Webull gives paper trading keys (the paperTrade part of its
Developer Console) apart from live ones, and each works only in its own environment: paper
keys in Webull's test environment, live keys in production. Add `--paper` for a paper key:

```sh
questionme trades enable webull-paper --kind webull_mcp --paper
questionme trades webull-signin webull-paper   # no approval in the Webull app is needed
```

In the app, turn on **Paper trading keys (Webull)** on the source. Live is the default, and
a source saved before this option stays live. To switch a source you already have, run
`questionme trades enable webull --paper` (or `--live`): running `enable` again for a source
changes only what you pass, so its region, accounts and key names stay. Store the matching
key with `questionme trades keys webull`, then sign in again. Each environment keeps its own
sign-in token, so switching a source never hands Webull the other one. Reading stays
read-only the same way in both (the six read tools, zero order limits).

Webull approves a paper trading application by itself, usually within minutes, and its
sandbox has no 2FA step. **Reset** on a paper account gives every paper account a new
account id, so leave **Accounts to read** empty for a paper source (it then reads them all).

If the sign-in says `401` and "Invalid credentials ... ensure you are connecting to the
correct environment", Webull does not know the key in the environment the source reads:
usually a paper key on a live source or the other way round (turn Paper on or off), an API
application not approved yet (Webull says 1 to 2 business days; there is no live key until
then), a typo, or **Reset Key** pressed after the key was stored. "x-signature is invalid"
means the key is known but the secret is wrong. The sign-in prints these itself.

The sign-in token lasts 15 days and renews when used; it is kept in QuestionMe's data folder
(`trades/webull-token/`), which `forget` deletes. The server runs through `uvx`, so
[uv](https://docs.astral.sh/uv/) must be installed. QuestionMe runs one checked version of
it (1.2.9), not whatever is newest: the server holds your Webull key, which can trade, so a
new release is run only after its read tools, order limits and answers have been checked.

**Alpaca.** `questionme trades enable alpaca --kind alpaca_api` reads the paper account
(add `--live` for the live account).

**Interactive Brokers.** In Client Portal, create an Activity Flex Query (Trades section,
Execution level, XML) and turn on the Flex Web Service to get a token. Then
`questionme trades enable ibkr --kind ibkr_flex --query-id 123456`. For a paper account,
make the query and token while logged in to the paper account: Flex reads whichever account
they belong to. Any of Flex's date
formats is read. With a slash date format the file's own dates settle month/day or
day/month (a day above 12); a file whose every date could be either is refused, so choose
`yyyyMMdd` if you can.

The first read of a connection goes back 30 days. A position opened before that and closed
later reads as a new trade the other way unless the broker says the fill closes something
(the Webull connection and IBKR say; Alpaca does not for options): set `"first_sync_days"`
on the source in `settings.json` to read further back the first time.

## What trades are compared with

Plan sources say what you meant to do. Add as many as you like with
`questionme trades plans add NAME --kind KIND`.

**A plans file** (`--kind file`, TOML or JSON) holds plans, signals and journal notes:

```toml
[[plan]]
id = "2026-12-01-fake-put"
title = "FAKE Jan 2027 $35 put"
action = "open"                  # open (an entry) or close (an exit)
symbol = "FAKE"
right = "put"                    # leave out right, strike and expiry for shares
strike = 35
expiry = "2027-01-15"
side = "buy"
quantity = 2                     # contracts or shares
price_low = 1.50                 # the range you meant to pay (per share)
price_high = 1.70
max_cost = 400                   # dollars, optional
created_at = "2026-12-01T09:00:00-05:00"
valid_until = "2026-12-01T16:00:00-05:00"

[[signal]]
symbol = "FAKE"
direction = "bearish"            # bullish, bearish, neutral, exit or avoid
at = "2026-11-30T15:30:00-05:00"

[[note]]
at = "2026-12-01T08:30:00-05:00"
symbols = ["FAKE"]
text = "Expecting FAKE to fade into earnings."
```

Multi-leg plans list `legs = [{symbol, right, strike, expiry, side, ratio}]`; their price
range is the net per spread. `questionme trades plans validate FILE` says what it read.

**A plugin** (`--kind NAME`): an installed package adds a plan source through the
`questionme.plan_sources` entry-point group. The entry point is a callable
`(config, context) -> PlanSource`, where a `PlanSource` has a `name`, the set of things it
`provides` (`plans`, `signals`, `journal`) and `async load(since, until) -> PlanBundle`.
When one of its reads fails, `load` sets the bundle's `read` to what it did read, so a
journal that could not be read is not taken as a journal with no note; when it read only
part of something (the newest of more entries than it can fetch), it sets `complete` to
`False`, and nothing is said to be missing that run.

The plugin's package must be installed where QuestionMe runs, which for the one-line install
is uv's tool environment. Install it there without its dependencies (QuestionMe is already
there), editable so that pulling the plugin's repository updates it:

```bash
uv pip install --python "$(uv tool dir)/questionme/bin/python" --no-deps -e /path/to/plugin
```

Updating QuestionMe rebuilds that environment. The one-line install notes plugins installed
from a folder this way before it rebuilds, and adds them back afterwards. Updating another
way (`uv tool install --force`, for example) removes the plugin; `questionme doctor` then
says the plan source is not installed. Run the same command again.
`context.fetch` reads connector locators (an MCP tool, for example) read-only. A private
package can add one for its own research tool's picks, signals and journal.

## The checks

For each position opened in the last 30 days (or still open), the check finds the plan it
most likely followed (same symbol; still valid, or made, in the 10 days before the trade, or
written up to 24 hours after it; the same contract scores highest), the latest signal on the
symbol before it, and the nearest journal note. A position's entry is its first day of
fills (with the rest of the order that opened it); each later addition is checked on its
own: its price and timing against the plan, a signal that came after the opening, and the
size it brought the position to. Then:

| Check | Asked when | Severity |
| --- | --- | --- |
| `contract_differs` | strike, expiry, call or put, or buy or sell differ from the plan | high |
| `off_size` | the size differs from the plan's by more than 10% | medium, high when larger |
| `over_budget` | the cost is over the plan's maximum (2% tolerance) | high |
| `price_outside` | you paid above (or sold below) the plan's range by more than 2% | medium |
| `entered_late` | opened more than 15 minutes after the plan's deadline | medium |
| `entered_early` | opened before the plan was valid | low |
| `plan_blocked` | the plan was blocked or cancelled | high |
| `against_signal` | the position bets against the latest signal (within 72 hours) | high |
| `no_plan` | no plan for the symbol at all (only with a plan source) | medium |
| `no_journal_note` | a trade that followed no plan has no note on the symbol within 48 hours (only with a journal source) | low |
| `exit_not_done` | an exit plan's deadline passed and the position is still open (high), or was held until it expired or was assigned (medium) | high or medium |
| `exit_price_off` | closed outside the exit plan's range by more than the tolerance | medium |

Each question names one trade, gives the numbers, shows the fill and the plan side by side,
and says what the difference could cost. Every number comes from the tested calculation
`trades.compare_to_plan`, cited in the evidence; no model is involved. A question is asked
once per position and check, and at most 5 new ones per run (most severe first, after your
priorities raise them; the rest wait for the next run). A check about a whole multi-leg
trade (no plan, against a signal, a missed exit) is asked about one of its legs, not each.
When a plan source could not be read in full, or is not installed (a QuestionMe update
removes plugins until you install them again), nothing is said to be missing (no plan, no
journal note) in that run. A trade source whose read failed is left out of that run's
check, so a sale it missed is not taken for a missed exit. A fill that two sources read
(an export and the connection for the same account) is counted once.

Positions are worked out from the running quantity of each contract across everything
imported, so exports that never say "open" or "close" (Webull) work too:

- A fill that closes something with nothing open (bought or sold before the imported history
  begins) starts a position whose exit alone is checked. A sale of shares with nothing held
  counts as that too, unless the export marks it as a short sale (they do), and so does the
  part of a sale beyond the shares the history holds (selling 150 with 50 bought closes the
  50 and sells 100 held from before).
- An option sold with nothing open opens a short position, since selling options to open is
  common. With an export that does not say open or close (Webull's CSV), a contract bought
  before your first import and sold after it reads as a new short: import from before you
  opened the options you hold, or use Webull's MCP server, which says (for a multi-leg
  order, the order's open or close applies to each leg).
- An option still held after its expiry day with nothing recorded for it (Webull lists no
  expirations) is taken as gone at that day's close. An expiration dated without a time
  comes after that day's trades.
- When an export gives only the day of a trade, a signal that day may have come before or
  after it: the trade is compared with that day's signals and the one before them, and only
  when they agree.
- Shares delivered by an assignment or exercise count like a buy or sale of shares; a
  position they open is not questioned as a trade decision.
- One leg of a spread is judged with its other legs: the short call of a bull call spread is
  not a bearish bet, and the closing leg of a roll is not part of its bet. A call sold on its
  own is not checked against your signals: it may be covered by shares bought before the
  imported history began.

Tolerances and windows live in `settings.json` under `"trades": {"checks": {...}}`
(`price_tolerance_pct`, `size_tolerance_pct`, `late_grace_minutes`, `match_before_hours`,
`match_after_days`, `signal_hours`, `journal_hours`, `lookback_days`, `max_questions`).

Questions are written in your `question-language` and the `questionme trades` commands and
the doctor line follow your interface language (`questionme settings set language zh-CN`;
[docs/display-and-language.md](display-and-language.md)). Times read `ET` or 美东时间, and
every figure is the same in both languages.

## Scheduled

The `trade_check` job runs at 12:45 and 16:45 ET on trading days: it syncs the sources you
turned on, runs the check and sends one notification with the new questions. While trade
reading is off it is skipped and touches nothing. To stop the job but keep trade reading on
for manual checks, set `"enabled": {"trade_check": false}` in `schedule.json`
([docs/schedule.md](schedule.md#settings)).

## Privacy

- Trades are stored in `trades/trades.db` inside QuestionMe's data folder (readable only by
  you), which is refused inside any git working tree, like the rest of the data folder.
- The `trades/` folder (your trades and the Webull sign-in token) is never copied into an
  export or backup, so a backup folder synced to the cloud holds neither. The trade check
  also keeps each position's fill list and its calculation's inputs as evidence for its
  questions, in QuestionMe's database: an export or backup clears those in its copy, as
  `forget` clears them in the database, so only the questions travel, with the figures they
  quote. Restoring a backup does not bring trades back: `questionme trades sync` reads them
  again. An archive made before this rule still restores, without them.
- `forget` cannot reach into a backup an earlier version made before archives cleared
  these: such a backup can still hold fill lists. `forget` names any in your backup folder,
  so you can delete them if no copy may remain.
- Nothing is sent anywhere by the check: it runs on your computer without a model. Only the
  broker connections you turn on make network requests, and only to read.
- The repository's guard blocks broker statements (`.ofx`, `.qfx`, `.qbo`, `.qif`, and
  OFX or Flex XML content under another name), the exports of IBKR, Schwab, Fidelity,
  Webull (CSV and the connection's answers), Robinhood, E*TRADE, tastytrade and Alpaca by
  their headers, also when saved as `.txt` or `.json`, and CSV or JSON files that pair real
  tickers or option symbols with prices, so an export cannot be committed by mistake.
- Keys stay in the keychain or environment, and are removed from every log line.
