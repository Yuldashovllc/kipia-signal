"""Conversion between analog signals and engineering values.

Linear scaling is the straight line through (signal low, value low) and
(signal high, value high).

Square-root scaling is for flow measured with a differential pressure (DP)
transmitter on an orifice plate, nozzle or Venturi tube. The flow rate is
proportional to the square root of the differential pressure (ISO 5167-1,
"Measurement of fluid flow by means of pressure differential devices"), so a
transmitter whose output is linear in DP needs square-root extraction:

    flow fraction = sqrt(DP fraction)
"""

from __future__ import annotations

import math

from ._validate import SignalError, check_number, check_span
from .ranges import MA_4_20, V_0_10, SignalRange

__all__ = [
    "scale",
    "signal_to_percent",
    "percent_to_signal",
    "signal_to_value",
    "value_to_signal",
    "ma_to_percent",
    "percent_to_ma",
    "ma_to_value",
    "value_to_ma",
    "volts_to_value",
    "value_to_volts",
]


def scale(x: float, in_low: float, in_high: float, out_low: float, out_high: float) -> float:
    """Map ``x`` linearly from ``[in_low, in_high]`` to ``[out_low, out_high]``.

    Values outside the input range are extrapolated, not clamped.

    >>> scale(12, 4, 20, 0, 100)
    50.0
    """
    x = check_number("x", x)
    in_low, in_high = check_span("in_low", in_low, "in_high", in_high)
    out_low = check_number("out_low", out_low)
    out_high = check_number("out_high", out_high)
    return out_low + (x - in_low) * (out_high - out_low) / (in_high - in_low)


def _clamp(x: float, a: float, b: float) -> float:
    lo, hi = (a, b) if a <= b else (b, a)
    return min(max(x, lo), hi)


def signal_to_percent(x: float, signal: SignalRange, *, clamp: bool = False) -> float:
    """Percent of span for a signal value. ``clamp`` limits the result to 0-100 %."""
    percent = scale(x, signal.low, signal.high, 0.0, 100.0)
    return _clamp(percent, 0.0, 100.0) if clamp else percent


def percent_to_signal(percent: float, signal: SignalRange) -> float:
    """Signal value for a percent of span."""
    return scale(percent, 0.0, 100.0, signal.low, signal.high)


def signal_to_value(
    x: float,
    signal: SignalRange,
    low: float,
    high: float,
    *,
    sqrt: bool = False,
    cutoff_percent: float = 0.0,
    clamp: bool = False,
) -> float:
    """Engineering value for a signal value.

    :param x: measured signal, in the unit of ``signal``.
    :param signal: signal range, for example :data:`~kipia_signal.MA_4_20`.
    :param low: engineering value at 0 % of span (lower range value, LRV).
    :param high: engineering value at 100 % of span (upper range value, URV).
        ``high`` may be below ``low`` for a reverse-acting range.
    :param sqrt: apply square-root extraction (DP flow measurement).
    :param cutoff_percent: square-root only. Below this percent of the
        *output* span the result is forced to ``low``. This is the usual
        low-flow cutoff that hides the high gain of the square root near zero.
    :param clamp: limit the signal to its nominal range before converting.
        Without it, values slightly outside the range (for example 3.9 mA) are
        extrapolated linearly.
    """
    lo, hi = check_span("low", low, "high", high)
    fraction = signal_to_percent(x, signal, clamp=clamp) / 100.0
    if not sqrt:
        if cutoff_percent:
            raise SignalError("cutoff_percent is only used with sqrt=True")
        return lo + fraction * (hi - lo)

    cutoff = check_number("cutoff_percent", cutoff_percent)
    if not 0.0 <= cutoff < 100.0:
        raise SignalError(f"cutoff_percent must be in [0, 100), got {cutoff_percent!r}")
    # A negative DP fraction (signal below 0 % of span) has no real square
    # root; physically it is zero (or reverse) flow, so report zero flow.
    flow_fraction = math.sqrt(fraction) if fraction > 0.0 else 0.0
    if flow_fraction * 100.0 < cutoff:
        flow_fraction = 0.0
    return lo + flow_fraction * (hi - lo)


def value_to_signal(
    value: float,
    signal: SignalRange,
    low: float,
    high: float,
    *,
    sqrt: bool = False,
) -> float:
    """Signal value that corresponds to an engineering value.

    The inverse of :func:`signal_to_value`. With ``sqrt=True`` the value is a
    flow and the result is the DP transmitter output (squared flow fraction).
    """
    value = check_number("value", value)
    lo, hi = check_span("low", low, "high", high)
    fraction = (value - lo) / (hi - lo)
    if sqrt:
        if fraction < 0.0:
            raise SignalError(
                f"value {value!r} is outside the flow range {lo!r}..{hi!r}; "
                "square-root inverse needs a value at or above low"
            )
        fraction = fraction * fraction
    return percent_to_signal(fraction * 100.0, signal)


# 4-20 mA shortcuts -------------------------------------------------------


def ma_to_percent(ma: float, *, clamp: bool = False) -> float:
    """Percent of span for a 4-20 mA current.

    >>> ma_to_percent(12.0)
    50.0
    >>> ma_to_percent(20.0)
    100.0
    """
    return signal_to_percent(ma, MA_4_20, clamp=clamp)


def percent_to_ma(percent: float) -> float:
    """4-20 mA current for a percent of span.

    >>> percent_to_ma(25)
    8.0
    """
    return percent_to_signal(percent, MA_4_20)


def ma_to_value(
    ma: float,
    low: float,
    high: float,
    *,
    sqrt: bool = False,
    cutoff_percent: float = 0.0,
    clamp: bool = False,
) -> float:
    """Engineering value for a 4-20 mA current. See :func:`signal_to_value`.

    >>> ma_to_value(12.0, 0, 10)       # 0-10 bar transmitter
    5.0
    >>> ma_to_value(8.0, 0, 100, sqrt=True)   # DP flow, 25 % DP -> 50 % flow
    50.0
    """
    return signal_to_value(
        ma, MA_4_20, low, high, sqrt=sqrt, cutoff_percent=cutoff_percent, clamp=clamp
    )


def value_to_ma(value: float, low: float, high: float, *, sqrt: bool = False) -> float:
    """4-20 mA current for an engineering value. See :func:`value_to_signal`.

    >>> value_to_ma(5.0, 0, 10)
    12.0
    """
    return value_to_signal(value, MA_4_20, low, high, sqrt=sqrt)


# Voltage shortcuts --------------------------------------------------------


def volts_to_value(
    volts: float,
    low: float,
    high: float,
    *,
    signal: SignalRange = V_0_10,
    clamp: bool = False,
) -> float:
    """Engineering value for a voltage signal (0-10 V by default, or 1-5 V).

    >>> from kipia_signal import V_1_5
    >>> volts_to_value(3.0, 0, 200, signal=V_1_5)
    100.0
    """
    return signal_to_value(volts, signal, low, high, clamp=clamp)


def value_to_volts(value: float, low: float, high: float, *, signal: SignalRange = V_0_10) -> float:
    """Voltage signal for an engineering value (0-10 V by default)."""
    return value_to_signal(value, signal, low, high)
