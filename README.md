# kipia-signal

[![PyPI](https://img.shields.io/pypi/v/kipia-signal)](https://pypi.org/project/kipia-signal/)
[![Python](https://img.shields.io/pypi/pyversions/kipia-signal)](https://pypi.org/project/kipia-signal/)
[![tests](https://github.com/Yuldashovllc/kipia-signal/actions/workflows/tests.yml/badge.svg)](https://github.com/Yuldashovllc/kipia-signal/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Small, dependency-free Python helpers for analog process signals:
4-20 mA and 0-10 V / 1-5 V scaling, square-root extraction for
differential-pressure flow, and NAMUR NE 43 signal status.

"KIPiA" (Russian: КИПиА) is the usual name for instrumentation and automation
in Uzbekistan and other CIS countries. The library is written by a working
instrumentation and metrology engineer for everyday loop checks, scripts,
data cleaning and teaching.

- Python 3.10+
- No dependencies
- Fully typed (`py.typed`)
- MIT license

## Install

```bash
pip install kipia-signal
```

## Quick start

```python
from kipia_signal import ma_to_value, value_to_ma, ma_to_percent, ne43_status

# Pressure transmitter 0-10 bar
ma_to_value(12.0, 0, 10)            # 5.0 bar
value_to_ma(2.5, 0, 10)             # 8.0 mA
ma_to_percent(16.0)                 # 75.0 %

# Temperature transmitter -50..150 degC
ma_to_value(12.0, -50, 150)         # 50.0 degC

# Values just outside 4-20 mA are extrapolated; clamp if you need the range
ma_to_value(3.9, 0, 16)             # about -0.1
ma_to_value(3.9, 0, 16, clamp=True) # 0.0

# NAMUR NE 43 status
ne43_status(12.0)                   # Ne43Status.MEASUREMENT
ne43_status(3.5).is_failure         # True
ne43_status(21.75)                  # Ne43Status.FAILURE_HIGH
```

### Differential-pressure flow (square-root extraction)

The flow through an orifice plate, nozzle or Venturi tube is proportional to
the square root of the differential pressure (ISO 5167-1). When the DP
transmitter output is linear in DP, use `sqrt=True`:

```python
from kipia_signal import ma_to_value, value_to_ma

ma_to_value(8.0, 0, 250, sqrt=True)                     # 125.0 m3/h (25 % DP -> 50 % flow)
ma_to_value(4.04, 0, 250, sqrt=True, cutoff_percent=6)  # 0.0, below low-flow cutoff
value_to_ma(125.0, 0, 250, sqrt=True)                   # 8.0 mA
```

`cutoff_percent` is in percent of the **flow** span. Below it the result is
forced to the lower range value, which hides the high gain of the square root
near zero.

### Voltage signals

```python
from kipia_signal import volts_to_value, value_to_volts, V_1_5

volts_to_value(5.0, 0, 100)              # 50.0 (0-10 V by default)
volts_to_value(3.0, 0, 200, signal=V_1_5)  # 100.0
value_to_volts(25, 0, 100)               # 2.5 V
```

### Any signal range

```python
from kipia_signal import SignalRange, signal_to_value

MA_0_20 = SignalRange(0, 20, "mA")
signal_to_value(10.0, MA_0_20, 0, 100)   # 50.0
```

## NAMUR NE 43 limits

| Status            | Current                |
|-------------------|------------------------|
| `FAILURE_LOW`     | I <= 3.6 mA            |
| `UNDEFINED_LOW`   | 3.6 mA < I <= 3.8 mA   |
| `MEASUREMENT`     | 3.8 mA < I < 20.5 mA   |
| `UNDEFINED_HIGH`  | 20.5 mA <= I < 21.0 mA |
| `FAILURE_HIGH`    | I >= 21.0 mA           |

NE 43 defines the failure and measurement bands. It does not assign
3.6-3.8 mA and 20.5-21.0 mA; this library reports them as `UNDEFINED_*` and
leaves the decision to you. Inside the measurement band, `is_under_range()`
(3.8-4.0 mA) and `is_over_range()` (20.0-20.5 mA) tell you that the process
value is outside the calibrated range while the signal is still valid.

Many transmitters let you choose the alarm current (for example 3.6 mA or
21.75 mA); check the device manual.

## Standards referenced

- IEC 60381-1:1982, *Analogue signals for process control systems - Part 1:
  Direct current signals* (4-20 mA).
- IEC 60381-2:1978, *Analogue signals for process control systems - Part 2:
  Direct voltage signals*.
- NAMUR NE 43, *Standardization of the signal level for the failure
  information of digital transmitters*. Limit values as reproduced in
  Beckhoff's analog I/O documentation, "NAMUR basic information".
- ISO 5167-1, *Measurement of fluid flow by means of pressure differential
  devices inserted in circular cross-section conduits running full - Part 1:
  General principles and requirements*.

This library is not a substitute for the standards themselves or for a
plant's own safety and calibration procedures.

## Development

```bash
pip install -e ".[test]"
pytest
```

## O'zbekcha qisqacha

`kipia-signal` asbobsozlik va avtomatika (KIPiA, КИПиА) muhandislari uchun
kichik Python kutubxonasi:

- 4-20 mA tokni muhandislik qiymatiga va teskari o'tkazish
  (`ma_to_value`, `value_to_ma`), shkala foizi (`ma_to_percent`);
- bosim farqi (perepad, differential pressure) bo'yicha sarf o'lchashda
  kvadrat ildiz chiqarish (`sqrt=True`), ISO 5167-1 asosida;
- 0-10 V va 1-5 V kuchlanish signallari;
- NAMUR NE 43 bo'yicha signal holati: nosozlik (≤3.6 mA yoki ≥21.0 mA),
  o'lchov (3.8 dan 20.5 mA gacha).

Misol:

```python
from kipia_signal import ma_to_value, ne43_status

ma_to_value(12.0, 0, 10)   # 0-10 bar datchik, 12 mA -> 5.0 bar
ne43_status(3.5)           # Ne43Status.FAILURE_LOW (liniya uzilgan yoki datchik nosoz)
```

Muallif: Ruslan Yuldashov. Litsenziya: MIT.
