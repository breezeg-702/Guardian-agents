"""CrawlerScout — the sixth Guardian Agent.

Victim reports teach the team after someone is targeted. CrawlerScout
hunts first: it fetches a small set of PUBLIC scam-awareness /
blocklist pages (plus URLs Aaron configures), extracts scam-script
signals with the shared vocabulary, and stores them in shared memory
tagged ``source="crawler"``. When a matching text later lands,
PatternMatcher cites the crawler intel — memory that grew from the
wild, not just from reports.

Politeness / safety rules, enforced in code:
- Public pages only: http(s), no credentials in URL, no private /
  loopback hosts (unless ``allow_local=True`` for the synthetic demo),
  no logins, no paywall bypass — a 401/403 is a stop, not a challenge.
- robots.txt is fetched and obeyed for our User-Agent before any page
  fetch; if robots can't be read (other than 404 = no rules), we skip.
- Clear User-Agent identifying the bot and its purpose.
- Per-host rate limit (default: one fetch per 2s per host, robots
  included), single-page fetches, response size capped, text only.
- No personal data collection: we store script signals, domains, URL
  path shapes (query strings dropped), and phone numbers ONLY as
  hashes + digit-shape. Page body text itself is never stored.
"""
from __future__ import annotations

import html
import ipaddress
import re
import time
import urllib.error
import urllib.request
import urllib.robotparser
from typing import Any, Callable
from urllib.parse import urlparse

from .memory import MemoryStore, hash_identifier
from .signals import (
    extract_domains_and_url_patterns,
    extract_text_signals,
    find_phone_shapes,
)

USER_AGENT = (
    "GuardianAgents-CrawlerScout/0.1 "
    "(public scam-awareness research; respects robots.txt)"
)
MAX_BYTES = 512_000
DEFAULT_MIN_INTERVAL_S = 2.0

# Small, verified-public scam-awareness pages (no login, robots-checked
# at fetch time like everything else). Aaron-configured URLs are added
# on top of these, never crawled beyond the exact page given.
DEFAULT_PUBLIC_PAGES = [
    # Verified fetchable + robots-allowed 2026-12-16. (consumer.ftc.gov
    # answered 503 to bots, so it is deliberately NOT a default.)
    "https://www.cisa.gov/secure-our-world/recognize-and-report-phishing",
    "https://www.usa.gov/scams-and-fraud",
]

# fetcher(url, headers) -> (status, content_type, body_bytes, final_url)
Fetcher = Callable[[str, dict[str, str]], tuple[int, str, bytes, str]]


def _urllib_fetcher(url: str, headers: dict[str, str]) -> tuple[int, str, bytes, str]:
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return (
                response.status,
                response.headers.get_content_type(),
                response.read(MAX_BYTES + 1),
                response.geturl(),
            )
    except urllib.error.HTTPError as error:
        return error.code, "", b"", url


def _is_private_host(host: str) -> bool:
    if host in ("localhost",) or host.endswith(".local"):
        return True
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        return False  # a DNS name; resolution is the fetcher's business


def html_to_text(body: bytes) -> str:
    text = body.decode("utf-8", errors="replace")
    text = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


