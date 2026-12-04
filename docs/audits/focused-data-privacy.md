# Focused audit: connectors, data and privacy (2026-12-04)

One of five focused audits MiniMe asked for before the first real run on their Mac ("they
can each run the audit twice"). This one covers only connectors and data: the Mingstreet MCP
connector and its sign-in, the keyless free data sources, the read-only guarantees, data
freshness, the replay harness, and security and privacy (secrets and the keychain, gitleaks,
the fences around untrusted data, the sandbox, and nothing private in the public repo or its
history). Scope: `TheMiniMingg/QuestionMe` and the private `TheMiniMingg/questionme-mingstreet`.
Sweeps [1](sweep-1.md) to [4](sweep-4.md) were read first and are not re-reported.

Pass 1 first, then pass 2: an independent re-audit from other angles that also checked the
pass 1 fixes.

Method: code reading, probes against fakes (httpx `MockTransport`, an in-process OAuth
server, a dictionary in place of the keychain), and the official endpoints and limits
checked on the web. No keys were used. The cloud container reaches none of the government
data hosts, so no live read was possible; the first live check is the first run on the Mac.

Baseline: main at `d357010`, rebased onto `30a3e6e` before merge. ruff, ruff format and
pyright clean. After the pass 1 fixes: 4587 tests passed and 3 skipped (macOS only) on Linux.

## Pass 1: fixed

Severity is the impact on a user before the fix.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | High | Mingstreet sign-in | The sign-in was saved under the server's name only (`oauth:mingstreet:tokens`), not its address. Changing the address (`questionme setup --mingstreet-url`, the address found in `claude mcp list`, or an edit to settings) kept the saved sign-in, and the next read sent the Mingstreet bearer token to the new host. Reproduced with a fake: a read of `https://other-host.example/mcp` carried `Bearer access-1`. Address detection takes the first `claude mcp list` line that contains "mingstreet", so a second server with that word in its name was enough. | Tokens and the client registration are saved with the address they belong to, and ones saved for another address read as signed out (scheme, host, port, path and query compared; host case and a trailing slash ignored). Sign-ins saved before this carry no address: they are used only on the site the sign-in itself named (`resource` in the details found at sign-in, when the server published one; the same host or a subdomain), and the next refresh saves the address. Setup forgets the sign-in when the address changes, and `sign_in` drops a sign-in kept for another address before starting. Detection prefers a server named exactly Mingstreet. |
| 2 | High | Data freshness | The review kept only the first 1,500 characters of a fetched item as its evidence excerpt, and that excerpt is all the model and the numbers gate see. The free data sources write their newest values into their own excerpt (FRED's last five observations, EDGAR's latest facts), but the review replaced it with the start of the content, which for a series is metadata and its oldest rows. A ten-year yield read as of today showed the model January 2025 values, and a question quoting the latest value could fail the numbers check. | `evidence_excerpt` leads with the connector's own excerpt when it chose one, then the start of the content, within the same 1,500 characters (no change when the content already starts with the excerpt, as files and MCP reads do). The evidence record also states each source's `data_as_of`, so stale data reads as stale. |
| 3 | Low | Free data (FRED) | FRED's keyless CSV, the default route, has refused some series since about May 2026 (HTTP 403, whatever the user agent) and answered others with a 200 maintenance page (sources below). QuestionMe said "HTTP 403" with no cause or fix. | A 401 or 403 says FRED refused the keyless download and that a free key moves reads to the API (`questionme setup --more-keys`). A web page instead of CSV says the series is missing or FRED is down or refusing, with the same fix. `docs/calc.md` and `docs/free-data.md` say so. |
| 4 | Low | Privacy | Setup fills the SEC EDGAR contact from git's name and email, and both go to the SEC in the User-Agent of every EDGAR request, without the user being told. | Setup says the contact came from git, that the SEC receives it with every lookup, and how to change it. `docs/free-data.md` says the same. |
| 5 | Low | Mingstreet sign-in | A refused sign-in printed the `error` text from the callback request as received. Anything that can reach the local callback port could put terminal control characters in front of the user. | Only printable characters are shown, at most 200. |
| 6 | Low | Read-only access | Token, password and key files under plain names were readable inside an allowed folder by the files, git and GitHub connectors: `token.json`, `.pgpass`, `.htpasswd`, `.boto`, kubeconfig, Terraform state and variables, `.ovpn`, `.p8`, `.ppk`. | Added to the secret names every connector refuses (and git diffs exclude). |
| 7 | Info | Public repo | `docs/audits/sweep-1.md` named Mingstreet's third-party code repository twice. | Replaced with "Mingstreet's code repository". Git history keeps the old text; see "Needs MiniMe". |

Tests: `tests/connectors/test_oauth.py` (address binding, old sign-ins, client registration,
callback text), `tests/review/test_focused_data_privacy.py` (a 400-row FRED series shows its
latest values; no repeat when content starts with its excerpt),
`tests/connectors/free_data/test_keyless.py` (FRED 403 and maintenance page),
`tests/interfaces/cli/test_setup_and_data.py` (SEC contact notice, sign-in dropped on a new
address), `tests/connectors/test_files.py` (the new secret names).

### Audit of the fixes

Read back after the PR was opened, with these corrections before merge:

- The fallback for sign-ins saved before addresses were kept first compared exact hosts. If
  Mingstreet's resource metadata names a subdomain of the MCP address (or the reverse), a
  sign-in made before this fix would have read as signed out and scheduled reads would have
  stopped until the next `questionme setup`. It now accepts the same site (same host, or
  one a subdomain of the other) and still refuses an unrelated host, including look-alikes
  such as `mingstreet.app.evil.example`. Mingstreet's metadata could not be read from the
  cloud, so this was chosen to be safe either way.
- `claude mcp list` detection still took the first line mentioning "mingstreet". It now
  prefers a server named exactly Mingstreet (with or without the `claude.ai` prefix), then
  one with the word in its name, then in its address.
- Checked that replay cannot leak through the new excerpt: replay rebuilds every item it
  serves from the filtered data, so the excerpt is never the live connector's.

## Pass 1: checked and sound

- **Read-only.** The MCP client refuses write-like tool names and anything the server marks
  destructive, and calls only allowlisted tools. Mingstreet's read allowlist and its
  argument names match the live tool schemas (`list_features` and the tool list, read
  through the Mingstreet connector on 2026-12-04). Every free data connector goes through
  one GET-only client with a host allowlist.
- **OAuth.** Tokens live in the keychain (service `questionme`), never in settings or logs;
  the SDK checks the `state` value with a constant-time compare; the callback listens on
  127.0.0.1 only; background reads never open a browser.
- **Secrets.** Keys are read from the keychain or the environment, scrubbed from errors and
  httpx's request log, and never written to settings (`known_secrets` check on save).
- **Untrusted data.** Every fetched text and record reaches the model inside
  `<untrusted_data>`, and the fence cannot be closed from inside (joiners and look-alike
  tags are stripped first, sweep 2).
- **Sandbox.** macOS: `sandbox-exec` with deny-by-default and no network; Linux: `unshare`
  with no network, `setpriv` with no capabilities, home and secrets hidden; both with a
  minimal environment.
- **Replay.** The recorded 2026-11-24 reads pass the leak scan; the private replay check
  passes; bare dates are New York days (sweep 3).
- **gitleaks.** CI scans every PR's commits and pushes to main. A scan of every ref of the
  private repo is clean. The data-file guard passes on every public branch.
- **Endpoints, checked on the web 2026-12-04.** SEC EDGAR allows 10 requests a second and
  asks for a contact in the User-Agent; QuestionMe sends 8 a second with the contact
  ([SEC](https://www.sec.gov/os/accessing-edgar-data)). Treasury's yield-curve XML feed URL
  is unchanged; its last format change (February 2025) added the 1.5-month tenor, which the
  connector keeps as a field like any other
  ([feed](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed),
  [notice](https://home.treasury.gov/developer-notice-xml-changes)). FINRA's bi-monthly
  short interest files keep the `cdn.finra.org/equity/otcmarket/biweekly/shrtYYYYMMDD.csv`
  pattern and now cover exchange-listed stocks too
  ([FINRA](https://www.finra.org/finra-data/browse-catalog/equity-short-interest/files)).
  FRED's keyless CSV: [quantmod #453](https://github.com/joshuaulrich/quantmod/issues/453)
  (403 for DTB3 from about 2026-05-30, a browser user agent does not help),
  [macropulse #1](https://github.com/thomthomthomas/macropulse/pull/1) (a 200 "Site
  Maintenance" page, 2026-10-22), and a
  [2026-11-27 post](https://alexanderhubbert.com/posts/download-fred-data-python/) reading
  four series keylessly. So it works for many series, not all.

## Pass 1: logged, not changed

- The MCP client keeps a failed tool call's error text out of the review (a W4 design
  choice against injection), so the review cannot see why a read failed.
- `SecretStore.lookup` reads any environment variable or keychain item that settings name.
  Settings are the user's own file, so this is by design, but a shared settings file could
  name an unrelated secret to send as a header.
- The OAuth callback takes the first request that reaches it. Another local program could
  end a sign-in early (the `state` check still refuses its code), so the worst case is a
  retry.
- The macOS strict sandbox profile allows reading system settings (`sysctl-read`, which
  includes the host name). No network, so nothing can leave.
- `as_of` means different things across sources: keyless FRED gives the read time, the API
  gives FRED's last update, EDGAR the latest filing. The new `data_as_of` shows each source's
  own meaning.
- Rate limits are per process, so two QuestionMe processes at once (a scheduled run while a
  manual review runs) can together pass FRED's 120 a minute. Retries cover a short burst.
- Replay: `moment()` reads a bare day as 23:59:59 UTC, and two forwarded keys (`by`, `exp`)
  are generic names. No current case is affected (private notes have the detail).

## Pass 2: fixed

Pass 2 re-read the pass 1 fixes against the latest main (they hold: the address binding,
the excerpt lead, the FRED messages, the SEC notice and the secret names, each with its
test) and then looked from other angles: what of each read the model actually sees, what
leaves the computer in a review, and two QuestionMe processes running at once. After the pass 2
fixes, on main at `2c580f5`: 4705 tests passed and 3 skipped (macOS only) on Linux.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 8 | High | Data freshness (Mingstreet) | An MCP answer is kept as pretty-printed JSON, and the model (and the numbers gate) sees only its first 1,500 characters. The recorded Mingstreet reads are 3,600 to 9,400 characters, so the model saw the envelope (`schema_version`, `source`, `limitations`...) and the oldest rows only: 6 of 25 price bars, the earliest ones, and none of the latest fear-and-greed readings. Questions about Mingstreet's current state were built on its oldest data. Pass 1's fix did not cover this, because an MCP answer has no connector excerpt of its own. | Structured data is shown as compact JSON, and when it still does not fit, every long list keeps its first and last rows around a count of the rows left out (a series can run either way), with fewer rows kept until it fits. On the recorded reads the model now sees the latest bar (2026-12-03) and the latest fear-and-greed score. A review's first look at its target (framing, 8,000 characters an item) uses the same view, so the largest recorded read no longer loses its latest snapshots there either. Text (files, diffs, pages) is unchanged. |
| 9 | Medium | Privacy | A review sent fetched content to the model provider as it was. A key someone left in a file, a commit or a page (an `sk-...` key in a `settings.py`, say) went to the provider and could appear in a question's code figure. The PR check already redacted its diffs; reviews did not. | Every fetched item is redacted where it enters the review (text, structured data, excerpt and title) with the same credential patterns the PR check uses. Citations keep the original's content hash. |
| 10 | Low | Free data (EDGAR) | The SEC allows 10 requests a second and limits an address that goes over. QuestionMe spaced EDGAR reads at 8 a second per process, and a scheduled run can overlap a review started by hand, so two together could reach 16. | 4 a second by default, so two processes together stay under 10. A review makes few EDGAR reads, so it is no slower in practice. |
| 11 | Medium | Privacy (source policies) | What a review carries in from earlier reviews (questions the user already answered, their answers and notes, questions they marked !, and the hypotheses and evidence a resumed review picks up) went into prompts with only the new review's own sources named. A `never` or `local_only` policy on a source that only an earlier review read (a policy added later, or a different model now) was never checked for that content, so text built from a private journal could still reach a cloud model. The review-loop audit thread spotted this. | Memory now checks each carried item against the user's source policies, using the sources of its evidence and claims (an answer also counts the question it quotes). An item a policy keeps from this model is left out, and the review's memory report counts it. What is carried is named with the review's sources, so the model layer checks it on every call as well. Shape counts of valued questions still include them, without their text. |

## Pass 2: logged, not changed

- Sign-in refresh across processes: each MCP session reloads the token from the keychain,
  so a refresh by one QuestionMe process is picked up by the next session of another. Two
  processes refreshing in the same moment could both spend one refresh token; if Mingstreet
  rotates refresh tokens strictly, the slower one's run fails once and asks for `questionme
  setup`. Rare (it needs both to start a session within the same second after expiry).
- A Mingstreet connection that uses a header key instead of a sign-in keeps sending that key
  when you change its address with `--mingstreet-url`. That only happens when you name the
  new address yourself.
- The macOS strict sandbox (model-written code) denies by default and imports Apple's
  `bsd.sb`. The Python-level guards already block `ctypes` and `os`, so the keychain is
  out of reach, but a probe on the Mac that the sandbox cannot reach the keychain service
  would confirm the OS layer alone holds too (it cannot run in the cloud).

- The excerpt is 1,500 characters (a review loop setting, a cost trade-off). One Mingstreet
  trade record is 2,000 to 3,600 characters even as compact JSON, so for such reads the
  model sees the envelope and the first part of the record. Told the review loop audit.
- Source policies govern what is sent to models during a review. QuestionMe's own MCP
  server shows your questions to the app you connect it to (Claude Desktop or Claude Code,
  a model in the cloud). With a cloud review model this changes nothing, since a
  `local_only` source is never read. Only with a model on your computer *and* a
  `local_only` source can a question quote that source and then be shown to the connected
  app. Written in the models guide; whether the MCP server should hide such questions is
  listed under Needs MiniMe.

## Needs MiniMe

- **Git history.** The public history still has the third-party repository's name in
  sweep 1's log, and three merged branches (`ws14-free-data`, `ws10-schedules`,
  `ws14-watch`) hold pre-squash commits with four fake, key-shaped test values that
  gitleaks flags on a full-history scan (main's history is clean). Deleting the merged
  branches removes the second; rewriting history for the first is optional and is your
  call.
- **FRED key.** Optional, but if FRED reads fail on the first run, a free key fixes them.
- **Local-only sources and the MCP server.** Only matters if you later review with a model
  on your computer and mark a source `local_only`: should QuestionMe's MCP server then hide
  questions built from that source from the connected Claude app, and point to `questionme
  open` instead? Suggested: yes, if you ever set that up.
