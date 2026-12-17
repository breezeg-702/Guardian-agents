"""CrawlerScout demo: intel first, victim second (stdlib only).

    python3 examples/demo_crawler.py           # synthetic local page
    python3 examples/demo_crawler.py --live    # + ONE real public page
    python3 examples/demo_crawler.py --meko    # store intel in Meko

Act 4: CrawlerScout fetches a public scam-awareness page (here a
synthetic one served on localhost; --live adds the CISA phishing page),
stores script intel tagged source=crawler, then a FRESH team meets a
matching scam text from a never-seen number and matches it from
crawler intel alone — warned before any victim ever reported.
"""
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardian_agents import CrawlerScout, GuardianTeam, LocalJSONMemory
from guardian_agents.crawler import DEFAULT_PUBLIC_PAGES
from guardian_agents.scenarios import (
    ACT4_CRAWLER_PAGE_HTML, ACT4_VICTIM_TEXT_AFTER_INTEL,
)


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/robots.txt":
            body, ctype = b"User-agent: *\nAllow: /\n", "text/plain"
        else:
            body, ctype = ACT4_CRAWLER_PAGE_HTML, "text/html"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    live = "--live" in sys.argv
    use_meko = "--meko" in sys.argv
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page_url = f"http://127.0.0.1:{server.server_port}/alerts"

    with tempfile.TemporaryDirectory() as tmp:
        if use_meko:
            from guardian_agents import MekoMemory
            memory = MekoMemory()
            print(f"Shared memory: Meko datapack {memory.datapack_name}")
        else:
            memory = LocalJSONMemory(Path(tmp) / "guardian_memory.json")
            print("Shared memory: local JSON (use --meko for the datapack)")

        print("\n=== ACT 4a — CrawlerScout hunts public intel ===")
        scout = CrawlerScout(memory, allow_local=True)  # demo page is local
        intel = scout.crawl_page(page_url)
        for line in (intel or {}).get("trace", []):
            print(" ", line)
        assert intel and intel["source"] == "crawler", "intel not stored"

        if live:
            print("\n=== ACT 4b — one real public page (robots-checked) ===")
            real = CrawlerScout(memory).crawl([DEFAULT_PUBLIC_PAGES[0]])
            for case in real:
                print(f"  stored intel from {case['source_url']}: "
                      f"brands={case['signals']['brands']}")
            if not real:
                print("  (page skipped — robots/fetch said no; that's the rule)")

        print("\n=== ACT 4c — victim text arrives, fresh team ===")
        case = GuardianTeam(memory).investigate(ACT4_VICTIM_TEXT_AFTER_INTEL)
        for line in case["trace"]:
            print(" ", line)
        print(f"  VERDICT: {case['verdict']} (score {case['score']}, "
              f"remembered={case['remembered']})")
        print(f"  WARNING: {case['warning']}")
        assert case["remembered"] and any(
            m["source"] == "crawler" for m in case["matches"]
        ), "no crawler-intel match"
        print("\nMemory grew from the wild — the warning beat the victim.")
    server.shutdown()


if __name__ == "__main__":
    main()
