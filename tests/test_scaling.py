import math

import pytest

from kipia_signal import (
    MA_4_20,
    V_0_10,
    V_1_5,
    SignalError,
    SignalRange,
    ma_to_percent,
    ma_to_value,
    percent_to_ma,
    scale,
    signal_to_value,
    value_to_ma,
    value_to_signal,
    value_to_volts,
    volts_to_value,
)


@pytest.mark.parametrize(
    "ma, percent",
    [(4.0, 0.0), (8.0, 25.0), (12.0, 50.0), (16.0, 75.0), (20.0, 100.0)],
)
def test_ma_to_percent_reference_points(ma, percent):
    assert ma_to_percent(ma) == pytest.approx(percent)
    assert percent_to_ma(percent) == pytest.approx(ma)


def test_ma_to_percent_extrapolates_outside_range():
    assert ma_to_percent(3.8) == pytest.approx(-1.25)
    assert ma_to_percent(20.5) == pytest.approx(103.125)


def test_ma_to_percent_clamp():
    assert ma_to_percent(3.8, clamp=True) == 0.0
    assert ma_to_percent(21.0, clamp=True) == 100.0


@pytest.mark.parametrize(
    "ma, low, high, expected",
    [
        (4.0, 0, 10, 0.0),
        (12.0, 0, 10, 5.0),
        (20.0, 0, 10, 10.0),
        (12.0, -50, 150, 50.0),  # temperature -50..150 degC
        (12.0, -1, 1, 0.0),  # compound pressure range
        (8.0, 100, 0, 75.0),  # reverse-acting range
    ],
)
def test_ma_to_value_linear(ma, low, high, expected):
    assert ma_to_value(ma, low, high) == pytest.approx(expected)


@pytest.mark.parametrize("value", [-50.0, 0.0, 12.5, 99.9, 150.0])
def test_linear_round_trip(value):
    ma = value_to_ma(value, -50, 150)
    assert ma_to_value(ma, -50, 150) == pytest.approx(value)


def test_clamp_limits_value_to_range():
    assert ma_to_value(3.9, 0, 10, clamp=True) == 0.0
    assert ma_to_value(20.4, 0, 10, clamp=True) == 10.0
    assert ma_to_value(3.9, 0, 16) == pytest.approx(-0.1)


@pytest.mark.parametrize(
    "ma, flow_percent",
    [
        (4.0, 0.0),
        (4.16, 10.0),  # 1 % DP -> 10 % flow
        (8.0, 50.0),  # 25 % DP -> 50 % flow
        (12.0, math.sqrt(0.5) * 100),
        (20.0, 100.0),
    ],
)
def test_ma_to_value_square_root(ma, flow_percent):
    assert ma_to_value(ma, 0, 100, sqrt=True) == pytest.approx(flow_percent)


def test_square_root_below_zero_is_zero_flow():
    assert ma_to_value(3.9, 0, 250, sqrt=True) == 0.0


def test_square_root_cutoff():
    # 0.25 % DP -> 5 % flow, below a 6 % cutoff
    assert ma_to_value(4.04, 0, 100, sqrt=True, cutoff_percent=6) == 0.0
    # 1 % DP -> 10 % flow, above the cutoff
    assert ma_to_value(4.16, 0, 100, sqrt=True, cutoff_percent=6) == pytest.approx(10.0)


def test_cutoff_needs_sqrt():
    with pytest.raises(SignalError):
        ma_to_value(4.04, 0, 100, cutoff_percent=5)


@pytest.mark.parametrize("bad", [-1, 100, 150])
def test_cutoff_bounds(bad):
    with pytest.raises(SignalError):
        ma_to_value(10, 0, 100, sqrt=True, cutoff_percent=bad)


@pytest.mark.parametrize("flow", [0.0, 10.0, 50.0, 70.7, 100.0])
def test_square_root_round_trip(flow):
    ma = value_to_ma(flow, 0, 100, sqrt=True)
    assert ma_to_value(ma, 0, 100, sqrt=True) == pytest.approx(flow)


def test_square_root_inverse_known_point():
    assert value_to_ma(50, 0, 100, sqrt=True) == pytest.approx(8.0)


def test_square_root_inverse_rejects_negative_flow():
    with pytest.raises(SignalError):
        value_to_ma(-1, 0, 100, sqrt=True)


def test_voltage_0_10():
    assert volts_to_value(5.0, 0, 100) == pytest.approx(50.0)
    assert value_to_volts(25, 0, 100) == pytest.approx(2.5)


def test_voltage_1_5():
    assert volts_to_value(3.0, 0, 200, signal=V_1_5) == pytest.approx(100.0)
    assert value_to_volts(0, 0, 200, signal=V_1_5) == pytest.approx(1.0)


def test_generic_signal_functions():
    assert signal_to_value(5.0, V_0_10, 0, 1) == pytest.approx(0.5)
    assert value_to_signal(0.5, MA_4_20, 0, 1) == pytest.approx(12.0)


def test_scale():
    assert scale(12, 4, 20, 0, 100) == pytest.approx(50.0)
    assert scale(0, -10, 10, 0, 1) == pytest.approx(0.5)


def test_signal_range():
    custom = SignalRange(0, 20, "mA")
    assert custom.span == 20
    assert str(MA_4_20) == "4-20 mA"
    with pytest.raises(SignalError):
        SignalRange(4, 4, "mA")


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "12", None, True])
def test_rejects_bad_numbers(bad):
    with pytest.raises(SignalError):
        ma_to_value(bad, 0, 10)


def test_rejects_zero_span():
    with pytest.raises(SignalError, match="must differ"):
        ma_to_value(12, 5, 5)


def test_signal_error_is_value_error():
    assert issubclass(SignalError, ValueError)
