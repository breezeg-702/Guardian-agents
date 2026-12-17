# Cold vs. remembered — what shared memory buys

Reproduce: `python3 examples/benchmark.py` (stdlib only, synthetic
data, no credentials, nothing leaves the machine).

**Method.** Every variant is run twice by a *fresh* `GuardianTeam`.
Cold = empty memory. Remembered = memory seeded with exactly one
prior case (Act 1 scam text, or Act 3 RAT phone). Same scoring
rubric, same variants — shared memory is the only variable. Scam
variants rotate sender, amount, and link path, and progressively
drop signals, because real reskins are weaker than the original.

## Rotated scam-text reskins (seed: Act 1, n=24)

| Mode | SCAM verdicts | Avg score | Remembered |
|---|---:|---:|---:|
| cold | 6/24 (25%) | 2.50 | 0/24 |
| remembered | 18/24 (75%) | 4.75 | 18/24 |

| Tier | Cold avg score | Remembered avg score |
|---|---:|---:|
| full script | 4.00 | 7.00 |
| no link | 3.00 | 6.00 |
| no urgency | 2.00 | 5.00 |
| brand only | 1.00 | 1.00 |

## RAT second victims (seed: Act 3, n=12)

| Mode | SCAM verdicts | Avg score | Remembered |
|---|---:|---:|---:|
| cold | 3/12 (25%) | 3.50 | 0/12 |
| remembered | 9/12 (75%) | 5.75 | 9/12 |

## Legit controls (seed: Act 1, n=12)

| Mode | SCAM verdicts | Avg score | Remembered |
|---|---:|---:|---:|
| cold | 0/12 (0%) | 0.25 | 0/12 |
| remembered | 0/12 (0%) | 0.25 | 0/12 |

## Reading it

- A cold agent only calls the *full-strength* script SCAM. Weaker
  reskins (no link, no urgency) score SUSPICIOUS cold — and cross
  to SCAM only when the team remembers the campaign. That is the
  product claim, measured: **25% → 75%** on rotated reskins, and
  the same **25% → 75%** for RAT second victims, from one seeded
  case.
- Memory does not inflate false alarms: legit controls score
  identically in both modes, and reports with script overlap < 2
  (brand only, symptoms only) never match — the threshold that
  keeps "same brand" from becoming "same scam."
- Local time-to-verdict is sub-millisecond in both modes; we do
  not claim a speed benefit. The benefit is confidence and the
  named match ("seen before from a different number"), which is
  what makes a person stop before tapping.

## Honest limits

Synthetic templates scored by the team's own rubric — this
measures the memory effect *inside this system*, not real-world
detection accuracy against live scam traffic. The Meko-backed
path (Acts 1–2 and CrawlerScout Act 4) is verified live
separately; this benchmark runs on the local backend so anyone
can reproduce it without credentials.
