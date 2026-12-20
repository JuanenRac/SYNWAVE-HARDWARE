# =============================================================================
# SYNWAVE - tools/check_gates.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# CERN-OHL-S-2.0 - see LICENSE
# =============================================================================
"""Fabrication is allowed only when every design gate is closed."""
from __future__ import annotations

import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "gates.json"


def problems(status: dict) -> list[str]:
    states = [gate["state"] for gate in status["gates"]]
    found = [f"unknown gate state {state}" for state in states if state not in ("open", "closed")]
    if status["fabrication_allowed"] and (not states or any(state != "closed" for state in states)):
        found.append("fabrication is allowed with open gates")
    return found


def main() -> int:
    found = problems(json.loads(DATA.read_text(encoding="utf-8")))
    print("GATES=FAIL " + "; ".join(found) if found else "GATES=PASS")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
