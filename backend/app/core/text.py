"""Text helpers: search normalization (Latin + Cyrillic, TZ M3), phone numbers, e-mail, log masking (TZ 9)."""

from __future__ import annotations

import re

_APOSTROPHES = re.compile(r"['‘’ʻʼ`´]")
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)
_SPACES = re.compile(r"\s+")

# Uzbek + Russian Cyrillic -> simplified Latin used only for search matching.
_CYR2LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh",
    "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g",
    "ҳ": "h",
}  # fmt: skip


def cyr_to_lat(text: str) -> str:
    return "".join(_CYR2LAT.get(ch, ch) for ch in text.lower())


def normalize_search(text: str | None) -> str:
    """Lowercase, Cyrillic->Latin, drop apostrophe variants (o' / oʻ / o`), collapse spaces.

    "Bugʻdoy", "bug'doy", "Буғдой" all become "bugdoy".
    """
    if not text:
        return ""
    s = cyr_to_lat(text)
    s = _APOSTROPHES.sub("", s)
    s = s.replace("ye", "e")  # Cyrillic "е" at word start is written "ye" in Latin
    s = _NON_WORD.sub(" ", s)
    return _SPACES.sub(" ", s).strip()


def build_search_text(*parts: str | None) -> str:
    return " | ".join(p for p in (normalize_search(x) for x in parts) if p)


class PhoneError(ValueError):
    pass


def normalize_phone(raw: str) -> str:
    """Return +998XXXXXXXXX or raise PhoneError. Accepts 9-digit local or 12-digit 998... forms."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 9:
        digits = "998" + digits
    if len(digits) != 12 or not digits.startswith("998"):
        raise PhoneError("invalid_phone")
    return "+" + digits


def mask_phone(phone: str | None) -> str:
    if not phone or len(phone) < 8:
        return "***"
    return f"{phone[:6]}***{phone[-4:]}"


class EmailError(ValueError):
    pass


# Pragmatic check (no DNS lookups): one "@", no spaces, a dot in the domain, sane length.
_EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")


def normalize_email(raw: str | None) -> str:
    """Trim + lowercase. 'User@Gmail.com ' and 'user@gmail.com' are the same account."""
    email = (raw or "").strip().lower()
    if len(email) > 254 or not _EMAIL_RE.match(email) or ".." in email:
        raise EmailError("invalid_email")
    local = email.split("@", 1)[0]
    if len(local) > 64 or local.startswith(".") or local.endswith("."):
        raise EmailError("invalid_email")
    return email


def mask_email(email: str | None) -> str:
    """'abdulla@gmail.com' -> 'a***@gmail.com' (logs must not contain full personal data, TZ 9)."""
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    return f"{local[:1]}***@{domain}"
