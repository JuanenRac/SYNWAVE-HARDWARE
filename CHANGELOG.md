# Changelog

All notable changes to this project are documented here.

## [Unreleased]

- CI: a push starts the workflow only on `main`, so a pull request is checked once.

## [0.0.1] - Pin, gate and test checks

- README (eight languages): the quick facts give the number of automated tests. The list of repositories includes SYNWAVE-IOS.
- Repository skeleton: Design folders and a gate list that keeps fabrication blocked; test.

### Added

- Tests of the two checkers at their limits and with damaged inputs: placeholder values, repeated values in another case, pairs written with signs, empty, binary and cut files, unknown gate states and the exit codes.
- Documentation of the tests (`docs/TESTING.md`).
- Checker of the single source of signals and pins (`tools/check_pins.py`, `docs/PIN_SOURCE.md`): repeated signals, contacts, nets and balls, broken or inverted P/N pairs, mixed bank voltages, the forbidden contacts of a private rules file and views that disagree with the source. No pin table is in the repository yet; tested with made-up examples.

### Fixed

- The gate list holds G0 to G9, not only G0 to G5, and the checker fails when a gate is missing or repeated; all stay open.

### Changed

- The project manifest and the texts of the README files (eight languages) describe what the repository does today in place of calling it a skeleton.
- README (eight languages) brought up to date from the shared sources: what is here today and the features row of the status table now say what is in the repository.
- The name and e-mail of the author are now in the file headers and in an author section of the README in the eight languages.
- README (eight languages): SYNWAVE-UPDATER added to the related repositories.
- The workflows use the newer pinned versions of the actions they call.
