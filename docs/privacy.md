# Privacy guards

QuestionMe's rule: **private data never sits where git can see it.** That is
enforced first by where QuestionMe writes, and only then by the backstops on
this page, which are there to catch mistakes.

| What | Where it lives | Seen by git? |
| --- | --- | --- |
| Core code, generic packs, generated fake test data, examples | This public repo | Yes, public |
| Your settings (no secrets), private pack knowledge, real-data evals | Your private companion repo (for example `questionme-mingstreet`), which installs this package and is never a fork | Yes, private only |
| Database of questions and answers, snapshots, logs, cache, backups | The QuestionMe data folder outside every repo (`~/Library/Application Support/questionme` on macOS) | No |
| Broker trades you let QuestionMe read (off until you turn it on) | `trades/` in the same data folder; your export files stay where you saved them | No |
| Model key, GitHub token, Mingstreet token, FRED key, broker API keys | macOS Keychain or environment variables; GitHub Actions secrets in CI | No |

## The backstops

1. **`.gitignore`** ignores databases, data files, logs, exports, backups and
   secret files, so they don't show up in `git status` by accident.
2. **Pre-commit hook** (`.pre-commit-config.yaml`) runs before every commit
   and push:
   - [gitleaks](https://github.com/gitleaks/gitleaks) with its default rules
     plus `.gitleaks.toml` (Anthropic, OpenAI, GitHub, FRED, `QUESTIONME_*`
     and Mingstreet tokens);
   - `detect-private-key`, a 1 MB large-file limit and merge-conflict markers;
   - `tools/check_data_files.py` (below).
3. **CI** (`.github/workflows/guards.yml`) runs the same scanners on every
   pull request and every push to `main`, on every commit rather than only the
   final tree, so a file added and then deleted inside a PR is still caught.
   It also runs `tools/guard_selftest.py`, which plants a key, a market-data
   CSV and a SQLite file in a scratch repo and fails unless both the hook and
   the CI checks block each of them, on macOS and Linux.
4. **GitHub push protection** rejects pushes that contain known provider keys,
   even from a clone without the hook. See below to confirm it is on.
5. **Log redaction** (`questionme.privacy`) strips keys, tokens, emails and
   home-folder user names from logs, error reports and `questionme bundle`. It is on
   in the two programs whose logs are written to files: the scheduler
   (`logs/scheduler.log` in the data folder) and the MCP server (whose log the Claude
   app keeps). Keys that travel in a URL (FRED, IBKR Flex) are also masked in the HTTP
   library's request log wherever it runs.
6. **Review redaction.** Anything shaped like a key or token in content a review
   reads (a file, a commit, a pull request, a web page, an MCP answer) is replaced
   before the model sees it or a question shows it. The PR check does the same
   for diffs.

## Set up the hook (once per clone)

```sh
uv tool install pre-commit     # or: brew install pre-commit
pre-commit install             # installs both the pre-commit and pre-push hooks
pre-commit run --all-files     # optional: check the whole tree now
```

The first run builds gitleaks with Go, which pre-commit downloads if it is
missing; that takes a minute once and is cached after.

## What `tools/check_data_files.py` blocks

- **Databases and binary data**: SQLite (by extension or by its contents),
  DuckDB, Parquet, Feather/Arrow, pickles, HDF5, NumPy arrays, spreadsheets,
  and database `-wal`, `-shm`, `-journal` and `.wal` files.
- **Archives and compressed files** (zip, gzip, tar, xz, zstd, 7z and others,
  by extension or by contents), because what is inside can't be checked.
- **Secret files, anywhere**: `.env` files, `.pem`/`.key`/`.p12` and other
  key files, SSH private keys, `.netrc`, cloud credential JSON, keychains and
  password vaults. Templates named `*.example`, `*.sample` or `*.template`
  pass.
- **Large data files**: CSV, TSV, JSON and JSONL over 256 KB, and any file
  over 1 MB (`uv.lock` excepted).
- **Real-looking market data**: CSV/TSV rows or JSON records that pair a
  real-looking ticker with a price (a `symbol` column next to `close`, a
  `{"ticker": ..., "fill_price": ...}` record, a `{"TICKER": price}` map).
  Option symbols (`AAPL270115P00035000`, `.AAPL270115P35`,
  `AAPL 01/15/2027 35.00 P`) count by their root, and broker export columns
  (`TradePrice`, `Avg Price`, `Underlying Symbol`...) are recognised.
- **Broker statements**: `.ofx`, `.qfx`, `.qbo` and `.qif` files, and OFX,
  QIF or Interactive Brokers Flex statements saved under another name (`.txt`,
  `.xml`, `.csv`, no extension...), detected from their contents. They hold
  your trades and account numbers; QuestionMe keeps what it imports in its data
  folder ([docs/brokers.md](brokers.md)).
- **Files from the private repo**: any file with a line that holds only the
  private-repo marker `# questionme:private` (any comment style: `#`, `//`,
  `--`, `<!-- -->`, or none). Every file template in the private companion
  repo carries that line, so a file copied from there into this repo is
  refused. Mentioning the marker inside a sentence, as here, is fine.

Run it by hand with `python tools/check_data_files.py FILE...`, `--all` for
every tracked file, or `--commits BASE..HEAD` for every commit in a range.

### Test data

Tests and examples use generated fake data only.

- Put fake data files under `tests/fixtures/fake/`. Database, size (up to
  1 MB) and market-data rules don't apply there; secret-file and private
  marker rules still do.
- Anywhere else, fake tickers must start with `FAKE`, `DEMO`, `TEST` or `ZZ`
  (for example `ZZA` or `FAKEB`), so examples can show realistic tables
  without looking like real quotes.
- Never write a key-shaped literal, even a fake one. Build it at runtime, for
  example `"sk-ant-" + "api03-" + "x" * 40`. There is deliberately no gitleaks
  path allowlist, so nothing can hide behind one. The fake values that
  reached `main` before the guards existed are listed by exact fingerprint
  (commit, file, rule and line) in `.gitleaksignore`. Editing those lines
  makes the scan fail again, so fix the test rather than adding a new entry.

### When the check blocks a file you meant to commit

Move generated data under `tests/fixtures/fake/` or switch it to fake tickers.
Real data belongs in the data folder or the private repo. If the rule itself is
wrong, change `tools/check_data_files.py` in a reviewed pull request with a
test; there is no inline override.

## Confirm GitHub push protection is on

Push protection is a repository setting, so it lives on GitHub, not in this
repo. As of 2026-12-03, `TheMiniMingg/QuestionMe` has **secret scanning and
push protection enabled**. To check again, as a repo admin:

```sh
gh api repos/TheMiniMingg/QuestionMe --jq .security_and_analysis
```

`secret_scanning.status` and `secret_scanning_push_protection.status` should
both be `"enabled"`. In the browser: the repo's **Settings**, then the
security section (**Advanced Security**), then **Secret Protection**, then
**Push protection**. GitHub's guide:
[Enabling push protection](https://docs.github.com/en/code-security/how-tos/secure-your-secrets/prevent-future-leaks/enable-push-protection).

Optional: in the same section, **non-provider patterns** extends scanning to
generic secrets such as private keys and connection strings. It is off today.

## If a key does get committed

Treat the key as leaked the moment it is pushed, even if the commit is removed
right after: a public pull request keeps its refs, and forks and mirrors copy
them.

1. Revoke or rotate the key with its provider first (Anthropic console,
   OpenAI dashboard, GitHub token settings, FRED account page).
2. Store the new key in the Keychain with `questionme setup --replace-key` (plain
   `questionme setup` keeps using the stored key).
3. Then remove it from the branch. Rewriting history is only worth it before
   the push; after, rotation is what protects you.

## Log redaction for code that handles secrets

```python
from questionme.privacy import install_log_redaction, redact, redact_obj, register_secret

# Once at start-up: redacts every log record, from any library.
install_log_redaction()

# Right after reading a key from the Keychain or the environment.
register_secret(api_key)

# Strings: keys, auth headers, cookies, URL credentials, api_key= params,
# emails and home-folder user names.
safe_text = redact(text)

# Dicts and lists: values under api_key, token, password, authorization and
# similar keys (camelCase too) are replaced whole.
safe_payload = redact_obj(payload)
```

`find_secrets(text)` lists secret-like values with their positions, for checks
that must refuse to ship a file (such as `questionme bundle`). Redaction leans
toward removing too much: a log line that loses a harmless value is better
than one that leaks a key. Token counts (`input_tokens`, `max_tokens`) are
kept so cost logs stay useful.
