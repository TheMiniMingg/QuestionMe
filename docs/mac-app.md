# The Mac app

QuestionMe.app is QuestionMe without the terminal. It installs QuestionMe for you, walks you
through setup, shows your questions, lets you point QuestionMe at what you are working on,
tells you at a glance whether it is running, and keeps every setting on one Settings page.
It needs macOS 13 (Ventura) or later, on Apple silicon or Intel.

The app and the terminal install are the same QuestionMe: they share one `questionme`
command, one data folder and one set of settings. You can use both, and switch between them
whenever you like.

## Download and install

1. Download [QuestionMe.dmg](https://github.com/TheMiniMingg/QuestionMe/releases/latest/download/QuestionMe.dmg)
   (always the latest release).
2. Open it and drag QuestionMe into the Applications folder.
3. Open QuestionMe from Applications. The first time, macOS stops it (see below).

### Opening it the first time

The app is not signed by Apple yet, so macOS warns that it cannot check it the first time
you open it. You allow it once and macOS remembers:

1. Open QuestionMe. When macOS says it could not verify the app, click **Done** (or
   **OK**). Don't click Move to Trash.
2. Open **System Settings**, then **Privacy & Security**, and scroll down to **Security**.
3. Next to "QuestionMe was blocked to protect your Mac", click **Open Anyway**. The button
   is there for about an hour after step 1.
4. Enter your login password, then click **Open Anyway** again.

On macOS 13 and 14 you can also Control-click QuestionMe in Applications, choose **Open**,
and click **Open** again. Apple explains this in
[Open a Mac app from an unknown developer](https://support.apple.com/guide/mac-help/mh40616/mac).

Once QuestionMe is signed and notarized (see [Signing](#signing-and-notarizing)), the
warning goes away and none of these steps are needed.

## First run

The window shows each step as it happens:

1. **Installing.** The app installs the `questionme` command the same way the one-line
   install does: it installs [uv](https://docs.astral.sh/uv/) if you don't have it, and uv
   fetches Python 3.12 if needed. It needs an internet connection and no password, and it
   puts the command in `~/.local/bin`, where the terminal finds it too. This takes a minute
   or two the first time.
2. **Setup.** Pick your model service and model, paste your key, choose your spending
   limits, and choose what runs in the background. The model list shows each known model's
   price and what its exams would cost; **Another model…** takes any other name. The key
   goes straight into your keychain; it is never written to a file or shown again.

   <img src="images/mac-app/setup-model.png" alt="Setup, step 2: the model service, a list of models with prices, and the API key" width="600">
3. **The window.** Setup ends in the main window, described next.

If QuestionMe was already installed from the terminal, the app skips setup.

## The window

<img src="images/mac-app/window-watching.png" alt="The QuestionMe window: the light and the places in the sidebar, Watching on the right" width="800">

The sidebar is always there. From the top:

- **The light**, which says whether QuestionMe is running (below).
- **Questions** (Command-1): your questions, with how many are waiting.
- **Watching** (Command-2): what QuestionMe looks at, with how many you watch.
- **Settings** (Command-3, or Command-comma): every setting, on one page.
- **Help** (Command-4, or Command-?): the manual, in English and 简体中文 (below).
- **This month's spend** against your monthly limit. Click it to see what the money went to.

The title bar has **back and forward** arrows (Command-[ and Command-]): they go back
through every place you have been, Questions, Watching, Settings, Help and each page you
opened on Questions.

### The light: is QuestionMe running?

| Light | Says | What it means | Its button |
| --- | --- | --- | --- |
| Green | Running · Next check 7:30 PM | Background work is on and checking on its own. | |
| Green | Reviewing pricing-model | A review is at work now; its questions appear under Questions when it ends. | |
| Green | Taking its exams | Your model is answering its exam questions; each topic turns on once its exam passes. | |
| Yellow | Starting | Background work was just turned on; its first check is a few minutes away. | |
| Yellow | Paused | Nothing runs on a schedule until the time shown, or until you resume. | **Resume** |
| Red | Not running | Background work is off: nothing is checked on its own. Reviews you start still run. | **Start** |
| Red | Stopped | Background work is on but has not checked anything for a while. | **Restart** |
| Red | Monthly limit reached | This month's spend reached your limit, so nothing more runs this month. | **Raise the limit** |
| Red | Running, but something failed | Scheduled runs or reviews failed in the last day. | **See what failed** |

Under it, a line says where QuestionMe runs and with which model: "On this Mac, with
claude-opus-5-5". QuestionMe always runs on your own Mac; the model is the only thing it
talks to, besides what you let it read.

<img src="images/mac-app/lights.png" alt="Every way the light can look" width="700">

### Questions

<img src="images/mac-app/window-questions.png" alt="Questions: the list sorted most serious first, and the picked question with its chart beside it" width="800">

The same page as `questionme open`: your questions, their evidence and the places they point
at. In a window about 880 points wide or more, the list stays on the left and the question
you pick opens beside it. **Sort:** puts them most serious first (the usual), newest first,
by what each is about, or by topic. Answer them right there. Links to other sites open in your browser, "open in the
editor" opens VS Code or Cursor at the line, and a link to a file on your Mac shows it in
the Finder (the app never opens a file itself: it may be a script from a repository under
review). The toolbar reloads the page (Command-R) or opens it in your browser. The page
reloads by itself when new questions arrive or you answer one in Claude or the terminal
(never while you are typing an answer), and the badge follows an answer at once. When
nothing is waiting, the page says what is watched and when it is checked next, with a
**Review something** button; before any exam is passed it says why reviews ask little, with
**Take the exams…**. **Problems and learning** at the top of the page logs a problem
QuestionMe should have caught and approves or rejects the monthly learning report's
proposals.

**Export:** each question's first line has **Export this question: Markdown PDF JSON**, the
list has **Export all** (HTML too) in the order shown, and a review's page exports its
questions. The app asks where to save the file (Downloads to start) and shows it in the
Finder; **File › Export Open Questions** (Command-E for Markdown) does the same for every
open question. Markdown is the one to hand to Claude. Exporting calls no model and costs
nothing, and it refuses a folder inside a git repository unless the repository ignores the
file.

### Watching: point QuestionMe at your work

**Review something…** (the button, the toolbar's **+**, or Command-N) asks what to look at:

- **Folder**: pick one on your Mac (a project, a notebook folder, a strategy's code).
- **GitHub**: type `owner/repo` or paste its address.
- **Web page**: type or paste its address.

Then, optionally, what to focus on ("the tax rate", "the new position sizing"). **Keep
watching it** gives it a quick review whenever it changes and a deeper one every Saturday.
**Review it now** starts a review at once; the light turns green with "Reviewing …" while
it runs. Choosing something here is your permission for QuestionMe to read it; it never
changes it.

<img src="images/mac-app/add-sheet.png" alt="Review something: a folder, a GitHub repository or a web page, what to focus on, whether to keep watching it, and how many questions Review now shows" width="480">

Each folder, repository or page then has its own row: its open questions, where it is
(click to show it in the Finder or open it in your browser), when it was last reviewed and
what that found, **Review now**, and **Watch** or **Stop watching**. A review you start
costs at most your limit per review. A watched row also has **Options…**: whether a change
starts a quick review, whether it is in the Saturday review, and at most how often its
changes start one (`questionme watch --no-changes`, `--no-weekly`, `--min-hours`).

**Review now shows** (above the rows, and in **Review something…**) picks how many questions
a review you start shows: **Quick** up to 5, the most important; **Standard** up to 8 (the
usual); **Deep** up to 30, grouped by topic (`questionme review --depth`). Every depth looks
just as hard and costs the same; it only sets how many of the questions it found you see.
The app remembers the choice. Watched targets keep their own: quick when they change, deep
on Saturdays. The row's last-review line opens that review; a failed one, or one that
finished but could not do everything, says why under it.

Until your model has passed some topic's exam, a review can only ask about context it is
missing. Watching and **Review something…** then say so, with what the exams cost once, and
**Take the exams…** asks before starting them. **Review now** asks too, with **Review
anyway**. The exams run in the background; the light says "Taking its exams" with **Stop
the exams** (`questionme exams stop`), and exams that finished keep their results.

**Scan…** (beside **Review something…**) lists everything QuestionMe can see, so you tick
what to watch instead of adding things one at a time (`questionme scan`):

- **Folders**: each folder you allowed, and the project folders inside it (two levels down,
  a folder with `.git`, a README or a project file such as `pyproject.toml`);
- **Git repositories on this Mac** you allowed;
- **GitHub repositories** you allowed and, once a GitHub token is stored, the others it can
  read, marked "not allowed yet: watching it lets QuestionMe read it";
- **Websites** you allowed, and pages reviewed before;
- **Connected tool servers**, one row each;
- **Trades**, when trade reading is on: for information only, since every new trade is
  already checked against your plans without a model.

Each row says whether it is watched already (no tick box), was reviewed before, or is new,
and about what one review of it costs: from its own past reviews when it has some, else from
your recent reviews or a review's typical use at your model's price, never above your limit
for a scheduled review. As you tick, the button says how many, and the line beside it adds up
about what their Saturday reviews cost a month, with a warning in orange when they would
make more Saturday reviews than your scheduled reviews per day allow (the rest are skipped
that week) or pass what is left of your monthly limit (both in Settings › Spending). **Watch** lets QuestionMe read each pick if
it could not (as **Review something…** does) and watches it. Change reviews start after a
pick's first review: the Saturday one, or **Review now** on its row. **Only this Mac** asks no
website or service. Scanning makes no model call and changes nothing.

<img src="images/mac-app/scan-sheet.png" alt="Scan: folders and GitHub repositories, each new, reviewed before or watched with about what a review costs, two ticked, and what they cost a month" width="560">

Below the list, **Runs on its own** lists the background jobs that would do something, with
when each runs next. **Change what runs, and when** opens their settings.

## Settings

<img src="images/mac-app/window-settings.png" alt="Settings: one page with an index at the top" width="800">

Every setting is on one scrolling page. The index at the top jumps to any part. Each change
runs the same command you would type, so the app and the terminal never disagree; the bar
at the bottom says whether it worked, and **Details** shows what the command printed.

| Part | What you can change | Same as |
| --- | --- | --- |
| Model and key | Model service and model (a list of known models with their price and exam cost, or another model), key (in the keychain), the address of your own server, prices for a model QuestionMe doesn't know, and whether this model's exams are done | `questionme setup --provider ...`, `exams` |
| Model connection | Retries after a failed call, time limit per call | `settings.json` `provider` |
| Spending | This month's spend and what it went to (exams, reviews, other), and each limit: monthly, per review, per model call, per scheduled review, scheduled reviews per day | `questionme caps` |
| Background work | On or off, pausing for a day, a week or until you resume, adding QuestionMe to Claude | `questionme schedule`, `pause`, `resume` |
| Notifications | Desktop notifications on or off, quiet hours, whether critical questions and data problems interrupt quiet hours, and **Send a test notification** | `settings.json` `notifications` |
| Morning digest | On or off, its time, how many questions, a folder to save a copy in | `schedule.json` |
| Scheduled work | Each background job on or off (learning report, trade check, change checks, Saturday deep reviews), how many scheduled reviews at once, the learning report's day and time, extra market holidays | `questionme schedule enable/disable`, `schedule.json` |
| Display | Language, the questions' language, theme, font, size, line spacing, density, width, high contrast, details open, your editor | `questionme settings` |
| How reviews run | Preview before a review (command line), published exam results, small calculations, topics and files no review touches, how questions are written, what matters most to you, a different model for some steps | `settings.json` `review`, `priorities`, `step_models` |
| Topics and checks | Packs turned off, folders with packs of your own | `settings.json` `packs` |
| Thresholds | All of them, searchable: your own value for any check, or back to the pack's | `questionme thresholds` |
| What QuestionMe may read | Folders, Git repositories, GitHub repositories, websites, MCP servers (every field), which models may see a source, free public data sources, SEC EDGAR contact | `settings.json` `connectors` |
| Keys and tokens | Optional keys for free data sources (FRED, BLS, BEA, FINRA), a GitHub token, and any secret an MCP server or trade source you added asks for. Each says whether it is stored in your keychain, set by an environment variable, or not stored; you paste a key in and it goes straight to the keychain | `QUESTIONME_*` environment variables |
| Backups | Folder, how often, how many to keep; back up now, on a schedule, or stop | `questionme backup` |
| Claude Code hook | On or off, which repositories and files | `questionme hook` |
| Trade reading | On or off, where trades and plans come from, how close a trade must be to its plan; read now, show, delete stored trades, and, once a Webull source is added, its app key and secret (to the keychain), **Paper trading keys (Webull)** (off: a live key) and **Sign in to Webull** | `questionme trades` |
| Follow-ups after losses | When a loss is big enough to log a problem | `settings.json` `postmortem` |
| This app | The menu bar item, opening at login | |
| Health | A full check with one fix for each problem, or the recent runs when something failed | `questionme doctor`, `schedule status` |
| About | Versions, the data folder, checking for updates, reinstalling and uninstalling | `questionme --version`, `uninstall` |

### Changing the model

Pick another model from the list under Model and key, and click **Save and test**. Each model
in the list shows its price per million tokens and, if it has exams left to take, about what
they cost. Exam results are kept per model: switching away and back again keeps the first
model's results, so its exams are never paid for twice. Models with published results need no
exams at all.

### Language

Pick English or 简体中文 under Display. The whole window switches at once: the sidebar, the
light, Watching, every Settings label, the Questions page and the menu bar. Switch back and
everything is back in English straight away.

### Notifications

With **Desktop notifications** on, a new critical question or follow-up pops up on your Mac,
except during quiet hours (unless you let critical ones through). With it off, nothing pops
up; every question still waits under Questions. **Send a test notification** shows one now.
If nothing appears, open System Settings, Notifications, and allow **Script Editor**: macOS
lists QuestionMe's notifications under it (or under terminal-notifier, if you installed it;
if terminal-notifier fails or hangs, QuestionMe falls back to macOS's own notifications).
Clicking a notification opens nothing unless terminal-notifier is installed (`brew install
terminal-notifier`); the questions always wait under Questions.

## Help

<img src="images/mac-app/window-help.png" alt="Help: the manual with its English and 简体中文 tabs, Contents and a search box, under Settings in the sidebar" width="800">

**Help**, directly under Settings in the sidebar (Command-4), is the manual: the whole
workflow, what each part of the window and each `questionme` command does, setting up
(the model and its key, what QuestionMe may read, Webull's live and paper keys and its
sign-in), what it costs, how to get the most from it, privacy and what to do when something
goes wrong. It has two tabs, **English** and **简体中文** (it opens in the app's language),
**Contents** to jump to a section, and a search box that keeps only the sections that
mention what you type. Links in it open the place they name (Settings, Spending, for one).

It works before setup too: **Help** on the setup screen, the Help menu (**QuestionMe help**,
Command-?, **What QuestionMe costs**, **When something goes wrong**) and the failure screen
open it in its own window. The app carries the manual itself, so it needs no network; an
installed add-on can add its own sections at the end. The same manual is on the local web
page at `/help` (see [web.md](web.md)). It lives in `src/questionme/help/` (one Markdown
file per language); after changing it, run `python3 macos/scripts/gen_help.py` to update
the app's copy.

## The menu bar

The menu bar item shows the light and how many questions are waiting. Its menu repeats the
light's line ("🟢 Running · next check 7:30 PM"), the waiting questions and this month's
spend, and has **Open QuestionMe**, **Review something…**, the light's button when it has
one, **Pause**, **Settings…** and **Quit**. You can hide it under Settings, This app.

Closing the window leaves QuestionMe's background work running, as before. Quitting the
app stops only the window; the scheduled reviews keep running until you turn background
work off.

## Updating

Download the new QuestionMe.dmg and drag it over the old app. The next time it opens, the
app updates the `questionme` command to the version it was built with. It never moves the
command back to an older version, so updating from the terminal first is fine too.
**Check now** under Settings, About, says whether a newer release is out. If the command
is newer than the app (you updated it in the terminal), About offers **Download** instead
of **Reinstall**, and so does the window that says so.

## Uninstalling

Under Settings, About, click **Uninstall…**, then **Uninstall**. It removes the scheduler and the Claude
entries (like `questionme uninstall`), removes the `questionme` command, and moves the app to
the Trash. Your questions and settings stay in the data folder (About shows where) until you
delete it yourself.

## When something goes wrong

- **The install fails.** The window shows the installer's last lines and a Try again
  button. The install needs to reach github.com, astral.sh and pypi.org. Behind a proxy,
  set it in System Settings, Network, or install once from the terminal (see
  [install.md](install.md)) and the app will use that install.
- **The light is red.** Its button fixes the usual cause (Start, Restart, Resume, Raise the
  limit). **See what failed** opens Health with the recent runs and why they failed.
- **The questions page doesn't load.** Click Reload in the toolbar (Command-R). The app
  restarts the page server when it stops.
- **Anything else.** Settings, Health runs `questionme doctor` and shows one fix for each
  problem.

## Building it yourself

The app's source is in `macos/` (SwiftUI, Swift Package Manager). On a Mac with Xcode 15 or
later:

```sh
cd macos
swift test
scripts/build-app.sh --dmg      # build/QuestionMe.app and build/QuestionMe.dmg
```

The app installs the `questionme` version recorded in it: a release tag for release builds,
the commit for test builds. `--install-ref` changes it.

The `mac app` workflow builds the app on every pull request, checks the disk image, installs
QuestionMe through the app and runs it with the test model, and saves screenshots of every
window in English and Chinese as the `screens` artifact. When a release is published it adds
`QuestionMe.dmg` to the release.

Two more steps draw the real window rather than its parts. `QuestionMe --window-pictures
<folder>` opens it at 900×600, 1180×820 and 1680×1000, light and dark, on Questions,
Watching and Settings, and fails if anything sits under the title bar or past the window's
edge. `QuestionMe --readme-pictures <pages.json> <folder>` takes the README's pictures
(`window-questions`, `window-watching`, `window-settings`, `window-help` and
`window-source-check`, and `-zh` for Chinese) with a sample questions page that
`macos/scripts/sample_page.py` serves from the bundled examples: the source check's
question about a read that failed, listed first, and a question whose chart was computed
ad hoc. To refresh the README's pictures, copy them from the `screens` artifact's `readme`
folder into `docs/images/mac-app/`, and `en-scan-sheet.png` and `zh-CN-scan-sheet.png`
from the artifact's top folder as `scan-sheet.png` and `scan-sheet-zh.png`.

### Signing and notarizing

The app is unsigned for now. Signing switches on by itself once these repository secrets
exist (Settings, Secrets and variables, Actions); no code changes are needed:

| Secret | What it is |
| --- | --- |
| `MACOS_CERTIFICATE` | the Developer ID Application certificate, exported as .p12 and base64-encoded |
| `MACOS_CERTIFICATE_PASSWORD` | the password of that .p12 |
| `MACOS_SIGN_IDENTITY` | the identity name, such as `Developer ID Application: Your Name (TEAMID)` |
| `APPLE_ID`, `APPLE_TEAM_ID`, `APPLE_APP_PASSWORD` | your Apple ID, team ID and an app-specific password, for notarizing |

With the first three the app is signed; with all six it is also notarized and stapled, and
macOS opens it without any warning.
