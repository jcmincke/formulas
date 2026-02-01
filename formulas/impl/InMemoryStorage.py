from typing import Sequence, Dict, Any
from formulas.core.type import Storage
from formulas.core.runtime.value import TimeSeriesFloat64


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
    
    def get_ts(self, ts_ids: Sequence[str]) -> Dict[str, TimeSeriesFloat64]:
        """Retrieve time series by IDs.
        
        Args:
            ts_ids: Sequence of time series IDs to retrieve
            
        Returns:
            Dictionary mapping ts_id to TimeSeriesFloat64 objects
            
        Raises:
            KeyError: If any requested ts_id is not found in storage
        """
        result = {}
        for ts_id in ts_ids:
            if ts_id not in self._store:
                raise KeyError(f"Time series '{ts_id}' not found in storage")
            result[ts_id] = self._store[ts_id]
        return result
    
    def clear(self) -> None:
        """Clear all stored time series."""
        self._store.clear()