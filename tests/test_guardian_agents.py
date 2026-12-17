"""Stdlib unittest suite: pattern matching + shared memory.

    python3 -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardian_agents import GuardianTeam, LocalJSONMemory
from guardian_agents.memory import hash_identifier
from guardian_agents.scenarios import (
    ACT1_SCAM_TEXT, ACT2_SCAM_TEXT_ROTATED,
    ACT3_RAT_PHONE, ACT3_RAT_PHONE_SECOND_VICTIM,
)


class GuardianAgentsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory.json"

    def tearDown(self):
        self.tmp.cleanup()

    def team(self):
        return GuardianTeam(LocalJSONMemory(self.path))

    def test_cold_scam_text_is_flagged(self):
        case = self.team().investigate(ACT1_SCAM_TEXT)
        self.assertEqual(case["verdict"], "SCAM")
        self.assertFalse(case["remembered"])

    def test_fresh_agent_remembers_rotated_number(self):
        self.team().investigate(ACT1_SCAM_TEXT)
        # Brand-new team + memory object, same shared store.
        case = self.team().investigate(ACT2_SCAM_TEXT_ROTATED)
        self.assertTrue(case["remembered"])
        self.assertEqual(case["verdict"], "SCAM")
        self.assertIn("seen before", case["warning"])

    def test_raw_number_never_stored(self):
        self.team().investigate(ACT1_SCAM_TEXT)
        blob = self.path.read_text()
        self.assertNotIn("555-010-1001", blob)
        self.assertNotIn("5550101001", blob)
        self.assertIn(hash_identifier("+1-555-010-1001"), blob)

    def test_rat_phone_flagged_and_remembered(self):
        first = self.team().investigate(ACT3_RAT_PHONE)
        self.assertEqual(first["verdict"], "SCAM")
        self.assertIn("Airplane mode", first["warning"])
        second = self.team().investigate(ACT3_RAT_PHONE_SECOND_VICTIM)
        self.assertTrue(second["remembered"])

    def test_benign_text_not_flagged(self):
        case = self.team().investigate({
            "kind": "text", "sender": "+1-555-010-2222",
            "text": "Hey, dinner at 7 still good?",
        })
        self.assertEqual(case["verdict"], "LIKELY OK")

    def test_memory_search(self):
        memory = LocalJSONMemory(self.path)
        GuardianTeam(memory).investigate(ACT1_SCAM_TEXT)
        self.assertEqual(len(memory.search(["cash app"])), 1)
        self.assertEqual(len(memory.search(["nonexistent"])), 0)


if __name__ == "__main__":
    unittest.main()


class FakeMekoTransport:
    """In-memory stand-in for the Meko MCP tools MekoMemory calls."""

    def __init__(self):
        self.memories = []
        self.calls = []

    def call(self, name, arguments):
        self.calls.append(name)
        if name == "conversation_create":
            return {"id": "conv-1"}
        if name == "datapack_list":
            return [{"datapack_name": "guardian-agents",
                     "datapack_id": "dp-1"}]
        if name == "memory_add":
            self.memories.append(arguments["text"])
            return {"results": [{"id": "m1", "event": "ADD"}]}
        if name == "conversation_add_message":
            return {"id": "msg-1"}
        if name == "memory_get_all":
            return {"memories": [{"data": t} for t in self.memories],
                    "total_pages": 1}
        if name == "memory_search":
            query = arguments["query"].lower()
            return {"results": [
                {"memory": t} for t in self.memories
                if any(word in t.lower() for word in query.split())
            ]}
        raise AssertionError(f"unexpected tool {name}")


class MekoMemoryTest(unittest.TestCase):
    def test_meko_backend_round_trip_and_match(self):
        from guardian_agents import MekoMemory

        transport = FakeMekoTransport()
        memory = MekoMemory(transport=transport)
        self.assertEqual(memory.datapack_id, "dp-1")
        first = GuardianTeam(memory).investigate(ACT1_SCAM_TEXT)
        self.assertEqual(first["verdict"], "SCAM")
        # Fresh team + fresh MekoMemory, same datapack transport.
        memory2 = MekoMemory(transport=transport)
        second = GuardianTeam(memory2).investigate(ACT2_SCAM_TEXT_ROTATED)
        self.assertTrue(second["remembered"])
        self.assertIn("memory_add", transport.calls)
        self.assertIn("memory_search", transport.calls)
        blob = " ".join(transport.memories)
        self.assertNotIn("555-010-1001", blob)


class CrawlerScoutTest(unittest.TestCase):
    """CrawlerScout: robots, extraction, hash-only, intel match."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory.json"

    def tearDown(self):
        self.tmp.cleanup()

    def team(self):
        return GuardianTeam(LocalJSONMemory(self.path))

    def _fetcher(self, pages, calls):
        def fetch(url, headers):
            calls.append((url, headers.get("User-Agent", "")))
            return pages.get(url, (404, "text/plain", b"", url))
        return fetch

    def _scout(self, pages, calls=None, **kw):
        from guardian_agents import CrawlerScout
        memory = LocalJSONMemory(self.path)
        kw.setdefault("min_interval_s", 0)
        scout = CrawlerScout(memory, fetcher=self._fetcher(pages, calls if calls is not None else []),
                             **kw)
        return scout, memory

    def test_robots_disallow_blocks_fetch(self):
        from guardian_agents.scenarios import ACT4_CRAWLER_PAGE_HTML
        calls = []
        scout, memory = self._scout({
            "https://alerts.example.org/robots.txt":
                (200, "text/plain", b"User-agent: *\nDisallow: /private\n",
                 "https://alerts.example.org/robots.txt"),
            "https://alerts.example.org/private/page":
                (200, "text/html", ACT4_CRAWLER_PAGE_HTML,
                 "https://alerts.example.org/private/page"),
        }, calls)
        self.assertIsNone(scout.crawl_page("https://alerts.example.org/private/page"))
        self.assertEqual(memory.all_cases(), [])
        # Page itself was never fetched — only robots.txt.
        self.assertEqual([u for u, _ in calls],
                         ["https://alerts.example.org/robots.txt"])
        self.assertIn("GuardianAgents-CrawlerScout", calls[0][1])

    def test_extraction_and_hash_only_storage(self):
        from guardian_agents.scenarios import ACT4_CRAWLER_PAGE_HTML
        scout, memory = self._scout({
            "https://alerts.example.org/robots.txt":
                (404, "text/plain", b"", "https://alerts.example.org/robots.txt"),
            "https://alerts.example.org/alerts":
                (200, "text/html", ACT4_CRAWLER_PAGE_HTML,
                 "https://alerts.example.org/alerts"),
        })
        case = scout.crawl_page("https://alerts.example.org/alerts")
        self.assertEqual(case["source"], "crawler")
        self.assertEqual(case["verdict"], "INTEL")
        signals = case["signals"]
        self.assertIn("cash app", signals["brands"])
        self.assertIn("tap the link", signals["urgency"])
        self.assertIn("example.invalid", signals["domains"])
        self.assertIn("example.invalid/dispute", signals["url_patterns"])
        blob = self.path.read_text()
        self.assertNotIn("555-010-1001", blob)      # raw number never stored
        self.assertNotIn("token=secret123", blob)   # query strings dropped
        self.assertIn(hash_identifier("+1-555-010-1001"), blob)

    def test_fresh_team_matches_crawler_intel(self):
        from guardian_agents.scenarios import (
            ACT4_CRAWLER_PAGE_HTML, ACT4_VICTIM_TEXT_AFTER_INTEL)
        scout, _ = self._scout({
            "https://alerts.example.org/robots.txt":
                (404, "text/plain", b"", "https://alerts.example.org/robots.txt"),
            "https://alerts.example.org/alerts":
                (200, "text/html", ACT4_CRAWLER_PAGE_HTML,
                 "https://alerts.example.org/alerts"),
        })
        scout.crawl_page("https://alerts.example.org/alerts")
        # Fresh team, never saw a victim case — only crawler intel exists.
        case = self.team().investigate(ACT4_VICTIM_TEXT_AFTER_INTEL)
        self.assertTrue(case["remembered"])
        self.assertEqual(case["verdict"], "SCAM")
        self.assertTrue(any(m["source"] == "crawler" for m in case["matches"]))
        self.assertIn("intel CrawlerScout gathered", case["warning"])

    def test_private_host_and_non200_skipped(self):
        scout, memory = self._scout({
            "https://alerts.example.org/robots.txt":
                (404, "text/plain", b"", "https://alerts.example.org/robots.txt"),
            "https://alerts.example.org/paywalled":
                (403, "text/html", b"login", "https://alerts.example.org/paywalled"),
        })
        self.assertIsNone(scout.crawl_page("http://127.0.0.1/admin"))
        self.assertIsNone(scout.crawl_page("https://alerts.example.org/paywalled"))
        self.assertEqual(memory.all_cases(), [])

    def test_rate_limit_sleeps_between_same_host_fetches(self):
        sleeps = []
        now = [1000.0]
        scout, _ = self._scout({
            "https://alerts.example.org/robots.txt":
                (404, "text/plain", b"", "https://alerts.example.org/robots.txt"),
            "https://alerts.example.org/a":
                (200, "text/html", b"<p>Cash App urgent</p>",
                 "https://alerts.example.org/a"),
        }, min_interval_s=2.0, sleep=sleeps.append, clock=lambda: now[0])
        scout.crawl_page("https://alerts.example.org/a")
        self.assertTrue(sleeps and sleeps[0] > 0)


