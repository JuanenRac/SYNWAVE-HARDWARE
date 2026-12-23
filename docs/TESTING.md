# Testing SYNWAVE-HARDWARE

```bash
python -m unittest discover -s tests -v
```

`test_gates.py` covers the check of the design gates and `test_pins.py` the check of pin tables (see [PIN_SOURCE.md](PIN_SOURCE.md)), both with invented data.

A pass says that files agree with each other. No board has been built, powered or measured.
