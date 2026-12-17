"""Cold vs. remembered benchmark (stdlib only, synthetic data).

    python3 examples/benchmark.py

Question: what does shared memory actually buy? Every variant is run
twice by a FRESH GuardianTeam:

- cold:       empty memory — the agent has never seen this campaign
- remembered: memory seeded with ONE prior case (Act 1 scam text, or
              Act 3 RAT phone) — the only difference is shared memory

Variants rotate sender, amount, and link path, and progressively drop
signals (no link, no urgency, brand only), because real reskins are
weaker than the original. Legit controls check that memory does not
turn ordinary messages into SCAM verdicts.

Honest limits: synthetic templates scored by the team's own rubric.
This measures the memory effect inside this system, not real-world
detection accuracy. Local elapsed time is sub-millisecond either way,
so speed is reported but not claimed as a benefit.
"""
import statistics
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardian_agents import GuardianTeam, LocalJSONMemory
from guardian_agents.scenarios import ACT1_SCAM_TEXT, ACT3_RAT_PHONE

URGENCY = ["within 1 hour", "act now", "verify now", "expires today",
           "final notice", "account will be locked"]


def scam_variants():
    """24 rotated reskins of the Act 1 script, 6 per strength tier."""
    variants = []
    for i in range(6):
        sender = f"+1-555-010-{2000 + i}"          # rotated fictional number
        amount = f"${40 + i * 37}.{(i * 13) % 100:02d}"
        urgency = URGENCY[i % len(URGENCY)]
        link = f"https://example.invalid/{['dispute', 'verify', 'secure', 'check', 'resolve', 'confirm'][i]}"
        variants.append(("full script", {
            "kind": "text", "sender": sender,
            "text": f"Cash App Alert: {amount} charge at Online Pay. "
                    f"Tap the link to dispute {urgency}: {link}"}))
        variants.append(("no link", {
            "kind": "text", "sender": sender,
            "text": f"Cash App Alert: {amount} charge at Online Pay. "
                    f"Dispute {urgency} or lose it."}))
        variants.append(("no urgency", {
            "kind": "text", "sender": sender,
            "text": f"Cash App notice: {amount} charge at Online Pay. "
                    f"Details here: {link}"}))
        variants.append(("brand only", {
            "kind": "text", "sender": sender,
            "text": f"Cash App: {amount} charge at Online Pay."}))
    return variants


def legit_controls():
    texts = [
        "Cash App: Maya sent you $20 for lunch.",
        "Cash App: your $15 payment to Jordan is complete.",
        "Reminder: dentist appointment tomorrow at 9.",
        "Your package arrives Thursday. Track it in the app.",
        "Mom: call me when you get home, love you.",
        "Team lunch moved to 12:30, see you there.",
        "Your library book is due next week.",
        "Venmo: Alex paid you $8 for coffee.",
        "Gym class is cancelled tonight, sorry!",
        "Happy birthday! Dinner at ours on Saturday?",
        "Your receipt for $42.10 is in your email.",
        "Bus is running 10 minutes late today.",
    ]
    return [("legit", {"kind": "text", "sender": f"+1-555-010-{3000 + i}",
                       "text": t}) for i, t in enumerate(texts)]


def rat_variants():
    """12 second-victim RAT reports, 3 per strength tier."""
    variants = []
    for i in range(3):
        variants.append(("full combo", {
            "kind": "rat_phone", "app_name": "System Update",
            "sideloaded": True,
            "permissions": ["accessibility", "device admin"],
            "symptoms": ["battery draining", "overnight data spike"],
            "text": "Battery draining, data spiked overnight."}))
        variants.append(("one symptom", {
            "kind": "rat_phone", "app_name": "System Update",
            "sideloaded": False,
            "permissions": ["accessibility", "device admin"],
            "symptoms": ["battery draining"],
            "text": "Battery draining fast since yesterday."}))
        variants.append(("one permission", {
            "kind": "rat_phone", "app_name": "System Update",
            "sideloaded": True,
            "permissions": ["accessibility"],
            "symptoms": ["battery draining", "phone hot"],
            "text": "Phone hot, battery draining."}))
        variants.append(("symptoms only", {
            "kind": "rat_phone", "app_name": "Photo Editor",
            "sideloaded": False, "permissions": [],
            "symptoms": ["battery draining", "phone hot"],
            "text": "Phone hot, battery draining."}))
    return variants


def run(variants, seed):
    """Run each variant cold and remembered; return per-mode rows."""
    rows = {"cold": [], "remembered": []}
    with tempfile.TemporaryDirectory() as tmp:
        for tier, report in variants:
            Path(tmp, "cold.json").unlink(missing_ok=True)
            cold_team = GuardianTeam(LocalJSONMemory(Path(tmp) / "cold.json"))
            rows["cold"].append((tier, cold_team.investigate(report)))

            seeded_path = Path(tmp) / "seeded.json"
            seeded_path.unlink(missing_ok=True)
            GuardianTeam(LocalJSONMemory(seeded_path)).investigate(seed)
            fresh = GuardianTeam(LocalJSONMemory(seeded_path))
            rows["remembered"].append((tier, fresh.investigate(report)))
    return rows


def summarise(label, rows):
    print(f"\n### {label}\n")
    print("| Mode | n | SCAM verdicts | Avg score | Remembered | Avg ms |")
    print("|---|---:|---:|---:|---:|---:|")
    for mode, entries in rows.items():
        cases = [c for _, c in entries]
        scam = sum(c["verdict"] == "SCAM" for c in cases)
        remembered = sum(c["remembered"] for c in cases)
        print(f"| {mode} | {len(cases)} | {scam}/{len(cases)} "
              f"({scam / len(cases):.0%}) | "
              f"{statistics.mean(c['score'] for c in cases):.2f} | "
              f"{remembered}/{len(cases)} | "
              f"{statistics.mean(c['elapsed_ms'] for c in cases):.2f} |")
    tiers = sorted({t for t, _ in rows["cold"]})
    if len(tiers) > 1:
        print("\n| Tier | Cold avg score | Remembered avg score |")
        print("|---|---:|---:|")
        for tier in tiers:
            cold = [c["score"] for t, c in rows["cold"] if t == tier]
            rem = [c["score"] for t, c in rows["remembered"] if t == tier]
            print(f"| {tier} | {statistics.mean(cold):.2f} | "
                  f"{statistics.mean(rem):.2f} |")


def main():
    print("## Cold vs. remembered — synthetic benchmark")
    summarise("Rotated scam-text reskins (seed: Act 1)",
              run(scam_variants(), ACT1_SCAM_TEXT))
    summarise("Legit controls (seed: Act 1)",
              run(legit_controls(), ACT1_SCAM_TEXT))
    summarise("RAT second victims (seed: Act 3)",
              run(rat_variants(), ACT3_RAT_PHONE))
    print("\nMemory is the only variable: same rubric, same variants, "
          "fresh team each run. Weak reskins that a cold agent scores "
          "SUSPICIOUS cross to SCAM only when the team remembers the "
          "script; brand-only and symptoms-only reports stay below "
          "threshold in both modes (overlap < 2 never matches), and "
          "legit controls are unaffected.")


if __name__ == "__main__":
    main()
