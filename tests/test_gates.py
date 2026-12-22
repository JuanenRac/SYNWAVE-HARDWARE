# =============================================================================
# SYNWAVE - tests/test_gates.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# CERN-OHL-S-2.0 - see LICENSE
# =============================================================================
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from check_gates import DATA, problems  # noqa: E402


class GatesTest(unittest.TestCase):
    def test_fabrication_is_blocked_today(self):
        status = json.loads(DATA.read_text(encoding="utf-8"))
        self.assertFalse(status["fabrication_allowed"])
        self.assertEqual(problems(status), [])

    def test_an_open_gate_blocks_fabrication(self):
        status = {"gates": [{"id": "G0", "state": "open"}], "fabrication_allowed": True}
        self.assertTrue(problems(status))

    def test_every_gate_is_listed_once(self):
        status = json.loads(DATA.read_text(encoding="utf-8"))
        self.assertEqual([gate["id"] for gate in status["gates"]], [f"G{n}" for n in range(10)])
        short = {"gates": status["gates"][:-1], "fabrication_allowed": False}
        self.assertEqual(problems(short), ["gate G9 is missing"])
        doubled = {"gates": status["gates"] + status["gates"][:1], "fabrication_allowed": False}
        self.assertEqual(problems(doubled), ["unknown or repeated gate G0"])


if __name__ == "__main__":
    unittest.main()
