import uuid
from typing import Iterable, List

from delta.generate_data import generate_ts_batch
from delta.write import write_batch_to_delta, prepare_for_write


def ingest_series(
    all_series_ids: List[uuid.UUID],
    years: Iterable[int],
    batch_size: int = 50,
):
    for year in years:
        for i in range(0, len(all_series_ids), batch_size):
            batch_ids = all_series_ids[i : i + batch_size]

            df = generate_ts_batch(batch_ids, year)
            df = prepare_for_write(df)

            write_batch_to_delta(df)

            print(
                f"Wrote year={year}, "
                f"series={len(batch_ids)}, "
                f"rows={df.height}"
            )
