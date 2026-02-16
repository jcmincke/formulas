

from formulas.core.runtime.value import TimeSeriesFloat64, create_ts, Lit, Value, TimeSeriesClassFloat64
from formulas.core.operators.dispatch import MultiCaseDispatcher
import polars as pl
import datetime

NumericalTimeSeries = TimeSeriesFloat64

# Create dispatcher for add operation
op_add = MultiCaseDispatcher("op_add")


@op_add.register(Lit, Lit)
def _(a: Lit, b: Lit) -> Lit:
    """Add two numeric literals."""
    return Lit(val=a.val + b.val)


@op_add.register(TimeSeriesFloat64, TimeSeriesFloat64)
def _(a: TimeSeriesFloat64, b: TimeSeriesFloat64) -> TimeSeriesFloat64:
    """Add two time series elementwise."""
    df1 = a.df.collect() if isinstance(a.df, pl.LazyFrame) else a.df
    df2 = b.df.collect() if isinstance(b.df, pl.LazyFrame) else b.df
    
    if df1.height != df2.height:
        raise ValueError("Time series have different lengths")
    
    times1 = df1.get_column("time")
    times2 = df2.get_column("time")
    if not (times1 == times2).all():
        raise ValueError("Time series times differ; expected identical time indices")
    
    result_df = pl.DataFrame({
        "time": df1.get_column("time"),
        "value": df1.get_column("value") + df2.get_column("value"),
    })
    return create_ts(TimeSeriesClassFloat64, result_df)


@op_add.register(TimeSeriesFloat64, Lit)
def _(a: TimeSeriesFloat64, b: Lit) -> TimeSeriesFloat64:
    """Add time series and scalar."""
    df = a.df.collect() if isinstance(a.df, pl.LazyFrame) else a.df
    result_df = pl.DataFrame({
        "time": df.get_column("time"),
        "value": df.get_column("value") + b.val,
    })
    return create_ts(TimeSeriesClassFloat64, result_df)


@op_add.register(Lit, TimeSeriesFloat64)
def _(a: Lit, b: TimeSeriesFloat64) -> TimeSeriesFloat64:
    """Add scalar and time series."""
    df = b.df.collect() if isinstance(b.df, pl.LazyFrame) else b.df
    result_df = pl.DataFrame({
        "time": df.get_column("time"),
        "value": a.val + df.get_column("value"),
    })
    return create_ts(TimeSeriesClassFloat64, result_df)


# Create dispatcher for add operation
op_minus = MultiCaseDispatcher("op_minus")


@op_minus.register(Lit, Lit)
def _(a: Lit, b: Lit) -> Lit:
    """Add two numeric literals."""
    return Lit(val=a.val - b.val)


@op_minus.register(TimeSeriesFloat64, TimeSeriesFloat64)
def _(a: TimeSeriesFloat64, b: TimeSeriesFloat64) -> TimeSeriesFloat64:
    """Add two time series elementwise."""
    df1 = a.df.collect() if isinstance(a.df, pl.LazyFrame) else a.df
    df2 = b.df.collect() if isinstance(b.df, pl.LazyFrame) else b.df

    if df1.height != df2.height:
        raise ValueError("Time series have different lengths")

    times1 = df1.get_column("time")
    times2 = df2.get_column("time")
    if not (times1 == times2).all():
        raise ValueError("Time series times differ; expected identical time indices")

    result_df = pl.DataFrame({
        "time": df1.get_column("time"),
        "value": df1.get_column("value") - df2.get_column("value"),
    })
    return create_ts(TimeSeriesClassFloat64, result_df)


@op_minus.register(TimeSeriesFloat64, Lit)
def _(a: TimeSeriesFloat64, b: Lit) -> TimeSeriesFloat64:
    """Add time series and scalar."""
    df = a.df.collect() if isinstance(a.df, pl.LazyFrame) else a.df
    result_df = pl.DataFrame({
        "time": df.get_column("time"),
        "value": df.get_column("value") - b.val,
    })
    return create_ts(TimeSeriesClassFloat64, result_df)


@op_minus.register(Lit, TimeSeriesFloat64)
def _(a: Lit, b: TimeSeriesFloat64) -> TimeSeriesFloat64:
    """Add scalar and time series."""
    df = b.df.collect() if isinstance(b.df, pl.LazyFrame) else b.df
    result_df = pl.DataFrame({
        "time": df.get_column("time"),
        "value": a.val - df.get_column("value"),
    })
    return create_ts(TimeSeriesClassFloat64, result_df)

