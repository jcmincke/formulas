from typing import Sequence, Dict, Any, Tuple
from formulas.core.type import Storage, TimeWindow
from formulas.core.runtime.value import TimeSeriesFloat64, ts_in_tw


class InMemoryStorage(Storage):
    """In-memory storage for time series data.
    
    Stores TimeSeriesFloat64 objects indexed by string IDs in a simple dict.
    Useful for testing and small datasets that fit in memory.
    """
    
    def __init__(self):
        """Initialize empty in-memory store."""
        self._store: Dict[str, TimeSeriesFloat64] = {}
    
    def put(self, ts_id: str, ts: TimeSeriesFloat64) -> None:
        """Store a time series by ID.
        
        Args:
            ts_id: Unique identifier for the time series
            ts: TimeSeriesFloat64 object to store
        """
        self._store[ts_id] = ts

    def get_ts(self, ts_w_ids: Sequence[Tuple[str, TimeWindow]]) -> Dict[str, TimeSeriesFloat64]:

        """Retrieve time series by IDs.
        
        Args:
            ts_ids: Sequence of time series IDs to retrieve
            
        Returns:
            Dictionary mapping ts_id to TimeSeriesFloat64 objects
            
        Raises:
            KeyError: If any requested ts_id is not found in storage
        """
        result = {}
        for ts_id, tw in ts_w_ids:
            if ts_id not in self._store:
                raise KeyError(f"Time series '{ts_id}' not found in storage")
            ts = self._store[ts_id]
            filtered_ts = ts_in_tw(ts, tw)
            result[ts_id] = filtered_ts
        return result
    
    def clear(self) -> None:
        """Clear all stored time series."""
        self._store.clear()