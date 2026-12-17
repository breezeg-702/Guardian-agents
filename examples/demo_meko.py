"""Guardian Agents demo against the real Meko datapack (synthetic data).

    python3 examples/demo_meko.py

Act 1 is worked and stored in Meko shared memory; Act 2 uses a brand-new
team + memory object, so the match can only come from the datapack.
Requires MEKO_API_KEY in the environment, MEKO_MCP_CLIENT, or the Muse
custom.meko connector client. No key is read from or written to disk here.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardian_agents import GuardianTeam, MekoMemory
from guardian_agents.scenarios import ACT1_SCAM_TEXT, ACT2_SCAM_TEXT_ROTATED
from demo import show


def main():
    memory_a = MekoMemory()
    print(f"Meko datapack: {memory_a.datapack_name} ({memory_a.datapack_id})")
    team_a = GuardianTeam(memory_a)
    show("ACT 1 - scam text, stored in Meko",
         team_a.investigate(ACT1_SCAM_TEXT))

    memory_b = MekoMemory()
    team_b = GuardianTeam(memory_b)
    show("ACT 2 - same script, rotated number, fresh agent, Meko memory",
         team_b.investigate(ACT2_SCAM_TEXT_ROTATED))
    print("\nOne agent's learning became every agent's advantage - via Meko.")


if __name__ == "__main__":
    main()
