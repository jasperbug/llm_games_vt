from __future__ import annotations

from types import SimpleNamespace

from src.agents.performance import _extract_json_response as extract_performance_json
from src.agents.state_update import _extract_json_response as extract_state_update_json


def test_state_update_parser_accepts_message_object_response() -> None:
    response = SimpleNamespace(
        message=SimpleNamespace(
            content="""```json
{
  "delta": {"intimacy": 0.02, "passion": 0.0, "commitment": 0.01},
  "mood_update": {"pleasure": 0.1, "arousal": 0.2, "dominance": 0.3, "withdrawal_intent": 0.2},
  "attachment_avoidance_triggered": false,
  "attachment_anxiety_triggered": true,
  "private_thought": "測試",
  "reasoning": "ok"
}
```"""
        )
    )

    parsed = extract_state_update_json(response)

    assert parsed["attachment_anxiety_triggered"] is True


def test_performance_parser_accepts_message_object_response() -> None:
    response = SimpleNamespace(
        message=SimpleNamespace(
            content="""```json
{
  "inner_state_before": "測試",
  "physical_action": "抬眼看你",
  "spoken_line": "嗯。",
  "subtext": "我有聽見。",
  "withheld_thought": "不要表現太多。",
  "emotional_leak": "停了一拍。"
}
```"""
        )
    )

    parsed = extract_performance_json(response)

    assert parsed["spoken_line"] == "嗯。"
