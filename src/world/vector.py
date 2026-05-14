from __future__ import annotations

from typing import List

import numpy as np
from pydantic import BaseModel, Field, field_validator


class RelationshipVector(BaseModel):
    intimacy: float
    passion: float
    commitment: float
    history: List[List[float]] = Field(default_factory=list)

    @field_validator("intimacy", "passion", "commitment")
    @classmethod
    def validate_dimension(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("Relationship dimensions must stay within [0, 1].")
        return value

    def as_array(self) -> np.ndarray:
        return np.array([self.intimacy, self.passion, self.commitment], dtype=float)

    def update(self, delta: np.ndarray) -> None:
        previous = self.as_array()
        new_position = np.clip(previous + delta, 0.0, 1.0)
        self.history.append(previous.tolist())
        if len(self.history) > 30:
            self.history.pop(0)
        self.intimacy, self.passion, self.commitment = new_position.tolist()

    def distance_to(self, target: np.ndarray) -> float:
        return float(np.linalg.norm(self.as_array() - target))
