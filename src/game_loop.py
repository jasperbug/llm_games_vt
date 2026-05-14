from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from src.agents.performance import CharacterPerformanceAgent
from src.agents.state_update import StateUpdateAgent
from src.endings.determiner import EndingChecker
from src.presentation.cli import CLIPresenter
from src.stt import STT
from src.world.state import CharacterState, TurnRecord, load_character_state


LOGGER = logging.getLogger(__name__)


class GameLoop:
    def __init__(
        self,
        character_yaml_path: str | Path,
        *,
        project_root: str | Path | None = None,
        session_base_path: str | Path | None = None,
        stt: STT | None = None,
        state_agent: StateUpdateAgent | None = None,
        perf_agent: CharacterPerformanceAgent | None = None,
        ending: EndingChecker | None = None,
        presenter: CLIPresenter | None = None,
        session_id: str | None = None,
        use_text_input: bool = True,
    ) -> None:
        self.project_root = Path(project_root) if project_root else Path(__file__).resolve().parents[1]
        self.character_yaml_path = self._resolve_path(character_yaml_path)
        self.session_base_path = (
            Path(session_base_path)
            if session_base_path
            else self.project_root / "data" / "sessions"
        )
        self.state: CharacterState = load_character_state(self.character_yaml_path)
        self.stt = stt or STT()
        self.state_agent = state_agent or StateUpdateAgent()
        self.perf_agent = perf_agent or CharacterPerformanceAgent(
            self.character_yaml_path,
            self.project_root / "prompts" / self.character_yaml_path.stem / "few_shots.yaml",
        )
        self.ending = ending or EndingChecker()
        self.presenter = presenter or CLIPresenter()
        self.history: list[TurnRecord] = []
        self.turn_count = 0
        self.use_text_input = use_text_input
        self.session_id = session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_dir = self.session_base_path / self.session_id
        self.audio_dir = self.session_dir / "audio"
        self.turns_path = self.session_dir / "turns.jsonl"
        self.summary_path = self.session_dir / "summary.json"
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    def run(self) -> tuple[str, str]:
        self.presenter.show_opening_scene(self.state)

        while True:
            self.turn_count += 1
            transcript, audio_path = self._get_player_input()
            state_before = self.state.model_copy(deep=True)

            update = self.state_agent.update(self.state, self.history[-5:], transcript)
            self.state.apply_update(update)

            performance = self.perf_agent.perform(self.state, self.history[-5:], transcript)
            self.presenter.show_performance(performance)

            self._record_turn(state_before, update, performance, transcript, audio_path)

            if self.ending.should_end(self.state, self.turn_count):
                attractor_id, scene_text = self.ending.determine(self.state, self.turn_count)
                self.presenter.show_ending(scene_text)
                self._save_session_summary(attractor_id)
                return attractor_id, scene_text

    def _get_player_input(self) -> tuple[str, str | None]:
        if self.use_text_input:
            return self.presenter.prompt_player_input(), None
        transcript, recorded_path = self.stt.transcribe_from_mic(timeout_seconds=30)
        return transcript, self._persist_audio_if_needed(recorded_path)

    def _persist_audio_if_needed(self, recorded_path: str) -> str:
        source = Path(recorded_path)
        target = self.audio_dir / f"{self.turn_count:03d}.wav"
        target.write_bytes(source.read_bytes())
        return str(target)

    def _record_turn(
        self,
        state_before: CharacterState,
        update,
        performance,
        transcript: str,
        audio_path: str | None,
    ) -> None:
        record = TurnRecord(
            turn_number=self.turn_count,
            timestamp=datetime.now().isoformat(timespec="seconds"),
            player_transcript=transcript,
            player_audio_path=audio_path,
            state_before=state_before,
            state_update=update,
            state_after=self.state.model_copy(deep=True),
            performance=performance,
        )
        self.history.append(record)
        with self.turns_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record.model_dump(mode="json"), ensure_ascii=False) + "\n")

    def _save_session_summary(self, attractor_id: str) -> None:
        summary = {
            "session_id": self.session_id,
            "attractor_id": attractor_id,
            "turn_count": self.turn_count,
            "final_relationship": self.state.relationship.model_dump(mode="json"),
            "final_mood": self.state.mood.model_dump(mode="json"),
            "turns_path": str(self.turns_path),
        }
        self.summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _resolve_path(self, path: str | Path) -> Path:
        candidate = Path(path)
        if candidate.is_absolute():
            return candidate
        resolved = self.project_root / candidate
        if resolved.exists():
            return resolved
        return candidate.resolve()
