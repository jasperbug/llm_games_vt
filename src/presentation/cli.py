from __future__ import annotations

from typing import Optional

try:
    from rich.console import Console
except ImportError:  # pragma: no cover - optional dependency
    Console = None


class CLIPresenter:
    def __init__(self) -> None:
        self.console: Optional[Console] = Console() if Console else None

    def show_opening_scene(self, state) -> None:
        text = (
            f"場景: {state.environment}\n"
            f"小雨正在{state.current_activity}。\n"
        )
        self._print(text)

    def show_performance(self, payload) -> None:
        if payload.physical_action:
            self._print(f"[動作] {payload.physical_action}", style="dim italic")
        if payload.spoken_line:
            self._print(f"[小雨] {payload.spoken_line}")
        if payload.emotional_leak:
            self._print(f"[洩漏] {payload.emotional_leak}", style="dim")

    def prompt_player_input(self) -> str:
        return input("你: ").strip()

    def show_ending(self, scene_text: str) -> None:
        self._print("\n=== Ending ===\n", style="bold")
        self._print(scene_text)

    def _print(self, text: str, style: str | None = None) -> None:
        if self.console:
            self.console.print(text, style=style)
        else:  # pragma: no cover - fallback path
            print(text)
