"""Secrets: model keys and tokens, kept in the system keychain or environment variables.

Secrets never go in the settings file, the database, an export, a backup or a bundle. They
are read in this order, and the first match wins:

1. ``QUESTIONME_<NAME>`` environment variable (for example ``QUESTIONME_ANTHROPIC_API_KEY``).
2. The provider's usual variable where there is one (``ANTHROPIC_API_KEY``,
   ``OPENAI_API_KEY``, ``FRED_API_KEY``, ``BLS_API_KEY``, ``BEA_API_KEY``,
   ``FINRA_API_CLIENT_ID``, ``FINRA_API_CLIENT_SECRET``, ``GITHUB_TOKEN``).
3. The system keychain through :mod:`keyring` (the macOS Keychain on a Mac), service
   ``questionme``, account = the secret's name.

Set ``QUESTIONME_NO_KEYRING=1`` to skip the keychain entirely (CI, containers, tests).

Values are wrapped in :class:`pydantic.SecretStr` so they never print by accident, and every
value read is registered with the log redactor (``questionme.privacy``) when that module is
installed, so it is scrubbed even where it matches no known key pattern.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from pydantic import SecretStr

from questionme.i18n import tr

KEYRING_SERVICE = "questionme"
NO_KEYRING_ENV = "QUESTIONME_NO_KEYRING"
MAX_SECRET_LENGTH = 4096


class SecretName(StrEnum):
    ANTHROPIC_API_KEY = "anthropic_api_key"
    OPENAI_API_KEY = "openai_api_key"
    OPENAI_COMPATIBLE_API_KEY = "openai_compatible_api_key"
    """Key for an OpenAI-compatible server; most local servers need none."""
    FRED_API_KEY = "fred_api_key"
    BLS_API_KEY = "bls_api_key"
    """Optional BLS registration key: raises the daily limit from 25 to 500 queries."""
    BEA_API_KEY = "bea_api_key"
    """BEA's 36-character UserID, free from apps.bea.gov/API/signup."""
    FINRA_CLIENT_ID = "finra_client_id"
    """Client id of a FINRA API (public) credential; needed for every FINRA dataset."""
    FINRA_CLIENT_SECRET = "finra_client_secret"  # noqa: S105 - the secret's name
    GITHUB_TOKEN = "github_token"  # noqa: S105 - the secret's name, not its value
    """Read-only token for the GitHub connector."""
    MINGSTREET_TOKEN = "mingstreet_token"  # noqa: S105 - name, not value


#: Environment variables checked for each secret, in order.
ENV_VARS: dict[SecretName, tuple[str, ...]] = {
    SecretName.ANTHROPIC_API_KEY: ("QUESTIONME_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY"),
    SecretName.OPENAI_API_KEY: ("QUESTIONME_OPENAI_API_KEY", "OPENAI_API_KEY"),
    SecretName.OPENAI_COMPATIBLE_API_KEY: ("QUESTIONME_OPENAI_COMPATIBLE_API_KEY",),
    SecretName.FRED_API_KEY: ("QUESTIONME_FRED_API_KEY", "FRED_API_KEY"),
    SecretName.BLS_API_KEY: ("QUESTIONME_BLS_API_KEY", "BLS_API_KEY"),
    SecretName.BEA_API_KEY: ("QUESTIONME_BEA_API_KEY", "BEA_API_KEY"),
    SecretName.FINRA_CLIENT_ID: ("QUESTIONME_FINRA_CLIENT_ID", "FINRA_API_CLIENT_ID"),
    SecretName.FINRA_CLIENT_SECRET: (
        "QUESTIONME_FINRA_CLIENT_SECRET",
        "FINRA_API_CLIENT_SECRET",
    ),
    SecretName.GITHUB_TOKEN: ("QUESTIONME_GITHUB_TOKEN", "GITHUB_TOKEN"),
    SecretName.MINGSTREET_TOKEN: ("QUESTIONME_MINGSTREET_TOKEN",),
}

#: Shapes that are almost certainly credentials. Used to refuse secrets in places that are
#: not secret (the settings file, exports, bundles). ``questionme.privacy`` has the fuller
#: set used for logs; this list is kept small so it has no false positives on settings.
SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"-----BEGIN[A-Z0-9 ]*PRIVATE KEY"),
    re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{35,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"\bhf_[A-Za-z0-9]{30,}"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{20,}"),
)


