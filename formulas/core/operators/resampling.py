

import numpy as np
import polars as pl
import datetime as dt

from formulas.core.runtime.value import (
    TimeSeriesFloat64, Value, TimeSeriesClassFloat64, create_ts
)
from formulas.core.operators.dispatch import MultiCaseDispatcher


# Create dispatcher for resampling operation
op_linear_resample = MultiCaseDispatcher("op_linear_resample")


@op_linear_resample.register(TimeSeriesFloat64, TimeSeriesFloat64)
def _(new_time_ts: TimeSeriesFloat64, ts: TimeSeriesFloat64) -> TimeSeriesFloat64:
    """Linear interpolation resampling of a time series.
    
    Resamples `ts` to match the time points in `new_time_ts` using linear interpolation.
    
    Args:
        new_time_ts: TimeSeriesFloat64 whose time column defines the new time points
        ts: TimeSeriesFloat64 to resample (source data)
        
    Returns:
        TimeSeriesFloat64: Resampled time series with times from new_time_ts
        and values interpolated from ts
        
    Raises:
        ValueError: If time arrays cannot be converted to numeric format
    """
    # Materialize both DataFrames
    new_df = new_time_ts.df.collect() if isinstance(new_time_ts.df, pl.LazyFrame) else new_time_ts.df
    src_df = ts.df.collect() if isinstance(ts.df, pl.LazyFrame) else ts.df
    
    # Extract time and value columns
    new_times = new_df.get_column("time").to_list()
    src_times = src_df.get_column("time").to_list()
    src_values = src_df.get_column("value").to_list()
    
    # Convert datetime to numeric (microseconds since epoch) for interpolation
    new_times_numeric = np.array([t.timestamp() * 1e6 for t in new_times])
    src_times_numeric = np.array([t.timestamp() * 1e6 for t in src_times])
    src_values_numeric = np.array(src_values)
    
    # Linear interpolation
    interpolated_values = np.interp(new_times_numeric, src_times_numeric, src_values_numeric)
    
    # Create result DataFrame
    result_df = pl.DataFrame({
        "time": new_times,
        "value": interpolated_values.tolist()
    })
    
    # Validate and return
    return create_ts(TimeSeriesClassFloat64, result_df)
    
