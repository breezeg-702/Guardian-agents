"""Wave 1 + Turncoat expansion agents.

CampaignCartographer (#7) connects stored cases into attacker campaigns.
RecoveryCaptain (#8) turns an incident into an ordered recovery plan.
The Handler (#9) runs the Turncoat Protocol: a synthetic scam playbook is
captured in a sealed sandbox, interrogated with fake data, and rebuilt as
defensive intel/training. It never contacts real people or systems.
"""
from __future__ import annotations

import time
from collections import Counter, defaultdict
from typing import Any

from .memory import MemoryStore
from .signals import extract_domains_and_url_patterns, extract_text_signals


def _signals(case: dict[str, Any]) -> dict[str, Any]:
    return case.get("signals") or {}


def _overlap(a: dict[str, Any], b: dict[str, Any]) -> tuple[int, list[str]]:
    """Script overlap between two cases; sender identity is excluded."""
    sa, sb = _signals(a), _signals(b)
    score = 0
    reasons: list[str] = []
    shared_brands = sorted(set(sa.get("brands") or []) & set(sb.get("brands") or []))
    if shared_brands:
        score += 1
        reasons.append("brand:" + ",".join(shared_brands))
    if sa.get("urgency") and sb.get("urgency"):
        score += 1
        reasons.append("urgency-script")
    if sa.get("has_link") and sb.get("has_link"):
        score += 1
        reasons.append("link-lure")
    shared_domains = sorted(set(sa.get("domains") or []) & set(sb.get("domains") or []))
    if shared_domains:
        score += 2
        reasons.append("domain:" + ",".join(shared_domains))
    shared_patterns = sorted(
        set(sa.get("url_patterns") or []) & set(sb.get("url_patterns") or [])
    )
    if shared_patterns:
        score += 1
        reasons.append("url-shape:" + ",".join(shared_patterns))
    shared_rat = sorted(
        set(sa.get("rat_permissions") or []) & set(sb.get("rat_permissions") or [])
    )
    if shared_rat:
        score += 2
        reasons.append("rat-permissions:" + ",".join(shared_rat))
    if sa.get("app_name") and sa.get("app_name") == sb.get("app_name"):
        score += 1
        reasons.append("app-disguise:" + str(sa["app_name"]))
    shared_symptoms = sorted(set(sa.get("symptoms") or []) & set(sb.get("symptoms") or []))
    if shared_symptoms:
        score += 1
        reasons.append("symptoms:" + ",".join(shared_symptoms))
    return score, reasons


class CampaignCartographer:
    """Agent #7: connect cases into campaigns across channels/time."""

    name = "CampaignCartographer"

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory

    def run(self) -> dict[str, Any]:
        cases = [
            c for c in self.memory.all_cases()
            if c.get("verdict") in {"SCAM", "SUSPICIOUS", "INTEL"}
        ]
        parent = list(range(len(cases)))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(x: int, y: int) -> None:
            rx, ry = find(x), find(y)
            if rx != ry:
                parent[ry] = rx

        edges: list[dict[str, Any]] = []
        for i in range(len(cases)):
            for j in range(i + 1, len(cases)):
                score, reasons = _overlap(cases[i], cases[j])
                if score >= 2:
                    union(i, j)
                    edges.append({
                        "from": cases[i].get("case_id"),
                        "to": cases[j].get("case_id"),
                        "overlap": score,
                        "reasons": reasons,
                    })

        groups: dict[int, list[int]] = defaultdict(list)
        for i in range(len(cases)):
            groups[find(i)].append(i)

        campaigns: list[dict[str, Any]] = []
        for number, indexes in enumerate(
            sorted(groups.values(), key=lambda xs: (-len(xs), xs[0])), start=1
        ):
            group = [cases[i] for i in indexes]
            brands = Counter(
                brand for case in group for brand in (_signals(case).get("brands") or [])
            )
            channels = Counter(str(case.get("kind") or "unknown") for case in group)
            sources = Counter(str(case.get("source") or "report") for case in group)
            domains = sorted({
                domain for case in group
                for domain in (_signals(case).get("domains") or [])
            })
            case_ids = [case.get("case_id") for case in group]
            group_edges = [
                edge for edge in edges
                if edge["from"] in case_ids and edge["to"] in case_ids
            ]
            campaigns.append({
                "campaign_id": f"campaign-{number}",
                "case_ids": case_ids,
                "case_count": len(group),
                "brands": [name for name, _ in brands.most_common()],
                "channels": dict(channels),
                "sources": dict(sources),
                "domains": domains,
                "edges": group_edges,
                "next_likely_move": self._next_move(group, channels),
                "summary": self._summary(number, group, brands, channels, sources),
            })

        return {
            "agent": self.name,
            "cases_examined": len(cases),
            "campaigns": campaigns,
            "trace": [
                f"[{self.name}] examined {len(cases)} cases; "
                f"found {len(campaigns)} campaign(s). Sender identity excluded."
            ],
        }

    @staticmethod
    def _next_move(group: list[dict[str, Any]], channels: Counter) -> str:
        if any(_signals(case).get("rat_permissions") for case in group):
            return "Expect the same RAT disguise under a new app name; check permissions first."
        if len(channels) >= 3:
            return "Campaign is cross-channel; warn the circle before the next channel switch."
        if "text" in channels and "call" not in channels:
            return "Expect a follow-up call or DM pretending to be support; use the callback rule."
        return "Expect the same script from a rotated sender with a changed amount."

    @staticmethod
    def _summary(number: int, group: list[dict[str, Any]], brands: Counter,
                 channels: Counter, sources: Counter) -> str:
        brand_text = ", ".join(name for name, _ in brands.most_common()) or "unknown brand"
        channel_text = ", ".join(sorted(channels)) or "unknown channel"
        source_text = ", ".join(sorted(sources)) or "report"
        return (
            f"Campaign #{number}: {len(group)} case(s), brand(s) {brand_text}, "
            f"channel(s) {channel_text}, source(s) {source_text}."
        )


