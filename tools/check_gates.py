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


GATES = tuple(f"G{number}" for number in range(10))


def problems(status: dict) -> list[str]:
    states = [gate["state"] for gate in status["gates"]]
    found = [f"unknown gate state {state}" for state in states if state not in ("open", "closed")]
    listed = [gate.get("id") for gate in status["gates"]]
    found += [f"gate {name} is missing" for name in GATES if name not in listed]
    found += [f"unknown or repeated gate {name}" for index, name in enumerate(listed)
              if name not in GATES or name in listed[:index]]
    if status["fabrication_allowed"] and (not states or any(state != "closed" for state in states)):
        found.append("fabrication is allowed with open gates")
    return found


def main() -> int:
    found = problems(json.loads(DATA.read_text(encoding="utf-8")))
    print("GATES=FAIL " + "; ".join(found) if found else "GATES=PASS")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
