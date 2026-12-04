# Focused audit: setup and the new user's first hour (2026-12-04)

One of five focused audits MiniMe asked for before the first real run on the Mac ("each
running audits on different parts", "they can each run the audit twice"). This one covers
what a new user meets first: the one-line installer, the README read literally,
`questionme setup`, `doctor`, choosing a provider and prices, `exams run`, the scheduler
(launchd first, then Linux), delivery (Mac notifications, the morning digest, Claude and
the MCP server, the terminal, `respond`, the local web page), the example projects and
`examples answers`, the PR check Action, and the private repo's own setup. Full sweeps
[1](sweep-1.md) to [4](sweep-4.md) were read first and are not re-reported.

Method: everything was walked as a stranger would, in fresh home folders, with the mock
model and a fake OpenAI-compatible server on localhost; no keys. macOS was simulated
(launchd with a recording runner, notifications through a fake `terminal-notifier`), and
the local web page was driven in Chromium. Baseline: main at `c35760c` (version 0.1.2 plus
#42 to #48); ruff, ruff format and pyright clean, 4503 passed and 3 skipped (macOS only).

## Pass 1

### Checked and working

- The installer (`install.sh`) installs the latest release (v0.1.2) with uv into a clean
  home and runs setup; `QUESTIONME_VERSION` and `QUESTIONME_NO_SETUP` do what the table says.
- All 100 commands and flags named in the README and the guides exist (checked by running
  each one's `--help`); the exam pack names in the docs match `exams run`.
- Setup asks only for the provider and key when nothing is found, offers the price prompt
  only for a model without a known price, and its second run asks nothing.
- Claude Code registration works with the real `claude` CLI (2.1.336 lists QuestionMe as
  "Connected"). Over MCP, `review_target`, `list_questions`, `show_question`, `respond`
  (the confirm form, accepted and declined) and `cancel_review` all behave as documented.
- The example projects copy, review and `examples answers` list what was planted;
  `respond 1 up` by list number works; the digest file and the notification fallback work.
- `pr-check run --diff` works offline with the mock; the Action's setup-uv pin is a full SHA.
- Anthropic prices in `pricing.py` (Opus 5.5 $4/$20, Sonnet 5.5 $2/$10 per million tokens)
  match the published price list.

### Fixed

Severity is the impact on a user before the fix.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | High | Web page | Every tap on the local web page (Answer, Later, Good question, Dismiss, Accept) was refused with "Not allowed from another site". The page sent `Referrer-Policy: no-referrer`, and under that policy browsers send `Origin: null` with every form POST (Fetch standard), which the page's own Origin check refuses. Reproduced in Chromium. | The page sends `Referrer-Policy: same-origin`: a form on the page carries its own origin, and nothing goes to other sites. `Origin: null` stays refused. Checked again in Chromium (303, saved). |
| 2 | High | Release vs docs | The installer installs the latest release (v0.1.2), but the README links to guides that follow `main`. Adding `priorities` to `settings.json` as `docs/review.md` shows breaks every command on v0.1.2 with pydantic's "Extra inputs are not permitted". | A setting this version does not know is named, with "it may describe a newer version than yours: update QuestionMe (docs/install.md says how), or remove the setting". `docs/install.md` says the guides follow `main` and how to install it. Still open: a release that includes #44 onwards (the tag is MiniMe's to make). |
| 3 | Medium | Reviews | A review only asks about topics whose exam the model has passed. Setup starts the exams in the background, so a first review run soon after (the README's Quick start) asked nothing, and said only "Not inspected: ..." with no reason. The web page's review view showed "Questions (0)" with no coverage at all. | Coverage records which topics were skipped for want of an exam (`not_examined`). The coverage line ends "Skipped until this model passes their exam: ...", the terminal and MCP views add what to run, and the web page shows the coverage line. The README's Quick start says to let the exams finish. The PR comment names the exam reason only for those topics, and lists the rest as "not inspected or not finished" (it gave both reasons for every topic). |
| 4 | Medium | Scheduler | When the agent failed to load, setup showed only the last line of the error. On macOS that line is launchctl's "Try re-running the command as root for richer errors", which is wrong for a per-user agent; the real error was dropped. | The error is kept without that line or systemd's "Created symlink" lines, and followed by a fix: on macOS, check Login Items & Extensions; on Linux, a user session or `loginctl enable-linger` when the bus is missing. |
| 5 | Medium | Doctor | For 20 minutes after a failed load, `doctor` (also the end of setup) said "installed, has not run yet (it runs every 5 minutes)". | Doctor asks launchd (`launchctl print`) or systemd (`systemctl --user is-active`) and says "installed, but launchd has not loaded it, so it does not run", with the fix. |
| 6 | Medium | Setup | With the model key only in the shell's environment, setup said "using the one in your environment variable" and went on. The scheduler and Claude's desktop app start without that environment, so every scheduled review would fail. Doctor warned; setup did not offer anything. Doctor also said "only in the environment" for a key that is in both. | Setup offers to keep a copy in the keychain (default yes); without a terminal it prints the one command that does it. Doctor reports a key in both as fine. |
| 7 | Medium | Tests | The test suite meant to replace `launchctl` and `systemctl` with a fake, but `install()` had bound the real runner as its default when the module loaded, so the fake never applied. Run on a Mac, the setup tests booted out the developer's own scheduler agent and loaded one pointing at a temporary folder. | The runner is looked up at call time; a test checks that tests never reach the real commands. |
| 8 | Medium | Scheduler (Linux) | On a Linux without systemd (WSL 1, many containers), setup ended in a traceback: `systemctl` was not found and the error was not caught. Found in the audit of the fixes. | A missing or hanging program is a failed step with its own fix ("run `questionme schedule tick` every 5 minutes another way, cron for example"); setup carries on. |
| 9 | Low | Doctor | For an OpenAI-compatible API with no key, doctor said "fine if the server needs none" even for a hosted API, where every call fails. | A server that is not on this computer or its network with no key is a failure naming its host; a local one (Ollama, LM Studio, LAN) is fine. |
| 10 | Low | Delivery | Targets were shown by their full locator (`file:/Users/.../backtest-repo`) in notification subtitles, the digest, the web page and the review header. | A short name: the name you gave, else a folder's or file's own name, a site's host and last path part. The review view still carries the full locator. |
| 11 | Low | Terminal | `questionme questions` showed no labels and not which project a question is about, so questions from several projects could not be told apart. The README promises labelled questions. | A label line under each question: categories, topics and "about <project>". Web page cards say "About: <project>". |
| 12 | Low | Delivery | The digest notification's subtitle was cut at 120 characters with no ellipsis. | Cut with an ellipsis like every other notification text. |
| 13 | Low | Docs | `docs/pr-check.md` and `docs/schedule.md` still used workstream names (W8 to W11) and said "a full commit SHA until tags exist" and "The scheduler (W10) will run the import" (it does not). | Reworded to what is true now. |

### Logged, not changed

- The MCP server reports the `mcp` library's version (1.30.0) as its own; FastMCP has no
  public way to set it. Cosmetic.
- macOS behaviour that cannot be checked off a Mac, now on the first-run checklist: the
  "Background Items Added" notice (it may name python3, which is QuestionMe's scheduler),
  the notification permission prompt, a keychain prompt after a uv Python upgrade, and
  privacy prompts if a reviewed folder sits in Documents, Desktop or iCloud Drive.
- Private repo: see below.
