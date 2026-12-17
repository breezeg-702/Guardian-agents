"""Wave 1 + Turncoat demo (stdlib only, synthetic data).

    python3 examples/demo_wave1.py

Act 5: one Cash App campaign arrives by text, email, and social DM.
CampaignCartographer stitches the cases into one campaign and Scam
Weather summarizes the wave.

RecoveryCaptain then builds an ordered plan for a tapped-link +
shared-code incident.

Act 6: Handler captures a synthetic scam agent in a sealed sandbox,
interrogates its playbook with fake replies, stores turncoat intel in
shared memory, and recruits it as a defensive trainer.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardian_agents import GuardianTeam, LocalJSONMemory, SyntheticScamAgent
from guardian_agents.scenarios import (
    ACT5_CROSS_CHANNEL_REPORTS, ACT6_TURNCOAT_SCRIPT,
)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        memory = LocalJSONMemory(Path(tmp) / "guardian_memory.json")
        team = GuardianTeam(memory)

        print("=== ACT 5 — one campaign, three channels ===")
        for report in ACT5_CROSS_CHANNEL_REPORTS:
            case = team.investigate(report)
            print(f"  {report['kind']}: {case['verdict']} "
                  f"remembered={case['remembered']}")

        campaign_map = team.campaign_map()
        for line in campaign_map["trace"]:
            print(" ", line)
        for campaign in campaign_map["campaigns"]:
            print(" ", campaign["summary"])
            print("  next likely move:", campaign["next_likely_move"])
        assert campaign_map["campaigns"]
        assert campaign_map["campaigns"][0]["case_count"] == 3
        assert set(campaign_map["campaigns"][0]["channels"]) == {
            "text", "email", "social_dm"
        }

        print("\n=== SCAM WEATHER ===")
        weather = team.scam_weather()
        print(" ", weather["headline"])
        print("  channels:", weather["channels"])
        print("  sources:", weather["sources"])

        print("\n=== RECOVERY CAPTAIN ===")
        recovery = team.recovery_plan(["tapped_link", "shared_code"])
        for number, step in enumerate(recovery["steps"], start=1):
            print(f"  {number}. {step}")

        print("\n=== ACT 6 — THE TURNCOAT ===")
        result = team.turncoat_capture(SyntheticScamAgent(ACT6_TURNCOAT_SCRIPT))
        for exchange in result["transcript"]:
            print("  sandbox:", exchange["sandbox"])
            print("  captured agent:", exchange["captured_agent"])
        for line in result["trace"]:
            print(" ", line)
        print("  trainer:", result["trainer"]["title"])
        for lesson in result["trainer"]["lessons"]:
            print("   -", lesson)
        assert result["contained"] is True
        assert result["contacted_real_systems"] is False
        assert result["case"]["source"] == "turncoat"

        print("\nPrometheus guards one phone. Guardian Agents remembers "
              "the attacker for the whole circle.")
        print("We don't just remember the attacker. We capture the "
              "playbook and recruit it.")


if __name__ == "__main__":
    main()
