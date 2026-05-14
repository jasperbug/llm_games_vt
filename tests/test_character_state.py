from __future__ import annotations

from pathlib import Path

from src.world.state import Delta, Mood, StateUpdatePayload, load_character_state


ROOT = Path(__file__).resolve().parents[1]


def _build_state():
    return load_character_state(ROOT / "content" / "characters" / "xiaoyu.yaml")


def test_withdrawal_baseline_survives_model_round_trip() -> None:
    state = _build_state()
    state.mood.withdrawal_intent = 0.62

    dumped = state.model_dump(mode="json")
    restored = state.__class__.model_validate(dumped)

    assert state.session_withdrawal_baseline == 0.2
    assert restored.session_withdrawal_baseline == 0.2


def test_withdrawal_decay_uses_session_baseline_floor() -> None:
    state = _build_state()
    state.mood.withdrawal_intent = 0.9

    update = StateUpdatePayload(
        delta=Delta(intimacy=0.0, passion=0.0, commitment=0.0),
        mood_update=Mood(
            pleasure=0.1,
            arousal=0.3,
            dominance=0.65,
            withdrawal_intent=0.09,
        ),
        attachment_avoidance_triggered=False,
        attachment_anxiety_triggered=False,
        private_thought="先冷靜一下。",
        reasoning="測試 withdrawal floor。",
    )

    state.apply_update(update)

    assert state.session_withdrawal_baseline == 0.2
    assert state.mood.withdrawal_intent == 0.06
