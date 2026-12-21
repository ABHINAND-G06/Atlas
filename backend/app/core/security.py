"""Password, token and cookie security helpers for Atlas."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from base64 import urlsafe_b64decode, urlsafe_b64encode

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_KEY_LENGTH = 32
SCRYPT_MAX_MEMORY = 64 * 1024 * 1024
SESSION_TOKEN_BYTES = 32
CSRF_TOKEN_BYTES = 24


def hash_password(password: str) -> str:
    """Hash one password with a random salt and return a portable string.

    The output format is ``scrypt$n$r$p$salt$hash``.  The format uses
    URL-safe Base64 encoding.
    """

    if not isinstance(password, str) or not password:
        raise ValueError("password must be a non-empty string")

    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        maxmem=SCRYPT_MAX_MEMORY,
        dklen=SCRYPT_KEY_LENGTH,
    )
    return "$".join(
        [
            "scrypt",
            str(SCRYPT_N),
            str(SCRYPT_R),
            str(SCRYPT_P),
            urlsafe_b64encode(salt).decode("ascii"),
            urlsafe_b64encode(derived).decode("ascii"),
        ]
    )


def verify_password(password: str, encoded_hash: str) -> bool:
    """Return True when the password matches the stored hash.

    Malformed hashes return False.  The function never raises for bad input.
    """

    try:
        algorithm, n_raw, r_raw, p_raw, salt_raw, hash_raw = encoded_hash.split("$")
        if algorithm != "scrypt":
            return False
        salt = urlsafe_b64decode(salt_raw.encode("ascii"))
        expected = urlsafe_b64decode(hash_raw.encode("ascii"))
        candidate = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n_raw),
            r=int(r_raw),
            p=int(p_raw),
            maxmem=SCRYPT_MAX_MEMORY,
            dklen=len(expected),
        )
        return hmac.compare_digest(candidate, expected)
    except (ValueError, TypeError, MemoryError):
        return False


def generate_session_token() -> str:
    """Return a new opaque session token."""

    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def generate_csrf_token() -> str:
    """Return a new CSRF token for the double-submit cookie pattern."""

    return secrets.token_urlsafe(CSRF_TOKEN_BYTES)


def token_digest(token: str) -> str:
    """Return a stable SHA-256 digest for storage lookup."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_equal(left: str, right: str) -> bool:
    """Compare two strings without leaking timing information."""

    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))
