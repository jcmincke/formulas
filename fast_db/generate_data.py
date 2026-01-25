# generate_data.py
from datetime import datetime, timedelta
import numpy as np
import polars as pl
from config import (
    YEAR,
    FORECAST_FREQ,
    POINTS_PER_FORECAST,
    POINT_FREQ,
)

def generate_ts_data(series_id, year):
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
        yield sid, generate_ts_data(sid, year)


if __name__ == "__main__":
    from catalog import generate_catalog

    catalog = generate_catalog()
    batch_id = 0
    series_ids = catalog[batch_id]

    sid, df = next(generate_batch_data(batch_id, series_ids[:1], YEAR))

    print(df.head())
    print(df.schema)
    print("Rows:", df.height)
