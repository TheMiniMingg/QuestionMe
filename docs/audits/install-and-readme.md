# Audit: download, install, first run and the README (2026-12-04)

One of six audit threads MiniMe asked for after the Chinese trade-reading work (#81): five
rounds over the whole repository, every branch and every addition. This thread covers
downloading and installing (`install.sh`, [install.md](../install.md)), the first run
(`questionme setup`, `doctor`, `open`), updating and removing it, and the README, which
also gains a Simplified Chinese section. The earlier
[setup audit](focused-setup-ux.md) and sweeps [1](sweep-1.md) to [4](sweep-4.md) were read
first and are not re-reported.

Method: everything was walked as a stranger would, in new home folders, with the mock
model and no keys: the one-line install of the latest release, the same install of `main`,
an update from the release to `main` over existing data, interactive setup in a pseudo
terminal (English, and a computer set to Chinese), `--yes` setup without a terminal,
doctor, `open`, and every `questionme` command the README, the guides and the program's own
messages name (each checked against `--help`). Baseline: main at `d9fffc6`; ruff, ruff
format and pyright clean, 7657 passed and 3 skipped (macOS only).

## Round 1

### Checked and working

- The one-line install puts uv's tool folder on PATH, installs with no sudo and no git,
  and says to open a new terminal; installing again over an older copy keeps every review
  and setting (v0.1.2 data opened by `main`).
- 204 command mentions in the README and guides, and 120 in the program's messages, name
  commands and flags that exist, apart from the two below.
- Every relative link and `#anchor` in the README and the guides resolves.
- Interactive setup asks only for the provider and key; on a computer set to Chinese it
  first asks for the language and then speaks Chinese throughout, and so does doctor.
- `questionme open` with no browser prints the link to open, and the page stops when idle.

### Fixed

Severity is the impact on a user before the fix.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium | Setup | When the test call failed (no key, a wrong key, no keychain on Linux), setup still started the exams in the background and reported them as running. All 435 calls failed the same way and every exam read "stopped". | After a failed test call, setup does not start them and says "not started, because the test call failed", with what to run once it is fixed. |
| 2 | Medium | Docs | [costs.md](../costs.md) told people to run `questionme data costs`, which does not exist. | `questionme costs`. The costs audit made the same fix at the same time. |
| 3 | Medium | Trades | When the Webull key was missing, `trades webull-signin` said to run `questionme keys set`, which does not exist (in English and Chinese). | It names `questionme trades enable <name> --kind webull_mcp`, which asks for both and keeps them in the keychain, or environment variables. The roadmap audit's #100 made the same fix at the same time. |
| 4 | Low | Installer | The one-line install with `sh -s -- --yes ...`, where there is no terminal (a script, a container) skipped setup with "no terminal to ask questions in", although `--yes` asks nothing. | With `--yes` or `-y`, setup runs without a terminal. CI runs it that way. |
| 5 | Low | Doctor | With neither Claude Code nor the Claude desktop app installed, doctor warned that QuestionMe is not added to Claude and sent people to `questionme setup`, which cannot add it to an app that is not there. | It says to use the command line or `questionme open`, and to install one of the apps first to use it from Claude. |
| 6 | Low | Docs | The uninstall steps in [install.md](../install.md) left the scheduled backup job (its own launchd or systemd job, pointing at a removed command) in place. | `questionme backup unschedule` is in the list, and the `questionme` lines run before `uv tool uninstall`. |
| 7 | Low | Setup | `setup --help` said the language is asked the first time; it is asked only on a computer set to Chinese. | The help says so. |

### Logged, needs MiniMe

- **The one-line install gives a copy without most of what the README describes.** It
  installs the latest release, v0.1.2 (`b3a9434`), which predates the installer itself and
  the 40 pull requests since (#42 to #81). On it, `settings` (language and display), `trades`,
  `caps`, `pause`, `resume`, `models` and `thresholds` do not exist, and `--version` says
  `0.1.2` for both. A new release from `main` fixes this; the version bump and the pinned
  commands in the README and [install.md](../install.md) follow once it exists.

### Logged, for later rounds

- Running the one-line install again to update (as the README says) rebuilds QuestionMe's
  environment, which removes any plan source installed into it, such as the private
  Mingstreet one. Doctor says so and its `install` puts it back (round 3).
- The README's Layout leaves out `data`, `i18n`, `jobs`, `memory`, `onboarding`, `privacy`
  and `replay` (round 2, with the README update).
