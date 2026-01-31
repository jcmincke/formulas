

from formulas.core.runtime.value import TimeSeriesFloat64, create_ts
import polars as pl

NumericalTimeSeries = TimeSeriesFloat64


def op_add(ts1: NumericalTimeSeries, ts2: NumericalTimeSeries) -> NumericalTimeSeries:
    """Elementwise add two ``TimeSeriesFloat64`` instances.

    Args:
        ts1 (TimeSeriesFloat64): First time series. Must follow the schema
            returned by ``TimeSeriesFloat64.get_schema()`` (columns
            ``time: Datetime("us", tz="UTC")`` and ``value: Float64``).
        ts2 (TimeSeriesFloat64): Second time series.

    Returns:
        TimeSeriesFloat64: A new time series with the same ``time`` index and
        ``value`` equal to the elementwise sum of the operands' ``value``
        columns.

    Raises:
        ValueError: If the inputs have different lengths or if the ``time``
            indices do not match exactly (order and values).
        KeyError, TypeError: If the created result does not conform to the
            expected schema (raised by ``create_ts``).

    Notes:
        Input ``df`` attributes may be either ``polars.DataFrame`` or
        ``polars.LazyFrame``; lazy frames are collected before computation.
    """
    df1 = ts1.df
    df2 = ts2.df

    # materialize lazy frames if necessary
    if isinstance(df1, pl.LazyFrame):
        df1 = df1.collect()
    if isinstance(df2, pl.LazyFrame):
        df2 = df2.collect()

    if df1.height != df2.height:
        raise ValueError("Time series have different lengths")

    times1 = df1.get_column("time")
    times2 = df2.get_column("time")
    # Use Polars intrinsic elementwise comparison for correctness/performance
    if not (times1 == times2).all():
        raise ValueError("Time series times differ; expected identical time indices")

    # elementwise addition of the value columns
    result_df = pl.DataFrame({"time": df1.get_column("time"), "value": df1.get_column("value") + df2.get_column("value")})

    return create_ts(TimeSeriesFloat64, result_df)