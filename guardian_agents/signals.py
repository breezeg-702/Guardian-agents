"""Shared scam-script signal vocabulary.

Spotter (victim reports) and CrawlerScout (public-page intel) extract
with the SAME vocabulary, so PatternMatcher can match a fresh report
against crawler intel exactly as it matches past victim cases.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

URGENCY_PHRASES = [
    "within 1 hour", "act now", "immediately", "urgent", "final notice",
    "account will be locked", "verify now", "tap the link", "tap link",
    "dispute within", "expires today",
]
BRANDS = ["cash app", "paypal", "venmo", "zelle", "apple", "amazon", "bank"]
RAT_PERMISSIONS = {"accessibility", "device admin", "notification access"}

_URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+", re.IGNORECASE)
# Phone-shaped strings only; callers hash them, raw values never stored.
_PHONE_RE = re.compile(r"(?:\+?1[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-])\d{3}[\s.\-]\d{4}")


def extract_text_signals(text: str) -> dict[str, Any]:
    """Brands, urgency, amounts, link presence — the script fingerprint."""
    lowered = (text or "").lower()
    return {
        "brands": [b for b in BRANDS if b in lowered],
        "urgency": [p for p in URGENCY_PHRASES if p in lowered],
        "amounts": re.findall(r"\$ ?\d+(?:\.\d{2})?", text or ""),
        "has_link": bool(re.search(r"https?://|bit\.ly|tinyurl", lowered)),
    }


def extract_domains_and_url_patterns(text: str) -> tuple[list[str], list[str]]:
    """Domains + path shapes of URLs mentioned in text (no query strings,
    which can carry tokens/personal data — those are dropped)."""
    domains: list[str] = []
    patterns: list[str] = []
    for raw in _URL_RE.findall(text or ""):
        parsed = urlparse(raw.rstrip(".,;"))
        host = (parsed.hostname or "").lower()
        if not host:
            continue
        if host not in domains:
            domains.append(host)
        # Path shape: segments with digits/ids generalised.
        segments = [
            "{id}" if re.fullmatch(r"[\d\-_a-f]{6,}", seg, re.IGNORECASE) else seg
            for seg in parsed.path.split("/") if seg
        ]
        pattern = host + ("/" + "/".join(segments) if segments else "/")
        if pattern not in patterns:
            patterns.append(pattern)
    return domains[:20], patterns[:20]


def find_phone_shapes(text: str) -> list[str]:
    """Raw phone-shaped strings found in text. HASH before storing."""
    return _PHONE_RE.findall(text or "")
