# =============================================================================
# SYNWAVE - tools/check_pins.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# CERN-OHL-S-2.0 - see LICENSE
# =============================================================================
"""Checks the single source of signals and pins, and every view against it. It corrects nothing.

    python tools/check_pins.py SOURCE.csv [VIEW.csv ...] [--rules RULES.json] [--json]

The forbidden contacts and fixed bank voltages of a board come from a rules file kept outside the repository, given with
--rules or in SYNWAVE_PIN_RULES; without one only the tables themselves are checked, and the result says so.
The columns are described in docs/PIN_SOURCE.md. Exit code 0 when all agrees, 1 with problems, 2 for a file
that cannot be read.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

RULES_VARIABLE = "SYNWAVE_PIN_RULES"
REQUIRED = ("signal_id", "source_and_page")
# Every contact, net and ball column may name each value only once, whatever the part it belongs to.
ASSIGNMENT = ("_contact", "_net", "_ball")
PAIR = re.compile(r"^(?P<base>.*?)(?:[_-](?P<side>[PN])|(?<=X)(?P<sign>[PN+-]))$")
EMPTY = {"", "-", "n/a", "tbd"}


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "signal_id" not in reader.fieldnames:
            raise ValueError("no signal_id column")
        return [{key: (value or "").strip() for key, value in row.items() if key} for row in reader]


def _problem(file: str, row: int, message: str, found: str = "", expected: str = "") -> dict:
    return {"file": file, "row": row, "message": message, "found": found, "expected": expected}


def _given(value: str) -> bool:
    return value.lower() not in EMPTY


def _side(name: str) -> tuple[str, str] | None:
    match = PAIR.match(name)
    if not match:
        return None
    side = match.group("side") or match.group("sign")
    return match.group("base"), "P" if side in ("P", "+") else "N"


def source_problems(rows: list[dict[str, str]], rules: dict, name: str) -> list[dict]:
    found: list[dict] = []
    seen: dict[tuple[str, str], int] = {}
    pairs: dict[str, dict[str, tuple[int, dict[str, str]]]] = {}
    voltages: dict[str, tuple[str, int]] = {bank: (volts, 0) for bank, volts in rules.get("bank_voltage", {}).items()}
    if not rows:
        return [_problem(name, 1, "the source has no signals")]
    for number, row in enumerate(rows, start=2):
        for column in REQUIRED:
            if not row.get(column):
                found.append(_problem(name, number, f"{column} is empty"))
        for column in ("signal_id", *(c for c in row if c.endswith(ASSIGNMENT))):
            value = row.get(column, "")
            if not _given(value):
                continue
            first = seen.setdefault((column, value.upper()), number)
            if first != number:
                found.append(_problem(name, number, f"{column} is repeated", value, f"once (also row {first})"))
        for column, forbidden in rules.get("forbidden_contacts", {}).items():
            reason = forbidden.get(row.get(column, "").upper())
            if reason:
                found.append(_problem(name, number, f"{column} must not be used: {reason}", row[column]))
        bank, volts = row.get("bank", ""), row.get("vccio", "")
        if _given(bank) and _given(volts):
            expected, first = voltages.setdefault(bank, (volts, number))
            if volts.upper() != expected.upper():
                found.append(_problem(name, number, f"bank {bank} has another voltage", volts,
                                      expected + (f" (row {first})" if first else "")))
        side = _side(row.get("signal_id", ""))
        if side:
            pairs.setdefault(side[0], {})[side[1]] = (number, row)
    for base, halves in pairs.items():
        for side, (number, row) in halves.items():
            if ("N" if side == "P" else "P") not in halves:
                found.append(_problem(name, number, f"pair {base} has no {'N' if side == 'P' else 'P'} signal"))
            # A net or ball whose own name says the other side is an inverted pair.
            for column in (c for c in row if c.endswith("_net")):
                other = _side(row[column])
                if other and other[1] != side:
                    found.append(_problem(name, number, f"{column} is inverted in pair {base}", row[column], f"a {side} net"))
    return found


def view_problems(source: list[dict[str, str]], view: list[dict[str, str]], name: str) -> list[dict]:
    """A view holds every signal of the source, no other, and the same value in every column they share."""
    found: list[dict] = []
    wanted = {row.get("signal_id", ""): row for row in source}
    shown = set()
    for number, row in enumerate(view, start=2):
        signal = row.get("signal_id", "")
        shown.add(signal)
        if signal not in wanted:
            found.append(_problem(name, number, "signal is not in the source", signal))
            continue
        for column, value in row.items():
            if column in wanted[signal] and value != wanted[signal][column]:
                found.append(_problem(name, number, f"{signal}: {column} differs", value, wanted[signal][column]))
    found += [_problem(name, 0, "signal is missing from the view", "", signal) for signal in wanted if signal not in shown]
    return found


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the single source of pins and its views.")
    parser.add_argument("source")
    parser.add_argument("views", nargs="*")
    parser.add_argument("--rules", default=os.environ.get(RULES_VARIABLE), help=f"private rules file (or {RULES_VARIABLE})")
    parser.add_argument("--json", action="store_true")
    options = parser.parse_args(arguments)
    try:
        rules = json.loads(Path(options.rules).read_text(encoding="utf-8")) if options.rules else {}
        source = read(Path(options.source))
        found = source_problems(source, rules, Path(options.source).name)
        for view in options.views:
            found += view_problems(source, read(Path(view)), Path(view).name)
    except (OSError, ValueError, csv.Error) as error:
        print(f"PINS=ERROR {error}")
        return 2
    if options.json:
        print(json.dumps({"result": "FAIL" if found else "PASS", "rules": bool(options.rules), "problems": found}, indent=2))
    else:
        for item in found:
            print(f"{item['file']}:{item['row']}: {item['message']}; found {item['found']!r}, expected {item['expected']!r}")
        print(f"PINS={'FAIL' if found else 'PASS'} problems={len(found)} rules={'loaded' if options.rules else 'none'}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
