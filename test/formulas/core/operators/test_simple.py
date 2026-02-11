"""Tests for simple operators: op_add and op_td_make."""

import pytest
from datetime import timedelta, datetime
import polars as pl
import datetime as dt

from formulas.core.operators.simple import op_add
from formulas.core.operators.time import op_td_make
from formulas.core.runtime.value import (
    Lit, Str, Bool, TimeDelta, TimeSeriesFloat64, TimeSeriesBool
)


class TestOpTdMake:
    """Test op_td_make operator."""

    def test_td_make_single_component(self):
        """Test creating timedelta with single component."""
        result = op_td_make(hours=Lit(1))
        assert isinstance(result, TimeDelta)
        assert result.delta == timedelta(hours=1)

    def test_td_make_multiple_components(self):
        """Test creating timedelta with multiple components."""
        result = op_td_make(
            days=Lit(1),
            hours=Lit(2),
            minutes=Lit(30)
        )
        assert isinstance(result, TimeDelta)
        assert result.delta == timedelta(days=1, hours=2, minutes=30)

    def test_td_make_all_components(self):
        """Test creating timedelta with all components."""
        result = op_td_make(
            days=Lit(1),
            seconds=Lit(30),
            microseconds=Lit(500),
            milliseconds=Lit(100),
            minutes=Lit(5),
            hours=Lit(3),
            weeks=Lit(2)
        )
        assert isinstance(result, TimeDelta)
        expected = timedelta(
            days=1, seconds=30, microseconds=500,
            milliseconds=100, minutes=5, hours=3, weeks=2
        )
        assert result.delta == expected

    def test_td_make_none_defaults_to_zero(self):
        """Test that None parameters default to 0."""
        result = op_td_make()
        assert isinstance(result, TimeDelta)
        assert result.delta == timedelta()

    def test_td_make_float_lit_raises_error(self):
        """Test that float Lit raises ValueError."""
        with pytest.raises(ValueError, match="must be Lit with int"):
            op_td_make(hours=Lit(1.5))

    def test_td_make_str_value_raises_error(self):
        """Test that Str value raises TypeError."""
        with pytest.raises(TypeError, match="must be Lit"):
            op_td_make(hours=Str(val="1"))  # type: ignore

    def test_td_make_bool_value_raises_error(self):
        """Test that Bool value raises TypeError."""
        with pytest.raises(TypeError, match="must be Lit"):
            op_td_make(hours=Bool(tf=True))  # type: ignore

    def test_td_make_time_series_value_raises_error(self):
        """Test that TimeSeriesFloat64 value raises TypeError."""
        df = pl.DataFrame({
            "time": [datetime(2025, 1, 1, 0, 0, tzinfo=dt.UTC)],
            "value": [1.0],
        })
        ts = TimeSeriesFloat64.__new__(TimeSeriesFloat64)
        object.__setattr__(ts, "df", df)
        
        with pytest.raises(TypeError, match="must be Lit"):
            op_td_make(hours=ts)  # type: ignore

    def test_td_make_zero_values(self):
        """Test creating timedelta with zero values."""
        result = op_td_make(days=Lit(0), hours=Lit(0))
        assert isinstance(result, TimeDelta)
        assert result.delta == timedelta()

    def test_td_make_negative_values(self):
        """Test creating timedelta with negative values."""
        result = op_td_make(hours=Lit(-2), minutes=Lit(-30))
        assert isinstance(result, TimeDelta)
        assert result.delta == timedelta(hours=-2, minutes=-30)


class TestOpAdd:
    """Test op_add operator."""

    def test_add_two_lits(self):
        """Test adding two Lit values."""
        result = op_add(Lit(5), Lit(3))
        assert isinstance(result, Lit)
        assert result.val == 8

    def test_add_lit_float(self):
        """Test adding two float Lit values."""
        result = op_add(Lit(5.5), Lit(2.5))
        assert isinstance(result, Lit)
        assert result.val == 8.0

    def test_add_lit_mixed(self):
        """Test adding int and float Lit values."""
        result = op_add(Lit(5), Lit(2.5))
        assert isinstance(result, Lit)
        assert result.val == 7.5

    def test_add_unsupported_types(self):
        """Test that unsupported type combinations raise TypeError."""
        with pytest.raises(TypeError, match="Unsupported operand types"):
            op_add(Str(val="a"), Str(val="b"))  # type: ignore
