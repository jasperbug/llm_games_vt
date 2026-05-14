from __future__ import annotations

import ast
import json
import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Callable

import yaml

from prompts.state_templates import build_recent_dialogue_summary, build_state_snapshot_context
from src.world.state import CharacterState, PerformancePayload, TurnRecord


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class CharacterPromptBuilder:
    def __init__(self, identity_anchor: str, performance_principles: str, few_shot_examples: list[dict]):
        self.identity_anchor = identity_anchor.strip()
        self.performance_principles = performance_principles.strip()
        self.few_shot_examples = few_shot_examples

    def build(
        self,
        character_state: CharacterState,
        recent_dialogue: list[TurnRecord],
        player_utterance: str,
        agency_directive: str | None = None,
    ) -> tuple[str, str]:
        state_snapshot = self._render_state_snapshot(character_state)
        recent_events_summary = build_recent_dialogue_summary(recent_dialogue, limit=5)
        agency_section = self._render_agency(agency_directive)

        system_prompt = f"""# 錨點 1:身份本質

{self.identity_anchor}

# 錨點 2:演出原則

{self.performance_principles}

# 錨點 3:當下狀態快照

{state_snapshot}

# 錨點 4:最近事件(你的視角)

{recent_events_summary}

{agency_section}

# 演出範例(示範你該如何回應)

{self._render_few_shots()}

# 輸出格式

請嚴格輸出 JSON,不要有任何其他文字。格式如下:
{{
  "inner_state_before": "第一人稱,你聽到他話後的直覺反應,2-3 句",
  "physical_action": "你的身體動作,具體可觀察,1-2 句",
  "spoken_line": "你實際說出口的話,短,1-3 句",
  "subtext": "這句台詞背後真正想傳達的訊息,1 句",
  "withheld_thought": "你刻意不說的話,1-2 句",
  "emotional_leak": "身體洩漏的訊號,1 句"
}}

記住:spoken_line 往往跟 inner_state_before 不一致。
這個不一致是戲劇張力的來源,不是 bug。
"""
        user_prompt = f"玩家剛剛說:「{player_utterance}」\n\n請以完整演出結構輸出你的回應。"
        return system_prompt, user_prompt

    def _render_state_snapshot(self, state: CharacterState) -> str:
        context = build_state_snapshot_context(state)
        return (
            f"你對這個客人的感受:{context['affection_description']}\n"
            f"你對他的信任:{context['trust_description']}\n"
            f"你此刻的情緒:{context['mood_description']}\n"
            f"你對親密的警戒:{context['avoidance_description']}\n"
            f"你內心對他的評價(不會說出口):{context['private_perception']}\n\n"
            f"你在做什麼:{context['current_activity']}\n"
            f"時間與環境:{context['environment']}"
        )

    @staticmethod
    def _render_agency(directive: str | None) -> str:
        if not directive:
            return ""
        if directive == "reveal_something_small":
            return (
                "# 此刻的戲劇契機\n\n"
                "現在是個好時機讓你主動透露一小塊自己。\n"
                "不是完整的真相,而是一個可被錯過的邊角。"
            )
        if directive == "withdraw_deeper":
            return (
                "# 此刻的戲劇契機\n\n"
                "剛才發生的事讓你想退得更遠。\n"
                "你的身體先一步想離開這段對話。"
            )
        return ""

    def _render_few_shots(self) -> str:
        rendered = []
        for example in self.few_shot_examples:
            rendered.append(
                "玩家:「{input}」\n\n回應:\n{output}".format(
                    input=example["input"],
                    output=json.dumps(example["output"], ensure_ascii=False, indent=2),
                )
            )
        return "\n\n".join(rendered)


class CharacterPerformanceAgent:
    def __init__(
        self,
        character_yaml_path: str | Path,
        few_shots_yaml_path: str | Path,
        model_name: str = "gemma4:e4b",
        *,
        chat_callable: Callable[..., Any] | None = None,
    ) -> None:
        self.model_name = model_name
        self.chat_callable = chat_callable or self._default_chat_callable
        self.character_yaml_path = Path(character_yaml_path)
        self.few_shots_yaml_path = Path(few_shots_yaml_path)
        character_id = self.character_yaml_path.stem
        identity_path = PROJECT_ROOT / "prompts" / character_id / "identity.md"
        principles_path = PROJECT_ROOT / "prompts" / "performance_principles.md"
        few_shots = yaml.safe_load(self.few_shots_yaml_path.read_text(encoding="utf-8"))["examples"]
        self.prompt_builder = CharacterPromptBuilder(
            identity_anchor=identity_path.read_text(encoding="utf-8"),
            performance_principles=principles_path.read_text(encoding="utf-8"),
            few_shot_examples=few_shots,
        )
        self._consecutive_failures = 0

    def perform(
        self,
        character_state: CharacterState,
        recent_dialogue: list[TurnRecord],
        player_transcript: str,
    ) -> PerformancePayload:
        system_prompt, user_prompt = self.prompt_builder.build(
            character_state=character_state,
            recent_dialogue=recent_dialogue,
            player_utterance=player_transcript,
        )
        temperatures = [0.85, 0.65, 0.45]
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
                    options={
                        "temperature": temperature,
                        "top_p": 0.9,
                        "num_predict": 500,
                    },
                )
                payload = PerformancePayload.model_validate(_extract_json_response(response))
                self._consecutive_failures = 0
                return payload
            except Exception as error:  # pragma: no cover - log path
                last_error = error
                LOGGER.warning(
                    "CharacterPerformanceAgent attempt %s failed: %s",
                    attempt,
                    error,
                )

        self._consecutive_failures += 1
        if self._consecutive_failures >= 3:
            LOGGER.error(
                "CharacterPerformanceAgent degraded=true after %s consecutive failures: %s",
                self._consecutive_failures,
                last_error,
            )
        else:
            LOGGER.warning(
                "CharacterPerformanceAgent fallback to silent payload after failure %s: %s",
                self._consecutive_failures,
                last_error,
            )
        return PerformancePayload.silent()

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
