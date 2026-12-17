"""The Guardian Agents.

CrawlerScout (hunts public pages for intel) feeds the same shared
memory the report pipeline reads:
Spotter -> NumberChecker -> PatternMatcher -> WarningWriter -> MemoryKeeper.
No single agent holds the full picture; the shared memory store does.
Blueprint mapping: Spotter=Scout, NumberChecker+PatternMatcher=Investigator,
WarningWriter=Warner, MemoryKeeper=Memory Keeper (+ decision trace/Auditor),
CrawlerScout=crawler scout.
"""
from __future__ import annotations

import time
from typing import Any

from .crawler import CrawlerScout
from .expansion import CampaignCartographer, Handler, RecoveryCaptain, ScamWeather
from .memory import MemoryStore, hash_identifier
from .signals import RAT_PERMISSIONS, extract_text_signals


class Spotter:
    """Extracts the script: brand, amount, urgency, link, symptom combo."""

    name = "Spotter"

    def run(self, report: dict[str, Any], trace: list[str]) -> dict[str, Any]:
        signals: dict[str, Any] = {"kind": report.get("kind", "text")}
        signals.update(extract_text_signals(report.get("text") or ""))
        amounts = signals["amounts"]
        # RAT-phone symptoms
        symptoms = report.get("symptoms") or []
        signals["symptoms"] = symptoms
        perms = {p.lower() for p in (report.get("permissions") or [])}
        signals["rat_permissions"] = sorted(perms & RAT_PERMISSIONS)
        signals["app_name"] = report.get("app_name")
        signals["sideloaded"] = bool(report.get("sideloaded"))
        trace.append(
            f"[{self.name}] brands={signals['brands']} urgency={signals['urgency']} "
            f"amounts={amounts} link={signals['has_link']} "
            f"symptoms={symptoms} rat_perms={signals['rat_permissions']}"
        )
        return signals


class NumberChecker:
    """Checks the sender/app identity — hashed, never stored raw."""

    name = "NumberChecker"

    def run(self, report: dict[str, Any], signals: dict[str, Any],
            memory: MemoryStore, trace: list[str]) -> dict[str, Any]:
        sender = report.get("sender") or report.get("app_name") or "unknown"
        sender_hash = hash_identifier(str(sender))
        seen_before = any(
            c.get("sender_hash") == sender_hash for c in memory.all_cases()
        )
        result = {
            "sender_hash": sender_hash,
            "sender_seen_before": seen_before,
            "likely_spoofed_or_fresh": not seen_before,
        }
        trace.append(
            f"[{self.name}] sender hashed ({sender_hash}), "
            f"seen_before={seen_before} — raw number never stored; "
            "it may be spoofed and belong to an innocent person."
        )
        return result


class PatternMatcher:
    """The shared-memory moment: has the team seen this script before?"""

    name = "PatternMatcher"

    def run(self, signals: dict[str, Any], memory: MemoryStore,
            trace: list[str]) -> dict[str, Any]:
        keywords = list(signals.get("brands") or [])
        if signals.get("rat_permissions"):
            keywords += ["rat", "accessibility", "device admin"]
        if signals.get("app_name"):
            keywords.append(str(signals["app_name"]).lower())
        past = memory.search(keywords) if keywords else []
        # A match needs script overlap, not just one shared word.
        matches = []
        for case in past:
            old = case.get("signals") or {}
            overlap = 0
            if set(old.get("brands") or []) & set(signals.get("brands") or []):
                overlap += 1
            if old.get("urgency") and signals.get("urgency"):
                overlap += 1
            if old.get("has_link") and signals.get("has_link"):
                overlap += 1
            if set(old.get("rat_permissions") or []) & set(signals.get("rat_permissions") or []):
                overlap += 2
            if old.get("app_name") and old.get("app_name") == signals.get("app_name"):
                overlap += 1
            if set(old.get("symptoms") or []) & set(signals.get("symptoms") or []):
                overlap += 1
            if overlap >= 2:
                matches.append({"case_id": case.get("case_id"), "overlap": overlap,
                                "verdict": case.get("verdict"),
                                "source": case.get("source", "report"),
                                "source_url": case.get("source_url")})
        result = {"matches": matches, "remembered": bool(matches)}
        if matches:
            via = (" (includes CrawlerScout intel gathered before any "
                   "victim reported)" if any(
                       m.get("source") == "crawler" for m in matches) else "")
            trace.append(
                f"[{self.name}] SHARED-MEMORY MATCH: {matches} — same script, "
                f"new sender. The team remembers.{via}"
            )
        else:
            trace.append(f"[{self.name}] no prior case matches this script (cold).")
        return result


