"""Tests for questionme.privacy.redact.

Every key-shaped string here is built at runtime by concatenation, so the repo
never holds a literal that a key scanner would (rightly) flag.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from questionme.privacy import (
    RedactingFilter,
    RedactingFormatter,
    clear_registered_secrets,
    find_secrets,
    install_log_redaction,
    placeholder,
    redact,
    redact_obj,
    register_secret,
    uninstall_log_redaction,
)

BODY = "Ab3dEf6hIj9kLm2nOp5qRs8tUv1wXy4z"  # 32 mixed characters, not a real key

ANTHROPIC = "sk-" + "ant-" + "api03-" + BODY + "_-" + BODY
OPENAI = "sk-" + "proj-" + BODY + BODY
OPENAI_LEGACY = "sk-" + BODY + "T3B" + "lbkFJ"
OPENROUTER = "sk-" + "or-v1-" + "0123456789abcdef" * 4
GITHUB_PAT = "ghp" + "_" + BODY + "abcd"
GITHUB_FINE = "github" + "_pat_" + "11ABCDEFG0" + BODY + "_" + BODY
AWS = "AKIA" + "IOSFODNN7" + "EXAMPLE"
GOOGLE = "AIza" + "Sy" + BODY + "abc"
SLACK = "xoxb" + "-123456789012-" + BODY
STRIPE = "sk_" + "live_" + BODY
HF = "hf" + "_" + BODY + "abcd"
JWT = (
    "eyJ"
    + "hbGciOiJIUzI1NiJ9"
    + "."
    + "eyJ"
    + "zdWIiOiIxMjM0NTY3ODkwIn0"
    + "."
    + "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
)
FRED = "0123456789abcdef" + "fedcba9876543210"
PRIVATE_KEY = (
    "-----BEGIN "
    + "RSA PRIVATE KEY-----\n"
    + "MIIEowIBAAKCAQEA"
    + BODY
    + "\n"
    + BODY
    + "\n-----END "
    + "RSA PRIVATE KEY-----"
)


@pytest.fixture(autouse=True)
def _clean_registry() -> Iterator[None]:
    clear_registered_secrets()
    yield
    clear_registered_secrets()


PROVIDER_CASES = [
    (ANTHROPIC, "anthropic_key"),
    (OPENAI, "openai_key"),
    (OPENAI_LEGACY, "openai_key"),
    (OPENROUTER, "openai_key"),
    (GITHUB_PAT, "github_token"),
    (GITHUB_FINE, "github_token"),
    (AWS, "aws_access_key"),
    (GOOGLE, "google_api_key"),
    (SLACK, "slack_token"),
    (STRIPE, "stripe_key"),
    (HF, "huggingface_token"),
    (JWT, "jwt"),
]


@pytest.mark.parametrize(
    ("secret", "kind"),
    PROVIDER_CASES,
    ids=[
        f"{kind}-{i}" for i, (_, kind) in enumerate(PROVIDER_CASES)
    ],  # keep key text out of test IDs
)
def test_provider_keys_are_redacted(secret: str, kind: str) -> None:
    text = f"calling model with {secret} now"
    out = redact(text)
    assert secret not in out
    assert out == f"calling model with {placeholder(kind)} now"


def test_private_key_block_is_redacted_whole() -> None:
    out = redact(f"before\n{PRIVATE_KEY}\nafter")
    assert "MIIEow" not in out
    assert BODY not in out
    assert out == f"before\n{placeholder('private_key')}\nafter"


def test_truncated_private_key_block_is_redacted_to_the_end() -> None:
    truncated = PRIVATE_KEY.split("-----END")[0]
    out = redact("log: " + truncated)
    assert BODY not in out
    assert out == "log: " + placeholder("private_key")


@pytest.mark.parametrize(
    "header",
    [
        "Authorization: Bearer {v}",
        "authorization: bearer {v}",
        "Authorization: Basic {v}",
        "Proxy-Authorization: Bearer {v}",
        "x-api-key: {v}",
        "X-Api-Key: {v}",
        "'x-api-key': '{v}'",
        '"Authorization": "Bearer {v}"',
        "PRIVATE-TOKEN: {v}",
    ],
)
def test_auth_headers_keep_the_name_and_drop_the_value(header: str) -> None:
    value = "opaque" + BODY
    out = redact(header.format(v=value))
    assert value not in out
    assert "[REDACTED:" in out


def test_url_credentials_and_query_parameters() -> None:
    url = f"https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&api_key={FRED}&file_type=json"
    out = redact(url)
    assert FRED not in out
    assert "series_id=DGS10" in out
    assert "file_type=json" in out
    assert f"api_key={placeholder('url_param')}" in out

    out = redact("cloning https://someone:" + "hunter2" + BODY + "@github.com/o/r.git")
    assert "hunter2" not in out
    assert "https://someone:" + placeholder("url_credentials") + "@github.com/o/r.git" in out

    out = redact("GET /v1/x?token=" + BODY + "#frag")
    assert BODY not in out
    assert out.endswith("#frag")


@pytest.mark.parametrize(
    "line",
    [
        "ANTHROPIC_API_KEY=" + "opaque" + BODY,
        "FRED_API_KEY = '" + FRED + "'",
        '{"client_secret": "' + "opaque" + BODY + '"}',
        "password: " + "correct-horse-" + BODY,
        "QUESTIONME_GITHUB_TOKEN=" + "opaque" + BODY,
        "mingstreet_token=" + "opaque" + BODY,
    ],
    ids=["env", "fred", "json", "password", "questionme", "mingstreet"],
)
def test_secret_assignments_are_redacted(line: str) -> None:
    out = redact(line)
    assert BODY not in out
    assert FRED not in out
    assert "[REDACTED:" in out


def test_token_counts_and_cost_fields_survive() -> None:
    line = (
        '{"input_tokens": 1200, "output_tokens": 340, "max_tokens": 4096, '
        '"cost_usd": 0.0123, "model": "x-1"}'
    )
    assert redact(line) == line


def test_emails_are_redacted_but_ssh_remotes_are_not() -> None:
    out = redact("User-Agent: QuestionMe Jane Doe " + "jane.doe" + "@" + "example.com")
    assert "jane.doe" not in out
    assert placeholder("email") in out
    remote = "git" + "@github.com:owner/repo.git"
    assert redact(remote) == remote
    assert redact("contact " + "a" + "@" + "b.io", emails=False) == "contact a@b.io"


def test_home_directory_paths_lose_the_user_name() -> None:
    assert redact("/Users/" + "minime/Library/Application Support/questionme") == (
        "/Users/<user>/Library/Application Support/questionme"
    )
    assert (
        redact("/home/" + "someone/.local/share/questionme")
        == "/home/<user>/.local/share/questionme"
    )
    assert redact("C:\\Users\\" + "someone\\AppData") == "C:\\Users\\<user>\\AppData"
    home = str(Path.home())
    if home not in ("/", ""):
        assert redact(home + "/notes.txt") in (
            "~/notes.txt",
            "/Users/<user>/notes.txt",
            "/home/<user>/notes.txt",
        )
    assert redact("/Users/" + "x/y", paths=False) == "/Users/x/y"


def test_registered_secrets_are_redacted_even_without_a_pattern() -> None:
    odd = "plainwords" + "butsecret42"
    register_secret(odd)
    assert redact(f"value={odd}!") == f"value={placeholder('registered_secret')}!"
    assert find_secrets(f"x {odd} y")[0].kind == "registered_secret"


def test_short_or_empty_registered_secrets_are_ignored() -> None:
    register_secret("abc")
    register_secret("")
    register_secret(None)
    assert redact("abc abc") == "abc abc"


def test_redaction_is_idempotent_and_keeps_the_specific_kind() -> None:
    text = (
        f"api_key={ANTHROPIC} Authorization: Bearer {OPENAI} "
        f"https://u:{'p' + BODY}@h/ ?token={BODY}"
    )
    once = redact(text)
    assert redact(once) == once
    assert placeholder("anthropic_key") in once
    assert placeholder("openai_key") in once


def test_plain_text_is_left_alone() -> None:
    text = (
        "Top pick AAPL call, strike 200, delta 0.42, cost $3.10; "
        "commit 3f2a9c1d4e5b6a7c8d9e0f1a2b3c4d5e6f7a8b9c"
    )
    assert redact(text) == text
    assert redact("") == ""


def test_find_secrets_reports_kinds_and_positions() -> None:
    text = f"a {ANTHROPIC} b {GITHUB_PAT}"
    findings = find_secrets(text)
    assert [f.kind for f in findings] == ["anthropic_key", "github_token"]
    assert text[findings[0].start : findings[0].end] == ANTHROPIC
    assert find_secrets("nothing here") == []


def test_redact_obj_replaces_values_under_secret_keys() -> None:
    data = {
        "api_key": 12345678,
        "nested": {"github_token": "x", "Authorization": "Bearer abc", "note": f"saw {OPENAI}"},
        "list": [{"password": "pw"}, "fine", ("t", ANTHROPIC)],
        "input_tokens": 1200,
        "max_tokens": 4096,
        "token_count": 5,
        "empty_secret": "",
        "user_agent": "QuestionMe " + "me" + "@" + "example.com",
    }
    out = redact_obj(data)
    secret = placeholder("secret_value")
    assert out["api_key"] == secret
    assert out["nested"]["github_token"] == secret
    assert out["nested"]["Authorization"] == secret
    assert out["nested"]["note"] == f"saw {placeholder('openai_key')}"
    assert out["list"][0]["password"] == secret
    assert out["list"][2] == ("t", placeholder("anthropic_key"))
    assert out["input_tokens"] == 1200
    assert out["max_tokens"] == 4096
    assert out["token_count"] == 5
    assert out["empty_secret"] == ""
    assert "example.com" not in out["user_agent"]
    assert data["api_key"] == 12345678  # input untouched


# --- logging ---------------------------------------------------------------


@pytest.fixture
def log_capture() -> Iterator[tuple[logging.Logger, list[str]]]:
    lines: list[str] = []

    class ListHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(self.format(record))

    logger = logging.getLogger("questionme.test.redact")
    logger.propagate = False
    logger.setLevel(logging.DEBUG)
    handler = ListHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logger.addHandler(handler)
    install_log_redaction([handler])
    try:
        yield logger, lines
    finally:
        uninstall_log_redaction()
        logger.removeHandler(handler)


def test_log_messages_and_arguments_are_redacted(
    log_capture: tuple[logging.Logger, list[str]],
) -> None:
    logger, lines = log_capture
    logger.info("calling %s with key %s", "https://x/?api_key=" + FRED, ANTHROPIC)
    logger.info({"headers": {"x-api-key": OPENAI}})
    joined = "\n".join(lines)
    assert FRED not in joined
    assert ANTHROPIC not in joined
    assert OPENAI not in joined
    assert placeholder("anthropic_key") in joined


def test_tracebacks_are_redacted(log_capture: tuple[logging.Logger, list[str]]) -> None:
    logger, lines = log_capture
    try:
        raise RuntimeError(f"provider rejected {ANTHROPIC}")
    except RuntimeError:
        logger.exception("model call failed")
    joined = "\n".join(lines)
    assert "RuntimeError" in joined
    assert ANTHROPIC not in joined
    assert placeholder("anthropic_key") in joined


def test_records_from_other_libraries_are_redacted_by_the_factory() -> None:
    lines: list[str] = []

    class ListHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(record.getMessage())

    lib = logging.getLogger("some.http.library")
    lib.propagate = False
    lib.setLevel(logging.DEBUG)
    handler = ListHandler()  # no RedactingFilter on this handler
    lib.addHandler(handler)
    install_log_redaction([])
    try:
        lib.debug("HTTP Request: GET https://api.example.com/v1?api_key=%s", FRED)
    finally:
        uninstall_log_redaction()
        lib.removeHandler(handler)
    assert FRED not in lines[0]


def test_bad_format_arguments_do_not_leak_or_crash(
    log_capture: tuple[logging.Logger, list[str]],
) -> None:
    logger, lines = log_capture
    logger.info("only one slot %s", ANTHROPIC, "extra")
    assert lines
    assert ANTHROPIC not in lines[-1]


def test_install_is_idempotent(log_capture: tuple[logging.Logger, list[str]]) -> None:
    logger, _ = log_capture
    handler = logger.handlers[0]
    install_log_redaction([handler])
    install_log_redaction([handler])
    assert sum(isinstance(f, RedactingFilter) for f in handler.filters) == 1


def test_redacting_formatter_wraps_another_formatter() -> None:
    formatter = RedactingFormatter(logging.Formatter("%(message)s"))
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "key %s", (GITHUB_PAT,), None)
    assert formatter.format(record) == f"key {placeholder('github_token')}"


# --- audit regressions -------------------------------------------------------


def test_camel_case_secret_keys_are_redacted_whole() -> None:
    token = "abcd1234" + "efgh5678"
    data = {
        "accessToken": token,
        "clientSecret": "zzzz" + "qqqq1111",
        "refreshToken": "r1",
        "maxTokens": 9,
    }
    out = redact_obj(data)
    secret = placeholder("secret_value")
    assert out == {
        "accessToken": secret,
        "clientSecret": secret,
        "refreshToken": secret,
        "maxTokens": 9,
    }


def test_camel_case_assignments_in_text_are_redacted() -> None:
    token = "abcd1234" + "efgh5678"
    out = redact('{"accessToken": "' + token + '", "inputTokens": 1200}')
    assert token not in out
    assert '"inputTokens": 1200' in out


@pytest.mark.parametrize(
    ("line", "leak"),
    [
        ("password=abc12", "abc12"),
        ("password=12345678", "12345678"),
        ('password="hunter two words"', "two words"),
        ("secret: 'a b; c'", "a b; c"),
        ("api_key = 42", "42"),
    ],
    ids=["short", "digits", "spaces", "separators", "numeric-key"],
)
def test_short_numeric_and_spaced_secret_values_are_redacted(line: str, leak: str) -> None:
    out = redact(line)
    assert leak not in out
    assert placeholder("secret_value") in out


def test_cookies_and_schemeless_authorization_are_redacted() -> None:
    out = redact("Cookie: session=abcdef123456; theme=dark")
    assert "abcdef123456" not in out
    assert out.startswith("Cookie: ")
    out = redact("Set-Cookie: sid=zyx987654321; Path=/; HttpOnly")
    assert "zyx987654321" not in out
    out = redact("Authorization: plainTokenValue123")
    assert "plainTokenValue123" not in out
    out = redact('{"Authorization": "Digest username=me, response=6629fae49393a053"}')
    assert "6629fae4" not in out


def test_makelogrecord_records_are_redacted_by_the_filter() -> None:
    install_log_redaction([])
    try:
        record = logging.makeLogRecord({"msg": "key %s", "args": (ANTHROPIC,)})
        RedactingFilter().filter(record)
    finally:
        uninstall_log_redaction()
    assert ANTHROPIC not in record.getMessage()
    assert placeholder("anthropic_key") in record.getMessage()


def test_empty_quoted_secret_does_not_swallow_the_rest_of_the_line() -> None:
    line = '{"token": "", "user": "bob", "note": "ok"}'
    assert redact(line, emails=False) == line
    out = redact("password=\"it's long\" next='kept'")
    assert "it's long" not in out
    assert "next='kept'" in out
