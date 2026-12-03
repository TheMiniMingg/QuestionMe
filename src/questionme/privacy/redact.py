"""Redact keys, tokens and personal details from text before it is logged or shared.

QuestionMe logs outbound calls, errors and model traffic. Any of those can carry a
model key, a GitHub token, an ``api_key=`` query parameter (FRED puts its key in
the URL) or the contact email that SEC EDGAR asks clients to send. This module
strips them out.

Two layers:

* Pattern rules catch anything that *looks* like a secret (provider key formats,
  bearer headers, URL credentials, ``secret=...`` style assignments, private key
  blocks), plus emails and home-directory paths.
* Registered secrets catch the exact values QuestionMe loaded from the keychain or
  environment, even when they match no pattern. Code that loads a secret should
  call :func:`register_secret` right away.

:func:`install_log_redaction` hooks the standard :mod:`logging` module so every
record, from QuestionMe or from a library such as ``httpx``, is redacted when it
is created, including exception tracebacks.

Over-redaction is the accepted failure mode here: a log line that loses a harmless
value is better than one that leaks a key.
"""

from __future__ import annotations

import logging
import re
import threading
import traceback
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

__all__ = [
    "REDACTED_PREFIX",
    "Finding",
    "RedactingFilter",
    "RedactingFormatter",
    "clear_registered_secrets",
    "find_secrets",
    "install_log_redaction",
    "placeholder",
    "redact",
    "redact_obj",
    "register_secret",
    "uninstall_log_redaction",
]

REDACTED_PREFIX = "[REDACTED"

# Registered secrets shorter than this are ignored: replacing every "abc" in a log
# would destroy it, and a key that short is not a real credential.
MIN_REGISTERED_SECRET_LENGTH = 8

# Not a redaction already: keeps redact() idempotent and keeps the specific kind
# ("anthropic_key") instead of overwriting it with a generic one.
_NOT_REDACTED = r"(?!\[REDACTED)"


def placeholder(kind: str) -> str:
    """Return the text that replaces a redacted value of the given kind."""
    return f"[REDACTED:{kind}]"


@dataclass(frozen=True)
class _Rule:
    kind: str
    pattern: re.Pattern[str]
    # Number of the capture group that holds the secret. 0 replaces the whole
    # match; anything else keeps the text around that group (a header name, a
    # "key=" prefix) so the redacted line still says what was there.
    group: int | str = 0
    # Optional: return True to leave a match alone (a false positive).
    keep: Callable[[re.Match[str]], bool] | None = None


def _rule(
    kind: str,
    pattern: str,
    group: int | str = 0,
    flags: int = 0,
    keep: Callable[[re.Match[str]], bool] | None = None,
) -> _Rule:
    return _Rule(kind, re.compile(pattern, flags), group, keep)


# Words that name a secret in "name = value" text and in mapping keys.
_KEY_NAME_WORDS = (
    r"(?:api[_\-]?key|apikey|secret|token|passw(?:or)?d|passphrase|private[_\-]?key|credential)s?"
)
# Keys that contain "token" but hold counts or settings, not credentials.
_NON_SECRET_KEY_NAME = re.compile(
    r"(?i)(?:^|[_\-.])(?:max|min|input|output|prompt|completion|cached|cache|total|"
    r"reasoning)[_\-.]?tokens?(?:$|[_\-.])|tokens?[_\-.]?(?:count|used|limit|budget|in|out)$"
)


