# Guardian Agents 🛡️

**ContextCon: Remember Everything · Theme 03 — Agentic Fraud Detection, "Remember the Attacker"**

> A team of AI agents that share one memory of scams — so when a scammer
> changes numbers, the team still remembers the script, and the next person
> gets warned in seconds.

Scammers rotate numbers, spoof caller ID, and reskin the same script. A
single agent working one report cold sees a stranger. A *team* sharing one
memory sees a campaign. Guardian Agents is that team: nine specialised
agents, one shared context layer (**Meko**, by YugabyteDB), and a decision
trace for every verdict.

## The team

| Agent | Job |
|---|---|
| **Spotter** | Extracts the script: brand impersonated, amount, urgency language, link, or RAT symptom/permission combo |
| **NumberChecker** | Hashes the sender (raw numbers are never stored), checks if it's been seen, flags likely spoofed/fresh |
| **PatternMatcher** | Searches shared memory — has the team seen this script before, from any number? |
| **WarningWriter** | Plain-language verdict + what to do instead |
| **MemoryKeeper** | Writes the case, verdict, warning, and decision trace into shared memory for every future agent |
| **CrawlerScout** | Hunts first: fetches public scam-awareness pages (robots.txt obeyed, rate-limited, no logins) and files script intel tagged `source=crawler`, so reports can match intel gathered before any victim reported |
| **CampaignCartographer** | Agent #7: stitches cases across text/email/DM/call into one attacker campaign graph and predicts the next move |
| **RecoveryCaptain** | Agent #8: ordered recovery plan if someone tapped, paid, installed, shared a code, or gave remote access |
| **Handler** | Agent #9: Turncoat Protocol — captures a synthetic scam playbook in a sealed sandbox, interrogates it with fake data, and recruits it as defensive intel/training |

No single agent holds the full picture. The shared memory does.

## How Meko shared memory is used

Every case flows through one governed **datapack** named
`guardian-agents` on Meko Cloud (the local JSON backend in this repo is
the credential-free stand-in with the identical interface):

- **Conversations** — one `conversation_create` session per team run;
  each verdict is logged with `conversation_add_message`
- **Shared memory** — cases stored via `memory_add` (signals, verdict,
  warning, trace; sender hashed), recalled cross-agent via
  `memory_search` and listed via `memory_get_all`
- **Datapack** — resolved by name via `datapack_list`, created via
  `datapack_create` only if missing
- **Decision traces** — the per-agent trace is stored with every case
  and replayed in the demo close

`MekoMemory` in `guardian_agents/memory.py` speaks MCP over HTTPS to
`https://mcp.mekodata.ai/mcp`. Set `MEKO_API_KEY` in your environment
(optionally `MEKO_ENDPOINT`, `MEKO_DATAPACK_ID` / `MEKO_DATAPACK_NAME`),
or point `MEKO_MCP_CLIENT` at an MCP client command that injects its
own credential. Keys are never committed or hardcoded. Verified live
2026-12-16: Act 1 stored in the datapack, Act 2 (fresh team, rotated
number) matched it from Meko memory alone.

## Run it (stdlib only, no installs)

```bash
python3 examples/demo.py                 # local-memory demo below
python3 examples/demo_meko.py            # same Acts 1-2 against real Meko
python3 examples/demo_crawler.py         # Act 4: crawler intel -> fresh-team match
python3 examples/demo_crawler.py --live --meko  # + real CISA page into Meko
python3 examples/demo_wave1.py           # Acts 5-6: campaign + Turncoat
python3 examples/benchmark.py            # cold vs. remembered metrics
python3 -m unittest discover -s tests -v # test suite
```

Requires Python 3.10+. No pip installs, no credentials for the local demo.

## Demo script (<5 minutes)

- **Act 1 — scam text, cold.** A fake "Cash App" alert arrives. The team
  works it from zero: verdict SCAM, warning drafted, case saved to memory.
- **Act 2 — same script, rotated number, different amount.** A *fresh*
  agent team that never saw Act 1 opens the shared memory, recognises the
  script instantly, and flags it: *"This exact script was seen before from
  a different number."* That's shared memory on screen.
