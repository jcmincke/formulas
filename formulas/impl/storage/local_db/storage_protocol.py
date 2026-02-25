"""Storage protocol and exceptions for local database implementations."""

from typing import Protocol, Sequence, Dict, Tuple
import datetime as dt

from formulas.core.runtime.value import TimeSeriesFloat64
from formulas.core.type import TimeWindow


class TSNotFoundError(Exception):
    """Raised when a time series ID is not found in storage."""
    pass


class StorageIOError(Exception):
    """Raised when a storage I/O operation fails (read, write, etc.)."""
    pass


class LocalDBStorage(Protocol):
    """Protocol for local database storage implementations.
    
    Extends the base Storage protocol with write capability for Parquet-backed storage.
    Implementations must handle reading/writing time series to persistent storage.
    """
    
    def get_ts(self, ts_ids: Sequence[Tuple[str, TimeWindow]]) -> Dict[str, TimeSeriesFloat64]:
        """Retrieve time series by IDs and time windows.
        
        Args:
            ts_ids: Sequence of (ts_id, TimeWindow) tuples
            
        Returns:
            Dictionary mapping ts_id to TimeSeriesFloat64 objects,
            filtered to the requested time windows.
            
        Raises:
            TSNotFoundError: If any requested ts_id is not found in storage.
            StorageIOError: If a read operation fails.
        """
        ...
    
    def write_ts(self, ts_id: str, ts: TimeSeriesFloat64) -> None:
        """Write/overwrite a time series to storage.
        
        Per spec: overwrites if ts_id already exists (no merge/append).
        
        Args:
            ts_id: Unique identifier for the time series
            ts: TimeSeriesFloat64 to store
            
        Raises:
            StorageIOError: If the write operation fails.
        """
        ...