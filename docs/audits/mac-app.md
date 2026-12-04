# Mac app audit (3 rounds)

The user asked on 2026-12-04 for QuestionMe as a Mac app ("an actual app on my mac", with
every setting inside it), then for 3 audits of the app and the README updated with both
installs. The app is in `macos/`, its guide in [docs/mac-app.md](../mac-app.md), and the
report it reads is `questionme app-state` (`src/questionme/interfaces/cli/commands/app_state.py`).

What each round looked at: every Swift file, the build script, the workflow, the app-state
report, the docs, and what CI showed (the self-test that installs QuestionMe through the
app, and the screenshots of every window in English and Chinese).

## Round 1

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | `Commands` and `WebView` clashed with SwiftUI's own names: the app did not compile. | High | Renamed to `CLI` and `PageWebView`. |
| 2 | `0.3.0.dev1` did not parse as a version (the dot before `dev` was kept). | Low | The trailing dot belongs to the suffix. |
| 3 | When `app-state` failed for any reason other than unreadable settings (a locked database, a bug), it printed a traceback; the app took that for a QuestionMe from before the app and installed over it, possibly an older version. | High | `app-state` always answers in JSON with its version and the error. |
| 4 | A QuestionMe newer than the app (updated in Terminal) whose report the app cannot read would be reinstalled at the app's older version. | High | A newer schema, or a newer `--version` that did not answer, asks for a newer app and installs nothing. |
| 5 | The first setup left the Mingstreet step to setup's default, which on 0.2.0 prints "Mingstreet: not connected" to everyone. | High | The app passes `--no-mingstreet` unless Mingstreet is offered (connected, or the private add-on installed). Setup's own gating comes with #114. |
| 6 | The private version could see that Mingstreet needed a sign-in, but signing in needed Terminal. | Medium | Connect and Sign in buttons; a hidden `questionme app-sign-in` opens the browser sign-in. |
| 7 | The PATH came from a login shell only, which skips `~/.zshrc`, where nvm (and so `claude`) usually is. | Medium | The shell is started as Terminal starts it (`-i -l`), still with a 4 s limit. |
| 8 | Install and setup log lines were appended by separate tasks (order not promised) and never trimmed. | Low | One ordered queue, the last 400 lines kept. |
| 9 | After setup, "The exams are already passed" showed whenever the exams had not started, even when starting them failed. | Low | Shown only when no exam questions are left. |
| 10 | Run straight from the disk image, the app works but cannot open at login or be updated in place. | Low | The welcome step says to drag it into Applications first. |
| 11 | The self-test did not check the version banner, Mingstreet staying out of setup, or the sign-in command. | Medium | Added. |
| 12 | `CFBundleVersion` was the commit count, always 1 in CI (it clones one commit). | Low | It is the release number. |

CI after round 1: `swift test` passed (20 tests), the universal app built (`x86_64 arm64`),
the disk image held the app and the Applications link, and the self-test installed
QuestionMe through the bundled install.sh, set it up in Chinese with the test model, and
then stopped where it should: setup's health check still listed Mingstreet for everyone.
That was #114's fix (Mingstreet only for its owner), merged the same evening; this branch
was rebased on it and `app-state` now reads `mingstreet.offered()` directly.

## Round 2

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | The app's Chinese said 提供商 for provider and 读入/写出 for input and output tokens; the command line (and the doctor output shown in the app) says 服务商 and 输入/输出. | Medium | Same words as the command line; the string test now fails on 提供商, on 读入/写出 in price text, and on any "review" without 评审. |
| 2 | A few Chinese lines read stiffly ("这份应用不完整", "{version} 版已发布", "在后台工作"); the README's Chinese install repeated one sentence. | Low | Reworded; the scheduler line names 调度程序 so it matches doctor. |
| 3 | Nothing stopped two exam runs at once. Reopening the app re-enabled "Take them now" while a run from setup, Terminal or the app before was still going: every exam taken and paid twice. | High | `questionme exams run` holds a lock in the data folder and says when a run is already going; `app-state` reports `exams_running`, and the app shows it and disables the button. |
| 4 | CI: the self-test's questions page took more than 30 s to print its link on a new Mac runner (first start of every library, with no compiled bytecode), and the app's own window would wait as long. | Medium | install.sh installs with `--compile-bytecode` (Terminal installs too); the app starts the page as soon as QuestionMe answers, so the first start happens during setup; the self-test waits up to 180 s and logs how long it took. |
| 5 | The Health tab shows doctor's fixes as Terminal commands with no hint that the app has buttons for them. | Low | A line under it says which tab does each. |
| 6 | `app-state --full`'s help and `app-sign-in`'s help named Mingstreet, reachable with `--help`. | Low | Worded without it. |
| 7 | The questions window handed every link that left the page to macOS to open. A browser refuses `file:` links from the page and asks before opening other apps; the app opened them, so a link to a file in a reviewed repository (a `.command` script, say) would have run it. | High | Only web pages, mail and the two editor links open; a local file is shown in the Finder, never opened; anything else is ignored (`ExternalLink`, with tests). |

## Round 3

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | With bytecode compiled at install, the page still took 35.8 s to print its link in CI: Python's HTTP server looks up the host's full name when it binds (`socket.getfqdn`), which can wait on the network. The same wait hit `questionme open` and `questionme web` in Terminal. | High | The page's server skips the lookup (it never used the name); a test fails if it is called. |
| 2 | The screenshots had no Health tab or failure screen, so neither had been looked at in Chinese. | Low | Both are drawn now, with sample doctor output in each language. |
| 3 | The Settings window kept the title of the language the app started in. | Low | The title follows a language change. |
| 4 | Settings, Model named the model in use by QuestionMe's internal provider id (`openai_compatible / deepseek-flash`). | Low | By the service: "DeepSeek · deepseek-flash", or the address's host for another service. |
| 5 | The guide described the windows without showing any. | Low | docs/mac-app.md shows setup, Costs and Background; the Chinese README section shows the Chinese setup step. |

Every screen was read in both languages (34 pictures, 3 of them dark): setup steps 1 to 4,
installing, the failure screen, each Settings tab, the status line and the menu. The text
fits in both languages, the Chinese uses the command line's words, and dark mode is
readable. In CI the page now prints its link 0.8 s after starting (it was 35.8 s), and the
self-test passes from install to the questions page.

A temporary workflow step printed the pictures into the CI log for this audit (artifact
downloads are blocked here); it was removed before merging.
