#!/bin/sh
# QuestionMe installer for macOS and Linux (and Windows through WSL).
#
#   curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh
#
# It installs uv if you don't have it (uv then fetches Python 3.12 if you don't have that
# either), installs the `questionme` command from the latest release, and runs
# `questionme setup`. Nothing needs sudo, and git is not needed. Run it again at any time
# to update: it replaces the installed version and setup notices what is already done.
#
# Arguments after `sh -s --` go to `questionme setup`, for example:
#   curl -LsSf .../install.sh | sh -s -- --provider openai
# With `--yes` among them, setup asks nothing, so it also runs where there is no terminal.
#
# Settings, all optional:
#   QUESTIONME_VERSION=v0.1.2   install this release tag, branch or commit (default: latest
#                               release, or main again when the copy installed came from main)
#   QUESTIONME_SOURCE=<spec>    install from this pip-style source instead (a path or URL)
#   QUESTIONME_NO_SETUP=1       install only; run `questionme setup` yourself later
set -eu

# Everything runs from main, called on the last line, so a download cut off midway runs nothing.
main() {
  REPO="TheMiniMingg/QuestionMe"
  PYTHON_VERSION="3.12"

  say() { printf '%s\n' "questionme-install: $*"; }
  die() { printf '%s\n' "questionme-install: error: $*" >&2; exit 1; }
  has() { command -v "$1" >/dev/null 2>&1; }

  case "$(uname -s)" in
    Darwin | Linux) ;;
    MINGW* | MSYS* | CYGWIN*)
      die "Windows is not supported directly. Install WSL (run \`wsl --install\` in PowerShell), then run this command inside Ubuntu." ;;
    *) die "unsupported system $(uname -s). QuestionMe runs on macOS and Linux." ;;
  esac

  if has curl; then
    fetch_stdout() { curl -fsSL "$1"; }
    # The URL that github.com/<repo>/releases/latest redirects to ends in /tag/<tag>.
    latest_url() { curl -fsSLI -o /dev/null -w '%{url_effective}' "$1"; }
  elif has wget; then
    fetch_stdout() { wget -qO- "$1"; }
    latest_url() { wget -S --spider "$1" 2>&1 | sed -n 's/^ *[Ll]ocation: *\([^ ]*\).*/\1/p' | tail -n 1 | tr -d '\r'; }
  else
    die "this installer needs curl or wget. Install one of them and run it again."
  fi

  # --- uv -----------------------------------------------------------------------------------
  find_uv() {
    if has uv; then command -v uv; return 0; fi
    for candidate in ${XDG_BIN_HOME:+"$XDG_BIN_HOME/uv"} "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
      if [ -x "$candidate" ]; then printf '%s\n' "$candidate"; return 0; fi
    done
    return 1
  }

  if UV=$(find_uv); then
    say "using uv at $UV"
  else
    say "installing uv, the Python tool manager QuestionMe installs with (https://docs.astral.sh/uv/)"
    uv_installer=$(fetch_stdout https://astral.sh/uv/install.sh) \
      || die "could not download the uv installer from astral.sh. Check your connection and try again."
    printf '%s\n' "$uv_installer" | sh
    UV=$(find_uv) || die "uv was installed but cannot be found. Open a new terminal and run this command again."
  fi

  # --- what to install ----------------------------------------------------------------------
  # Whether an earlier install came from main. Running this again then updates main: the
  # latest release is older than main, and moving to it would drop what main added (settings
  # written for main would stop loading). Releases, commits and other branches are not followed.
  installed_from_main() {
    receipt="$("$UV" tool dir 2>/dev/null)/questionme/uv-receipt.toml"
    [ -f "$receipt" ] && grep -q "github\.com/$REPO/archive/main\.tar\.gz" "$receipt"
  }

  if [ -n "${QUESTIONME_SOURCE:-}" ]; then
    SOURCE="$QUESTIONME_SOURCE"
    WHAT="$SOURCE"
  else
    VERSION="${QUESTIONME_VERSION:-}"
    if [ -z "$VERSION" ] && installed_from_main; then
      VERSION="main"
      say "your copy came from main, so this updates it from main (QUESTIONME_VERSION=<release tag> moves to a release)"
    fi
    if [ -z "$VERSION" ]; then
      url=$(latest_url "https://github.com/$REPO/releases/latest" || true)
      case "$url" in
        */releases/tag/*) VERSION="${url##*/releases/tag/}" ;;
        *) VERSION="main"; say "could not look up the latest release, so installing from main" ;;
      esac
    fi
    case "$VERSION" in
      *[!A-Za-z0-9._/-]*) die "QUESTIONME_VERSION has unexpected characters: $VERSION" ;;
    esac
    # A source archive, so git is not needed (on a fresh Mac, git asks to install Xcode tools).
    SOURCE="https://github.com/$REPO/archive/$VERSION.tar.gz"
    WHAT="QuestionMe $VERSION"
  fi

  # --- add-ons -------------------------------------------------------------------------------
  # Packages added to QuestionMe's environment from a folder (a private plan source, checks or
  # jobs) are lost when the install below rebuilds it, so note them first and add them back.
  # Each line is "e<TAB>path" (editable) or "-<TAB>path".
  TOOL_PY="$("$UV" tool dir 2>/dev/null)/questionme/bin/python"
  addons=""
  if [ -x "$TOOL_PY" ]; then
    addons=$("$TOOL_PY" -I -c '
import json
from importlib import metadata
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname
for d in metadata.distributions():
    if (d.metadata["Name"] or "").lower() == "questionme":
        continue
    if not any(ep.group.startswith("questionme.") for ep in d.entry_points):
        continue
    info = json.loads(d.read_text("direct_url.json") or "{}")
    url = urlparse(info.get("url", ""))
    if url.scheme == "file" and not info.get("vcs_info"):
        mark = "e" if info.get("dir_info", {}).get("editable") else "-"
        print(mark + "\t" + url2pathname(unquote(url.path)))
' 2>/dev/null || true)
  fi

  say "installing $WHAT"
  # --force replaces an earlier install, so running this again updates QuestionMe, and
  # --refresh-package fetches the source again rather than reusing a cached build of it.
  # --compile-bytecode does now, once, what the first run of each command would otherwise
  # do: the first page or review then starts in seconds, not a minute.
  "$UV" tool install --force --refresh-package questionme --compile-bytecode \
    --python "$PYTHON_VERSION" "questionme @ $SOURCE"

  if [ -n "$addons" ]; then
    tab=$(printf '\t')
    printf '%s\n' "$addons" | while IFS="$tab" read -r mark path; do
      [ -n "$path" ] || continue
      if [ ! -e "$path" ]; then
        say "not adding back $path: it is not there any more"
        continue
      fi
      say "adding back $path"
      # --no-deps: it was built for QuestionMe, which is already installed.
      if [ "$mark" = "e" ]; then
        "$UV" pip install --quiet --python "$TOOL_PY" --no-deps -e "$path" \
          || say "could not add back $path; install it again yourself"
      else
        "$UV" pip install --quiet --python "$TOOL_PY" --no-deps "$path" \
          || say "could not add back $path; install it again yourself"
      fi
    done
  fi

  setup_status=0
  BIN_DIR=$("$UV" tool dir --bin)
  QM="$BIN_DIR/questionme"
  [ -x "$QM" ] || die "the questionme command was not found in $BIN_DIR after installing."
  # Puts uv's tool folder on PATH for new terminals; does nothing when it is already there.
  "$UV" tool update-shell >/dev/null 2>&1 || true
  say "installed: $("$QM" --version)"

  # --- setup --------------------------------------------------------------------------------
  # `--yes` (or `-y`) among the arguments means setup asks nothing, so it needs no terminal.
  asks_nothing=""
  for arg in "$@"; do
    case "$arg" in --yes | -y) asks_nothing=1 ;; esac
  done

  if [ -n "${QUESTIONME_NO_SETUP:-}" ]; then
    say "skipping setup. Run \`questionme setup\` when you are ready."
  elif (exec </dev/tty) 2>/dev/null; then
    say "running \`questionme setup\` (run it again at any time)"
    # `curl | sh` gives this script the download as its input, so setup reads the terminal.
    "$QM" setup "$@" </dev/tty || setup_status=$?
  elif [ -n "$asks_nothing" ]; then
    say "running \`questionme setup\` without questions (--yes)"
    "$QM" setup "$@" </dev/null || setup_status=$?
  else
    say "no terminal to ask questions in, so setup did not run. Run \`questionme setup\` next."
  fi

  case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) say "open a new terminal to use \`questionme\` (it is in $BIN_DIR)." ;;
  esac
  if [ "$setup_status" -ne 0 ]; then
    say "setup stopped before the end. Run \`questionme setup\` to pick up where it stopped."
    exit "$setup_status"
  fi
}

main "$@"
