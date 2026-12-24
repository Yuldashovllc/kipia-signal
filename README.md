# kipia-signal

[![PyPI](https://img.shields.io/pypi/v/kipia-signal)](https://pypi.org/project/kipia-signal/)
[![Python](https://img.shields.io/pypi/pyversions/kipia-signal)](https://pypi.org/project/kipia-signal/)
[![tests](https://github.com/Yuldashovllc/kipia-signal/actions/workflows/tests.yml/badge.svg)](https://github.com/Yuldashovllc/kipia-signal/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Small, dependency-free Python helpers for analog process signals:
4-20 mA and 0-10 V / 1-5 V scaling, square-root extraction for
differential-pressure flow, NAMUR NE 43 signal status, and Pt100
(IEC 60751) / 100П (GOST 6651-2009) resistance to temperature.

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

### Pt100 and 100П temperature sensors

```python
from kipia_signal import PtCurve, celsius_to_ohm, ohm_to_celsius

# Pt100, IEC 60751 (default)
celsius_to_ohm(100)                             # 138.5055 ohm
ohm_to_celsius(119.40)                          # about 50.01 degC
celsius_to_ohm(100, r0=1000)                    # 1385.055 ohm (Pt1000)

# 100П, GOST 6651-2009
ohm_to_celsius(139.11, curve=PtCurve.PT391)     # about 100.01 degC
celsius_to_ohm(-50, curve=PtCurve.PT391)        # about 80.00 ohm
celsius_to_ohm(100, r0=50, curve=PtCurve.PT391) # about 69.55 ohm (50П)
```

**Check the marking on your sensor first.** There are two platinum curves:

| Marking                         | Curve                     | alpha   | Standard                   |
|---------------------------------|---------------------------|---------|----------------------------|
| Pt100, Pt1000 (Latin, before)   | `PtCurve.PT385` (default) | 0.00385 | IEC 60751, GOST 6651-2009  |
| 100П, 50П (Russian П, after)    | `PtCurve.PT391`           | 0.00391 | GOST 6651-2009             |

GOST 6651-2009 covers both, so the word "GOST" in the documents does not tell
you the curve. The library cannot detect a wrong choice: the resistance looks
normal, only the temperature is wrong. A 100П read as a Pt100:

| True temperature | 100П resistance | Read with the default curve |
|------------------|-----------------|-----------------------------|
| -100 degC        | 59.64 ohm       | -101.5 degC                 |
| 100 degC         | 139.11 ohm      | 101.6 degC                  |
| 200 degC         | 177.04 ohm      | 203.2 degC                  |
| 500 degC         | 283.85 ohm      | 508.6 degC                  |

The range is -200 to 850 degC for both curves, the range of the equations in
both standards. Outside it, for example with a broken or shorted sensor,
`SignalError` is raised; nothing is extrapolated. Your sensor may cover less:
in GOST 6651-2009 the tolerance classes end at 660 degC for wire-wound and
600 degC for film platinum sensors.

`ohm` is the resistance of the sensor alone. With a two-wire connection
subtract the lead resistance: for a 100 ohm sensor, 0.39 ohm is about 1 degC
near 0 degC. The result is the nominal curve; the tolerance class of the sensor
and its calibration corrections are not included.

**Older 100П sensors (GOST 6651-94, W100 = 1.3910).** That edition had slightly
different coefficients. Its table A.1 read with `PtCurve.PT391` differs by at
most 0.03 degC from -190 to 200 degC, 0.13 degC at -200 and 500 degC, 0.18 degC
at 600 degC and 0.45 degC at 850 degC. This is below the class A and class B
tolerances, but matters if you compare with a calibration sheet made to the
1994 table. Editions before 1994 were not checked.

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
- IEC 60751:2022, *Industrial platinum resistance thermometers and platinum
  temperature sensors*. Equations, coefficients and range as shown in the free
  preview pages (clause 4.2). The full text was not available, so the tests
  compare with the tables reproduced by Heraeus ("Grundwerte DIN EN 60751,
  100 Ohm") and Isotech ("Industrial Platinum Resistance Thermometer Tables",
  IEC 60751:2008).
- GOST 6651-2009, *Platinum, copper and nickel resistance thermometers*:
  equation and coefficients for alpha = 0.00391 (clause 5.2), table A.2 and
  tolerance ranges (table 2), read in the text published on meganorm.ru.
- GOST 6651-94 (replaced by the 2009 edition), table A.1 for W100 = 1.3910,
  read in the text published on dnaop.com, only for the comparison above.

This library is not a substitute for the standards themselves or for a
plant's own safety and calibration procedures. It is alpha software: do not use
it in safety functions (SIS, fire and gas systems).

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
  o'lchov (3.8 dan 20.5 mA gacha);
- Pt100 / Pt1000 (IEC 60751) va 100П / 50П (ГОСТ 6651-2009) qarshiligini
  haroratga va teskari o'tkazish (`ohm_to_celsius`, `celsius_to_ohm`),
  -200 dan 850 °C gacha.

**Diqqat:** datchik markasiga qarang. Pt100 (α = 0,00385) uchun hech narsa
qo'shmang, 100П (α = 0,00391) uchun `curve=PtCurve.PT391` yozing. Adashsangiz,
100 °C da 1,6 °C, 500 °C da 8,6 °C xato chiqadi va kutubxona buni sezmaydi.

Misol:

```python
from kipia_signal import PtCurve, ma_to_value, ne43_status, ohm_to_celsius

ma_to_value(12.0, 0, 10)   # 0-10 bar datchik, 12 mA -> 5.0 bar
ne43_status(3.5)           # Ne43Status.FAILURE_LOW (liniya uzilgan yoki datchik nosoz)
ohm_to_celsius(138.51)     # Pt100, taxminan 100 °C
ohm_to_celsius(139.11, curve=PtCurve.PT391)  # 100П, taxminan 100 °C
```

Muallif: Ruslan Yuldashov. Litsenziya: MIT.
