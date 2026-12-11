"""Shared test data that always passes the app's own rules.

A random password from `secrets.token_urlsafe` alone has no digit about one time in 40,
and the password rule (8+ characters, a letter and a digit) then refuses the user with a
422: a test that fails now and then on the same code. Use these, not raw random values,
for any field the app validates.
"""

import secrets


def strong_password() -> str:
    """A unique password that always has a letter, a digit and 8+ characters."""
    return f"Pw1-{secrets.token_urlsafe(12)}"
