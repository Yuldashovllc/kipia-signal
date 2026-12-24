import pytest

from kipia_signal import PtCurve, SignalError, celsius_to_ohm, ohm_to_celsius

PT385 = PtCurve.PT385
PT391 = PtCurve.PT391

# Pt100 basic values, the same in both published reproductions:
# Heraeus "Grundwerte DIN EN 60751, 100 Ohm" and Isotech "Industrial Platinum
# Resistance Thermometer Tables" (IEC 60751 Ed. 2, 2008).
TABLE_385 = [
    (-200, 18.52),
    (-150, 39.72),
    (-100, 60.26),
    (-50, 80.31),
    (-10, 96.09),
    (0, 100.00),
    (10, 103.90),
    (50, 119.40),
    (100, 138.51),
    (200, 175.86),
    (300, 212.05),
    (400, 247.09),
    (500, 280.98),
    (600, 313.71),
    (700, 345.28),
    (800, 375.70),
    (850, 390.48),
]

# 100П, alpha = 0.00391: GOST 6651-2009, table A.2.
TABLE_391 = [
    (-200, 17.24),
    (-180, 25.96),
    (-150, 38.79),
    (-120, 51.37),
    (-100, 59.64),
    (-80, 67.83),
    (-50, 80.00),
    (-20, 92.04),
    (-10, 96.03),
    (0, 100.00),
    (10, 103.96),
    (20, 107.91),
    (50, 119.70),
    (100, 139.11),
    (150, 158.22),
    (200, 177.04),
    (300, 213.81),
    (400, 249.41),
    (500, 283.85),
    (600, 317.11),
    (700, 349.21),
    (800, 380.14),
    (850, 395.16),
]

TABLE = [(PT385, *row) for row in TABLE_385] + [(PT391, *row) for row in TABLE_391]


@pytest.mark.parametrize("curve, t, ohm", TABLE)
def test_resistance_matches_published_table(curve, t, ohm):
    # Half of the last printed digit, plus float noise.
    assert abs(celsius_to_ohm(t, curve=curve) - ohm) <= 0.005 + 1e-9


@pytest.mark.parametrize("curve, t, ohm", TABLE)
def test_temperature_matches_published_table(curve, t, ohm):
    # 0.005 ohm is at most 0.017 degC on these curves (0.29 ohm/degC at 850 degC).
    assert ohm_to_celsius(ohm, curve=curve) == pytest.approx(t, abs=0.018)


@pytest.mark.parametrize("curve", list(PtCurve))
@pytest.mark.parametrize("r0", [50.0, 100.0, 1000.0])
def test_round_trip_over_the_whole_range(curve, r0):
    for tenth in range(-2000, 8501):
        t = tenth / 10
        ohm = celsius_to_ohm(t, r0=r0, curve=curve)
        assert ohm_to_celsius(ohm, r0=r0, curve=curve) == pytest.approx(t, abs=1e-8)


@pytest.mark.parametrize("curve", list(PtCurve))
def test_ice_point_is_exact(curve):
    assert celsius_to_ohm(0, curve=curve) == 100.0
    assert ohm_to_celsius(100, curve=curve) == 0.0


@pytest.mark.parametrize("curve", list(PtCurve))
def test_resistance_always_rises_with_temperature(curve):
    values = [celsius_to_ohm(t, curve=curve) for t in range(-200, 851)]
    assert all(a < b for a, b in zip(values, values[1:]))


@pytest.mark.parametrize("curve, alpha", [(PT385, 0.00385), (PT391, 0.00391)])
def test_alpha(curve, alpha):
    # alpha = (R100 - R0) / (R0 * 100 degC), rounded to five decimal places
    r100 = celsius_to_ohm(100, curve=curve)
    assert round((r100 - 100) / (100 * 100), 5) == alpha


def test_default_curve_is_iec_60751():
    assert celsius_to_ohm(100) == celsius_to_ohm(100, curve=PT385)
    assert ohm_to_celsius(138.51) == ohm_to_celsius(138.51, curve=PT385)


def test_wrong_curve_gives_a_wrong_temperature():
    # The warning table in the README: a 100П read as a Pt100.
    assert ohm_to_celsius(59.64) == pytest.approx(-101.5, abs=0.05)
    assert ohm_to_celsius(139.11) == pytest.approx(101.6, abs=0.05)
    assert ohm_to_celsius(177.04) == pytest.approx(203.2, abs=0.05)
    assert ohm_to_celsius(283.85) == pytest.approx(508.6, abs=0.05)


@pytest.mark.parametrize("bad", ["PT391", "100П", 391, 0.00391, None])
def test_curve_must_be_a_pt_curve(bad):
    with pytest.raises(SignalError, match="PtCurve"):
        celsius_to_ohm(20, curve=bad)
    with pytest.raises(SignalError, match="PtCurve"):
        ohm_to_celsius(108, curve=bad)


def test_other_nominal_resistance_scales():
    assert celsius_to_ohm(100, r0=1000) == pytest.approx(10 * celsius_to_ohm(100))
    assert ohm_to_celsius(1385.055, r0=1000) == pytest.approx(100.0)
    assert ohm_to_celsius(69.553, r0=50, curve=PT391) == pytest.approx(100.0, abs=0.01)


@pytest.mark.parametrize("curve", list(PtCurve))
@pytest.mark.parametrize("t", [-200.1, 850.1, -273.15, 1000])
def test_temperature_outside_range_is_rejected(curve, t):
    with pytest.raises(SignalError, match="-200..850"):
        celsius_to_ohm(t, curve=curve)


@pytest.mark.parametrize(
    "curve, ohm",
    [(PT385, 18.51), (PT385, 390.49), (PT391, 17.23), (PT391, 395.17)]
    + [(curve, ohm) for curve in PtCurve for ohm in (0.0, -5.0, 1e6)],
)
def test_resistance_outside_range_is_rejected(curve, ohm):
    # 0 ohm: shorted sensor; 1e6 ohm: broken wire
    with pytest.raises(SignalError, match=curve.name):
        ohm_to_celsius(ohm, curve=curve)


@pytest.mark.parametrize("curve, low, high", [(PT385, 18.52, 390.485), (PT391, 17.24, 395.16)])
def test_rounded_table_limits_are_accepted(curve, low, high):
    # 18.52 ohm is below the exact Pt100 value at -200 degC (18.52008 ohm)
    assert ohm_to_celsius(low, curve=curve) == pytest.approx(-200, abs=0.018)
    assert ohm_to_celsius(high, curve=curve) == pytest.approx(850, abs=0.018)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "100", None, True])
def test_bad_numbers_are_rejected(bad):
    with pytest.raises(SignalError):
        celsius_to_ohm(bad)
    with pytest.raises(SignalError):
        ohm_to_celsius(bad)
    with pytest.raises(SignalError):
        celsius_to_ohm(20, r0=bad)


@pytest.mark.parametrize("r0", [0, -100])
def test_r0_must_be_positive(r0):
    with pytest.raises(SignalError, match="r0"):
        celsius_to_ohm(20, r0=r0)
    with pytest.raises(SignalError, match="r0"):
        ohm_to_celsius(108, r0=r0)
