# =============================================================================
# SYNWAVE - tests/test_pins.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# CERN-OHL-S-2.0 - see LICENSE
# =============================================================================
"""The signals and pins here are made up; they describe no board."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from check_pins import RULES, main, source_problems, view_problems  # noqa: E402

HEADER = "signal_id,cm7s_contact,cm7s_net,ac7200_contact,ac7200_net,fpga_ball,bank,vccio,source_and_page"
ROWS = [
    "DEMO-TXP,A.1,DEMO_TXP,B.1,RX_P,X1,16,3.3V,sheet 1",
    "DEMO-TXN,A.2,DEMO_TXN,B.2,RX_N,X2,16,3.3V,sheet 1",
    "DEMO-RESET,A.3,DEMO_RST,B.3,RESET,X3,14,3.3V,sheet 2",
]


def table(rows):
    columns = HEADER.split(",")
    return [dict(zip(columns, row.split(","))) for row in rows]


def rules():
    return json.loads(RULES.read_text(encoding="utf-8"))


def messages(rows):
    return [item["message"] for item in source_problems(table(rows), rules(), "source.csv")]


class PinSourceTest(unittest.TestCase):
    def test_a_good_source_and_view_agree(self):
        self.assertEqual(messages(ROWS), [])
        self.assertEqual(view_problems(table(ROWS), table(ROWS), "view.csv"), [])

    def test_changed_repeated_inverted_and_deleted_are_all_reported(self):
        changed = [ROWS[0], ROWS[1], ROWS[2].replace("B.3", "B.9")]
        self.assertIn("DEMO-RESET: ac7200_contact differs",
                      [p["message"] for p in view_problems(table(ROWS), table(changed), "v")])
        self.assertIn("ac7200_contact is repeated", messages(ROWS[:2] + [ROWS[2].replace("B.3", "B.1")]))
        inverted = [ROWS[0].replace("RX_P", "RX_N"), ROWS[1].replace("RX_N", "RX_P"), ROWS[2]]
        self.assertEqual(messages(inverted).count("ac7200_net is inverted in pair DEMO-TX"), 2)
        deleted = view_problems(table(ROWS), table(ROWS[:2]), "v")
        self.assertEqual([(p["message"], p["expected"]) for p in deleted],
                         [("signal is missing from the view", "DEMO-RESET")])

    def test_half_a_pair_a_forbidden_contact_and_a_mixed_bank(self):
        self.assertIn("pair DEMO-TX has no N signal", messages([ROWS[0], ROWS[2]]))
        self.assertIn("ac7200_contact must not be used: PUDC_B", messages([ROWS[2].replace("B.3", "CON2.64")]))
        self.assertIn("bank 16 has another voltage", messages([ROWS[0], ROWS[1].replace("3.3V", "1.8V")]))
        self.assertIn("bank 34 has another voltage", messages([ROWS[2].replace("14,3.3V", "34,3.3V")]))

    def test_an_empty_source_and_a_signal_without_source_fail(self):
        self.assertEqual(messages([]), ["the source has no signals"])
        self.assertIn("source_and_page is empty", messages([ROWS[2].replace("sheet 2", "")]))

    def test_the_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            source, bad = Path(folder, "source.csv"), Path(folder, "bad.csv")
            source.write_text("\n".join([HEADER, *ROWS]) + "\n", encoding="utf-8")
            bad.write_text("name\nx\n", encoding="utf-8")
            for arguments, code, text in (([str(source)], 0, "PINS=PASS"), ([str(source), "--json"], 0, '"PASS"'),
                                          ([str(source), str(bad)], 2, "PINS=ERROR"),
                                          ([str(Path(folder, "none.csv"))], 2, "PINS=ERROR")):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(arguments), code)
                self.assertIn(text, output.getvalue())


if __name__ == "__main__":
    unittest.main()
