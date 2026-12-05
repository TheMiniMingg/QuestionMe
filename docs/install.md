# Installing QuestionMe

QuestionMe runs on macOS and Linux. On Windows it runs inside WSL (see below).

On a Mac you can skip the terminal: the [Mac app](mac-app.md) installs QuestionMe, sets it
up in a window and keeps every setting in one place. Download
[QuestionMe.dmg](https://github.com/TheMiniMingg/QuestionMe/releases/latest/download/QuestionMe.dmg).
It installs the same `questionme` command as the line below, so you can use both.

## The one-line install

Open a terminal and paste:

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh
```

What it does, in order:

1. Installs [uv](https://docs.astral.sh/uv/), the Python tool manager QuestionMe installs
   with, if you don't already have it. uv downloads Python 3.12 for QuestionMe if your
   computer doesn't have it, without touching your system Python.
2. Installs the `questionme` command from the latest release into its own environment
   (`~/.local/bin/questionme`). It needs no `sudo` and no git.
3. Runs `questionme setup`, which asks for your model key and sets up everything else.
   See [Set up](../README.md#set-up).

You need a key for one of the [supported model providers](../README.md#supported-model-providers),
or a model running on your own computer (Ollama, LM Studio). Nothing else needs an account:
the data sources work without sign-ups.

When it finishes, open a new terminal so `questionme` is on your PATH, and run
`questionme doctor` to check everything.

### Options

Anything after `sh -s --` is passed to `questionme setup`:

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh -s -- --provider openai
```

Setup asks its questions in the terminal. Where there is none (a script or a container),
it runs only when you pass `--yes`, which asks nothing and uses your flags and what it
detects: for example `sh -s -- --yes --provider anthropic --language zh-CN`, with the key
in `ANTHROPIC_API_KEY`.

Set these before `sh` to change what it does:

| Setting | What it does |
| --- | --- |
| `QUESTIONME_VERSION=0.4.1` | installs that release tag (or a branch or commit) instead of the latest release (or of `main`, when your copy came from `main`) |
| `QUESTIONME_NO_SETUP=1` | installs only; run `questionme setup` yourself later |
| `QUESTIONME_SOURCE=<path or URL>` | installs from a local clone or another source archive |

For example: `curl -LsSf .../install.sh | QUESTIONME_VERSION=0.4.1 sh`.

The guides in the repository describe `main`, which can be ahead of the latest release. If a
setting or command they describe is missing from yours (`questionme --version` says the
version and where it was installed from), install `main` with `QUESTIONME_VERSION=main`, or
wait for the next release.

### Read it before you run it

Piping a script into `sh` runs it without showing it to you. To read it first:

```sh
curl -LsSfO https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh
less install.sh
sh install.sh
```

It is short: it checks your system, installs uv from astral.sh if needed, then runs
`uv tool install` and `questionme setup`.

## Other ways to install

Each of these installs the same thing. Run `questionme setup` afterwards.

**If you already use uv:**

```sh
uv tool install --python 3.12 git+https://github.com/TheMiniMingg/QuestionMe@0.4.1
```

**With pipx** (needs Python 3.12 or newer on your computer):

```sh
pipx install --python python3.12 git+https://github.com/TheMiniMingg/QuestionMe@0.4.1
```

**With pip, in a virtual environment of its own:**

```sh
python3.12 -m venv ~/.venvs/questionme
~/.venvs/questionme/bin/pip install git+https://github.com/TheMiniMingg/QuestionMe@0.4.1
~/.venvs/questionme/bin/questionme setup
```

The `git+https` forms need git. Replace `0.4.1` with the
[latest release](https://github.com/TheMiniMingg/QuestionMe/releases/latest).

Don't run QuestionMe with `uvx` or `pipx run`. Those make a temporary environment that can
be deleted at any time, and the scheduler and Claude need a lasting install to point at.
Setup notices this and says so.

## Windows (WSL)

QuestionMe's background scheduler and calculation sandbox use macOS and Linux features, so
on Windows it runs inside WSL, the Linux that ships with Windows:

1. In PowerShell, run `wsl --install`, then restart when it asks.
2. Open **Ubuntu** from the Start menu and create your Linux user.
3. In that Ubuntu window, run the one-line install above.

Things to know about WSL (not yet tested there, so tell us what you find):

- The scheduler uses systemd, which Ubuntu from `wsl --install` has on by default. If
  `questionme doctor` says the scheduler is not running, add `[boot]` and `systemd=true` to
  `/etc/wsl.conf`, then run `wsl --shutdown` in PowerShell and open Ubuntu again.
- Use QuestionMe from Claude Code inside WSL, from the CLI, or from the local page
  (`questionme open`). Setup connects the Claude desktop app only when the app runs on the
  same system, so the Windows desktop app is not connected automatically.
- WSL usually has no system keychain. See "No keychain on Linux" below.

## Updating

Run the one-line install again. It replaces the installed version with the latest release,
or with the newest `main` when your copy came from `main` (a release is older than `main`;
`QUESTIONME_VERSION=<tag>` moves you to one). Setup skips everything that is already done.
Packages you added to QuestionMe's environment from a folder, such as a private plan source,
are added back after the update. `questionme doctor --online` says when a newer release is
out. With uv directly, run the same `uv tool install` command with the new tag (that drops
added packages). Your questions, answers and settings stay in your data folder and are not
touched.

## Uninstalling

```sh
questionme uninstall            # removes the scheduler, scheduled backups and the Claude entries
uv tool uninstall questionme    # or: pipx uninstall questionme
```

`questionme uninstall` undoes what setup changed outside the data folder: the background
scheduler, a backup job (`questionme backup schedule`), the entry in Claude Code and the
one in the Claude desktop app's `claude_desktop_config.json` (restart the app afterwards).
It asks first, and ends with the command that removes QuestionMe itself. Your data folder
(`questionme info` shows where) and the keychain entries under the service name
`questionme` are kept until you delete them; [costs.md](costs.md#removing-it-completely)
says how. To stop it for a while instead, `questionme pause`.

## Troubleshooting

**`questionme: command not found`.** Open a new terminal. The installer adds
`~/.local/bin` to your PATH through your shell's startup file, which only new terminals
read. `~/.local/bin/questionme` works straight away.

**Wrong model key (`HTTP 401` / `authentication_error`).** Run `questionme setup
--replace-key`, paste the right key (it does not show as you type), then let it start the
exams, or run `questionme exams run`. In a terminal, setup also asks for the right key by
itself when the test call is refused. If the key comes from an environment variable such as
`ANTHROPIC_API_KEY`, that variable is read before the keychain: correct or unset it instead.

**No keychain on Linux.** QuestionMe keeps keys in the system keychain, which on Linux
means a Secret Service such as GNOME Keyring or KWallet. Servers and WSL often have none,
and setup then says the key was not stored. Set the key in an environment variable instead,
for example `QUESTIONME_ANTHROPIC_API_KEY` (or `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`,
`QUESTIONME_OPENAI_COMPATIBLE_API_KEY`). Your shell's startup file covers the CLI. For the
background scheduler, also put it in `~/.config/environment.d/questionme.conf` as
`QUESTIONME_ANTHROPIC_API_KEY=...`, make that file readable only by you
(`chmod 600`), and log out and back in. See [models-and-data.md](models-and-data.md).

**Behind a company proxy.** uv uses the usual `HTTPS_PROXY` setting. If your proxy
replaces certificates, set `UV_SYSTEM_CERTS=1` (`UV_NATIVE_TLS=1` on older uv) so uv
trusts your system's certificates.

**Slow or failing downloads.** The install reaches GitHub, astral.sh and PyPI. Set
`HTTPS_PROXY` if you use a proxy. To fetch the Python packages from a PyPI mirror, set
`UV_DEFAULT_INDEX` for the installer, for example
`curl -LsSf .../install.sh | UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple sh`.

**Something else.** `questionme doctor` names one fix per problem, and
`questionme bundle` packages a redacted report you can attach to an issue.

## For maintainers: publishing to PyPI

Once QuestionMe is on PyPI, people can install it with `uv tool install questionme` or
`pipx install questionme`, and the installer can use it. The
[release workflow](../.github/workflows/release.yml) builds the package, checks that the
version matches the tag, installs the built wheel to make sure it runs, and uploads it to
PyPI with trusted publishing (no API token is stored anywhere). One-time setup:

1. Sign in to [pypi.org](https://pypi.org) and open
   [Publishing](https://pypi.org/manage/account/publishing/).
2. Add a pending publisher: project name `questionme`, owner `TheMiniMingg`, repository
   `QuestionMe`, workflow `release.yml`, environment `pypi`.
3. On GitHub, open Actions, choose **release**, click **Run workflow** and enter the tag
   to publish, for example `0.4.1`.

Run it the same way for each later release, or add a `release` trigger to the workflow so
publishing a GitHub release runs it. Bump `version` in `pyproject.toml` before tagging:
PyPI refuses a version it already has.
