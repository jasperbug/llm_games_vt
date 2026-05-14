from __future__ import annotations

from pathlib import Path

from src.world.state import Attractor


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ATTRACTORS = [
    Attractor(
        id="companionate_love",
        center=[0.75, 0.35, 0.65],
        basin_radius=0.25,
        min_turn_count=18,
        scene_template_path="content/endings/companionate_love.md",
        drama_signature="兩個克制的人願意把明天交給彼此。",
    ),
    Attractor(
        id="incompatibility",
        center=[0.30, 0.25, 0.35],
        basin_radius=0.25,
        min_turn_count=12,
        scene_template_path="content/endings/incompatibility.md",
        drama_signature="彼此都看見了對方,也看見了不相容。",
    ),
    Attractor(
        id="bittersweet_default",
        center=[0.45, 0.25, 0.30],
        basin_radius=1.0,
        min_turn_count=0,
        scene_template_path="content/endings/bittersweet_default.md",
        drama_signature="保底的錯身而過。",
    ),
]


def get_attractor(attractor_id: str) -> Attractor:
    for attractor in ATTRACTORS:
        if attractor.id == attractor_id:
            return attractor
    raise KeyError(f"Unknown attractor id: {attractor_id}")


def load_scene(attractor_id: str) -> str:
    attractor = get_attractor(attractor_id)
    return (PROJECT_ROOT / attractor.scene_template_path).read_text(encoding="utf-8")
