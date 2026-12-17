# Guardian Agents — Architecture

## Flow

```
public pages ──▶ CrawlerScout ──┐ (intel, source=crawler)
                                ▼
report ──▶ Spotter ──▶ NumberChecker ──▶ PatternMatcher ──▶ WarningWriter ──▶ MemoryKeeper
              │              │                  │                                   │
              └──────────────┴──── shared memory store (one datapack) ────────────┘
```

CrawlerScout (`guardian_agents/crawler.py`) is the proactive sixth
agent: single-page fetches of configured URLs plus a small verified
public set (CISA phishing guidance, USA.gov scams), robots.txt obeyed
before any fetch, per-host rate limit (2s default), identifying
User-Agent, no logins/paywall bypass, private/loopback hosts refused
(localhost only behind an explicit demo flag). It extracts with the
shared signal vocabulary (`guardian_agents/signals.py` — same brands /
urgency / link signals Spotter uses) plus domains, URL path shapes
(query strings dropped), and phone hashes/shapes. Page text is never
stored. Intel cases carry `source="crawler"`, `verdict="INTEL"`;
PatternMatcher matches them like report cases and WarningWriter cites
the crawler when a match came from intel. Verified 2026-12-16:
synthetic-page intel → fresh-team match (local + Meko), real CISA page
stored as intel in the datapack.

Each agent is a small class with a single `run(...)` step; `GuardianTeam`
orchestrates them and records a human-readable decision trace line per step.
The trace is stored with the case, so any verdict can be replayed and
explained in under two minutes (auditability).

## Memory abstraction

`guardian_agents/memory.py` defines `MemoryStore` with three operations:
`add_case`, `all_cases`, `search`. Two backends implement it:

1. **`LocalJSONMemory`** — one JSON file. Every `GuardianTeam` instance
   pointed at the same path shares one memory, which is exactly how the
   demo proves the concept: Act 2 uses a brand-new team object whose only
   knowledge of Act 1 comes from the shared store. Works today, no
   credentials, stdlib only.
2. **`MekoMemory`** — the real Meko MCP context layer, datapack
   `guardian-agents` on Meko Cloud (`https://mcp.mekodata.ai/mcp`).
   Transport: direct MCP-over-HTTPS with `MEKO_API_KEY` from the
   environment, or an external MCP client command (`MEKO_MCP_CLIENT`)
   that injects its own credential. Mapping, verified live 2026-12-16:
   - datapack resolution → `datapack_list` by name, `datapack_create`
     only if missing
   - session/traces → `conversation_create` + `conversation_add_message`
     per verdict (reasoning carries the agent trace)
   - `add_case` → `memory_add` (case JSON embedded in memory text,
     verdict metadata attached)
   - `search` → `memory_search` (hybrid, cross-agent), keyword-scan
     fallback over `memory_get_all`
   - `all_cases` → `memory_get_all`, paged

`default_memory()` picks Meko when configured (env key/client, or the
Muse custom.meko connector client), local otherwise;
`GUARDIAN_MEMORY=local|meko` forces a backend. Tests and the local demo
never need secrets.

## Pattern matching

`PatternMatcher` retrieves candidate past cases from shared memory by
keyword (brand, RAT permissions, app name), then scores *script overlap*:
same brand, urgency language, link presence, RAT permission combo (weighted
double), same disguise app name, shared symptoms. Overlap ≥ 2 counts as the
same campaign. Sender identity is deliberately *not* part of the match —
rotating numbers is the attacker's whole trick.

## Privacy design

- Senders are SHA-256 hashed (salted, truncated) in `NumberChecker` before
  anything is persisted; raw numbers never reach the store (test-enforced).
- Verdicts warn that numbers may be spoofed and belong to innocent people.
- All bundled scenarios are synthetic: fictional 555 numbers,
  `example.invalid` links, invented app reports.

## Roadmap to submission (Jan 17, 2027)

1. ~~Provision Meko datapack; implement `MekoMemory`; prove Act 2
   against Meko~~ — done 2026-12-16 (datapack `guardian-agents`,
   Acts 1-2 verified live).
2. ~~CrawlerScout intel agent~~ — done 2026-12-16.
3. ~~Metrics: cold vs. remembered~~ — done 2026-12-16
   (`examples/benchmark.py`, `docs/METRICS.md`): rotated reskins
   25% → 75% SCAM verdicts from one seeded case, legit controls
   unaffected, sub-ms both modes (no speed claim).
4. Demo UI + recorded walkthrough under 5 minutes.
5. Submit by Jan 15 (two-day buffer).


## Wave 1 + Turncoat expansion

`guardian_agents/expansion.py` adds three agents over the same shared
memory:

- **CampaignCartographer (#7)** clusters SCAM/SUSPICIOUS/INTEL cases by
  script overlap (brand, urgency, link lure, domains/URL shapes, RAT
  permissions, app disguise, symptoms). Sender identity is excluded.
  Connected components become campaigns with channels, sources, edges,
  and a next-likely-move prediction.
- **ScamWeather** summarizes stored cases into rising/falling brands,
  channels, sources, and top urgency phrases.
- **RecoveryCaptain (#8)** maps incident events (`tapped_link`,
  `entered_password`, `shared_code`, `sent_money`, `installed_app`,
  `remote_access`) to a deduplicated, urgency-ordered recovery plan.
- **Handler (#9) / Turncoat Protocol** captures a synthetic scam agent
  in a sealed sandbox with fake replies/data, extracts moves and script
  fingerprints, stores intel tagged `source=turncoat`, and rebuilds the
  playbook as a defensive trainer/detector. It never contacts real
  people, accounts, money, or systems.

Demo: `python3 examples/demo_wave1.py` (Act 5 cross-channel campaign,
Scam Weather, RecoveryCaptain, Act 6 Turncoat). Tests: 16/16.
