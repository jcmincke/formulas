

import datetime as dt

from abc import abstractmethod, ABC
from dataclasses import dataclass
from typing import TypeAlias, TypeVar, ClassVar, Protocol, Type, cast, Generic, TYPE_CHECKING, Sequence

import polars as pl
import datetime as dt
import pandera as pa
from pandera.polars import DataFrameSchema, Column

from formulas.core.ur.expr import Expr

if TYPE_CHECKING:
    from formulas.core.type import TimeWindow
#from polars.type_aliases import Schema
from typing import Optional, Dict



Schema = dict[str, pl.DataType]

def validate_schema(
    df: pl.DataFrame,
    schema: DataFrameSchema,
    *,
    allow_extra: bool = True,
) -> None:
    """Validate DataFrame against a pandera DataFrameSchema.
    
    Args:
        df: Polars DataFrame to validate
        schema: Pandera DataFrameSchema defining expected structure and constraints
        allow_extra: If False, raise error on unexpected columns
        
    Raises:
        pandera.SchemaError: If validation fails
        TypeError: If unexpected columns exist and allow_extra is False
    """
    # Validate with pandera schema (includes dtype, nullable, uniqueness checks)
    schema.validate(df, lazy=False)

    if not allow_extra:
        extra = set(df.columns) - set(schema.columns.keys())
        if extra:
            raise TypeError(f"Unexpected columns: {extra}")

def copy_with_schema(df: pl.DataFrame, schema: DataFrameSchema) -> pl.DataFrame:
    """
    Return a new DataFrame with columns reordered and cast to schema types.
    Uses name-based mapping to match df columns to schema.
    => copy = arrow level memory optimization
    """
    return df.select([
        pl.col(col_name).cast(col.dtype)
        for col_name, col in schema.columns.items()
    ]).rechunk()


@dataclass
class Lit:
    val: int | float


@dataclass
class Str:
    val: str


@dataclass
class Bool:
    tf: bool


@dataclass
class TimeDelta:
    delta: dt.timedelta


@dataclass
class Fct:
    args: Sequence[str]
    body: Expr  # expression using the bound variables


DFLike = pl.DataFrame | pl.LazyFrame




@dataclass(frozen=True, init=False)
class TimeSeriesFloat64:
    df: DFLike




@dataclass(frozen=True, init=False)
class TimeSeriesBool:
    df: DFLike


Value = Lit|Str|Bool|TimeDelta|TimeSeriesFloat64|TimeSeriesBool


TS = TypeVar("TS", TimeSeriesBool, TimeSeriesFloat64, covariant=True)

class TimeSeriesClass(Protocol[TS]):

    @classmethod
    def get_schema(cls) -> DataFrameSchema: ...

    @classmethod
    def get_class(cls) -> Type[TS]: ...


class TimeSeriesClassFloat64(TimeSeriesClass[TimeSeriesFloat64]):
    @classmethod
    def get_schema(cls) -> DataFrameSchema:
        """Return pandera schema for Float64 time series.

        Constraints:
        - time: Datetime("us", tz="UTC"), not null, unique
        - value: Float64
        """
        return DataFrameSchema({
            "time": Column(
                pl.Datetime("us", time_zone="UTC"),  # type: ignore [arg-type]
                nullable=False,
                unique=True,
                description="Time index (UTC, microsecond precision, strictly increasing)"
            ),
            "value": Column(
                pl.Float64,
                description="Numeric values"
            ),
        })

    @classmethod
    def get_class(cls) -> Type["TimeSeriesFloat64"]:
        return TimeSeriesFloat64


class TimeSeriesClassBool(TimeSeriesClass[TimeSeriesBool]):

    @classmethod
    def get_schema(cls) -> DataFrameSchema:
        """Return pandera schema for Boolean time series.

        Constraints:
        - time: Datetime("us", tz="UTC"), not null, unique
        - value: Boolean
        """
        return DataFrameSchema({
            "time": Column(
                pl.Datetime("us", time_zone="UTC"),  # type: ignore [arg-type]
                nullable=False,
                unique=True,
                description="Time index (UTC, microsecond precision, strictly increasing)"
            ),
            "value": Column(
                pl.Boolean,
                description="Boolean values"
            ),
        })

    @classmethod
    def get_class(cls) -> Type["TimeSeriesBool"]:
        return TimeSeriesBool


def create_ts(p: TimeSeriesClass[TS],
              df: pl.DataFrame,
              optimize_layout: bool=False
              ) -> TS:
        schema = p.get_schema()
        validate_schema(df, schema)

        if optimize_layout:
            df = copy_with_schema(df, schema)

        klass = p.get_class()
        obj = object.__new__(klass)
        object.__setattr__(obj, "df", df)
        return obj


def shift_ts(val: Value, td: dt.timedelta) -> Value:

    def shift_df(df: pl.DataFrame|pl.LazyFrame) -> pl.DataFrame:
        df = df.collect() if isinstance(df, pl.LazyFrame) else df
        times = df.get_column("time").to_list()
        values = df.get_column("value").to_list()
        shifted_times = [t + td for t in times]
        shifted_df = pl.DataFrame({"time": shifted_times, "value": values})
        return shifted_df

    match val:
        case TimeSeriesFloat64() as v:
            return create_ts(TimeSeriesClassFloat64, shift_df(v.df))
        case TimeSeriesBool() as v:
            return create_ts(TimeSeriesClassBool, shift_df(v.df))
        case _:
            return val


def ts_in_tw(val: Value, tw: 'TimeWindow') -> Value:
    """Filter time series to keep only times within TimeWindow.
    
    Args:
        val: Value to filter (TimeSeriesFloat64, TimeSeriesBool, or other)
        tw: TimeWindow defining start_time and end_time bounds
        
    Returns:
        Filtered time series (or original value if not a time series)
    """
    def filter_df(df: pl.DataFrame|pl.LazyFrame) -> pl.DataFrame:
        df = df.collect() if isinstance(df, pl.LazyFrame) else df
        # Keep only rows where time is within [tw.start_time, tw.end_time]
        times = df.get_column("time")
        mask = (times >= tw.start_time) & (times < tw.end_time)
        return df.filter(mask)

    match val:
        case TimeSeriesFloat64() as v:
            return create_ts(TimeSeriesClassFloat64, filter_df(v.df))
        case TimeSeriesBool() as v:
            return create_ts(TimeSeriesClassBool, filter_df(v.df))
        case _:
            return val


if __name__ == "__main__":

    import polars as pl
    from datetime import datetime

    df = pl.DataFrame(
        {
            "time": [
                datetime(2025, 1, 1, 0, 0, tzinfo=dt.UTC),
                datetime(2025, 1, 1, 1, 0, tzinfo=dt.UTC),
            ],
            "value": [12.1, 12.1],
        },
        #schema=SCHEMA,  # 👈 forces exact dtypes
    )

    ts = create_ts(TimeSeriesClassFloat64, df)
    #ts1 = create_ts(TimeSeriesBool, df)


