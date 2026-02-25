"""Generate and prepare time series data for testing and demonstrations.

Example:
    >>> from formulas.wb.prepare.ts import TSGenerator, ConstantGenerator
    >>> from formulas.impl.InMemoryStorage import InMemoryStorage
    >>> from datetime import datetime, timedelta
    >>>
    >>> storage = InMemoryStorage()
    >>> gen = TSGenerator(
    ...     start=datetime(2025, 1, 1),
    ...     end=datetime(2025, 1, 2),
    ...     interval=timedelta(hours=1),
    ...     value_gen=ConstantGenerator(value=42.0)
    ... )
    >>> ts = gen.generate()
    >>> storage.put("my_ts", ts)
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
import math
import random

import polars as pl
from formulas.core.runtime.value import TimeSeriesFloat64, create_ts


class ValueGenerator(ABC):
    """Protocol for generating time series values at each time point."""

    @abstractmethod
    def value_at(self, idx: int, time: datetime) -> float:
        """Generate a value for the given index and timestamp.

        Args:
            idx: 0-based index in the sequence
            time: datetime at this index

        Returns:
            float: numeric value
        """
        ...


@dataclass
class ConstantGenerator(ValueGenerator):
    """Generate constant values.

    Args:
        value: The constant value to repeat
    """

    value: float

    def value_at(self, idx: int, time: datetime) -> float:
        return self.value


@dataclass
class RandomGenerator(ValueGenerator):
    """Generate random values from a uniform distribution.

    Args:
        low: Lower bound (inclusive)
        high: Upper bound (inclusive)
        seed: Optional seed for reproducibility
    """

    low: float
    high: float
    seed: int | None = None

    def __post_init__(self):
        if self.seed is not None:
            random.seed(self.seed)

    def value_at(self, idx: int, time: datetime) -> float:
        return random.uniform(self.low, self.high)


@dataclass
class LinearGenerator(ValueGenerator):
    """Generate linearly increasing/decreasing values.

    Args:
        start: Value at idx=0
        slope: Change per step
    """

    start: float
    slope: float

    def value_at(self, idx: int, time: datetime) -> float:
        return self.start + self.slope * idx


@dataclass
class SineGenerator(ValueGenerator):
    """Generate sinusoidal values.

    Args:
        amplitude: Max amplitude
        frequency: Cycles per full period (in hours, relative to time span)
        offset: Vertical offset
    """

    amplitude: float
    frequency: float
    offset: float = 0.0

    def value_at(self, idx: int, time: datetime) -> float:
        # Convert frequency to radians per step
        # Assumes we iterate hourly; adjust if needed
        phase = 2 * math.pi * self.frequency * idx / 24.0
        return self.amplitude * math.sin(phase) + self.offset


@dataclass
class FunctionGenerator(ValueGenerator):
    """Generate values from a user-provided callable.

    Args:
        func: Callable(idx: int, time: datetime) -> float
    """

    func: callable

    def value_at(self, idx: int, time: datetime) -> float:
        return self.func(idx, time)


@dataclass
class TSGenerator:
    """Generate a TimeSeriesFloat64 with a given time range and value generator.

    Args:
        start: Start datetime (UTC)
        end: End datetime (UTC)
        interval: Timedelta between consecutive time points
        value_gen: ValueGenerator instance for producing values
    """

    start: datetime
    end: datetime
    interval: timedelta
    value_gen: ValueGenerator

    def generate(self) -> TimeSeriesFloat64:
        """Generate and return a TimeSeriesFloat64 instance.

        Returns:
            TimeSeriesFloat64: New time series with generated data

        Raises:
            ValueError: If start >= end or interval <= 0
        """
        if self.start >= self.end:
            raise ValueError(f"start ({self.start}) must be < end ({self.end})")
        if self.interval <= timedelta(0):
            raise ValueError(f"interval must be positive, got {self.interval}")

        times = []
        values = []

        current_time = self.start
        idx = 0
        while current_time <= self.end:
            times.append(current_time)
            values.append(self.value_gen.value_at(idx, current_time))
            current_time += self.interval
            idx += 1

        # Create DataFrame with UTC timezone
        df = pl.DataFrame({
            "time": times,
            "value": values,
        }).with_columns(
            pl.col("time").dt.replace_time_zone("UTC")
        )

        # Cast to proper schema and validate
        return create_ts(TimeSeriesFloat64, df)