def _camel_to_snake(name: str) -> str:
    """accessToken -> access_Token, so word-boundary rules see camelCase words."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)


def _keep_assignment(match: re.Match[str]) -> bool:
    """Leave token counts and settings alone: max_tokens=4096, "input_tokens": 12."""
    name = _camel_to_snake(match.group("name"))
    if _NON_SECRET_KEY_NAME.search(name):
        return True
    value = match.group("value")
    names_a_password = re.search(r"(?i)passw|secret|key|credential|passphrase", name)
    return value.isdigit() and not names_a_password


# Order matters: specific provider formats first, generic shapes last.
_SECRET_RULES: tuple[_Rule, ...] = (
    _rule(
        "private_key",
        r"-----BEGIN[A-Z0-9 ]*PRIVATE KEY( BLOCK)?-----.*?"
        r"(?:-----END[A-Z0-9 ]*PRIVATE KEY( BLOCK)?-----|\Z)",
        flags=re.DOTALL,
    ),
    _rule("anthropic_key", r"\bsk-ant-[A-Za-z0-9_\-]{16,}"),
    # OpenAI (sk-, sk-proj-, sk-svcacct-, sk-admin-) and OpenAI-compatible hosts
    # such as OpenRouter (sk-or-v1-) all share the sk- prefix.
    _rule("openai_key", r"\bsk-[A-Za-z0-9_\-]{20,}"),
    _rule("github_token", r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}"),
    _rule("github_token", r"\bgithub_pat_[A-Za-z0-9_]{30,}"),
    _rule("aws_access_key", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    _rule("google_api_key", r"\bAIza[0-9A-Za-z_\-]{35,}"),
    _rule("slack_token", r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    _rule("stripe_key", r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}"),
    _rule("huggingface_token", r"\bhf_[A-Za-z0-9]{30,}"),
    _rule(
        "jwt",
        r"\beyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}",
    ),
    # Authorization: <anything>. The scheme word (Bearer, Basic...) is kept,
    # everything after it to the end of the line or closing quote is removed.
    _rule(
        "auth_header",
        r"(?i)\b((?:proxy-)?authorization[\"']?\s*[:=]\s*[\"']?"
        r"(?:(?:bearer|basic|token|apikey|digest|negotiate|ntlm)\s+)?)"
        + _NOT_REDACTED
        + r"(?!(?:bearer|basic|token|apikey|digest|negotiate|ntlm)\s+\[REDACTED)"
        + r"([^\s\"'][^\r\n\"']*)",
        group=2,
    ),
    _rule(
        "auth_header",
        r"(?i)\b((?:x-api-key|api-key|x-auth-token|x-access-token|private-token)[\"']?\s*[:=]\s*[\"']?)"
        + _NOT_REDACTED
        + r"([^\s\"',;]+)",
        group=2,
    ),
    # Cookie: a=b; c=d  /  Set-Cookie: session=...; Path=/  (whole value)
    _rule(
        "cookie",
        r"(?i)\b((?:set-)?cookie[\"']?\s*[:=]\s*[\"']?)" + _NOT_REDACTED + r"([^\s\"'][^\r\n\"']*)",
        group=2,
    ),
    # scheme://user:password@host
    _rule(
        "url_credentials",
        r"(?i)\b[a-z][a-z0-9+.\-]*://[^/\s:@]+:" + _NOT_REDACTED + r"([^/\s@]+)@",
        group=1,
    ),
    # ?api_key=...&token=... (FRED sends its key this way)
    _rule(
        "url_param",
        r"(?i)([?&](?:api[_\-]?key|apikey|access[_\-]?token|auth[_\-]?token|token|key|secret|"
        r"client[_\-]?secret|password|passwd|sig|signature)=)" + _NOT_REDACTED + r"([^&\s#\"']+)",
        group=2,
    ),
    # api_key = "...", "client_secret": "...", clientSecret: '...', password=...
    # A quoted value is removed up to its closing quote, spaces included.
    _rule(
        "secret_value",
        r"(?i)(?P<name>\b[A-Za-z0-9_\-]*" + _KEY_NAME_WORDS + r"[A-Za-z0-9_\-]*)[\"']?\s*[:=]\s*"
        r"(?P<q>[\"'])" + _NOT_REDACTED + r"(?P<value>(?:(?!(?P=q))[^\r\n])+)(?P=q)",
        group="value",
        keep=_keep_assignment,
    ),
    # Unquoted: up to whitespace or a separator.
    _rule(
        "secret_value",
        r"(?i)(?P<name>\b[A-Za-z0-9_\-]*"
        + _KEY_NAME_WORDS
        + r"[A-Za-z0-9_\-]*)[\"']?\s*[:=][ \t]*"
        + _NOT_REDACTED
        + r"(?P<value>[^\s\"',;}{\[\]]+)",
        group="value",
        keep=_keep_assignment,
    ),
)

_EMAIL_RULE = _rule(
    "email",
    # "git@github.com:owner/repo" is an SSH remote, not a person's address.
    r"(?<![A-Za-z0-9._%+\-])(?!git@)[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}\b",
)

# Home directories name the user. Replace the name, keep the rest of the path.
_PATH_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"/Users/(?!<user>)[^/\s\"':]+"), "/Users/<user>"),
    (re.compile(r"/home/(?!<user>)[^/\s\"':]+"), "/home/<user>"),
    (re.compile(r"(?i)\b([A-Z]:\\Users\\)(?!<user>)[^\\\s\"':]+"), r"\1<user>"),
)

# Mapping keys whose value is replaced whole by redact_obj, whatever it looks like.
_SECRET_KEY_NAME = re.compile(
    r"(?i)(?:^|[_\-.])(?:api[_\-]?key|apikey|secret|token|passw(?:or)?d|passphrase|"
    r"private[_\-]?key|credentials?|authorization|cookie|session[_\-]?id)s?(?:$|[_\-.])"
)

_registered: set[str] = set()
_registered_lock = threading.Lock()


def register_secret(value: str | None) -> None:
    """Remember a secret's exact value so redact() removes it wherever it appears.

    Call this as soon as a key is read from the keychain or the environment.
    Values shorter than eight characters are ignored.
    """
    if not value:
        return
    value = value.strip()
    if len(value) < MIN_REGISTERED_SECRET_LENGTH:
        return
    with _registered_lock:
        _registered.add(value)


def clear_registered_secrets() -> None:
    """Forget every registered secret (for tests and for key rotation)."""
    with _registered_lock:
        _registered.clear()


def _registered_snapshot() -> list[str]:
    with _registered_lock:
        # Longest first, so a secret that contains another is replaced whole.
        return sorted(_registered, key=len, reverse=True)


@dataclass(frozen=True)
class Finding:
    """One secret-like value found in a text: its kind and where it sits."""

    kind: str
    start: int
    end: int


def _replace(rule: _Rule, text: str) -> str:
    repl = placeholder(rule.kind)
    if rule.group == 0 and rule.keep is None:
        return rule.pattern.sub(repl, text)

    def sub(match: re.Match[str]) -> str:
        whole = match.group(0)
        if rule.keep is not None and rule.keep(match):
            return whole
        start, end = match.span(rule.group)
        offset = match.start(0)
        return whole[: start - offset] + repl + whole[end - offset :]

    return rule.pattern.sub(sub, text)


def redact(text: str, *, emails: bool = True, paths: bool = True) -> str:
    """Return ``text`` with secrets, and by default emails and home paths, replaced.

    The result is stable: redacting it again changes nothing.
    """
    if not text:
        return text
    for secret in _registered_snapshot():
        if secret in text:
            text = text.replace(secret, placeholder("registered_secret"))
    for rule in _SECRET_RULES:
        text = _replace(rule, text)
    if emails:
        text = _replace(_EMAIL_RULE, text)
    if paths:
        home = _home_dir()
        if home and len(home) > 1 and home in text:
            text = re.sub(re.escape(home) + r"(?=[/\\]|$|[\s\"'])", "~", text)
        for pattern, repl in _PATH_RULES:
            text = pattern.sub(repl, text)
    return text


def _home_dir() -> str | None:
    try:
        return str(Path.home())
    except (RuntimeError, KeyError):  # no HOME and no passwd entry
        return None


def find_secrets(text: str) -> list[Finding]:
    """List secret-like values in ``text`` (emails and paths are not reported).

    Used by checks that must refuse to ship a file, such as ``questionme bundle``.
    """
    findings: list[Finding] = []
    for secret in _registered_snapshot():
        start = text.find(secret)
        while start != -1:
            findings.append(Finding("registered_secret", start, start + len(secret)))
            start = text.find(secret, start + 1)
    for rule in _SECRET_RULES:
        for match in rule.pattern.finditer(text):
            if rule.keep is not None and rule.keep(match):
                continue
            start, end = match.span(rule.group)
            # Rules run most specific first; a later, more generic rule that
            # overlaps an earlier finding describes the same value.
            if any(start < f.end and f.start < end for f in findings):
                continue
            findings.append(Finding(rule.kind, start, end))
    findings.sort(key=lambda f: (f.start, f.end))
    return findings


def _is_secret_key(key: object) -> bool:
    if not isinstance(key, str):
        return False
    key = _camel_to_snake(key)
    return bool(_SECRET_KEY_NAME.search(key)) and not _NON_SECRET_KEY_NAME.search(key)


def redact_obj(obj: Any, *, emails: bool = True, paths: bool = True) -> Any:
    """Redact a JSON-like structure: dicts, lists, tuples and strings, recursively.

    A value under a key that names a secret (``api_key``, ``token``, ``password``,
    ``authorization``...) is replaced whole, whatever its type. Other strings go
    through :func:`redact`. The input is not modified.
    """
    if isinstance(obj, str):
        return redact(obj, emails=emails, paths=paths)
    if isinstance(obj, Mapping):
        out: dict[Any, Any] = {}
        for key, value in obj.items():
            if _is_secret_key(key) and value not in (None, "", b""):
                out[key] = placeholder("secret_value")
            else:
                out[key] = redact_obj(value, emails=emails, paths=paths)
        return out
    if isinstance(obj, list):
        return [redact_obj(v, emails=emails, paths=paths) for v in obj]
    if isinstance(obj, tuple):
        return tuple(redact_obj(v, emails=emails, paths=paths) for v in obj)
    return obj


# --- logging ---------------------------------------------------------------


def _redact_record(record: logging.LogRecord) -> None:
    """Redact a log record in place: message, arguments, traceback and stack.

    Runs again on every layer (record factory, then handler filter) rather than
    trusting a "done" flag: records rebuilt with ``logging.makeLogRecord`` (queue
    and socket handlers) get their message after the factory ran. Redaction is
    idempotent, so a second pass changes nothing on a clean record.
    """
    try:
        message = record.getMessage()
    except Exception:  # a bad format string must not break logging or leak args
        message = f"{record.msg!s} (unformattable log arguments dropped)"
    record.msg = redact(message)
    record.args = None
    if record.exc_info and record.exc_info[0] is not None:
        record.exc_text = redact("".join(traceback.format_exception(*record.exc_info)).rstrip("\n"))
        # Drop the live exception: a handler that re-formats it would bypass us,
        # and its frames can hold secrets in local variables.
        record.exc_info = None
    elif record.exc_text:
        record.exc_text = redact(record.exc_text)
    if record.stack_info:
        record.stack_info = redact(record.stack_info)


class RedactingFilter(logging.Filter):
    """A logging filter that redacts each record. Attach it to a handler."""

    def filter(self, record: logging.LogRecord) -> bool:
        _redact_record(record)
        return True


class RedactingFormatter(logging.Formatter):
    """Wrap another formatter and redact everything it produces."""

    def __init__(self, inner: logging.Formatter | None = None) -> None:
        super().__init__()
        self.inner = inner or logging.Formatter()

    def format(self, record: logging.LogRecord) -> str:
        return redact(self.inner.format(record))


_install_lock = threading.Lock()
_original_factory: Callable[..., logging.LogRecord] | None = None


def install_log_redaction(handlers: Iterable[logging.Handler] | None = None) -> None:
    """Redact every log record created from now on, process-wide.

    Wraps the log record factory, so records from any library are redacted before
    any handler sees them. Handlers passed in (or, by default, the root logger's
    handlers) also get a :class:`RedactingFilter` as a second layer. Safe to call
    more than once.
    """
    global _original_factory
    with _install_lock:
        if _original_factory is None:
            original = logging.getLogRecordFactory()
            _original_factory = original

            def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
                record = original(*args, **kwargs)
                _redact_record(record)
                return record

            logging.setLogRecordFactory(factory)
    for handler in handlers if handlers is not None else logging.getLogger().handlers:
        if not any(isinstance(f, RedactingFilter) for f in handler.filters):
            handler.addFilter(RedactingFilter())


def uninstall_log_redaction() -> None:
    """Undo :func:`install_log_redaction`'s record factory (handler filters stay)."""
    global _original_factory
    with _install_lock:
        if _original_factory is not None:
            logging.setLogRecordFactory(_original_factory)
            _original_factory = None
