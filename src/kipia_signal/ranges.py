"""Standard analog signal ranges.

* 4-20 mA: live-zero direct current signal, IEC 60381-1
  ("Analogue signals for process control systems - Part 1: Direct current
  signals").
* 0-10 V and 1-5 V: direct voltage signals, the subject of IEC 60381-2
  ("Analogue signals for process control systems - Part 2: Direct voltage
  signals"). These are the two voltage ranges most often met in practice.
"""

from __future__ import annotations

from dataclasses import dataclass

from ._validate import check_span


@dataclass(frozen=True)
class SignalRange:
    """A physical signal range, for example 4-20 mA.

    ``low`` maps to 0 % of span and ``high`` maps to 100 % of span.
    """

    low: float
    high: float
    unit: str

    def __post_init__(self) -> None:
        lo, hi = check_span("low", self.low, "high", self.high)
        object.__setattr__(self, "low", lo)
        object.__setattr__(self, "high", hi)

    @property
    def span(self) -> float:
        """``high - low``."""
        return self.high - self.low

    def __str__(self) -> str:
        return f"{self.low:g}-{self.high:g} {self.unit}"


MA_4_20 = SignalRange(4.0, 20.0, "mA")
"""4-20 mA current loop (IEC 60381-1)."""

V_0_10 = SignalRange(0.0, 10.0, "V")
"""0-10 V voltage signal (IEC 60381-2 covers direct voltage signals)."""

V_1_5 = SignalRange(1.0, 5.0, "V")
"""1-5 V voltage signal, for example 4-20 mA across a 250 ohm resistor."""
