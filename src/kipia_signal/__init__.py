"""kipia-signal: 4-20 mA, 0-10 V and NAMUR NE 43 helpers for instrumentation.

KIPiA (Russian: КИПиА) means instrumentation and automation.
"""

from __future__ import annotations

from ._validate import SignalError
from .namur import (
    NE43_FAILURE_HIGH_MIN,
    NE43_FAILURE_LOW_MAX,
    NE43_MEASUREMENT_HIGH,
    NE43_MEASUREMENT_LOW,
    Ne43Status,
    is_failure,
    is_measurement,
    is_over_range,
    is_under_range,
    ne43_status,
)
from .ranges import MA_4_20, V_0_10, V_1_5, SignalRange
from .scaling import (
    ma_to_percent,
    ma_to_value,
    percent_to_ma,
    percent_to_signal,
    scale,
    signal_to_percent,
    signal_to_value,
    value_to_ma,
    value_to_signal,
    value_to_volts,
    volts_to_value,
)

__version__ = "0.1.0"

__all__ = [
    "MA_4_20",
    "NE43_FAILURE_HIGH_MIN",
    "NE43_FAILURE_LOW_MAX",
    "NE43_MEASUREMENT_HIGH",
    "NE43_MEASUREMENT_LOW",
    "V_0_10",
    "V_1_5",
    "Ne43Status",
    "SignalError",
    "SignalRange",
    "__version__",
    "is_failure",
    "is_measurement",
    "is_over_range",
    "is_under_range",
    "ma_to_percent",
    "ma_to_value",
    "ne43_status",
    "percent_to_ma",
    "percent_to_signal",
    "scale",
    "signal_to_percent",
    "signal_to_value",
    "value_to_ma",
    "value_to_signal",
    "value_to_volts",
    "volts_to_value",
]