def looks_like_secret(text: str) -> bool:
    """True if ``text`` contains something shaped like a key or token."""
    return any(p.search(text) for p in SECRET_PATTERNS)


class SecretError(RuntimeError):
    pass


class MissingSecretError(SecretError):
    def __init__(self, name: SecretName) -> None:
        self.name = name
        env = " / ".join(ENV_VARS[name])
        super().__init__(
            tr(
                "No {name} found. Run `questionme setup` to store it in the keychain, or set "
                "{env}.",
                name=name.value,
                env=env,
            )
        )


class KeychainUnavailableError(SecretError):
    pass


class SecretSource(StrEnum):
    ENV = "env"
    KEYCHAIN = "keychain"


@dataclass(frozen=True)
class FoundSecret:
    name: SecretName
    value: SecretStr
    source: SecretSource
    env_var: str | None = None

    @property
    def where(self) -> str:
        """Where the value came from, for display. Never the value itself."""
        if self.source is SecretSource.ENV:
            return tr("environment variable {name}", name=self.env_var)
        return tr("system keychain (service {service})", service=repr(KEYRING_SERVICE))


def _register_with_redactor(value: str) -> None:
    """Tell the log redactor about a secret value, if the privacy module is installed."""
    try:
        from questionme.privacy import register_secret  # type: ignore[attr-defined]
    except ImportError:  # pragma: no cover - depends on whether W1 is installed
        return
    try:
        register_secret(value)
    except Exception:  # pragma: no cover - redaction must never break secret loading
        return


def _clean(value: str, max_length: int = MAX_SECRET_LENGTH) -> str:
    value = value.strip()
    if not value:
        raise SecretError(tr("empty value"))
    if len(value) > max_length:
        raise SecretError(tr("value is too long to be a key"))
    if any(ch in value for ch in "\r\n\x00"):
        raise SecretError(tr("value contains a line break; paste the key on one line"))
    return value


