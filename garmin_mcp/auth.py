"""Garmin Connect authentication, shared across all garmin-mcp tools.

Logs in once per process and caches the session token to disk (via garth,
under the hood of garminconnect) so subsequent runs don't need to
re-authenticate or re-prompt for MFA unless the cached token itself has
expired or been revoked.
"""
from __future__ import annotations

import os
from pathlib import Path

from garminconnect import Garmin

TOKEN_STORE = Path(__file__).resolve().parent.parent / ".garmin_tokens"

_client: Garmin | None = None


def _prompt_mfa() -> str:
    code = os.environ.get("GARMIN_MFA_CODE")
    if code:
        return code
    return input("Enter Garmin MFA code: ")


def get_client() -> Garmin:
    """Return a logged-in Garmin client, reusing the cached token store when possible."""
    global _client
    if _client is not None:
        return _client

    email = os.environ.get("GARMIN_EMAIL")
    password = os.environ.get("GARMIN_PASSWORD")
    if not email or not password:
        raise RuntimeError(
            "GARMIN_EMAIL and GARMIN_PASSWORD must be set (see .env.example)."
        )

    garmin = Garmin(email=email, password=password, prompt_mfa=_prompt_mfa)
    garmin.login(tokenstore=str(TOKEN_STORE))
    _client = garmin
    return garmin


def reset_client() -> None:
    """Drop the cached in-process client (does not clear the on-disk token store)."""
    global _client
    _client = None


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    client = get_client()
    print(f"Logged in as: {client.get_full_name()}")
    print(f"Token store: {TOKEN_STORE}")
