from __future__ import annotations

from pathlib import Path

from src.endings.determiner import EndingChecker
from src.world.state import load_character_state


ROOT = Path(__file__).resolve().parents[1]


def test_should_end_with_turn_limit() -> None:
    state = load_character_state(ROOT / "content" / "characters" / "xiaoyu.yaml")
    checker = EndingChecker()

    assert checker.should_end(state, 22) is True


def test_should_end_with_high_withdrawal_after_turn_eight() -> None:
    state = load_character_state(ROOT / "content" / "characters" / "xiaoyu.yaml")
    state.mood.withdrawal_intent = 0.9
    checker = EndingChecker()

    assert checker.should_end(state, 8) is True


def test_determine_picks_nearest_available_attractor() -> None:
    state = load_character_state(ROOT / "content" / "characters" / "xiaoyu.yaml")
    state.relationship.intimacy = 0.76
    state.relationship.passion = 0.34
    state.relationship.commitment = 0.66
    checker = EndingChecker()

    attractor_id, _ = checker.determine(state, 18)

    assert attractor_id == "companionate_love"
