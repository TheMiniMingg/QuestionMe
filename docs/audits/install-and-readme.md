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

## Round 2: the README

[#89](https://github.com/TheMiniMingg/QuestionMe/pull/89), on `main`.

### Checked and working

- The install line and the key points are still at the very top, and the example questions
  name nothing Mingstreet-related.
- Every number in the two Chinese example questions is computed from the example projects
  by the same test that checks the English ones, so they cannot drift from the data.
- The README renders cleanly with a CommonMark and tables renderer, the Chinese section
  included, and its `#简体中文` anchor works.

### Fixed

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium | README | There was no Chinese explanation for people who scroll past the English. | A Simplified Chinese section after the English: what QuestionMe is, installing (with `--language zh-CN`, and a proxy or PyPI mirror when downloads are slow), setup, choosing a model, the examples, using it on your own work, answering, two example questions, the Chinese interface, costs, exams, trade reading, data and privacy, and status. A link at the top points to it. |
| 2 | Low | README | The key points left out the spend caps, `pause` and the Chinese interface. | A "Spending you control" point, and the language in "Use it where you work". |
| 3 | Low | README | The Layout left out seven packages. | It lists every package. |

## Round 3: updating, removing and finding your way back

Walked as a user who has used QuestionMe for a while: an update over a private plan source,
`show` with the number from `questionme questions`, doctor before and after an update, and
removing it.

### Checked and working

- `questionme doctor --online` against the real GitHub releases page reads the latest
  release (v0.1.2 today) and compares it with the installed one.
- `questionme uninstall` in a new home folder with the scheduler, a backup job and both
  Claude entries in place removes all four, keeps the data folder and the keychain items,
  and says so.

### Fixed

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium | Installer | Updating with the one-line install, as the README says, rebuilt QuestionMe's environment and removed every package added to it from a folder, such as a private plan source, checks or jobs. Nothing said so until the next `doctor`. | The installer notes those packages before it installs and adds each back afterwards (editable ones stay editable), saying which. CI installs an add-on, updates, and checks it is still there. |
| 2 | Medium | Removing | Removing QuestionMe took five manual steps; missing one left a launchd or systemd job, or a Claude entry, pointing at a command that is gone. | `questionme uninstall` removes the scheduler, the backup job and both Claude entries, asks first, keeps the data and keys, and ends with the command that removes QuestionMe itself. [install.md](../install.md) and [costs.md](../costs.md) use it. |
| 3 | Low | Show | `questionme show` took only a question id, while `questions` lists numbers and `respond 2 up` takes them. `show 2` said there was no such question. | `show` takes the number, the id or a unique part of it, like `respond`. |
| 4 | Low | Doctor | Doctor did not say which version was installed or where from, so "a command in the README is missing" had no first clue. | Its first line is the version and source; with `--online` it also says when a newer release is out and how to update. |

## Round 4: the README and guides against the code

### Checked and working

- After rounds 1 to 3, all 215 `questionme` commands in the README and the guides name
  commands and flags that exist, and every link and anchor resolves.
- The README's quick start, walked from this branch in a new home folder: the one-line
  install, `setup --yes --provider mock`, `examples copy`, the review command it prints,
  `questions`, `respond`, `examples answers` and `uninstall`. With the mock model no exam
  is passed, so the review asks nothing and says why, as the README warns.
- The README's numbers match the code: 31 packs, 3 to 5 questions in a quick review, up to 5
  in the digest, change triggers every 15 minutes, the deep review on Saturdays, the page
  stopping after 30 idle minutes, the cap defaults ($50, $2, $2, $1) and the default model.

### Fixed

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium | README | The DeepSeek example set `deepseek-v4-pro` at $0.50 in and $2 out per million tokens. Its price is $1.32 and $3.96 at peak (DeepSeek's pricing page, 2026-12-04), so someone copying the line would have their spend counted at less than half of what it is, and the caps would let through 2 to 2.6 times what they say. | The example uses the peak price and says when it was read, in English and Chinese. |
| 2 | Low | README | The Chinese section still said `show <问题 id>` and did not mention `questionme uninstall`, `doctor --online` or answering by list number. | It does now. |
| 3 | Low | Install guide | Help for slow or failing downloads (a proxy, a PyPI mirror) was only in the Chinese section. | [install.md](../install.md) has it too. |
| 4 | Low | Uninstall | With no Claude desktop app, `uninstall` said "QuestionMe was not added" where setup and doctor say "not installed here". | It says "not installed here". |
| 5 | Low | Respond | After `questionme questions` printed "No questions.", `respond 1 up` said to run `questionme questions` first, which had just been done. | It says the last list was empty, or how many it had. |
| 6 | Low | CI | Round 2's PR failed lint: its Chinese example numbers use full-width punctuation. | The example tests may hold Chinese punctuation, like the other Chinese tests. |

## Round 5: the final sweep

Run after the other five audits had merged their last rounds (25 pull requests since round
1), on `main` with rounds 1 to 4 on top.

### Checked and working

- The first run in Chinese, from the one-line install with `--yes --language zh-CN` and no
  terminal through setup, `doctor --online`, `questions`, `respond`, `show` and
  `uninstall`: every line is in Chinese apart from commands, paths and the click library's
  `Invalid value:` prefix.
- The same first run in English, then the README's quick start on the final tree.
- All 255 `questionme` commands in the README and the guides exist with the flags they
  name, and every link and anchor resolves.
- The full suite, ruff, ruff format and pyright pass.

### Fixed

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium | README | The README said nothing about what the other audits added today, including the answer to "take me to the line this question is about": every question's "where to look" (file and line, page, data series), the context page on the local web page and the editor link. Nor did it mention the preview before a review, review scope, turning packs or checks off, packs of your own, replaying one of your own reviews, `questionme delete` or the Claude Code hook. | All of these are in the English and the Chinese sections, each with its command. |
| 2 | Low | Setup | With no Claude app installed, setup's step line gave only a `claude mcp add` command (which needs Claude Code) while doctor said to use the command line or `questionme open`. | Setup says the same as doctor, and keeps the `claude mcp add` line for a Claude Code that setup cannot find. |
| 3 | Low | Release | The version was still 0.1.2, the same as the release the one-line install gives, which predates everything since #42. | Version 0.2.0, and the pinned install lines name `v0.2.0`, which is published from `main` once this merges (MiniMe's choice on 2026-12-04). |
| 4 | Low | Release | The release went out with the tag `0.2.0`, without the `v` of `v0.1.2`. The pinned install lines named `v0.2.0`, which does not exist, doctor's newer-release check read only `v` tags, and the PyPI workflow wanted the `v`. | The pins name `0.2.0`; doctor and the workflow take either form. The one-line install already picked `0.2.0` (checked in a new home folder). |
