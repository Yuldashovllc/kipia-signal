"""Run the usage examples in the docstrings of the installed package."""

import doctest

import pytest

import kipia_signal.namur
import kipia_signal.ranges
import kipia_signal.rtd
import kipia_signal.scaling


@pytest.mark.parametrize(
    "module",
    [kipia_signal.scaling, kipia_signal.namur, kipia_signal.ranges, kipia_signal.rtd],
)
def test_docstring_examples(module):
    result = doctest.testmod(module)
    assert result.failed == 0
