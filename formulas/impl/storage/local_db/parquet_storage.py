from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple
import polars as pl
import pyarrow.parquet as pq

from formulas.core.runtime.value import TimeSeriesFloat64, create_ts, TimeSeriesClassFloat64
from formulas.core.type import Storage, TimeWindow
from formulas.impl.storage.local_db.storage_protocol import TSNotFoundError, StorageIOError
#from formulas.impl.value_types import TimeSeriesFloat64, TimeWindow


class ParquetStorage(Storage):
    """Parquet-backed timeseries storage using a single file."""
    
    def __init__(self, file_path: str):
        """
        Initialize ParquetStorage.
        
        Args:
            file_path: Path to the Parquet file. Parent directories are created if needed.
        """
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            raise StorageIOError(f"Parquet file not found: {self.file_path}")

    def get_ts(self, ts_tws: Sequence[Tuple[str, TimeWindow]]) -> Dict[str, TimeSeriesFloat64]:

        df = self._read_parquet()
        
        result = {}
        for ts_id, tw in ts_tws:
            df_1 = (df
                    .filter(pl.col('ts_id') == ts_id)
                    .filter(pl.col('time') >= tw.start_time)
                    .filter(pl.col('time') <= tw.end_time)
                    .drop("ts_id")
                    )
            xdf = df_1.collect()
            # Convert to TimeSeriesFloat64
            result[ts_id] = create_ts(TimeSeriesClassFloat64, df_1)

        return result
    
    def _read_parquet(self) -> pl.DataFrame:
        """
        Load Parquet file into DataFrame.
        
        Returns:
            DataFrame with columns: ts_id, t, v
        """
        try:
            return pl.scan_parquet(self.file_path)
        except Exception as e:
            raise StorageIOError(f"Failed to read Parquet file: {e}") from e
    
    def _write_parquet(self, df: pl.DataFrame) -> None:
        """
        Write DataFrame to Parquet file (overwrites existing).
        
        Args:
            df: DataFrame with columns: ts_id, t, v
        
        Raises:
            StorageIOError: If write fails.
        """
        try:
            df.write_parquet(self.file_path, index=False)
        except Exception as e:
            raise StorageIOError(f"Failed to write Parquet file: {e}") from e