- **Act 3 — RAT phone.** A fake "System Update" app holding accessibility +
  device admin + notification access, phone hot, data spiking at 3AM. The
  team names it and writes the safe-order cleanup (airplane mode → revoke
  admin → revoke accessibility → uninstall). A second victim is recognised
  from memory before the camera light ever flickers.
- **Act 4 — CrawlerScout hunts first.** Before any victim reports,
  CrawlerScout fetches a public scam-awareness page (robots-checked,
  polite rate limit, clear User-Agent), extracts the script signals,
  and stores intel tagged `source=crawler`. A fresh team then meets a
  matching text from a never-seen number and matches it from crawler
  intel alone: *"This script matches intel CrawlerScout gathered from
  public pages before it reached you."* Memory that grows from the
  wild, not just from reports.
- **Act 5 — one campaign, three channels.** The same Cash App script
  arrives by text, email, and social DM. CampaignCartographer stitches
  them into Campaign #1, Scam Weather names the wave, and RecoveryCaptain
  gives the ordered plan for a tapped link + shared code.
- **Act 6 — The Turncoat.** Handler captures a synthetic scam agent in a
  sealed sandbox, interrogates its playbook with fake replies, stores
  turncoat intel in shared memory, and recruits it as a defensive
  trainer: *"We don't just remember the attacker. We capture the
  playbook and recruit it."*
- **Close — the trace.** Replay decisions from stored traces and show
  cold vs. remembered: time-to-verdict and context used.

## Judging-criteria mapping

| Criterion | Weight | How Guardian Agents answers it |
|---|---|---|
| Use of Meko | 30% | All five context surfaces used visibly: conversations, shared memory, knowledge, artifacts (warnings), decision traces |
| Impact & usefulness | 25% | A real problem for real people — scam texts and RATs hitting family and community groups |
| Technical execution | 20% | Working multi-agent system, clean public repo, stdlib-only demo, tests |
| Innovation | 15% | Memory as a shield: the attacker changes identity, the script can't hide |
| Presentation | 10% | Act 1 → Act 2 payoff demo, docs, measured cold-vs-remembered numbers |

## Privacy guardrails (built in, said out loud in the demo)

- **Numbers are hashed, never stored raw.** Numbers get spoofed; innocent
  people own them. Every verdict carries that warning.
- **No doxxing, no private owner lookups.** We remember *scripts*, not people.
- **Synthetic data only** in this repo and the demo (fictional 555 numbers,
  `example.invalid` links). Real cases only with the reporter's permission,
  redacted.
- **Crawler is polite and public-only.** robots.txt obeyed before any
  fetch, per-host rate limit, single pages (no link-following), no
  logins/paywall bypass (401/403 = stop), private hosts refused, page
  text never stored — only script signals, domains, URL path shapes
  (query strings dropped), and phone numbers as hashes.
- **Secrets stay out of git.** Meko credentials come from the environment;
  `.env` is gitignored.

## Status

Nine agents, synthetic scenarios, demos, and tests (16/16) run today on
local memory, and `MekoMemory` is wired to the real `guardian-agents`
datapack (Acts 1-2 verified against Meko Cloud, 2026-12-16).
CrawlerScout verified the same day: synthetic-page intel matched by a
fresh team locally and in Meko, plus one real public page (CISA
phishing guidance, robots-allowed) stored as intel in the datapack.
Cold-vs-remembered metrics measured 2026-12-16 (`docs/METRICS.md`):
on rotated scam reskins a cold team calls 25% SCAM, a team with one
seeded case in shared memory calls 75% — same 25% → 75% for RAT
second victims, legit controls unaffected. Wave 1 + Turncoat built 2026-12-16:
CampaignCartographer, Scam Weather, RecoveryCaptain, Handler/Turncoat
Protocol, Act 5 cross-channel campaign demo, Act 6 Turncoat demo
(`examples/demo_wave1.py`). Next milestones: Act 3 on Meko, demo video,
and community immune memory (see `docs/EXPANSION.md`).

## License

MIT — see `LICENSE`.
