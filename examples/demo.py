"""Runnable Guardian Agents demo (stdlib only, synthetic data).

    python3 examples/demo.py

Act 1: scam text worked cold.
Act 2: SAME script, rotated number — a fresh GuardianTeam instance that
       never saw Act 1 catches it purely from shared memory.
Act 3: RAT phone, then a second victim recognised from memory.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardian_agents import GuardianTeam, LocalJSONMemory
from guardian_agents.scenarios import (
    ACT1_SCAM_TEXT, ACT2_SCAM_TEXT_ROTATED,
    ACT3_RAT_PHONE, ACT3_RAT_PHONE_SECOND_VICTIM,
)


def show(title, case):
    print(f"\n=== {title} ===")
    for line in case["trace"]:
        print(" ", line)
    print(f"  VERDICT: {case['verdict']} (score {case['score']}, "
          f"{case['elapsed_ms']} ms, remembered={case['remembered']})")
    print(f"  WARNING: {case['warning']}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        memory_path = Path(tmp) / "guardian_memory.json"

        team_a = GuardianTeam(LocalJSONMemory(memory_path))
        show("ACT 1 — scam text, cold", team_a.investigate(ACT1_SCAM_TEXT))

        # Fresh team, fresh memory object, same shared store on disk:
        # it never saw Act 1 — only the shared memory did.
        team_b = GuardianTeam(LocalJSONMemory(memory_path))
        show("ACT 2 — same script, rotated number, fresh agent",
             team_b.investigate(ACT2_SCAM_TEXT_ROTATED))

        show("ACT 3a — RAT phone, first victim",
             team_b.investigate(ACT3_RAT_PHONE))
        team_c = GuardianTeam(LocalJSONMemory(memory_path))
        show("ACT 3b — RAT phone, second victim, fresh agent",
             team_c.investigate(ACT3_RAT_PHONE_SECOND_VICTIM))

        print("\nOne agent's learning became every agent's advantage.")


if __name__ == "__main__":
    main()