class ScamWeather:
    """Early-warning summary over stored reports and crawler/turncoat intel."""

    name = "ScamWeather"

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory

    def report(self) -> dict[str, Any]:
        cases = [
            c for c in self.memory.all_cases()
            if c.get("verdict") in {"SCAM", "SUSPICIOUS", "INTEL"}
        ]
        midpoint = len(cases) // 2
        earlier, recent = cases[:midpoint], cases[midpoint:]

        def brand_counts(items: list[dict[str, Any]]) -> Counter:
            return Counter(
                brand for case in items
                for brand in (_signals(case).get("brands") or [])
            )

        earlier_counts, recent_counts = brand_counts(earlier), brand_counts(recent)
        brands = sorted(set(earlier_counts) | set(recent_counts))
        rising = [
            brand for brand in brands
            if recent_counts[brand] > earlier_counts[brand]
        ]
        falling = [
            brand for brand in brands
            if recent_counts[brand] < earlier_counts[brand]
        ]
        channels = Counter(str(case.get("kind") or "unknown") for case in cases)
        sources = Counter(str(case.get("source") or "report") for case in cases)
        urgency = Counter(
            phrase for case in cases
            for phrase in (_signals(case).get("urgency") or [])
        )
        headline_brand = recent_counts.most_common(1)[0][0] if recent_counts else None
        headline = (
            f"Watch for {headline_brand} script reskins."
            if headline_brand else "No scam weather yet; memory is quiet."
        )
        return {
            "agent": self.name,
            "cases_examined": len(cases),
            "headline": headline,
            "rising_brands": rising,
            "falling_brands": falling,
            "channels": dict(channels),
            "sources": dict(sources),
            "top_urgency_phrases": [phrase for phrase, _ in urgency.most_common(5)],
            "trace": [f"[{self.name}] {headline}"],
        }


class RecoveryCaptain:
    """Agent #8: ordered recovery plan after something already happened."""

    name = "RecoveryCaptain"

    _PLANS: dict[str, list[str]] = {
        "tapped_link": [
            "Close the page; do not enter anything else.",
            "Screenshot the message/page for evidence, then block/report the sender.",
            "If you entered a password, change it from a clean device and revoke sessions.",
            "Watch the targeted account for resets, new payees, and unfamiliar devices.",
        ],
        "entered_password": [
            "From a clean device, change the password immediately.",
            "Turn on or reset two-factor authentication; prefer an authenticator/passkey.",
            "Revoke other sessions and review recovery email/phone settings.",
            "Change reused passwords on email and banking first.",
        ],
        "shared_code": [
            "Call the bank/provider using the number on the card or official app now.",
            "Ask for a freeze/lock and session revocation.",
            "Change the password from a clean device and review recent activity.",
            "Never share another code; legitimate support does not need it.",
        ],
        "sent_money": [
            "Call the bank/payment app immediately and ask for a fraud freeze/recall attempt.",
            "Save transaction IDs, receipts, screenshots, and the full timeline.",
            "Change passwords from a clean device and revoke sessions.",
            "Report to the platform and local police non-emergency if money is gone.",
            "Place a credit freeze if identity details were shared.",
        ],
        "installed_app": [
            "Turn on airplane mode to cut phone-home traffic.",
            "Screenshot the app name and permissions for evidence.",
            "Revoke device admin, then accessibility/notification access.",
            "Uninstall the app; restart and watch battery/data behavior.",
            "Change important passwords from a clean device.",
        ],
        "remote_access": [
            "Disconnect Wi-Fi/data and end the remote session immediately.",
            "Call the bank from another phone and request a freeze.",
            "Do not use the affected device for banking until it is cleaned/reset.",
            "Change passwords from a clean device and revoke sessions.",
            "Preserve screenshots/logs for the evidence packet.",
        ],
    }

    def plan(self, incident: dict[str, Any] | list[str]) -> dict[str, Any]:
        if isinstance(incident, dict):
            events = incident.get("events") or []
            if incident.get("event"):
                events = [incident["event"], *events]
        else:
            events = list(incident)
        normalized = [str(event).strip().lower().replace(" ", "_") for event in events]
        steps: list[str] = []
        unknown: list[str] = []
        for event in normalized:
            plan = self._PLANS.get(event)
            if plan is None:
                unknown.append(event)
                continue
            for step in plan:
                if step not in steps:
                    steps.append(step)
        if not steps:
            steps = [
                "Stop interacting with the sender and preserve screenshots.",
                "Verify through the official app/site or a trusted contact.",
                "Tell Guardian Agents exactly what happened: tapped, paid, installed, or shared a code.",
            ]
        return {
            "agent": self.name,
            "events": normalized,
            "unknown_events": unknown,
            "steps": steps,
            "trace": [f"[{self.name}] built {len(steps)}-step recovery plan."],
        }


