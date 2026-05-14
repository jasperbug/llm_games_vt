from __future__ import annotations

import numpy as np

from src.world.attractors import ATTRACTORS, load_scene
from src.world.state import CharacterState


class EndingChecker:
    def should_end(self, state: CharacterState, turn_count: int) -> bool:
        if turn_count >= 22:
            return True
        if turn_count >= 8 and state.mood.withdrawal_intent > 0.85:
            return True
        return False

    def determine(self, state: CharacterState, turn_count: int) -> tuple[str, str]:
        candidates: list[tuple[float, object]] = []
        for attractor in ATTRACTORS:
            if turn_count < attractor.min_turn_count:
                continue
            distance = state.relationship.distance_to(np.array(attractor.center, dtype=float))
            candidates.append((distance, attractor))

        if not candidates:
            return "bittersweet_default", load_scene("bittersweet_default")

        candidates.sort(key=lambda item: item[0])
        winner = candidates[0][1]
        return winner.id, load_scene(winner.id)
