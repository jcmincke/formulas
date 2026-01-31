import polars as pl
import numpy as np

import datetime as dt

from formulas.core.runtime.df_stats import report_memory_layout

# Parameters
n_rows = 10_000_000  # 10 million rows
start_time = dt.datetime(2000, 1, 1)
end_time = dt.datetime(2020, 1, 1)

def mk_df():
    # 1️⃣ Generate a datetime range
    # Polars can create a range of timestamps
    time_series = pl.date_range(
        start=start_time,
        end=end_time,
        interval="1d",         # 1-second intervals
        #time_zone="UTC",
        eager=True
    )

    # 2️⃣ If needed, repeat/truncate to match n_rows
    if len(time_series) < n_rows:
        # Repeat the time series to reach n_rows
        repeats = (n_rows + len(time_series) - 1) // len(time_series)
        time_series = pl.concat([time_series] * repeats)
    time_series = time_series[:n_rows]

    # 3️⃣ Generate random float values
    values = np.random.rand(n_rows)  # float64 by default
    values_series = pl.Series("value", values)

    # 4️⃣ Create the DataFrame
    df = pl.DataFrame({
        "time": time_series,
        "value": values_series
    })

    # 5️⃣ Enforce schema explicitly (optional)
    SCHEMA = {
        "time": pl.Datetime("us", time_zone="UTC"),
        "value": pl.Float64
    }
    df = df.select([
        pl.col(name).cast(dtype) for name, dtype in SCHEMA.items()
    ])

    print(df)
    print(df.dtypes)

    return df

df = mk_df()

report_memory_layout(df, df.schema)
