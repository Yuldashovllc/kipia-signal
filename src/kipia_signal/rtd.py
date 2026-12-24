"""Platinum resistance thermometers: Pt100 (IEC 60751) and 100П (GOST 6651-2009).

The resistance of the sensor at temperature ``t`` (degC) is:

=====================  ==================================================
-200 ... 0 degC        R = R0 * (1 + A*t + B*t^2 + C*(t - 100)*t^3)
0 ... 850 degC         R = R0 * (1 + A*t + B*t^2)
=====================  ==================================================

``R0`` is the resistance at 0 degC: 100 ohm for a Pt100 or a 100П.

There are two platinum curves, and the wrong one gives a wrong temperature
(1.6 degC at 100 degC, 8.6 degC at 500 degC). Go by the marking on the sensor:

=================  ===============  ========================================
Marking            Curve            Standard
=================  ===============  ========================================
Pt100, Pt1000      ``PT385``        IEC 60751 and GOST 6651-2009
100П, 50П          ``PT391``        GOST 6651-2009 (Russian letter П after R0)
=================  ===============  ========================================

Sources. ``PT385``: the free preview pages of IEC 60751:2022, clause 4.2; the
full text, with its resistance tables, was not available. ``PT391``: the text of
GOST 6651-2009, clause 5.2 and table A.2, as published on meganorm.ru.
"""

from __future__ import annotations

import math
from enum import Enum

from ._validate import SignalError, check_number

__all__ = ["PtCurve", "celsius_to_ohm", "ohm_to_celsius"]

_T_MIN = -200.0
_T_MAX = 850.0

# Published tables round a 100 ohm sensor to 0.01 ohm, so 18.52 ohm (Pt100 at
# -200 degC) is a hair below the exact limit. Accept half of that last digit,
# as a part of R0.
_TABLE_ROUNDING = 0.005 / 100.0


class PtCurve(Enum):
    """Platinum resistance curve; the value holds the coefficients (A, B, C)."""

    PT385 = (3.9083e-3, -5.775e-7, -4.183e-12)
    """alpha = 0.00385 1/degC: Pt100, Pt1000 (IEC 60751, GOST 6651-2009)."""

    PT391 = (3.9690e-3, -5.841e-7, -4.330e-12)
    """alpha = 0.00391 1/degC: 100П, 50П (GOST 6651-2009)."""

    def __init__(self, a: float, b: float, c: float) -> None:
        self.a = a
        self.b = b
        self.c = c

    def __str__(self) -> str:
        return self.name


def _ratio(t: float, curve: PtCurve) -> float:
    """R/R0 at ``t`` degC."""
    ratio = 1.0 + curve.a * t + curve.b * t**2
    if t < 0.0:
        ratio += curve.c * (t - 100.0) * t**3
    return ratio


def _check_sensor(r0: object, curve: object) -> tuple[float, PtCurve]:
    result = check_number("r0", r0)
    if result <= 0.0:
        raise SignalError(f"r0 must be above 0 ohm, got {r0!r}")
    if not isinstance(curve, PtCurve):
        raise SignalError(f"curve must be PtCurve.PT385 or PtCurve.PT391, got {curve!r}")
    return result, curve


def celsius_to_ohm(t: float, *, r0: float = 100.0, curve: PtCurve = PtCurve.PT385) -> float:
    """Resistance (ohm) of a platinum sensor at ``t`` degC.

    :param t: temperature, -200 to 850 degC. Outside this range the equation
        is not defined and :class:`SignalError` is raised.
    :param r0: resistance at 0 degC: 100 for Pt100 and 100П (default), 1000 for
        Pt1000, 50 for 50П.
    :param curve: ``PtCurve.PT385`` for Pt100 (default), ``PtCurve.PT391`` for
        100П.

    >>> round(celsius_to_ohm(100), 2)
    138.51
    >>> round(celsius_to_ohm(100, r0=1000), 1)
    1385.1
    >>> round(celsius_to_ohm(100, curve=PtCurve.PT391), 2)
    139.11
    """
    t = check_number("t", t)
    r0, curve = _check_sensor(r0, curve)
    if not _T_MIN <= t <= _T_MAX:
        raise SignalError(f"t must be in {_T_MIN:g}..{_T_MAX:g} degC, got {t!r}")
    return r0 * _ratio(t, curve)


def ohm_to_celsius(ohm: float, *, r0: float = 100.0, curve: PtCurve = PtCurve.PT385) -> float:
    """Temperature (degC) for the resistance of a platinum sensor.

    The inverse of :func:`celsius_to_ohm`, with the same ``r0`` and ``curve``.
    ``ohm`` is the resistance of the sensor alone: with two-wire connection
    subtract the lead resistance first (for a 100 ohm sensor, 0.39 ohm is about
    1 degC near 0 degC).

    A resistance outside the range of the curve, for example from a broken or
    shorted sensor, raises :class:`SignalError`.

    >>> round(ohm_to_celsius(119.40), 1)
    50.0
    >>> round(ohm_to_celsius(60.26), 1)
    -100.0
    >>> round(ohm_to_celsius(119.70, curve=PtCurve.PT391), 1)
    50.0
    """
    ohm = check_number("ohm", ohm)
    r0, curve = _check_sensor(r0, curve)
    low, high = _ratio(_T_MIN, curve), _ratio(_T_MAX, curve)
    ratio = ohm / r0
    if not low - _TABLE_ROUNDING <= ratio <= high + _TABLE_ROUNDING:
        raise SignalError(
            f"ohm must be in {low * r0:.6g}..{high * r0:.6g} for r0={r0:g} and curve {curve} "
            f"({_T_MIN:g}..{_T_MAX:g} degC), got {ohm!r}"
        )
    ratio = min(max(ratio, low), high)

    # Exact solution of the quadratic, valid from 0 degC up. This form keeps
    # full precision near 0 degC and is exactly 0.0 at ohm == r0.
    x = ratio - 1.0
    t = 2.0 * x / (curve.a + math.sqrt(curve.a**2 + 4.0 * curve.b * x))
    if ratio < 1.0:
        # Below 0 degC the equation is of fourth degree: refine with Newton's
        # method. The quadratic starts within 3 degC, so this converges fast.
        for _ in range(6):
            slope = curve.a + 2.0 * curve.b * t + curve.c * (4.0 * t - 300.0) * t**2
            t -= (_ratio(t, curve) - ratio) / slope
    return min(max(t, _T_MIN), _T_MAX)