class SyntheticScamAgent:
    """Deterministic synthetic attacker used only inside the sandbox."""

    def __init__(self, script: list[str] | None = None) -> None:
        self.script = script or [
            "Cash App Alert: $169.89 charge. Tap the link to dispute within 1 hour: https://example.invalid/dispute",
            "Your account will be locked. Verify now to stop the charge.",
            "Stay on this chat and send the code we text you so support can reverse it.",
        ]
        self.turn = 0

    def respond(self, _sandbox_reply: str) -> str | None:
        if self.turn >= len(self.script):
            return None
        message = self.script[self.turn]
        self.turn += 1
        return message


class Handler:
    """Agent #9: Turncoat Protocol in a sealed, fake-data sandbox."""

    name = "Handler"
    sandbox_replies = [
        "I see a charge I do not recognize. What happens next?",
        "I am nervous. Is there a safer way to check?",
        "I will not send codes or money. What are you asking me to do?",
    ]

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory

    def capture(self, attacker: SyntheticScamAgent | None = None) -> dict[str, Any]:
        attacker = attacker or SyntheticScamAgent()
        transcript: list[dict[str, str]] = []
        captured_messages: list[str] = []
        for reply in self.sandbox_replies:
            message = attacker.respond(reply)
            if message is None:
                break
            captured_messages.append(message)
            transcript.append({"sandbox": reply, "captured_agent": message})

        combined = "\n".join(captured_messages)
        signals = extract_text_signals(combined)
        domains, url_patterns = extract_domains_and_url_patterns(combined)
        signals.update({
            "kind": "turncoat_sandbox",
            "symptoms": [],
            "rat_permissions": [],
            "app_name": None,
            "sideloaded": False,
            "domains": domains,
            "url_patterns": url_patterns,
            "moves": self._moves(captured_messages),
        })
        case = {
            "case_id": f"turncoat-{int(time.time() * 1000)}",
            "kind": "turncoat_sandbox",
            "source": "turncoat",
            "sender_hash": "sandbox-synthetic",
            "signals": signals,
            "matches": [],
            "verdict": "INTEL",
            "score": 0,
            "warning": (
                "Turncoat intel captured in a sealed sandbox with fake data. "
                "Use it to recognize and train against the script."
            ),
            "trace": [
                f"[{self.name}] captured synthetic playbook in sealed sandbox; "
                "no real people, accounts, money, or systems contacted.",
                f"[{self.name}] extracted moves={signals['moves']} "
                f"brands={signals['brands']} urgency={signals['urgency']}.",
                f"[{self.name}] recruited playbook as defensive trainer/detector intel.",
            ],
            "synthetic": True,
        }
        self.memory.add_case(case)
        trainer = self._trainer(signals)
        return {
            "agent": self.name,
            "contained": True,
            "contacted_real_systems": False,
            "transcript": transcript,
            "case": case,
            "trainer": trainer,
            "trace": case["trace"],
        }

    @staticmethod
    def _moves(messages: list[str]) -> list[str]:
        moves: list[str] = []
        text = "\n".join(messages).lower()
        checks = [
            ("fake-charge-hook", ("charge", "alert")),
            ("link-lure", ("tap the link", "http")),
            ("lockout-threat", ("locked", "verify now")),
            ("secrecy-pressure", ("stay on this chat", "do not tell")),
            ("code-theft-ask", ("send the code", "one-time code")),
            ("payment-ask", ("gift card", "send money", "pay")),
        ]
        for move, needles in checks:
            if any(needle in text for needle in needles):
                moves.append(move)
        return moves

    @staticmethod
    def _trainer(signals: dict[str, Any]) -> dict[str, Any]:
        brands = ", ".join(signals.get("brands") or ["unknown brand"])
        return {
            "title": f"Spot the {brands} turncoat script",
            "lessons": [
                "A surprise charge plus a link is the hook; open the real app yourself.",
                "Lockout threats are pressure, not proof.",
                "Never send one-time codes to someone who contacted you first.",
                "Break the script: hang up, wait, and call a trusted number/contact.",
            ],
            "detector_keywords": sorted({
                *(signals.get("brands") or []),
                *(signals.get("urgency") or []),
                *(signals.get("moves") or []),
            }),
        }
