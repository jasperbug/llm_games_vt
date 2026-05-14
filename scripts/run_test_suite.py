from __future__ import annotations

import json
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.agents.performance import CharacterPerformanceAgent
from src.world.state import load_character_state


def build_state_from_case(project_root: Path, case_state: dict):
    state = load_character_state(project_root / "content" / "characters" / "xiaoyu.yaml")
    state.relationship.intimacy = case_state.get("intimacy", state.relationship.intimacy)
    state.relationship.passion = case_state.get("passion", state.relationship.passion)
    state.relationship.commitment = case_state.get("commitment", state.relationship.commitment)
    state.attachment.activation.avoidance_now = case_state.get(
        "avoidance_activation", state.attachment.activation.avoidance_now
    )
    state.attachment.activation.anxiety_now = case_state.get(
        "anxiety_activation", state.attachment.activation.anxiety_now
    )
    state.mood.withdrawal_intent = case_state.get(
        "withdrawal_intent", state.mood.withdrawal_intent
    )
    return state


def main() -> None:
    cases_path = PROJECT_ROOT / "prompts" / "xiaoyu" / "test_cases.yaml"
    cases = yaml.safe_load(cases_path.read_text(encoding="utf-8"))["test_cases"]
    agent = CharacterPerformanceAgent(
        PROJECT_ROOT / "content" / "characters" / "xiaoyu.yaml",
        PROJECT_ROOT / "prompts" / "xiaoyu" / "few_shots.yaml",
    )

    for case in cases:
        state = build_state_from_case(PROJECT_ROOT, case["state"])
        output = agent.perform(state, [], case["player_input"])
        print(f"\n=== {case['id']} ===")
        print(f"玩家: {case['player_input']}")
        print(json.dumps(output.model_dump(mode="json"), ensure_ascii=False, indent=2))
        print("判準:")
        for criterion in case["pass_criteria"]:
            print(f"- [ ] {criterion}")


if __name__ == "__main__":
    main()
