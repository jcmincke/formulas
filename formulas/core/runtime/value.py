

from abc import abstractmethod, ABC
from dataclasses import dataclass
from typing import TypeAlias, TypeVar, ClassVar, Protocol, Type, cast, Generic

import polars as pl
import datetime as dt
import pandera as pa
from pandera.polars import DataFrameSchema, Column
#from polars.type_aliases import Schema
from typing import Optional, Dict



Schema = dict[str, pl.DataType]

def validate_schema(
    df: pl.DataFrame,
    schema: DataFrameSchema,
    *,
    allow_extra: bool = False,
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


DFLike = pl.DataFrame | pl.LazyFrame


@dataclass(frozen=True, init=False)
class TimeSeriesFloat64:
    df: DFLike

    @classmethod
    def get_schema(cls) -> DataFrameSchema:
        """Return pandera schema for Float64 time series.
        
        Constraints:
        - time: Datetime("us", tz="UTC"), not null, unique
        - value: Float64
        """
        return DataFrameSchema({
            "time": Column(
                pl.Datetime("us", time_zone="UTC"),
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
        return cls


@dataclass(frozen=True, init=False)
class TimeSeriesBool:
    df: DFLike

    @classmethod
    def get_schema(cls) -> DataFrameSchema:
        """Return pandera schema for Boolean time series.
        
        Constraints:
        - time: Datetime("us", tz="UTC"), not null, unique
        - value: Boolean
        """
        return DataFrameSchema({
            "time": Column(
                pl.Datetime("us", time_zone="UTC"),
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
        return cls

Value = Lit|Str|Bool|TimeSeriesFloat64|TimeSeriesBool

TS = TypeVar("TS", TimeSeriesBool, TimeSeriesFloat64, covariant=True)


class TimeSeriesClass(Protocol[TS]):
    def get_schema(self) -> DataFrameSchema: ...
    def get_class(self) -> Type[TS]: ...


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

    ts = create_ts(TimeSeriesFloat64, df)
    #ts1 = create_ts(TimeSeriesBool, df)


