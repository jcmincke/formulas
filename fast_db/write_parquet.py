# write_parquet.py
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path
from typing import List

from config import (
    MAX_TS_PER_FILE,
    ROW_GROUP_SIZE,
    PARQUET_COMPRESSION,
)
from layout import batch_dir


def write_parquet_file(
    dfs: List[pl.DataFrame],
    output_path: Path,
):
    """
    Write one Parquet file containing a small number of TS.
    """

    # 1️⃣ Concatenate
    df = pl.concat(dfs)

    # 2️⃣ Sort (CRITICAL)
    df = df.sort(
        ["series_id", "forecast_date", "time"],
        maintain_order=False,
    )

    # 3️⃣ Convert to Arrow
    table = df.to_arrow()

    # 4️⃣ Write Parquet with dictionary encoding
    pq.write_table(
        table,
        output_path,
        compression=PARQUET_COMPRESSION,
        row_group_size=ROW_GROUP_SIZE,
        use_dictionary=["series_id"],
        write_statistics=True,
    )


def write_batch(
    year: int,
    batch_id: int,
    batch_generator,
):
    """
    batch_generator yields (series_id, DataFrame)
    """

    out_dir = batch_dir(year, batch_id)

    buffer = []
    file_index = 0

    for series_id, df in batch_generator:
        buffer.append(df)

        if len(buffer) >= MAX_TS_PER_FILE:
            output_path = out_dir / f"ts_part_{file_index:03d}.parquet"

            write_parquet_file(buffer, output_path)

            buffer.clear()
            file_index += 1

    # Flush remaining
    if buffer:
        output_path = out_dir / f"ts_part_{file_index:03d}.parquet"
        write_parquet_file(buffer, output_path)


def write_all(catalog, year):
    from generate_data import generate_batch_data

    for batch_id, series_ids in catalog.items():
        print(f"Writing batch {batch_id} ({len(series_ids)} TS)")
        gen = generate_batch_data(batch_id, series_ids, year)
        write_batch(year, batch_id, gen)


if __name__ == "__main__":
    from catalog import generate_catalog
    from config import YEAR

    catalog = generate_catalog()
    write_all(catalog, YEAR)
