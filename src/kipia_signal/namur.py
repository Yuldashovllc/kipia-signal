"""NAMUR NE 43 signal status for 4-20 mA transmitters.

NAMUR recommendation NE 43 ("Standardization of the signal level for the
failure information of digital transmitters") separates measurement
information from failure information on a 4-20 mA loop:

=====================  ===========================
Failure, low           I <= 3.6 mA
Measurement            3.8 mA < I < 20.5 mA
Failure, high          I >= 21.0 mA
=====================  ===========================

NE 43 does not assign the bands 3.6-3.8 mA and 20.5-21.0 mA. This library
reports them as ``UNDEFINED_LOW`` / ``UNDEFINED_HIGH`` so the caller can decide
(most systems treat them as invalid).

Inside the measurement band, 3.8-4.0 mA and 20.0-20.5 mA are the under-range
and over-range parts (the process value is outside the calibrated range, but
the signal still carries measurement information).

Boundary values above are taken from the NE 43 limit table reproduced in
Beckhoff's analog I/O documentation ("NAMUR basic information"). Check your
transmitter manual: many devices let you choose the alarm current
(for example 3.6 mA or 21.75 mA).
"""

from __future__ import annotations

from enum import Enum

from ._validate import check_number

__all__ = [
    "NE43_FAILURE_LOW_MAX",
    "NE43_MEASUREMENT_LOW",
    "NE43_MEASUREMENT_HIGH",
    "NE43_FAILURE_HIGH_MIN",
    "Ne43Status",
    "ne43_status",
    "is_measurement",
    "is_failure",
    "is_under_range",
    "is_over_range",
]

NE43_FAILURE_LOW_MAX = 3.6
"""Currents at or below this value (mA) signal a failure (NE 43)."""

NE43_MEASUREMENT_LOW = 3.8
"""Lower limit of the measurement band (mA), exclusive (NE 43)."""

NE43_MEASUREMENT_HIGH = 20.5
"""Upper limit of the measurement band (mA), exclusive (NE 43)."""

NE43_FAILURE_HIGH_MIN = 21.0
"""Currents at or above this value (mA) signal a failure (NE 43)."""

_NOMINAL_LOW = 4.0
_NOMINAL_HIGH = 20.0


class Ne43Status(str, Enum):
    """Signal status of a 4-20 mA current according to NAMUR NE 43."""

    FAILURE_LOW = "failure_low"
    UNDEFINED_LOW = "undefined_low"
    MEASUREMENT = "measurement"
    UNDEFINED_HIGH = "undefined_high"
    FAILURE_HIGH = "failure_high"

    @property
    def is_failure(self) -> bool:
        """``True`` for ``FAILURE_LOW`` and ``FAILURE_HIGH``."""
        return self in (Ne43Status.FAILURE_LOW, Ne43Status.FAILURE_HIGH)

    @property
    def is_measurement(self) -> bool:
        """``True`` when the current carries valid measurement information."""
        return self is Ne43Status.MEASUREMENT

    def __str__(self) -> str:
        return self.value


def ne43_status(ma: float) -> Ne43Status:
    """Classify a loop current according to NAMUR NE 43.

    >>> ne43_status(12.0)
    <Ne43Status.MEASUREMENT: 'measurement'>
    >>> ne43_status(3.5).is_failure
    True
    """
    current = check_number("ma", ma)
    if current <= NE43_FAILURE_LOW_MAX:
        return Ne43Status.FAILURE_LOW
    if current <= NE43_MEASUREMENT_LOW:
        return Ne43Status.UNDEFINED_LOW
    if current < NE43_MEASUREMENT_HIGH:
        return Ne43Status.MEASUREMENT
    if current < NE43_FAILURE_HIGH_MIN:
        return Ne43Status.UNDEFINED_HIGH
    return Ne43Status.FAILURE_HIGH


def is_measurement(ma: float) -> bool:
    """``True`` if the current is inside the NE 43 measurement band."""
    return ne43_status(ma).is_measurement


def is_failure(ma: float) -> bool:
    """``True`` if the current is an NE 43 failure signal (<= 3.6 or >= 21.0 mA)."""
    return ne43_status(ma).is_failure


def is_under_range(ma: float) -> bool:
    """``True`` for 3.8 mA < I < 4.0 mA: valid signal, process below range."""
    current = check_number("ma", ma)
    return NE43_MEASUREMENT_LOW < current < _NOMINAL_LOW


def is_over_range(ma: float) -> bool:
    """``True`` for 20.0 mA < I < 20.5 mA: valid signal, process above range."""
    current = check_number("ma", ma)
    return _NOMINAL_HIGH < current < NE43_MEASUREMENT_HIGH