class SecretStore:
    """Reads and writes secrets. Construct one per process (cheap; holds no values)."""

    def __init__(
        self,
        *,
        environ: Mapping[str, str] | None = None,
        keyring_backend: Any | None = None,
        use_keyring: bool | None = None,
    ) -> None:
        self._environ = environ if environ is not None else os.environ
        self._backend = keyring_backend
        if use_keyring is None:
            use_keyring = self._environ.get(NO_KEYRING_ENV, "").strip().lower() not in {
                "1",
                "true",
                "yes",
            }
        self._use_keyring = use_keyring

    # -- keychain ------------------------------------------------------------------------

    def _keyring(self) -> Any | None:
        """The keyring backend, or ``None`` when there is no usable one."""
        if not self._use_keyring:
            return None
        if self._backend is not None:
            return self._backend
        try:
            import keyring
            from keyring.backends import fail, null
        except ImportError:  # pragma: no cover - keyring is a dependency
            return None
        backend = keyring.get_keyring()
        if isinstance(backend, fail.Keyring | null.Keyring):
            return None
        return backend

    def keychain_available(self) -> bool:
        return self._keyring() is not None

    def keychain_name(self) -> str:
        backend = self._keyring()
        if backend is None:
            return "none"
        return getattr(backend, "name", type(backend).__name__)

    # -- reads ---------------------------------------------------------------------------

    def get(self, name: SecretName) -> FoundSecret | None:
        for var in ENV_VARS[name]:
            raw = self._environ.get(var)
            if raw and raw.strip():
                value = raw.strip()
                _register_with_redactor(value)
                return FoundSecret(name, SecretStr(value), SecretSource.ENV, var)
        backend = self._keyring()
        if backend is None:
            return None
        try:
            raw = backend.get_password(KEYRING_SERVICE, name.value)
        except Exception:  # a locked or broken keychain reads as "not there"
            return None
        if not raw:
            return None
        _register_with_redactor(raw)
        return FoundSecret(name, SecretStr(raw), SecretSource.KEYCHAIN)

    def in_keychain(self, name: SecretName) -> bool:
        """Whether the keychain holds ``name``, whatever the environment says. Background
        runs (the scheduler, Claude's apps) see only the keychain."""
        backend = self._keyring()
        if backend is None:
            return False
        try:
            return bool(backend.get_password(KEYRING_SERVICE, name.value))
        except Exception:
            return False

    def lookup(self, name: str) -> str | None:
        """A secret by the name a setting gives (for connectors that name their token).

        ``name`` may be a known secret (``github_token``) or one of its environment
        variables (``GITHUB_TOKEN``), read in the usual order; any other name is read from
        the environment variable of that name, then from the keychain item of that name
        under the ``questionme`` service.
        """
        name = name.strip()
        if not name or len(name) > 200 or any(c.isspace() for c in name):
            return None
        for known, variables in ENV_VARS.items():
            if name.lower() == known.value or name in variables:
                found = self.get(known)
                return found.value.get_secret_value() if found is not None else None
        raw = self._environ.get(name)
        if raw and raw.strip():
            _register_with_redactor(raw.strip())
            return raw.strip()
        backend = self._keyring()
        if backend is None:
            return None
        try:
            raw = backend.get_password(KEYRING_SERVICE, name)
        except Exception:
            return None
        if not raw:
            return None
        _register_with_redactor(raw)
        return raw

    def require(self, name: SecretName) -> SecretStr:
        found = self.get(name)
        if found is None:
            raise MissingSecretError(name)
        return found.value

    def status(self) -> dict[SecretName, FoundSecret | None]:
        """Where each secret is set (values stay wrapped)."""
        return {name: self.get(name) for name in SecretName}

    def known_values(self) -> list[str]:
        """Every secret value currently set, for leak checks on files QuestionMe writes."""
        return [f.value.get_secret_value() for f in self.status().values() if f is not None]

    # -- writes --------------------------------------------------------------------------

    def set(self, name: SecretName, value: str) -> None:
        """Store ``value`` in the keychain. Raises :class:`KeychainUnavailableError`."""
        value = _clean(value)
        backend = self._keyring()
        if backend is None:
            raise KeychainUnavailableError(
                tr(
                    "No system keychain is available here. Set {env} in your environment instead.",
                    env=ENV_VARS[name][0],
                )
            )
        try:
            backend.set_password(KEYRING_SERVICE, name.value, value)
        except Exception as exc:
            raise KeychainUnavailableError(
                tr(
                    "The keychain refused to store {name}: {error}",
                    name=name.value,
                    error=type(exc).__name__,
                )
            ) from None
        _register_with_redactor(value)

    # -- other keychain items (OAuth tokens) --------------------------------------------------

    def get_raw(self, account: str) -> str | None:
        """A keychain item that is not a named secret (OAuth tokens, for example)."""
        backend = self._keyring()
        if backend is None:
            return None
        try:
            raw = backend.get_password(KEYRING_SERVICE, account)
        except Exception:
            return None
        return raw or None

    def set_raw(self, account: str, value: str, *, max_length: int = MAX_SECRET_LENGTH) -> None:
        value = _clean(value, max_length)
        backend = self._keyring()
        if backend is None:
            raise KeychainUnavailableError(
                tr("No system keychain is available here, so the sign-in cannot be kept.")
            )
        try:
            backend.set_password(KEYRING_SERVICE, account, value)
        except Exception as exc:
            raise KeychainUnavailableError(
                tr(
                    "The keychain refused to store {name}: {error}",
                    name=account,
                    error=type(exc).__name__,
                )
            ) from None

    def delete_raw(self, account: str) -> None:
        backend = self._keyring()
        if backend is None:
            return
        try:
            backend.delete_password(KEYRING_SERVICE, account)
        except Exception:
            return

    def delete(self, name: SecretName) -> bool:
        backend = self._keyring()
        if backend is None:
            return False
        try:
            backend.delete_password(KEYRING_SERVICE, name.value)
        except Exception:
            return False
        return True


def contains_known_secret(text: str, values: list[str]) -> bool:
    """True if ``text`` contains any of ``values`` or anything shaped like a key."""
    return looks_like_secret(text) or any(v and len(v) >= 8 and v in text for v in values)
