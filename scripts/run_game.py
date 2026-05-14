from __future__ import annotations

import logging
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.game_loop import GameLoop


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    loop = GameLoop(
        PROJECT_ROOT / "content" / "characters" / "xiaoyu.yaml",
        project_root=PROJECT_ROOT,
        use_text_input=True,
    )
    try:
        loop.run()
    except EOFError:
        print("\nInput stream ended. Session closed.")


if __name__ == "__main__":
    main()