class WarningWriter:
    """Plain-language verdict + what to do instead."""

    name = "WarningWriter"

    def run(self, report: dict[str, Any], signals: dict[str, Any],
            match: dict[str, Any], trace: list[str]) -> dict[str, Any]:
        score = 0
        if signals.get("brands"):
            score += 1
        if signals.get("urgency"):
            score += 2
        if signals.get("has_link"):
            score += 1
        if len(signals.get("rat_permissions") or []) >= 2:
            score += 3
        if signals.get("sideloaded"):
            score += 1
        if len(signals.get("symptoms") or []) >= 2:
            score += 2
        if match.get("remembered"):
            score += 3
        verdict = "SCAM" if score >= 4 else ("SUSPICIOUS" if score >= 2 else "LIKELY OK")

        if signals.get("rat_permissions"):
            warning = (
                "RAT LIKELY — 1) Airplane mode NOW (cut the phone-home) "
                "2) Screenshot the app + permissions 3) Revoke device admin, "
                "then accessibility 4) Uninstall 5) Change passwords from a "
                "clean device."
            )
        elif verdict == "SCAM":
            if any(m.get("source") == "crawler" for m in match.get("matches") or []):
                remembered = (" This script matches intel CrawlerScout gathered "
                              "from public pages before it reached you.")
            elif match.get("remembered"):
                remembered = " This exact script was seen before from a different number."
            else:
                remembered = ""
            warning = (
                f"SCAM —{remembered} Don't tap the link. Check the app directly, "
                "forward the text to 7726, then block. The number may be "
                "spoofed and belong to an innocent person."
            )
        elif verdict == "SUSPICIOUS":
            warning = "SUSPICIOUS — don't tap links; verify through the official app/site."
        else:
            warning = "No strong scam signals. Stay alert for urgency + links."
        trace.append(f"[{self.name}] score={score} verdict={verdict}")
        return {"verdict": verdict, "score": score, "warning": warning}


class MemoryKeeper:
    """Writes the case + decision trace into shared memory for the team."""

    name = "MemoryKeeper"

    def run(self, report: dict[str, Any], signals: dict[str, Any],
            sender: dict[str, Any], match: dict[str, Any],
            decision: dict[str, Any], trace: list[str],
            memory: MemoryStore) -> dict[str, Any]:
        case = {
            "case_id": f"case-{int(time.time() * 1000)}",
            "kind": report.get("kind", "text"),
            "source": "report",
            "sender_hash": sender["sender_hash"],
            "signals": signals,
            "matches": match["matches"],
            "verdict": decision["verdict"],
            "score": decision["score"],
            "warning": decision["warning"],
            "trace": list(trace),
            "synthetic": True,
        }
        memory.add_case(case)
        trace.append(
            f"[{self.name}] case {case['case_id']} stored in shared memory "
            f"(verdict={case['verdict']}); next fresh agent will remember it."
        )
        case["trace"] = list(trace)
        return case


class GuardianTeam:
    """Nine agents, one shared memory: CrawlerScout hunts public intel,
    five agents work reports, CampaignCartographer maps campaigns,
    RecoveryCaptain plans recovery, and Handler runs Turncoat Protocol."""

    def __init__(self, memory: MemoryStore, crawler: CrawlerScout | None = None) -> None:
        self.memory = memory
        self.crawler_scout = crawler or CrawlerScout(memory)
        self.spotter = Spotter()
        self.number_checker = NumberChecker()
        self.pattern_matcher = PatternMatcher()
        self.warning_writer = WarningWriter()
        self.memory_keeper = MemoryKeeper()
        self.campaign_cartographer = CampaignCartographer(memory)
        self.scam_weather_agent = ScamWeather(memory)
        self.recovery_captain = RecoveryCaptain()
        self.handler = Handler(memory)

    def crawl(self, urls: list[str] | None = None) -> list[dict[str, Any]]:
        """CrawlerScout pass: store public-page intel in shared memory."""
        return self.crawler_scout.crawl(urls)

    def campaign_map(self) -> dict[str, Any]:
        """CampaignCartographer pass over everything shared memory holds."""
        return self.campaign_cartographer.run()

    def scam_weather(self) -> dict[str, Any]:
        """Scam Weather early-warning summary from shared memory."""
        return self.scam_weather_agent.report()

    def recovery_plan(self, incident: dict[str, Any] | list[str]) -> dict[str, Any]:
        """RecoveryCaptain ordered plan for an incident already underway."""
        return self.recovery_captain.plan(incident)

    def turncoat_capture(self, attacker: Any | None = None) -> dict[str, Any]:
        """Handler captures a synthetic playbook in a sealed sandbox."""
        return self.handler.capture(attacker)

    def investigate(self, report: dict[str, Any]) -> dict[str, Any]:
        started = time.perf_counter()
        trace: list[str] = []
        signals = self.spotter.run(report, trace)
        sender = self.number_checker.run(report, signals, self.memory, trace)
        match = self.pattern_matcher.run(signals, self.memory, trace)
        decision = self.warning_writer.run(report, signals, match, trace)
        case = self.memory_keeper.run(
            report, signals, sender, match, decision, trace, self.memory
        )
        case["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
        case["remembered"] = match["remembered"]
        return case
