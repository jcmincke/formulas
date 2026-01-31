

from abc import abstractmethod, ABC
from dataclasses import dataclass
from typing import TypeAlias, TypeVar, ClassVar, Protocol, Type, cast, Generic

import polars as pl
import datetime as dt
#from polars.type_aliases import Schema
from typing import Optional, Dict



Schema = dict[str, pl.DataType]

def validate_schema(
    df: pl.DataFrame,
    schema: Schema,
    *,
    allow_extra: bool = False,
) -> None:
    for col, dtype in schema.items():
        if col not in df.columns:
            raise KeyError(f"Missing column {col}")
        if df.schema[col] != dtype:
            raise TypeError(
                f"{col}: expected {dtype}, got {df.schema[col]}"
            )

    if not allow_extra:
        extra = set(df.columns) - schema.keys()
        if extra:
            raise TypeError(f"Unexpected columns: {extra}")


def copy_with_schema(df: pl.DataFrame, schema: dict[str, pl.DataType]) -> pl.DataFrame:
    """
    Return a new DataFrame with columns renamed and cast to schema types.
    => copy = arrow level memory optimization
    """
    return df.select([
        pl.col(old_name).alias(new_name).cast(dtype)
        for old_name, new_name, dtype in zip(df.columns, schema.keys(), schema.values())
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
    def get_schema(cls) -> Schema:

        SCHEMA: dict[str, pl.DataType] = {
            "time": pl.Datetime("us", time_zone="UTC"),
            "value": cast(pl.DataType, pl.Float64),
        }
        return SCHEMA

    @classmethod
    def get_class(cls) -> Type["TimeSeriesFloat64"]:
        return cls


@dataclass(frozen=True, init=False)
class TimeSeriesBool:
    df: DFLike

    @classmethod
    def get_schema(cls) -> Schema:

        SCHEMA: dict[str, pl.DataType] = {
            "time": pl.Datetime("us", time_zone="UTC"),
            "value": cast(pl.DataType, pl.Boolean),
        }
        return SCHEMA

    @classmethod
    def get_class(cls) -> Type["TimeSeriesBool"]:
        return cls


TS = TypeVar("TS", TimeSeriesBool, TimeSeriesFloat64, covariant=True)


class TimeSeriesClass(Protocol[TS]):
    def get_schema(self) -> Schema: ...
    def get_class(self) -> Type[TS]: ...


def create_ts(p: TimeSeriesClass[TS],
              df: pl.DataFrame,
              optimize_layout: bool=False
              ) -> TS:
        schema = p.get_schema()
        validate_schema(df,schema )
        df = df.select([pl.col(name).cast(dtype) for name, dtype in schema.items()])
        if optimize_layout:
            df = copy_with_schema(df, schema)
        else:
            df = df.select([pl.col(name).cast(dtype) for name, dtype in schema.items()])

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