class Wave1TurncoatTest(unittest.TestCase):
    """Campaign map, scam weather, recovery, and Turncoat Protocol."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory.json"

    def tearDown(self):
        self.tmp.cleanup()

    def team(self):
        return GuardianTeam(LocalJSONMemory(self.path))

    def test_campaign_cartographer_stitches_cross_channel_cases(self):
        from guardian_agents.scenarios import ACT5_CROSS_CHANNEL_REPORTS
        team = self.team()
        for report in ACT5_CROSS_CHANNEL_REPORTS:
            team.investigate(report)
        campaign_map = team.campaign_map()
        self.assertEqual(campaign_map["cases_examined"], 3)
        self.assertEqual(len(campaign_map["campaigns"]), 1)
        campaign = campaign_map["campaigns"][0]
        self.assertEqual(campaign["case_count"], 3)
        self.assertEqual(set(campaign["channels"]), {"text", "email", "social_dm"})
        self.assertIn("cash app", campaign["brands"])
        self.assertTrue(campaign["edges"])
        self.assertIn("cross-channel", campaign["next_likely_move"])

    def test_scam_weather_summarizes_wave(self):
        from guardian_agents.scenarios import ACT5_CROSS_CHANNEL_REPORTS
        team = self.team()
        for report in ACT5_CROSS_CHANNEL_REPORTS:
            team.investigate(report)
        weather = team.scam_weather()
        self.assertEqual(weather["cases_examined"], 3)
        self.assertIn("cash app", weather["headline"])
        self.assertEqual(weather["channels"]["email"], 1)

    def test_recovery_captain_orders_and_dedupes_steps(self):
        plan = self.team().recovery_plan(["sent_money", "shared_code"])
        self.assertTrue(any("fraud freeze" in step for step in plan["steps"]))
        self.assertTrue(any("Never share another code" in step for step in plan["steps"]))
        self.assertEqual(len(plan["steps"]), len(set(plan["steps"])))

    def test_turncoat_capture_is_contained_and_recruited(self):
        from guardian_agents import SyntheticScamAgent
        from guardian_agents.scenarios import ACT6_TURNCOAT_SCRIPT
        team = self.team()
        result = team.turncoat_capture(SyntheticScamAgent(ACT6_TURNCOAT_SCRIPT))
        self.assertTrue(result["contained"])
        self.assertFalse(result["contacted_real_systems"])
        self.assertEqual(result["case"]["source"], "turncoat")
        self.assertEqual(result["case"]["verdict"], "INTEL")
        self.assertIn("code-theft-ask", result["case"]["signals"]["moves"])
        self.assertIn("cash app", result["trainer"]["title"])
        blob = self.path.read_text()
        self.assertNotIn("555-010", blob)
        # Turncoat intel is now shared memory a fresh team can match.
        fresh = self.team().investigate(ACT2_SCAM_TEXT_ROTATED)
        self.assertTrue(fresh["remembered"])
