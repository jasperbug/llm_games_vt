from __future__ import annotations

import ast
import json
import logging
from collections.abc import Mapping
from pathlib import Path
from string import Template
from typing import Any, Callable

from prompts.state_templates import (
    attachment_to_description,
    build_recent_dialogue_summary,
    personality_to_description,
    secrets_to_brief,
)
from src.world.state import CharacterState, StateUpdatePayload, TurnRecord


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class StateUpdateAgent:
    def __init__(
        self,
        model_name: str = "gemma4:e4b",
        *,
        chat_callable: Callable[..., Any] | None = None,
        prompt_path: str | Path | None = None,
    ) -> None:
        self.model_name = model_name
        self.chat_callable = chat_callable or self._default_chat_callable
        resolved_prompt = Path(prompt_path) if prompt_path else PROJECT_ROOT / "prompts" / "state_update_agent.md"
        self.prompt_template = Template(resolved_prompt.read_text(encoding="utf-8"))

    def update(
        self,
        character_state: CharacterState,
        recent_dialogue: list[TurnRecord],
        player_transcript: str,
    ) -> StateUpdatePayload:
        system_prompt, user_prompt = self._build_prompt(
            character_state=character_state,
            recent_dialogue=recent_dialogue,
            player_transcript=player_transcript,
        )

        temperatures = [0.3, 0.1, 0.1]
        last_error: Exception | None = None

        for attempt, temperature in enumerate(temperatures, start=1):
            try:
                response = self.chat_callable(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    format="json",
                    think=False,
                    options={"temperature": temperature, "num_predict": 400},
                )
                payload = StateUpdatePayload.model_validate(_extract_json_response(response))
                return payload
            except Exception as error:  # pragma: no cover - log path
                last_error = error
                LOGGER.warning(
                    "StateUpdateAgent attempt %s failed: %s",
                    attempt,
                    error,
                )

        LOGGER.warning("StateUpdateAgent fallback to zero delta: %s", last_error)
        return StateUpdatePayload.zero_delta(character_state)

    def _build_prompt(
        self,
        *,
        character_state: CharacterState,
        recent_dialogue: list[TurnRecord],
        player_transcript: str,
    ) -> tuple[str, str]:
        recent_dialogue_text = build_recent_dialogue_summary(recent_dialogue, limit=5)
        rendered = self.prompt_template.substitute(
            name=character_state.name,
            personality_desc=personality_to_description(character_state.personality),
            attachment_desc=attachment_to_description(character_state.attachment),
            secrets_brief=secrets_to_brief(character_state.secrets),
            intimacy=f"{character_state.relationship.intimacy:.2f}",
            passion=f"{character_state.relationship.passion:.2f}",
            commitment=f"{character_state.relationship.commitment:.2f}",
            pleasure=f"{character_state.mood.pleasure:.2f}",
            arousal=f"{character_state.mood.arousal:.2f}",
            dominance=f"{character_state.mood.dominance:.2f}",
            withdrawal_intent=f"{character_state.mood.withdrawal_intent:.2f}",
            anxiety_now=f"{character_state.attachment.activation.anxiety_now:.2f}",
            avoidance_now=f"{character_state.attachment.activation.avoidance_now:.2f}",
            private_thoughts=character_state.private_thoughts,
            recent_dialogue=recent_dialogue_text,
            transcript=player_transcript,
        )
        return rendered, "請只輸出合法 JSON。"

    @staticmethod
    def _default_chat_callable(**kwargs: Any) -> Any:
        import ollama

        return ollama.chat(**kwargs)


def _extract_json_response(response: Any) -> dict[str, Any]:
    content = _extract_message_content(response)
    if isinstance(content, str):
        normalized = content.strip()
    else:
        normalized = str(content).strip()

    if normalized.startswith("```"):
        normalized = _strip_markdown_fence(normalized)

    try:
        return json.loads(normalized)
    except json.JSONDecodeError:
        extracted = _extract_braced_object(normalized)
        try:
            return json.loads(extracted)
        except json.JSONDecodeError:
            parsed = ast.literal_eval(extracted)
            if isinstance(parsed, dict):
                return parsed
            raise


def _extract_message_content(response: Any) -> Any:
    if isinstance(response, Mapping):
        message = response.get("message")
        if isinstance(message, Mapping):
            return message.get("content", "")

    if hasattr(response, "message"):
        message = getattr(response, "message")
        if isinstance(message, Mapping):
            return message.get("content", "")
        if hasattr(message, "content"):
            return getattr(message, "content")

    if isinstance(response, str):
        return response
    return str(response)


def _strip_markdown_fence(content: str) -> str:
    lines = content.splitlines()
    if not lines:
        return content
    if lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _extract_braced_object(content: str) -> str:
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise json.JSONDecodeError("No JSON object found", content, 0)
    return content[start : end + 1]
