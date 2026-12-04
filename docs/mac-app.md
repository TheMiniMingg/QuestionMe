# The Mac app

QuestionMe.app is QuestionMe without the terminal. It installs QuestionMe for you, walks you
through setup in a window, shows your questions, and keeps every setting (model, key,
spending limits, language, background work) in one Settings window. It needs macOS 13
(Ventura) or later, on Apple silicon or Intel.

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
2. **Setup.** Pick your model service, paste your key, choose your spending limits, and
   choose what runs in the background. The key goes straight into your keychain; it is
   never written to a file or shown again.

   <img src="images/mac-app/setup-model.png" alt="Setup, step 2: the model service, model and API key" width="600">
3. **Your questions.** The main window shows the same page as `questionme open`: your
   questions, their evidence and the places they point at. Links to other sites open in
   your browser, "open in the editor" opens VS Code or Cursor at the line, and a link to a
   file on your Mac shows it in the Finder (the app never opens a file itself: it may be a
   script from a repository under review).

If QuestionMe was already installed from the terminal, the app skips setup and opens your
questions.

## Settings

Open Settings from the app menu (or press Command-comma). Every change runs the same
command you would type, so the app and the terminal never disagree.

| Tab | What you can change | Same as |
| --- | --- | --- |
| General | Language (English or 简体中文), display settings (font, size, theme and more, on the page), the menu bar item, opening at login | `questionme settings` |
| Model | Model service, model, key (stored in the keychain), and the test after saving | `questionme setup --provider ...` |
| Costs | Spending this month against your monthly limit, and each limit: monthly, per review, per model call, per scheduled review, reviews per day | `questionme caps` |
| Background | Background work on or off, pausing for a while, adding QuestionMe to Claude, the capability exams with their cost estimate | `questionme schedule`, `pause`, `resume`, `exams` |
| Health | A full check with one fix for each problem | `questionme doctor` |
| About | Versions, the data folder, checking for updates, reinstalling and uninstalling | `questionme --version`, `uninstall` |

<img src="images/mac-app/settings-costs.png" alt="Settings, Costs: spending this month and each limit" width="420"> <img src="images/mac-app/settings-background.png" alt="Settings, Background: background work, pause, Claude and the exams" width="420">

The menu bar item shows how many questions are waiting, and lets you open QuestionMe,
pause or resume, and see this month's spending. You can hide it in General.

Closing the window leaves QuestionMe's background work running, as before. Quitting the
app stops only the window; the scheduled reviews keep running until you turn them off in
Background.

## Updating

Download the new QuestionMe.dmg and drag it over the old app. The next time it opens, the
app updates the `questionme` command to the version it was built with. It never moves the
command back to an older version, so updating from the terminal first is fine too.
**Check for updates** in Settings, About, says whether a newer release is out.

## Uninstalling

In Settings, About, click **Uninstall QuestionMe**. It removes the scheduler and the Claude
entries (like `questionme uninstall`), removes the `questionme` command, and moves the app to
the Trash. Your questions and settings stay in the data folder (About shows where) until you
delete it yourself.

## When something goes wrong

- **The install fails.** The window shows the installer's last lines and a Try again
  button. The install needs to reach github.com, astral.sh and pypi.org. Behind a proxy,
  set it in System Settings, Network, or install once from the terminal (see
  [install.md](install.md)) and the app will use that install.
- **The questions page doesn't load.** Use View, Reload the page (Command-R). The app restarts the
  page server when it stops.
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
