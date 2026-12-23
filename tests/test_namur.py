import pytest

from kipia_signal import (
    Ne43Status,
    SignalError,
    is_failure,
    is_measurement,
    is_over_range,
    is_under_range,
    ne43_status,
)


@pytest.mark.parametrize(
    "ma, status",
    [
        (0.0, Ne43Status.FAILURE_LOW),  # open loop
        (-0.5, Ne43Status.FAILURE_LOW),
        (3.6, Ne43Status.FAILURE_LOW),  # boundary belongs to failure
        (3.7, Ne43Status.UNDEFINED_LOW),
        (3.8, Ne43Status.UNDEFINED_LOW),  # 3.8 itself is outside measurement
        (3.81, Ne43Status.MEASUREMENT),
        (4.0, Ne43Status.MEASUREMENT),
        (12.0, Ne43Status.MEASUREMENT),
        (20.0, Ne43Status.MEASUREMENT),
        (20.49, Ne43Status.MEASUREMENT),
        (20.5, Ne43Status.UNDEFINED_HIGH),
        (20.9, Ne43Status.UNDEFINED_HIGH),
        (21.0, Ne43Status.FAILURE_HIGH),  # boundary belongs to failure
        (21.75, Ne43Status.FAILURE_HIGH),  # common high alarm setting
        (25.0, Ne43Status.FAILURE_HIGH),
    ],
)
def test_ne43_status(ma, status):
    assert ne43_status(ma) is status


def test_status_flags():
    assert Ne43Status.FAILURE_LOW.is_failure
    assert Ne43Status.FAILURE_HIGH.is_failure
    assert not Ne43Status.UNDEFINED_LOW.is_failure
    assert Ne43Status.MEASUREMENT.is_measurement
    assert not Ne43Status.UNDEFINED_HIGH.is_measurement


def test_status_string():
    assert str(Ne43Status.MEASUREMENT) == "measurement"
    assert Ne43Status("failure_low") is Ne43Status.FAILURE_LOW


def test_helpers():
    assert is_measurement(12.0)
    assert not is_measurement(3.7)
    assert is_failure(3.5)
    assert is_failure(22.0)
    assert not is_failure(20.7)


@pytest.mark.parametrize("ma, expected", [(3.8, False), (3.9, True), (4.0, False), (12.0, False)])
def test_under_range(ma, expected):
    assert is_under_range(ma) is expected


@pytest.mark.parametrize("ma, expected", [(20.0, False), (20.3, True), (20.5, False)])
def test_over_range(ma, expected):
    assert is_over_range(ma) is expected


@pytest.mark.parametrize("bad", [float("nan"), "4", None])
def test_rejects_bad_input(bad):
    with pytest.raises(SignalError):
        ne43_status(bad)
