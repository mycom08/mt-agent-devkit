#!/usr/bin/env python3
"""Working mirror for the distributed stage transition command.

The canonical implementation is the active shared distribution. Sibling helpers
resolve in this folder, where the retro helper finds its wait helper.
"""

from pathlib import Path
import runpy


runpy.run_path(str(Path(__file__).resolve().parents[1] / "distribution/phase2/templates/scripts/stage_transition.py"),
               init_globals={"SIBLING_DIR": str(Path(__file__).resolve().parent)}, run_name="__main__")
