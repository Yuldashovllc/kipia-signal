# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-24

### Added

- Platinum resistance thermometers, -200 to 850 degC: `celsius_to_ohm` and
  `ohm_to_celsius`, with `r0` for other nominal resistances such as Pt1000.
  Values outside the range raise `SignalError`.
- `PtCurve` selects the curve: `PT385` for Pt100 after IEC 60751 (default),
  `PT391` for 100П after GOST 6651-2009.

### Changed

- The README says plainly that the library is not for safety functions.

## [0.1.1] - 2026-12-23

### Fixed

- Package metadata now requires Python 3.10+, matching the README and the
  tested versions (0.1.0 on PyPI said 3.9+).
- `annotations` no longer appears in the package namespace.

### Added

- PyPI, Python version, tests and license badges in the README.
- Test that the public names match `__all__`.

## [0.1.0] - 2026-12-22

### Added

- Linear conversion between 4-20 mA and engineering values
  (`ma_to_value`, `value_to_ma`), percent of span (`ma_to_percent`,
  `percent_to_ma`).
- Square-root extraction for differential-pressure flow (`sqrt=True`) with an
  optional low-flow cutoff (`cutoff_percent`).
- 0-10 V and 1-5 V voltage helpers (`volts_to_value`, `value_to_volts`).
- Generic `SignalRange` with `signal_to_value`, `value_to_signal`, `scale`.
- NAMUR NE 43 signal status (`ne43_status`, `Ne43Status`, `is_failure`,
  `is_measurement`, `is_under_range`, `is_over_range`).
- `SignalError` (a `ValueError`) for invalid inputs and ranges.
