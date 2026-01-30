
import datetime as dt
import uuid
from typing import Iterable
import polars as pl
import numpy as np

from delta.config import bucket_for_series, ts_schema, POINTS_PER_FORECAST


def generate_ts_batch(
    series_id: Iterable[uuid.UUID],
    year: int,
    forecast_horizon_hours: int = 15 * 24,
) -> pl.DataFrame:

    FORECAST_FREQ = dt.timedelta(hours=1)
    POINT_FREQ = dt.timedelta(hours=1)

    #def generate_ts_data_fast(series_id, year):

    POINT_FREQ_NS = int(POINT_FREQ.total_seconds() * 1_000_000_000)
    FORECAST_FREQ_NS = int(FORECAST_FREQ.total_seconds() * 1_000_000_000)

    start = np.datetime64(f"{year}-01-01", "ns")
    end = np.datetime64(f"{year + 1}-01-01", "ns")

    forecast_dates = np.arange(
        start,
        end,
        np.timedelta64(FORECAST_FREQ_NS, "ns"),
        dtype="datetime64[ns]",
    )

    n_forecasts = forecast_dates.size

    horizon = np.arange(POINTS_PER_FORECAST) * np.timedelta64(
        POINT_FREQ_NS, "ns"
    )

    times = forecast_dates[:, None] + horizon[None, :]
    times_flat = times.reshape(-1)

    forecast_dates_full = np.repeat(forecast_dates, POINTS_PER_FORECAST)

    i = np.tile(np.arange(POINTS_PER_FORECAST), n_forecasts)
    values = np.sin(i / 24.0) + np.random.normal(0, 0.1, size=i.size)

    return pl.DataFrame(
        {
            "series_id": np.full(times_flat.size, series_id.bytes, dtype=object),
            "forecast_date": forecast_dates_full,
            "time": times_flat,
            "value": values,
            "publication_date": forecast_dates_full,
        }
    )



def generate_ts_batch_old(
    series_ids: Iterable[uuid.UUID],
    year: int,
    forecast_horizon_hours: int = 15 * 24,
) -> pl.DataFrame:
    """
    Generates 1 year of forecasts for a batch of series_ids.
    """

    rows = []

    year_start = dt.datetime(year, 1, 1)
    n_hours_year = 365 * 24

    for sid in series_ids:
        bucket_id = bucket_for_series(sid)

        forecast_dates = [
            year_start + dt.timedelta(hours=h)
            for h in range(n_hours_year)
        ]

        for forecast_date in forecast_dates:
            publication_date = forecast_date - dt.timedelta(hours=6)

            times = [
                forecast_date + dt.timedelta(hours=i)
                for i in range(forecast_horizon_hours)
            ]

            rows.extend(
                {
                    "bucket_id": bucket_id,
                    "series_id": str(sid),
                    "forecast_date": forecast_date,
                    "time": t,
                    "publication_date": publication_date,
                    "value": float(np.random.normal()),
                    "year": year,
                }
                for t in times
            )

    df = pl.DataFrame(rows, schema=ts_schema())

    return df
