# Single source of signals and pins

One CSV file says which signal is on which contact, net and ball. A change is made there first; every other table is a view of it and is checked
against it by `tools/check_pins.py`. The repository holds no such table yet: nothing here describes a verified board.

```bash
python tools/check_pins.py SOURCE.csv [VIEW.csv ...] [--rules RULES.json] [--json]
```

| Column | Meaning | Checked |
|---|---|---|
| `signal_id` | Name of the signal; a differential pair ends in `TXP`/`TXN` or `_P`/`_N` | Required, unique, both halves of a pair |
| `source_and_page` | Where the assignment comes from | Required in the source |
| any column ending in `_contact`, `_net` or `_ball` | The assignment | Unique; in a `_net` column, a net of the other side of a pair is an inversion |
| `bank`, `vccio` | Optional: bank and its voltage | One voltage per bank |

An empty value, `-`, `n/a` or `TBD` is not yet assigned and is not compared for repetition. A view has a `signal_id` column, holds every signal of the
source and no other, and agrees in every column they share.

## Rules of a board

The contacts that must not be used and the banks with a fixed voltage are not kept in this repository. They are read from a private file given with
`--rules` or in the `SYNWAVE_PIN_RULES` environment variable. Without it only the tables themselves are checked and the output says `rules=none`.
The format, with invented values:

```json
{"forbidden_contacts": {"module_contact": {"J9.99": "invented reason"}}, "bank_voltage": {"92": "0.7V"}}
```

A pass says that the tables agree with each other and with the rules given, not that the board is right.
