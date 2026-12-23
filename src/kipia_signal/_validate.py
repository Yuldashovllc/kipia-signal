"""Internal input checks shared by all modules."""

from __future__ import annotations

import math
from numbers import Real


class SignalError(ValueError):
    """Raised when an input value or a range definition is not usable."""


def check_number(name: str, value: object) -> float:
    """Return ``value`` as float, or raise :class:`SignalError`.

    Booleans are rejected on purpose: ``True`` is an ``int`` in Python, but a
    current of "True mA" is always a bug in the calling code.
    """
    if isinstance(value, bool) or not isinstance(value, Real):
        raise SignalError(f"{name} must be a real number, got {value!r}")
    result = float(value)
    if not math.isfinite(result):
        raise SignalError(f"{name} must be finite, got {value!r}")
    return result


def check_span(low_name: str, low: object, high_name: str, high: object) -> tuple[float, float]:
    """Check a range definition. ``high`` may be below ``low`` (reverse acting)."""
    lo = check_number(low_name, low)
    hi = check_number(high_name, high)
    if lo == hi:
        raise SignalError(f"{low_name} and {high_name} must differ, both are {lo!r}")
    return lo, hi
