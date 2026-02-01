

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
        ``polars.LazyFrame``. Times are validated by materialization and
        element-wise comparison.
    """
    df1 = ts1.df
    df2 = ts2.df

    # Materialize for validation
    df1_mat = df1.collect() if isinstance(df1, pl.LazyFrame) else df1
    df2_mat = df2.collect() if isinstance(df2, pl.LazyFrame) else df2

    if df1_mat.height != df2_mat.height:
        raise ValueError("Time series have different lengths")

    times1 = df1_mat.get_column("time")
    times2 = df2_mat.get_column("time")
    # Use Polars intrinsic elementwise comparison
    if not (times1 == times2).all():
        raise ValueError("Time series times differ; expected identical time indices")

    # Compute result using elementwise addition
    result_df = pl.DataFrame({
        "time": df1_mat.get_column("time"),
        "value": df1_mat.get_column("value") + df2_mat.get_column("value")
    })

    return create_ts(TimeSeriesFloat64, result_df)