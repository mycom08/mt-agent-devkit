#!/usr/bin/env python3
"""Working mirror for the distributed telemetry collector.

The canonical implementation is the active shared distribution. Delegating keeps
the devkit's active Claude workflow executable without duplicating schema logic
that could drift from the script installed into target projects. Importing this
mirror exposes the collector's functions without running its command line.
"""

from pathlib import Path
import runpy

_COLLECTOR = str(Path(__file__).resolve().parents[1] / "distribution/phase2/templates/scripts/telemetry.py")

if __name__ == "__main__":
    runpy.run_path(_COLLECTOR, run_name="__main__")
else:
    globals().update({name: value for name, value in runpy.run_path(_COLLECTOR).items() if not name.startswith("__")})
