# Mac app audits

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

## The one-window redesign (0.4.0): 2 rounds

After using 0.3.0 the user asked for one window with a running light, a way to point
QuestionMe at their work, every setting in one place, easy model switching, and working
notifications, then for 2 audit rounds before merging. They also found that switching the
language to Chinese and back left the top of the window in Chinese for up to a minute.
Each round read the Swift sources, the `app-state`/`app-settings` commands, the docs, and
what the macOS CI showed (unit tests, the self-test that installs QuestionMe through the
app, and the pictures of every screen).

### Round 1

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | The Settings page crashed as soon as it was drawn: the Thresholds group's header and its one setting had the same id ("thresholds"), and two views with one id in a macOS form crash it ("Index 0 out of bounds"). Found by drawing each part of the page in its own process. | High | Headers get ids of their own (`PartHeader.anchor`). The pictures of the window and of the whole Settings page fail CI if it comes back. |
| 2 | `Decimal.init(string:)` passed as a function: the app did not compile. | High | A closure. |
| 3 | Setup's exams switch was on by default, so one click on Continue started a paid run, against the rule that exams are a one-time cost you agree to. | High | Off unless you turn it on; it shows how many questions and about what they cost, and is hidden when none are left. |
| 4 | Switching the language left words in the old one (the status strip, Settings' list, the page) until the next minute's refresh. | High | A change redraws every view at once, reads Settings' list again in the new language, reloads the page, and the app re-reads the report when it comes to the front. Tests: every app string English → Chinese → English, a drawn window compared before and after the round trip, and the page's words both ways. |
| 5 | With terminal-notifier installed but hanging or not allowed (as on the CI Mac), the test notification failed after 15 s and background notices were lost the same way. | High | The Mac notifier waits 5 s for terminal-notifier, then falls back to macOS's own notifications, and says which way the notice went. |
| 6 | Typing in a record's fields (an MCP server, a trade source) lost what was typed when another field changed. | High | The sheet keeps what you type until Save. |
| 7 | After the exams ended, the light kept saying "Taking its exams" (and refreshing every 10 s) until the app was reopened. | Medium | The report's lock decides; a run this app just started counts for a minute. |
| 8 | Background work that was turned on but never ran showed yellow "Starting" forever. | Medium | The report says when it was turned on; after 20 minutes without a check the light is red with Restart. |
| 9 | Optional keys (FRED, BLS, BEA, FINRA, a GitHub token, keys an MCP server or trade source names) could only be stored in Terminal. | Medium | Settings, Keys and tokens: each says where its key is; a pasted key goes to the keychain on standard input and is never shown again. |
| 10 | Only the first 200 of the 242 thresholds were listed. | Medium | All of them, searchable, 60 at a time with "Show more". |
| 11 | Watching something while background work is off did nothing, without saying so. | Medium | The Add window says so, and Watching has a Start button. |
| 12 | Return in a field saved twice. | Low | One save. |
| 13 | The model list estimated exam costs one way, setup and Settings another. | Low | One estimate (`exam_estimate`) everywhere. |
| 14 | A job an add-on brings showed its internal name. | Low | Shown as readable words. |
| 15 | Settings' text fields had no border, so the examples in them (`node_modules/*`, `owner/repo`, `2026-12-24`, `GITHUB_TOKEN`, an EDGAR name and email) read as saved values. | Medium | Every field in a form has a border, so an example looks like one. |
| 16 | Model and key showed the API key twice, and said "Stored in your keychain" for a key that comes from an environment variable. | Low | One field, which names the environment variable when that is where the key comes from. |
| 17 | The pictures of the window showed a blank sidebar (a split view's sidebar is glass, which a picture leaves out), so the language round trip never looked at the sidebar, where the user saw words stay in Chinese. | Medium | Pictures lay the sidebar beside the rest; the round trip now covers it. |

CI after round 1: 40 unit tests, the self-test, every screen in both languages, and both
language round trips (the window and Settings: English again differs from the first
picture by 0.000%, Chinese by about 7%) pass.

### Round 2: the user's six points, each tested

| # | The user asked | How it was tested | Result |
| --- | --- | --- | --- |
| 1 | Settings holds ALL settings | A test walks every field of both settings files and fails if one is neither on the Settings page nor named where the app covers it elsewhere; the self-test reads every group; the whole page was drawn in both languages and read (65 settings in 12 groups after the app's own parts, 9 buttons, 242 thresholds, 6 keys). Nothing is behind an overflow menu: the index at the top links every part. | Pass |
| 2 | Point it at a repo or folder and review it from the app | The self-test adds a folder through the app's command, watches it, starts a review with a focus, sees it under Watching, stops watching, and the folder stays listed; tests cover GitHub repositories and web pages landing in the right list. | Pass |
| 3 | Clear on/off status | Unit tests of the light (green, yellow, red and gray, including background work that never started); the self-test turns background work on with the light's Start (not red) and off again (red); a picture of each of its 9 states. | Pass |
| 4 | Easy model switching | The self-test switches the model and back the way Save and test does, and checks the language and limits stay; the dropdown lists known models with their prices and exam cost. | Pass |
| 5 | Notifications fire when on, silent when off | Off: nothing reaches the desktop (test and self-test). On: the self-test sends one on the CI Mac (through the fallback, since its terminal-notifier hangs). Quiet hours hold notices (test). | Pass |
| 6 | Everything works | 9,413 Python tests, 40 Swift unit tests, the self-test from install to the questions page, every screen drawn in both languages, the language round trips. | Pass |

Round 2 findings:

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | A hanging terminal-notifier still cost 15 s per notice batch before the fallback. | Low | 5 s, then macOS's own notifications. |
| 2 | Checked for other id clashes like round 1's crash: the 65 setting keys, 9 buttons and every choice list are unique, and headers can no longer clash with rows. | None | |

On a real Mac the first notification may need permission: macOS lists QuestionMe's notices
under Script Editor (or terminal-notifier) in System Settings, Notifications. The temporary
workflow step that printed the pictures into the CI log was removed before merging.

## The independent check of 0.4.0 (main 0786b16): fixes and 2 rounds

A read-only check of main after the redesign found 3 High, 9 Medium and 13 Low issues
across the app, the web page, the CLI and MCP server, the installer and the docs. All 25
were fixed in one pull request (exams, their generators and calculations were left alone:
any change there forces a paid retake):

- **H1** A review before any exam passed could only ask about missing context, and nothing
  said so. The review preview, `review --yes`, the empty questions page, Watching and the
  Review something sheet now say it, with what the exams cost once and **Take the exams…**,
  which still asks first. **Review now** asks too (**Review anyway**).
- **H2** The Questions page reloads when new questions arrive or an answer is given in
  Claude or the terminal (never while you type), and the badge follows an answer at once
  (also L10).
- **H3** The README says the download is the 0.3.0 app until 0.4.0 is released.
- **M1** `app-set` takes negative numbers. **M2** Reinstall never moves a newer QuestionMe
  back; the app offers **Download** instead. **M3** A failure fixed by a later good run no
  longer keeps the light red for a day. **M4** The README says what a notification click
  does with and without terminal-notifier. **M5** `questionme allow <target>` is public;
  `review`, `watch` and MCP `review_target` name it when a target is not allowed (also
  L12: it refuses missing folders and host names without a dot). **M6** A watched row has
  **Options…** (changes, Saturdays, how often). **M7** `questionme exams stop` and **Stop
  the exams** on the light and in Settings. **M8** The page's **Problems and learning** logs
  problems, links them, and approves or rejects the learning report's proposals. **M9** The
  language switches as soon as it is saved; `app-state --full` reads the packs once.
- **Low** The MCP server reports QuestionMe's version; docs name the app's buttons; help
  is grouped (Start here first) without stray breaks; "where to look" prints a path once;
  English check titles are left off the Chinese page, and calculation ids are only a
  tooltip; chart callouts near an edge turn inward; setup's key hint names the Anthropic
  console; the app finds a `questionme` on PATH; the install screen names its step, and the
  failure screen says what happened, in the app's language; the GitHub tab says a private
  repository needs a token.

### Round 1: a fresh read of the whole change

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | `exams stop` reads the run's command line with `ps`, which cuts it at the terminal width: with a long home folder "exams" fell off the end, so a real run was taken for another program and not stopped. | Medium | `ps -ww` (no width limit); the run must name both "questionme" and "exams". A test covers it. |
| 2 | A run stopped part way said "Spent $0.00": its cost was added only when a model's exams all finished. | Low | Added in a `finally`, so the stopped line shows what the calls cost (test). |
| 3 | The install screen went back to "Installing QuestionMe…" after the install finished, on install.sh's setup and PATH notes. | Low | Only install lines name a step; later notes keep "Installed." (unit test). |
| 4 | Settings' "Take the exams?" question lacked the one-time-cost note the other one has. | Low | Same note in both. |

### Round 2: the new screens in both languages, and the new page flows

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | An approved learning change that waits for its exams could only be applied with `questionme learning apply`, so an app-only user could approve it but never apply it. | Medium | The page lists approved changes waiting for their exams, with **Apply the ones whose exams passed**. |
| 2 | Approving on the page with no model set said "Could not save it", though the approval was saved. | Medium | Approving and applying are reported apart: it says it is approved and waits for its exams. |
| 3 | `questionme allow` suggested `questionme review file:/…` (or `github:…`) instead of the target as typed. | Low | It repeats what you typed. |
| 4 | Watch options read "At most: at most one review every 12 hours" (in Chinese too). | Low | The picker is "How often". |
| 5 | Checked by picture: Watching and Review something with the no-exams note (English and Chinese), Watch options, every light including **Stop the exams**, the install screen with a step, and the Chinese failure screen. | None | |

The temporary workflow step that printed the pictures into the CI log was removed before
merging.

## First real use of 0.4.0 (0.4.1): layout, navigation and the first live review

The first day on a real Mac (macOS 26) showed:

- **Settings pushed off the right edge, About out of reach, Watching unable to scroll up,
  text showing through under the title bar.** Once the sidebar was folded away (macOS 26's
  split view offers that, and the button to fold it was never removed), the detail lost its
  safe area: it slid under the title bar and past the right edge. The sidebar is now a fixed
  column (no fold), with a standard toolbar and a hard top edge on macOS 26.
- **No way back to the main screen.** The window has back and forward arrows (and ⌘[ ⌘]),
  which remember every place: Questions, Watching, Settings and each page shown on
  Questions. The page's own swipe-back is off, so there is one history.
- **Empty margins on a wide window.** At 880 points and wider the Questions page shows the
  list beside the picked question, like a mail app.
- **"Last review 12 h ago failed" with no reason.** Rows and the Reviews list say why, and
  the row's line opens the review.
- **The first live review (AMD) stopped at its $2 budget** after 1 of 12 topics: 28 model
  calls, $1.74. It asked to read the target's own name (`mingstreet:position/AMD`) five
  times and failed each time, read the same items again and again, and listed plain
  `edgar`. A target's name now reads its main read, a repeat reuses the copy in hand at no
  cost, an unreadable locator lists the forms that work, and a review that read nothing of
  its target says "Incomplete". A review may run 30 minutes (was 15); the user raised the
  per-review limit to $5 in Settings.

A new CI step, `QuestionMe --window-pictures`, opens the real window (real toolbar, real
sidebar) at 900×600, 1180×820 and 1680×1000, light and dark, on Questions, Watching and
Settings, and fails unless every view sits inside the window's content area below the
toolbar and Settings' index and About are in reach.

### Round 1: a fresh read of the whole change

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | A finished review with an "Incomplete" note looked like a clean "done" on its Watching row and in the Reviews list. | Medium | Both show the note (`app-state` passes it for finished reviews too). |
| 2 | The row's "last review …" link took the line's grey, so it did not look like something to click (seen in the CI pictures). | Low | Link-coloured. |
| 3 | Fetching a target's name with no Mingstreet connector said the name was malformed. | Low | It says no Mingstreet connector is set up. |
| 4 | A listing asked again with another limit (the frame lists 200, a plan 100) read the source again. | Low | A listing that went at least as far, or came back complete, answers it. |
| 5 | Going back to a page while a fresh-content reload was pending could reload the page being left and cancel the new one. | Low | Loading the asked page counts as the reload. |
| 6 | The docs did not say a repeat read is free, that a target's name can be read, or what "Incomplete" means. | Low | `docs/review.md` and `docs/costs.md`. |
| 7 | Exam fingerprints: no exam spec, generator, calculation, `framework.py` or `runner.EXAM_SYSTEM` changed; the shipped-results guard passes. | None | |

### Round 2: the first live review again, end to end, and the pictures

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | With some Mingstreet tools left out of the allowed list, reading or listing a target's name said Mingstreet was not set up. | Low | Listing uses whichever of its reads a connector allows; both errors name the two causes. |
| 2 | The end-to-end review test counted every tool call as charged; a re-read is now free. | None | The test checks the scripted review re-reads and is charged only for real reads. |
| 3 | Checked by picture: Watching at 900×600 (link-coloured last-review lines, the failure reason), Watching in Chinese, Questions in dark mode, Settings at 1680×1000; and the web page at 820 and 1400 points (list beside the picked question, the Reviews list with an "Incomplete" note). | None | |
| 4 | Full Python suite, pyright and ruff pass; exam fingerprints unchanged. | None | |

The temporary workflow step that printed the pictures into the CI log was removed before
merging.

### Added after round 2, at the user's asks: review depth and sorting

The user asked whether a review's depth can be changed and what it does, and whether the
questions can be sorted. Neither could be done in the app. **Review now shows**
(Quick, Standard, Deep, with what each gives) sits above the rows and in **Review
something…**, and the questions page has **Sort:** (most serious first, newest first, by
what it is about, by topic). Checked: the depth reaches `questionme review --depth` (unit
test) and is remembered; every word has Chinese; the sort order is marked, kept in the list's
links and in the forms' way back (`safe_back`), an unknown order falls back to the usual one,
and an unknown `q` is not echoed into the links (tests); pictures of the page sorted by topic
at 1400 points and newest first at 820.

### Round 3 (asked for by the user): the Mac app's code, navigation and layout again

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | A review opened from Watching before the questions page had logged in (just after launch, or while it started again) was dropped: the login went to the home page instead. | Low | The page asked for waits for the login, then opens. |
| 2 | When the page started again (unused for two hours), it came back on the home page, not the one you were on, and back and forward gained a stray step. | Low | It returns to the page you were on; the detour is not recorded. |
| 3 | Checked: back and forward through sections and pages (a page left loaded stays loaded, so going back is instant), ⌘[ and ⌘], the 900×600 minimum window, the depth picker's binding and its use by **Review anyway**, every new word in Chinese. | None | |

### Round 4 (asked for by the user): reviews, the web page, Chinese and the docs

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | A target whose every item was too large to read was told "every read failed or was refused". | Low | "Nothing of the target could be read: every read failed, was refused or was too large" (Chinese too, and in `docs/review.md`). |
| 2 | Switching the page's language or look from a sorted list came back unsorted, with the first question picked. | Low | The buttons come back to the same order and question; **Open questions** stays marked. |
| 3 | Replays of reviews made before 0.4.1 that read one item twice now reuse the first copy, as a new review would; the second copy is only different if the source changed during that review. | None | Accepted: a review now sees one copy of each item. |
| 4 | Checked: a re-read is free and still cited with its first read time, a target's name, narrowed Mingstreet tools, listings across limits, the "Incomplete" note on rows and in the Reviews list, the sort orders and their links, `safe_back` for the new links, the 30-minute limit in `questionme caps`, Chinese for every new string, and that no exam file changed. | None | |

### Added after round 4, at the user's ask: model-written code that guessed a field name

The AMD review's own calculation failed with `KeyError: 'moves'`: the code the model wrote
looked up a field its data does not have. The code tool now says a reference arrives with
the key names the read's outline shows, and a failed lookup (a missing key or item, or a
wrong type) adds to its error whether that key is anywhere in the inputs, the names closest
to it and the outline of what the code was given (keys and list lengths only). The error is
the concern's evidence, so the next plan for it sees the real names. Checked by tests: a
guessed key (`moves` → `move_pct`), data passed by reference (outlined as resolved, not as
the reference), a missing list item, and that other errors and values are left out.

## Follow-up to 0.4.1: README pictures, Webull set up in the app, paper trading keys

Asked by the user after their first Webull sign-in failed with HTTP 401 "Invalid
credentials": enter the keys in the app, explain the 401, add paper trading, and audit it
afterwards. Webull's own pages were read again for the facts it rests on: a paper trading
(sandbox) application is approved by itself in minutes and has no 2FA step, the sandbox and
production are fully isolated (a key works only in its own), and Reset on a paper account
gives every paper account a new id. Webull's MCP server calls its sandbox `uat`.

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | The app's Add sheet turns every on/off field on, so a Webull source added in the app read as paper, while `trades enable` and the docs say live is the default. | High | A record field can say what a new record starts with; **Paper trading keys (Webull)** starts off. |
| 2 | `trades enable NAME --paper` (or `--live`), which the 401 explanation suggests, rebuilt the source: its region, accounts, key names and first-read days went back to defaults, and without `--kind` it became a file source. | Medium | Running `enable` again for a source of the same kind changes only what is passed; the kind defaults to the source's own. |
| 3 | A failed **Sign in to Webull** in the app showed its explanation only behind Details. | Medium | The last lines (the explanation) show under the button. |
| 4 | A paper source with **Accounts to read** stops reading after a sandbox Reset (new account ids). | Low | Docs: leave it empty for a paper source. |
| 5 | The README said `--paper` reads Alpaca's paper account "instead"; Alpaca reads paper by default. | Low | EN and ZH say so, and name the app's switch. |
| 6 | Checked: live sources saved before the option stay live (`webull_paper` is its own field; Alpaca's `paper` was saved true on every source); paper sign-in and reads use Webull's test environment with their own token folder; the same six read tools and zero order limits in both; app keys go to the keychain and are never shown back; one key id per Form (no crash); `trades keys` only in a terminal; Chinese for every new string; no exam file changed. | None | |
