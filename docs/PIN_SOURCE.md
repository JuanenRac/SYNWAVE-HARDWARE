# Single source of signals and pins

One CSV file says which signal is on which contact, net and ball. A change is made there first; every other table is a view of it and is checked
against it by `tools/check_pins.py`. The repository holds no such table yet: nothing here describes a verified board.

```bash
python tools/check_pins.py SOURCE.csv [VIEW.csv ...] [--rules data/pin_rules.json] [--json]
```

| Column | Meaning | Checked |
|---|---|---|
| `signal_id` | Name of the signal; a differential pair ends in `TXP`/`TXN` or `_P`/`_N` | Required, unique, both halves of a pair |
| `source_and_page` | Where the assignment comes from | Required in the source |
| `cm7s_contact`, `cm7s_net`, `ac7200_contact`, `ac7200_net`, `fpga_ball` | The assignment | Unique; a net of the other side of a pair is an inversion |
| `bank`, `vccio` | Optional: FPGA bank and its voltage | One voltage per bank |

An empty value, `-`, `n/a` or `TBD` is not yet assigned and is not compared for repetition. A view has a `signal_id` column, holds every signal of the
source and no other, and agrees in every column they share. [data/pin_rules.json](../data/pin_rules.json) lists contacts that must not be used and banks
with a fixed voltage. A pass says that the tables agree with each other, not that the board is right.
