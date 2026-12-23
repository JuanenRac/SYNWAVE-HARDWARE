# =============================================================================
# SYNWAVE - tests/test_checker_faults.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# CERN-OHL-S-2.0 - see LICENSE
# =============================================================================
"""Limits and damaged inputs of the two checkers. Every signal, contact and rule here is INVENTED."""
import contextlib
import io
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import check_gates  # noqa: E402
from check_pins import main, read, source_problems, view_problems  # noqa: E402

HEADER = "signal_id,module_contact,module_net,bank,vccio,source_and_page"


def rows(*lines):
    columns = HEADER.split(",")
    return [dict(zip(columns, line.split(","))) for line in lines]


def run(arguments):
    with contextlib.redirect_stdout(io.StringIO()) as output:
        code = main([str(item) for item in arguments])
    return code, output.getvalue()


class PinLimitsTest(unittest.TestCase):
    def test_empty_and_placeholder_values_are_not_counted_as_repeated(self):
        source = rows("DEMO-A,-,n/a,TBD,,made up", "DEMO-B,-,N/A,tbd,,made up")
        self.assertEqual(source_problems(source, {}, "s"), [])

    def test_a_repeated_value_is_found_whatever_its_case(self):
        source = rows("DEMO-A,J9.1,demo_x,,,made up", "DEMO-B,J9.2,DEMO_X,,,made up")
        found = source_problems(source, {}, "s")
        self.assertEqual([(item["message"], item["row"]) for item in found], [("module_net is repeated", 3)])

    def test_a_pair_written_with_signs_is_a_pair(self):
        self.assertEqual(source_problems(rows("DEMO-TX+,J9.1,A_P,,,x", "DEMO-TX-,J9.2,A_N,,,x"), {}, "s"), [])
        self.assertEqual([item["message"] for item in source_problems(rows("DEMO_CLKX+,J9.1,A_P,,,x"), {}, "s")],
                         ["pair DEMO_CLKX has no N signal"])

    def test_a_view_in_another_order_agrees_and_an_extra_signal_does_not(self):
        source = rows(*(f"DEMO-S{n},J9.{n},NET{n},,,x" for n in range(40)))
        view = list(source)
        random.Random(3).shuffle(view)
        self.assertEqual(view_problems(source, view, "v"), [])
        view.append(dict(source[0], signal_id="DEMO-EXTRA"))
        self.assertEqual([(item["message"], item["found"], item["row"]) for item in view_problems(source, view, "v")],
                         [("signal is not in the source", "DEMO-EXTRA", 42)])


class PinDamagedFilesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def file(self, name, data):
        path = self.folder / name
        path.write_bytes(data)
        return path

    def test_a_byte_order_mark_and_short_rows_are_read(self):
        path = self.file("s.csv", ("\ufeff" + HEADER + "\n DEMO-A ,J9.1\n").encode("utf-8"))
        self.assertEqual(read(path)[0]["signal_id"], "DEMO-A")
        code, text = run([path])
        self.assertEqual(code, 1)
        self.assertIn("source_and_page is empty", text)

    def test_an_empty_binary_or_cut_file_is_an_error(self):
        source = self.file("s.csv", f"{HEADER}\nDEMO-A,J9.1,NET,,,x\n".encode())
        for name, data in (("empty.csv", b""), ("binary.csv", b"\xff\xfe\x00\x01")):
            self.assertEqual(run([self.file(name, data)])[0], 2, name)
            self.assertEqual(run([source, self.folder / name])[0], 2, name)
        self.assertEqual(run([source, "--rules", self.file("rules.json", b'{"bank_voltage": {')])[0], 2)

    def test_a_source_cut_after_the_header_fails(self):
        code, text = run([self.file("s.csv", f"{HEADER}\n".encode())])
        self.assertEqual(code, 1)
        self.assertIn("the source has no signals", text)


class GatesFaultsTest(unittest.TestCase):
    def test_an_unknown_state_blocks_fabrication(self):
        status = {"gates": [{"id": f"G{n}", "state": "closed"} for n in range(10)], "fabrication_allowed": True}
        self.assertEqual(check_gates.problems(status), [])
        status["gates"][9]["state"] = "Closed"
        self.assertEqual(check_gates.problems(status),
                         ["unknown gate state Closed", "fabrication is allowed with open gates"])

    def test_the_command_reports_and_returns_the_exit_code(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "gates.json")
            for status, code, text in (
                    (json.loads(check_gates.DATA.read_text(encoding="utf-8")), 0, "GATES=PASS"),
                    ({"gates": [], "fabrication_allowed": True}, 1, "fabrication is allowed with open gates")):
                path.write_text(json.dumps(status), encoding="utf-8")
                with mock.patch.object(check_gates, "DATA", path), contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(check_gates.main(), code)
                self.assertIn(text, output.getvalue())


if __name__ == "__main__":
    unittest.main()
