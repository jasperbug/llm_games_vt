from __future__ import annotations

import json
import logging
from pathlib import Path

from src.agents.performance import CharacterPerformanceAgent, _extract_json_response
from src.world.state import load_character_state


ROOT = Path(__file__).resolve().parents[1]


def _build_state():
    return load_character_state(ROOT / "content" / "characters" / "xiaoyu.yaml")


def test_performance_agent_retries_then_succeeds() -> None:
    state = _build_state()
    responses = iter(
        [
            {"message": {"content": "not-json"}},
            {
                "message": {
                    "content": json.dumps(
                        {
                            "inner_state_before": "他真的回來了。",
                            "physical_action": "她把杯子放下。",
                            "spoken_line": "嗯,好久不見。",
                            "subtext": "我記得你,只是我不打算先說太多。",
                            "withheld_thought": "我以為你不會再回來。",
                            "emotional_leak": "她把視線停在你臉上多了一秒。",
                        },
                        ensure_ascii=False,
                    )
                }
            },
        ]
    )

    agent = CharacterPerformanceAgent(
        ROOT / "content" / "characters" / "xiaoyu.yaml",
        ROOT / "prompts" / "xiaoyu" / "few_shots.yaml",
        chat_callable=lambda **_: next(responses),
    )
    payload = agent.perform(state, [], "好久不見。")

    assert payload.spoken_line == "嗯,好久不見。"
    assert payload.withheld_thought == "我以為你不會再回來。"


def test_performance_agent_logs_degraded_after_three_failed_rounds(caplog) -> None:
    state = _build_state()
    agent = CharacterPerformanceAgent(
        ROOT / "content" / "characters" / "xiaoyu.yaml",
        ROOT / "prompts" / "xiaoyu" / "few_shots.yaml",
        chat_callable=lambda **_: {"message": {"content": "bad-json"}},
    )

    with caplog.at_level(logging.ERROR):
        for _ in range(3):
            payload = agent.perform(state, [], "你好。")

    assert payload.physical_action == "[沉默了很久]"
    assert any("degraded=true" in record.message for record in caplog.records)


def test_performance_parser_accepts_python_style_dict() -> None:
    response = {
        "message": {
            "content": "{'inner_state_before': '我先看著你。', 'physical_action': '她停下手。', 'spoken_line': '嗯。', 'subtext': '我有在聽。', 'withheld_thought': '我以為你不會回來。', 'emotional_leak': '她慢了半拍。'}"
        }
    }

    parsed = _extract_json_response(response)

    assert parsed["spoken_line"] == "嗯。"
