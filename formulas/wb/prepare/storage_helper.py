"""Convenient utilities for populating storage with generated time series."""

from datetime import datetime, timedelta
from typing import Dict
from formulas.wb.prepare.ts import TSGenerator, ValueGenerator
from formulas.impl.storage.memory.storage import InMemoryStorage


def populate_storage(
    storage: InMemoryStorage,
    specs: Dict[str, tuple[datetime, datetime, timedelta, ValueGenerator]],
) -> None:
    """Populate an InMemoryStorage with generated time series.

    Args:
        storage: InMemoryStorage instance to populate
        specs: Dict mapping ts_id -> (start, end, interval, value_gen)
               where each generator spec will be used to create and store a TS

    Example:
        >>> from formulas.wb.prepare.ts import ConstantGenerator, LinearGenerator
        >>> from datetime import datetime, timedelta
        >>> from formulas.impl.InMemoryStorage import InMemoryStorage
        >>>
        >>> storage = InMemoryStorage()
        >>> populate_storage(
        ...     storage,
        ...     {
        ...         "constant_ts": (
        ...             datetime(2025, 1, 1),
        ...             datetime(2025, 1, 2),
        ...             timedelta(hours=1),
        ...             ConstantGenerator(42.0),
        ...         ),
        ...         "linear_ts": (
        ...             datetime(2025, 1, 1),
        ...             datetime(2025, 1, 2),
        ...             timedelta(hours=1),
        ...             LinearGenerator(start=0.0, slope=1.5),
        ...         ),
        ...     }
        ... )
        >>> ts = storage.get_ts(["constant_ts"])["constant_ts"]
    """
    for ts_id, (start, end, interval, value_gen) in specs.items():
        gen = TSGenerator(start=start, end=end, interval=interval, value_gen=value_gen)
        ts = gen.generate()
        storage.put(ts_id, ts)
