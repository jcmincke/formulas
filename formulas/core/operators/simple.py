

from formulas.core.runtime.value import TimeSeriesFloat64, create_ts, Lit, Value
import polars as pl
import datetime

NumericalTimeSeries = TimeSeriesFloat64


def op_add(a: Value, b: Value) -> NumericalTimeSeries | Lit:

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
    # Validate that both operands are NumericalTimeSeries or Lit
    match a, b:
        case (TimeSeriesFloat64() | Lit()), (TimeSeriesFloat64() | Lit()):
            return op_add_helper(a, b)
        case _:
            raise TypeError(
                f"op_add requires both operands to be TimeSeriesFloat64 or Lit, "
                f"got {type(a).__name__} and {type(b).__name__}"
            )

def _materialize(df: pl.DataFrame | pl.LazyFrame) -> pl.DataFrame:
    return df.collect() if isinstance(df, pl.LazyFrame) else df

def _validate_same_time(df1: pl.DataFrame, df2: pl.DataFrame) -> None:
    if df1.height != df2.height:
        raise ValueError("Time series have different lengths")
    times1 = df1.get_column("time")
    times2 = df2.get_column("time")
    if not (times1 == times2).all():
        raise ValueError("Time series times differ; expected identical time indices")

def _add_dfs(df1: pl.DataFrame, df2: pl.DataFrame) -> pl.DataFrame:
    return pl.DataFrame({
        "time": df1.get_column("time"),
        "value": df1.get_column("value") + df2.get_column("value"),
    })

def op_add_helper(a: NumericalTimeSeries | Lit, b: NumericalTimeSeries | Lit) -> NumericalTimeSeries | Lit:
    """Add two operands which may be `TimeSeriesFloat64` or `Lit`.

    Behavior:
    - Lit + Lit -> Lit (numeric literal addition)
    - TS + TS -> TimeSeriesFloat64 (elementwise)
    - TS + Lit or Lit + TS -> TimeSeriesFloat64 (add constant to all values)
    """
    match a, b:
        case Lit(val=va), Lit(val=vb):
            return Lit(val=va + vb)

        case TimeSeriesFloat64() as ts1, TimeSeriesFloat64() as ts2:
            df1 = _materialize(ts1.df)
            df2 = _materialize(ts2.df)
            _validate_same_time(df1, df2)
            result_df = _add_dfs(df1, df2)
            return create_ts(TimeSeriesFloat64, result_df)

        case TimeSeriesFloat64() as ts, Lit(val=lv):
            df = _materialize(ts.df)
            result_df = pl.DataFrame({
                "time": df.get_column("time"),
                "value": df.get_column("value") + lv,
            })
            return create_ts(TimeSeriesFloat64, result_df)

        case Lit(val=lv), TimeSeriesFloat64() as ts:
            df = _materialize(ts.df)
            result_df = pl.DataFrame({
                "time": df.get_column("time"),
                "value": lv + df.get_column("value"),
            })
            return create_ts(TimeSeriesFloat64, result_df)

        case _:
            raise TypeError(f"Unsupported operand types for op_add: {type(a)}, {type(b)}")
    

