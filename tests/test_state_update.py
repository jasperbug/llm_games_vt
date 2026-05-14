from __future__ import annotations

import json
from pathlib import Path

from src.agents.state_update import StateUpdateAgent, _extract_json_response
from src.world.state import load_character_state


ROOT = Path(__file__).resolve().parents[1]


def _build_state():
    return load_character_state(ROOT / "content" / "characters" / "xiaoyu.yaml")


def test_state_update_retries_then_succeeds() -> None:
    state = _build_state()
    responses = iter(
        [
            {"message": {"content": "not json"}},
            {
                "message": {
                    "content": json.dumps(
                        {
                            "delta": {
                                "intimacy": 0.05,
                                "passion": -0.01,
                                "commitment": 0.02,
                            },
                            "mood_update": {
                                "pleasure": 0.2,
                                "arousal": 0.4,
                                "dominance": 0.6,
                                "withdrawal_intent": 0.2,
                            },
                            "attachment_avoidance_triggered": False,
                            "attachment_anxiety_triggered": False,
                            "private_thought": "他還記得我。",
                            "reasoning": "玩家的發話讓她稍微放鬆。",
                        },
                        ensure_ascii=False,
                    )
                }
            },
        ]
    )

    agent = StateUpdateAgent(chat_callable=lambda **_: next(responses))
    payload = agent.update(state, [], "好久不見。")

    assert payload.delta.intimacy == 0.05
    assert payload.private_thought == "他還記得我。"


def test_state_update_falls_back_to_zero_delta() -> None:
    state = _build_state()
    responses = iter(
        [
            {"message": {"content": "bad-1"}},
            {"message": {"content": "bad-2"}},
            {"message": {"content": "bad-3"}},
        ]
    )

    agent = StateUpdateAgent(chat_callable=lambda **_: next(responses))
    payload = agent.update(state, [], "妳最近還好嗎?")

    assert payload.delta.intimacy == 0.0
    assert payload.delta.passion == 0.0
    assert payload.delta.commitment == 0.0
    assert payload.mood_update.withdrawal_intent == state.mood.withdrawal_intent
    assert payload.private_thought == state.private_thoughts


def test_state_update_parser_accepts_fenced_json() -> None:
    response = {
        "message": {
            "content": """```json
{
  "delta": {"intimacy": 0.01, "passion": 0.0, "commitment": 0.0},
  "mood_update": {"pleasure": 0.1, "arousal": 0.3, "dominance": 0.6, "withdrawal_intent": 0.2},
  "attachment_avoidance_triggered": false,
  "attachment_anxiety_triggered": false,
  "private_thought": "我記得你。",
  "reasoning": "有效 JSON。"
}
```"""
        }
    }

    parsed = _extract_json_response(response)

    assert parsed["delta"]["intimacy"] == 0.01
