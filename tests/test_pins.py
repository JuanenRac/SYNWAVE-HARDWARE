# =============================================================================
# SYNWAVE - tests/test_pins.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# CERN-OHL-S-2.0 - see LICENSE
# =============================================================================
"""Every signal, contact, net, ball, bank and voltage here is INVENTED for the test; they describe no board."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from check_pins import RULES_VARIABLE, main, source_problems, view_problems  # noqa: E402

HEADER = "signal_id,module_contact,module_net,chip_ball,bank,vccio,source_and_page"
ROWS = [
    "DEMO-TXP,J9.1,DEMO_TXP,ZZ1,90,0.9V,made up 1",
    "DEMO-TXN,J9.2,DEMO_TXN,ZZ2,90,0.9V,made up 1",
    "DEMO-RESET,J9.3,DEMO_RST,ZZ3,91,0.9V,made up 2",
]
# INVENTED rules; the real ones of a board stay in a private file outside the repository.
RULES = {"forbidden_contacts": {"module_contact": {"J9.99": "invented reason"}}, "bank_voltage": {"92": "0.7V"}}


def table(rows):
    columns = HEADER.split(",")
    return [dict(zip(columns, row.split(","))) for row in rows]


def messages(rows, rules=RULES):
    return [item["message"] for item in source_problems(table(rows), rules, "source.csv")]


class PinSourceTest(unittest.TestCase):
    def test_a_good_source_and_view_agree(self):
        self.assertEqual(messages(ROWS), [])
        self.assertEqual(view_problems(table(ROWS), table(ROWS), "view.csv"), [])

    def test_changed_repeated_inverted_and_deleted_are_all_reported(self):
        changed = [ROWS[0], ROWS[1], ROWS[2].replace("J9.3", "J9.8")]
        self.assertIn("DEMO-RESET: module_contact differs",
                      [p["message"] for p in view_problems(table(ROWS), table(changed), "v")])
        self.assertIn("module_contact is repeated", messages(ROWS[:2] + [ROWS[2].replace("J9.3", "J9.1")]))
        inverted = [ROWS[0].replace("DEMO_TXP", "OTHER_N"), ROWS[1].replace("DEMO_TXN", "OTHER_P"), ROWS[2]]
        self.assertEqual(messages(inverted).count("module_net is inverted in pair DEMO-TX"), 2)
        deleted = view_problems(table(ROWS), table(ROWS[:2]), "v")
        self.assertEqual([(p["message"], p["expected"]) for p in deleted],
                         [("signal is missing from the view", "DEMO-RESET")])

    def test_half_a_pair_a_forbidden_contact_and_a_mixed_bank(self):
        self.assertIn("pair DEMO-TX has no N signal", messages([ROWS[0], ROWS[2]]))
        forbidden = [ROWS[2].replace("J9.3", "J9.99")]
        self.assertIn("module_contact must not be used: invented reason", messages(forbidden))
        self.assertEqual(messages(forbidden, {}), [])
        self.assertIn("bank 90 has another voltage", messages([ROWS[0], ROWS[1].replace("0.9V", "0.8V")]))
        self.assertIn("bank 92 has another voltage", messages([ROWS[2].replace("91,0.9V", "92,0.9V")]))

    def test_an_empty_source_and_a_signal_without_source_fail(self):
        self.assertEqual(messages([]), ["the source has no signals"])
        self.assertIn("source_and_page is empty", messages([ROWS[2].replace("made up 2", "")]))

    def test_the_command_line_and_where_the_rules_come_from(self):
        with tempfile.TemporaryDirectory() as folder:
            source, bad, rules = Path(folder, "source.csv"), Path(folder, "bad.csv"), Path(folder, "rules.json")
            forbidden = Path(folder, "forbidden.csv")
            source.write_text("\n".join([HEADER, *ROWS]) + "\n", encoding="utf-8")
            forbidden.write_text("\n".join([HEADER, ROWS[2].replace("J9.3", "J9.99")]) + "\n", encoding="utf-8")
            bad.write_text("name\nx\n", encoding="utf-8")
            rules.write_text(json.dumps(RULES), encoding="utf-8")
            for arguments, variable, code, text in (
                    ([str(source)], "", 0, "rules=none"),
                    ([str(source), "--json"], "", 0, '"PASS"'),
                    ([str(forbidden)], "", 0, "rules=none"),
                    ([str(forbidden), "--rules", str(rules)], "", 1, "rules=loaded"),
                    ([str(forbidden)], str(rules), 1, "rules=loaded"),
                    ([str(source)], str(Path(folder, "none.json")), 2, "PINS=ERROR"),
                    ([str(source), str(bad)], "", 2, "PINS=ERROR"),
                    ([str(Path(folder, "none.csv"))], "", 2, "PINS=ERROR")):
                with mock.patch.dict(os.environ, {RULES_VARIABLE: variable}), \
                        contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(arguments), code, arguments)
                self.assertIn(text, output.getvalue())


if __name__ == "__main__":
    unittest.main()
