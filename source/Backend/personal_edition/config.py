from __future__ import annotations

import os
import re


OWNER_EMAIL_ENV = "PERSONAL_OWNER_EMAIL"
OWNER_ROLE_ENV = "PERSONAL_OWNER_ROLE"
OWNER_EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def owner_email() -> str:
    value = str(os.getenv(OWNER_EMAIL_ENV) or "").strip().lower()
    if not value or not OWNER_EMAIL_PATTERN.fullmatch(value):
        raise RuntimeError("PERSONAL_OWNER_EMAIL_REQUIRED")
    return value


def owner_role() -> str:
    value = str(os.getenv(OWNER_ROLE_ENV) or "admin").strip().lower()
    if value not in {"admin", "owner"}:
        raise RuntimeError("PERSONAL_OWNER_ROLE_INVALID")
    return value


ALLOWED_SYMBOLS = ("EURUSD", "XAUUSD")

