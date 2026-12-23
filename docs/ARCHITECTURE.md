# SYNWAVE-HARDWARE architecture

The design files of the carrier board: converters, clocks, low-level RF and interlock.

It holds design work only. Fabrication stays blocked until the design gates are closed with evidence.

Flow: Requirements (gates) -> SYNWAVE-HARDWARE (design files) -> Fabrication (blocked).

## Today

Empty design folders, a gate list with every gate open and a test that keeps fabrication blocked. No schematics or boards. A checker of the single list of signals and pins and of the gates G0 to G9 runs with the tests.

![Architecture](../images/architecture.svg)
