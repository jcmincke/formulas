# generate_data.py
from datetime import datetime, timedelta
import datetime as dt
import numpy as np
import polars as pl

from datetime import datetime, timedelta

from config import (
    YEAR,
    FORECAST_FREQ,
    POINTS_PER_FORECAST,
    POINT_FREQ,
)


def generate_ts_data_fast(series_id, year):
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


def generate_ts_data_orig(series_id, year):
    """
    Generates all rows for ONE time series for ONE year.

    Returns:
        Polars DataFrame
    """

    start = datetime(year, 1, 1)
    end = datetime(year + 1, 1, 1)

    forecast_dates = []
    times = []
    values = []
    publication_dates = []

    current_forecast = start

    while current_forecast < end:
        # Horizon points
        for i in range(POINTS_PER_FORECAST):
            t = current_forecast + i * POINT_FREQ

            forecast_dates.append(current_forecast)
            times.append(t)

            # Fake but stable signal
            values.append(
                np.sin(i / 24.0) + np.random.normal(0, 0.1)
            )

            publication_dates.append(current_forecast)

        current_forecast += FORECAST_FREQ

    df = pl.DataFrame(
        {
            "series_id": [series_id.bytes] * len(times),
            "forecast_date": forecast_dates,
            "time": times,
            "value": values,
            "publication_date": publication_dates,
        }
    )

    return df


def generate_batch_data(batch_id, series_ids, year):
    """
    Generator yielding (series_id, DataFrame) for a batch.
    """
    for sid in series_ids:
        yield sid, generate_ts_data_fast(sid, year)


if __name__ == "__main__":
    from catalog import generate_catalog

    catalog = generate_catalog()
    batch_id = 0
    series_ids = catalog[batch_id]

    sid, df = next(generate_batch_data(batch_id, series_ids[:1], YEAR))

    print(df.head())
    print(df.schema)
    print("Rows:", df.height)
