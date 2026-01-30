import os

import polars as pl
from deltalake import write_deltalake

from delta.config import ts_schema, DELTA_PATH


def prepare_for_write(df: pl.DataFrame) -> pl.DataFrame:
    """
    Enforces deterministic sort order for Parquet row-group quality.
    """
    return df.sort(
        [
            "year",
            "bucket_id",
            "series_id",
            "forecast_date",
            "time",
        ]
    )


def init_delta_table(path: str):

    os.makedirs(path, exist_ok=True)

    empty_df = pl.DataFrame(schema=ts_schema())

    write_deltalake(
        path,
        empty_df,
        mode="overwrite",
        partition_by=["year"],
    )


def write_batch_to_delta(
    df: pl.DataFrame,
    path: str = DELTA_PATH,
    ):
    write_deltalake(
        path,
        df,
        mode="append",
        partition_by=["year"],
        writer_properties={
            "compression": COMPRESSION,
            "statistics_enabled": True,
        },
        max_rows_per_group=ROW_GROUP_SIZE,
    )

