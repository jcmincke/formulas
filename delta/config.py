# core
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable, List

# data
import numpy as np
import polars as pl

# storage
from deltalake import write_deltalake


# ---------- GLOBAL CONFIG ----------

STORAGE_ROOT = "./storage_root"
DELTA_PATH = os.path.join(STORAGE_ROOT, "ts_delta")

N_BUCKETS = 32
ROW_GROUP_SIZE = 360  # exactly one forecast horizon
COMPRESSION = "snappy"



#--------


N_BATCHES = 50                 # scale up later (e.g. 50 → 100)
TS_PER_BATCH = 100             # 100–200 in production
YEAR = 2024

FORECAST_FREQ = timedelta(hours=1)
HORIZON_DAYS = 15
POINT_FREQ = timedelta(hours=1)

# Derived
POINTS_PER_FORECAST = HORIZON_DAYS * 24

#------



def bucket_for_series(series_id: uuid.UUID, n_buckets: int = N_BUCKETS) -> int:
    return hash(series_id) % n_buckets


def ts_schema() -> dict:
    return {
        "bucket_id": pl.Int32,
        "series_id": pl.Utf8,  # UUID as string → better Parquet stats
        "forecast_date": pl.Datetime("us"),
        "time": pl.Datetime("us"),
        "publication_date": pl.Datetime("us"),
        "value": pl.Float64,
        "year": pl.Int16,
    }
