import uuid
from typing import List

from delta.config import bucket_for_series, DELTA_PATH

import polars as pl

def read_timeseries_batch(
    series_ids: List[uuid.UUID],
    year: int,
    path: str = DELTA_PATH,
) -> pl.DataFrame:
    series_str = [str(s) for s in series_ids]
    bucket_ids = list({bucket_for_series(s) for s in series_ids})

    return (
        pl.scan_delta(path)
        .filter(pl.col("year") == year)
        .filter(pl.col("bucket_id").is_in(bucket_ids))
        .filter(pl.col("series_id").is_in(series_str))
        .collect()
    )
