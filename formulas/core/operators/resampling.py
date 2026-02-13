

import numpy as np
import polars as pl
import datetime as dt

from formulas.core.runtime.value import (
    TimeSeriesFloat64, Value, TimeSeriesClassFloat64, create_ts
)


def op_linear_resample(new_time_ts: Value, ts: Value) -> TimeSeriesFloat64:
    """Linear interpolation resampling of a time series.
    
    Resamples `ts` to match the time points in `new_time_ts` using linear interpolation.
    
    Args:
        new_time_ts: TimeSeriesFloat64 whose time column defines the new time points
        ts: TimeSeriesFloat64 to resample (source data)
        
    Returns:
        TimeSeriesFloat64: Resampled time series with times from new_time_ts
        and values interpolated from ts
        
    Raises:
        TypeError: If either input is not TimeSeriesFloat64
        ValueError: If time arrays cannot be converted to numeric format
    """
    # Validate both inputs are TimeSeriesFloat64
    match new_time_ts, ts:
        case TimeSeriesFloat64() as new_ts, TimeSeriesFloat64() as source_ts:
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
         case _:
            raise TypeError(
                    f"op_linear_resample requires both arguments to be TimeSeriesFloat64, "
                    f"got {type(new_time_ts).__name__} and {type(ts).__name__}"
                    )
    
