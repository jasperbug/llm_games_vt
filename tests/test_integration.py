from __future__ import annotations

import json
from pathlib import Path

from src.game_loop import GameLoop
from src.world.state import Delta, Mood, PerformancePayload, StateUpdatePayload


ROOT = Path(__file__).resolve().parents[1]


class ScriptedPresenter:
    def __init__(self, inputs: list[str]) -> None:
        self._inputs = iter(inputs)
        self.performances: list[PerformancePayload] = []
        self.ending_text = ""

    def show_opening_scene(self, state) -> None:
        self.opening_seen = state.name

    def show_performance(self, payload: PerformancePayload) -> None:
        self.performances.append(payload)

    def prompt_player_input(self) -> str:
        return next(self._inputs)

    def show_ending(self, scene_text: str) -> None:
        self.ending_text = scene_text


class ScriptedStateAgent:
    def __init__(self) -> None:
        self.turn = 0

    def update(self, character_state, recent_dialogue, player_transcript):
        self.turn += 1
        trigger_avoidance = self.turn >= 8
        withdrawal = 0.95 if trigger_avoidance else 0.20
        return StateUpdatePayload(
            delta=Delta(intimacy=0.01, passion=0.0, commitment=0.0),
            mood_update=Mood(
                pleasure=0.1,
                arousal=0.3,
                dominance=0.65,
                withdrawal_intent=withdrawal,
            ),
            attachment_avoidance_triggered=trigger_avoidance,
            attachment_anxiety_triggered=False,
            private_thought="我還在觀察他。",
            reasoning="測試用狀態更新。",
        )


class ScriptedPerformanceAgent:
    def perform(self, character_state, recent_dialogue, player_transcript):
        return PerformancePayload(
            inner_state_before="我先收著。",
            physical_action="她把杯子轉了半圈。",
            spoken_line="嗯。",
            subtext="我有在聽,但先到這裡。",
            withheld_thought="你回來得比我想像中久。",
            emotional_leak="她回答前多停了半秒。",
        )


def test_game_loop_writes_turn_log_and_summary(tmp_path) -> None:
    presenter = ScriptedPresenter(
        ["第一句", "第二句", "第三句", "第四句", "第五句", "第六句", "第七句", "第八句"]
    )
    loop = GameLoop(
        ROOT / "content" / "characters" / "xiaoyu.yaml",
        session_base_path=tmp_path,
        state_agent=ScriptedStateAgent(),
        perf_agent=ScriptedPerformanceAgent(),
        presenter=presenter,
        session_id="test_session",
        use_text_input=True,
    )

    attractor_id, scene_text = loop.run()

    turns_path = tmp_path / "test_session" / "turns.jsonl"
    summary_path = tmp_path / "test_session" / "summary.json"

    assert attractor_id == "bittersweet_default"
    assert "Bittersweet" in scene_text
    assert turns_path.exists()
    assert summary_path.exists()
    assert len(turns_path.read_text(encoding="utf-8").strip().splitlines()) == 8

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["attractor_id"] == "bittersweet_default"
    assert presenter.ending_text == scene_text
