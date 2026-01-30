# reader.py
from pathlib import Path
from config import DATA_ROOT

def files_for_batch(year: int, batch_id: int):
    path = Path(DATA_ROOT) / f"year={year}" / f"batch={batch_id:03d}"
    return list(path.glob("*.parquet"))


import polars as pl
from typing import List

def read_ts_batch(year: int, batch_id: int, series_ids: List[bytes]):
    """
    Read one batch of TS using lazy Polars and row-group pruning.
    series_ids: list of series_id.bytes
    """
    files = files_for_batch(year, batch_id)
    if not files:
        return pl.DataFrame()

    # Lazy scan multiple files
    lazy_frames = [pl.scan_parquet(str(f)) for f in files]
    lazy_df = pl.concat(lazy_frames)

    # first find all TS
    lazy_df_filtered = lazy_df.select("series_id")
    series_id_df = lazy_df_filtered.collect()

    series_ids = list(set(series_id_df["series_id"]))[0:100]

    import random

    random.shuffle(series_ids)

    # Filter by requested TS
    # series_ids = [b'\x8f\x08ET\x86\xd1Li\xaf\x01J\x1f\xcc\x08\x84\xda']
    # series_ids = [b'\xdf\xe0xsq\x80H\xa2\x8dt\x15s\xb7\xf1x`']
    lazy_df_filtered = lazy_df.filter(pl.col("series_id").is_in(series_ids))

    # Collect results
    df = lazy_df_filtered.select(["value"]).collect()
    df = lazy_df_filtered.collect()
    return df


import time

def benchmark_batch(year: int, batch_id: int, series_ids: List[bytes]):
    start = time.time()
    df = read_ts_batch(year, batch_id, series_ids)
    end = time.time()

    print(f"Batch {batch_id} | TS requested: {len(series_ids)}")
    print(f"Rows returned: {df.height}")
    print(f"Elapsed time: {end - start:.3f}s")
    return df


if __name__ == "__main__":
    from catalog import generate_catalog
    from config import YEAR

    catalog = generate_catalog()

    # Example: pick batch 0
    batch_id = 0
    series_ids = catalog[batch_id][:10]  # pick 10 TS to query
    series_ids_bytes = [s.bytes for s in series_ids]

    df = benchmark_batch(YEAR, batch_id, series_ids_bytes)

    print(df.head())