class CrawlerScout:
    """Fetches public pages politely and files intel into shared memory."""

    name = "CrawlerScout"

    def __init__(
        self,
        memory: MemoryStore,
        fetcher: Fetcher | None = None,
        min_interval_s: float = DEFAULT_MIN_INTERVAL_S,
        allow_local: bool = False,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.memory = memory
        self.fetcher = fetcher or _urllib_fetcher
        self.min_interval_s = min_interval_s
        self.allow_local = allow_local
        self._sleep = sleep
        self._clock = clock
        self._last_fetch: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}

    # -- politeness ---------------------------------------------------
    def _throttle(self, host: str) -> None:
        last = self._last_fetch.get(host)
        if last is not None:
            wait = self.min_interval_s - (self._clock() - last)
            if wait > 0:
                self._sleep(wait)
        self._last_fetch[host] = self._clock()

    def _fetch(self, url: str) -> tuple[int, str, bytes, str]:
        self._throttle(urlparse(url).hostname or "")
        return self.fetcher(url, {"User-Agent": USER_AGENT,
                                   "Accept": "text/html, text/plain"})

    def robots_allows(self, url: str) -> bool:
        """True only if robots.txt permits our UA to fetch this URL."""
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots:
            parser: urllib.robotparser.RobotFileParser | None = None
            try:
                status, _, body, _ = self._fetch(origin + "/robots.txt")
            except Exception:
                status, body = 0, b""
            if status == 200:
                parser = urllib.robotparser.RobotFileParser()
                parser.parse(body.decode("utf-8", errors="replace").splitlines())
            elif status == 404:
                parser = urllib.robotparser.RobotFileParser()
                parser.parse([])  # no robots.txt = no restrictions
            # Any other outcome: parser stays None -> we do not fetch.
            self._robots[origin] = parser
        parser = self._robots[origin]
        return parser is not None and parser.can_fetch(USER_AGENT, url)

    # -- intel extraction ---------------------------------------------
    def extract_intel(self, url: str, text: str) -> dict[str, Any]:
        signals = extract_text_signals(text)
        domains, url_patterns = extract_domains_and_url_patterns(text)
        phone_hashes, phone_shapes = [], []
        for raw in find_phone_shapes(text):
            digest = hash_identifier(raw)
            if digest not in phone_hashes:
                phone_hashes.append(digest)
                digits = sum(ch.isdigit() for ch in raw)
                phone_shapes.append(f"{digits}-digit")
        signals.update({
            "kind": "crawler_intel",
            "symptoms": [],
            "rat_permissions": [],
            "app_name": None,
            "sideloaded": False,
            "domains": domains,
            "url_patterns": url_patterns,
            "phone_hashes": phone_hashes[:20],
            "phone_shapes": sorted(set(phone_shapes)),
        })
        return signals

    # -- main entry -----------------------------------------------------
    def crawl_page(self, url: str, trace: list[str] | None = None) -> dict[str, Any] | None:
        """Fetch ONE public page, store its intel case, return it.

        Returns None (and stores nothing) if the URL is not public,
        robots.txt disallows it, or the fetch is not clean public text.
        """
        trace = trace if trace is not None else []
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in ("http", "https") or not host or parsed.username:
            trace.append(f"[{self.name}] skip {url}: not a public http(s) URL")
            return None
        if _is_private_host(host) and not self.allow_local:
            trace.append(f"[{self.name}] skip {url}: private/loopback host")
            return None
        if not self.robots_allows(url):
            trace.append(f"[{self.name}] skip {url}: robots.txt disallows / unreadable")
            return None
        try:
            status, content_type, body, final_url = self._fetch(url)
        except Exception as error:  # network hiccup: skip, never retry-loop
            trace.append(f"[{self.name}] skip {url}: fetch failed ({type(error).__name__})")
            return None
        if status != 200:
            trace.append(f"[{self.name}] skip {url}: HTTP {status} (no bypass attempts)")
            return None
        if content_type not in ("text/html", "text/plain", ""):
            trace.append(f"[{self.name}] skip {url}: content-type {content_type}")
            return None
        text = html_to_text(body[:MAX_BYTES])
        signals = self.extract_intel(final_url, text)
        case = {
            "case_id": f"intel-{int(time.time() * 1000)}",
            "kind": "crawler_intel",
            "source": "crawler",
            "source_url": final_url,
            # The page itself is the sender; store only its hash.
            "sender_hash": hash_identifier(final_url),
            "signals": signals,
            "matches": [],
            "verdict": "INTEL",
            "score": 0,
            "warning": "Crawler intel: script signals from a public page, "
                       "stored so future reports can match before harm.",
            "trace": list(trace),
            "synthetic": False,
        }
        self.memory.add_case(case)
        trace.append(
            f"[{self.name}] intel {case['case_id']} stored from {final_url}: "
            f"brands={signals['brands']} urgency={signals['urgency']} "
            f"domains={signals['domains'][:5]} "
            f"phone_hashes={len(signals['phone_hashes'])} (hash-only)"
        )
        case["trace"] = list(trace)
        return case

    def crawl(self, urls: list[str] | None = None) -> list[dict[str, Any]]:
        """Crawl configured URLs (default: the verified public pages).

        One page per URL, rate-limited per host — never link-following.
        """
        trace: list[str] = []
        cases = []
        for url in urls if urls is not None else DEFAULT_PUBLIC_PAGES:
            case = self.crawl_page(url, trace)
            if case is not None:
                cases.append(case)
        return cases
