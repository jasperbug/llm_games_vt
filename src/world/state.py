from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import yaml
from pydantic import BaseModel, Field, field_validator

from src.world.vector import RelationshipVector


def _validate_unit_interval(value: float) -> float:
    if not 0.0 <= value <= 1.0:
        raise ValueError("Value must be within [0, 1].")
    return value


class Secret(BaseModel):
    id: str
    description: str
    reveal_triggers: list[str] = Field(default_factory=list)


class Personality(BaseModel):
    neuroticism: float
    extraversion: float
    openness: float
    agreeableness: float
    conscientiousness: float

    @field_validator(
        "neuroticism",
        "extraversion",
        "openness",
        "agreeableness",
        "conscientiousness",
    )
    @classmethod
    def validate_trait(cls, value: float) -> float:
        return _validate_unit_interval(value)


class AttachmentBaseline(BaseModel):
    anxiety: float
    avoidance: float

    @field_validator("anxiety", "avoidance")
    @classmethod
    def validate_value(cls, value: float) -> float:
        return _validate_unit_interval(value)


class AttachmentActivation(BaseModel):
    anxiety_now: float
    avoidance_now: float
    last_trigger_reason: Optional[str] = None

    @field_validator("anxiety_now", "avoidance_now")
    @classmethod
    def validate_value(cls, value: float) -> float:
        return _validate_unit_interval(value)


class Attachment(BaseModel):
    baseline: AttachmentBaseline
    activation: AttachmentActivation


class Mood(BaseModel):
    pleasure: float
    arousal: float
    dominance: float
    withdrawal_intent: float

    @field_validator("pleasure")
    @classmethod
    def validate_pleasure(cls, value: float) -> float:
        if not -1.0 <= value <= 1.0:
            raise ValueError("Pleasure must stay within [-1, 1].")
        return value

    @field_validator("arousal", "dominance", "withdrawal_intent")
    @classmethod
    def validate_unit(cls, value: float) -> float:
        return _validate_unit_interval(value)


class Delta(BaseModel):
    intimacy: float
    passion: float
    commitment: float

    @field_validator("intimacy", "passion", "commitment")
    @classmethod
    def validate_delta(cls, value: float) -> float:
        if abs(value) > 0.1:
            raise ValueError("Delta magnitude must stay within [-0.1, 0.1].")
        return value

    def as_array(self) -> np.ndarray:
        return np.array([self.intimacy, self.passion, self.commitment], dtype=float)


class StateUpdatePayload(BaseModel):
    delta: Delta
    mood_update: Mood
    attachment_avoidance_triggered: bool
    attachment_anxiety_triggered: bool
    private_thought: str
    reasoning: str

    @classmethod
    def zero_delta(
        cls,
        reference_state: "CharacterState",
        *,
        reasoning: str = "Fallback payload after invalid state update response.",
    ) -> "StateUpdatePayload":
        return cls(
            delta=Delta(intimacy=0.0, passion=0.0, commitment=0.0),
            mood_update=reference_state.mood.model_copy(deep=True),
            attachment_avoidance_triggered=False,
            attachment_anxiety_triggered=False,
            private_thought=reference_state.private_thoughts,
            reasoning=reasoning,
        )


class PerformancePayload(BaseModel):
    inner_state_before: str
    physical_action: str
    spoken_line: str
    subtext: str
    withheld_thought: str
    emotional_leak: str

    @classmethod
    def silent(cls) -> "PerformancePayload":
        return cls(
            inner_state_before="",
            physical_action="[沉默了很久]",
            spoken_line="",
            subtext="",
            withheld_thought="",
            emotional_leak="",
        )


class Attractor(BaseModel):
    id: str
    center: list[float]
    basin_radius: float
    min_turn_count: int
    scene_template_path: str
    drama_signature: str


class CharacterState(BaseModel):
    name: str
    personality: Personality
    attachment: Attachment
    relationship: RelationshipVector
    mood: Mood
    private_thoughts: str
    current_activity: str
    environment: str
    secrets: list[Secret] = Field(default_factory=list)
    session_withdrawal_baseline: Optional[float] = None

    def model_post_init(self, __context) -> None:
        if self.session_withdrawal_baseline is None:
            self.session_withdrawal_baseline = self.mood.withdrawal_intent

    def apply_update(self, update: StateUpdatePayload) -> None:
        if self.session_withdrawal_baseline is None:
            self.session_withdrawal_baseline = self.mood.withdrawal_intent
        self.relationship.update(update.delta.as_array())
        self.private_thoughts = update.private_thought
        self.mood = update.mood_update.model_copy(deep=True)
        self._apply_attachment(update)
        self._apply_withdrawal_decay(update)

    def _apply_attachment(self, update: StateUpdatePayload) -> None:
        activation = self.attachment.activation
        baseline = self.attachment.baseline

        if update.attachment_avoidance_triggered:
            activation.avoidance_now = min(1.0, activation.avoidance_now + 0.1)
        if update.attachment_anxiety_triggered:
            activation.anxiety_now = min(1.0, activation.anxiety_now + 0.1)

        if not update.attachment_avoidance_triggered and not update.attachment_anxiety_triggered:
            activation.avoidance_now = _move_towards(
                activation.avoidance_now, baseline.avoidance, 0.03
            )
            activation.anxiety_now = _move_towards(
                activation.anxiety_now, baseline.anxiety, 0.03
            )
            activation.last_trigger_reason = None
        else:
            activation.last_trigger_reason = update.reasoning

    def _apply_withdrawal_decay(self, update: StateUpdatePayload) -> None:
        if update.attachment_avoidance_triggered:
            return

        baseline = max(0.0, (self.session_withdrawal_baseline or 0.0) * 0.3)
        self.mood.withdrawal_intent = max(
            baseline,
            min(1.0, self.mood.withdrawal_intent - 0.05),
        )


class TurnRecord(BaseModel):
    turn_number: int
    timestamp: str
    player_transcript: str
    player_audio_path: Optional[str] = None
    state_before: CharacterState
    state_update: StateUpdatePayload
    state_after: CharacterState
    performance: PerformancePayload


def _move_towards(current: float, baseline: float, amount: float) -> float:
    if current < baseline:
        return min(baseline, current + amount)
    if current > baseline:
        return max(baseline, current - amount)
    return current


def load_character_state(path: str | Path) -> CharacterState:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    state = CharacterState.model_validate(data)
    return state


def load_player_profile(path: str | Path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))
