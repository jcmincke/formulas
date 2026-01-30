import hashlib
import uuid
import hashlib
from delta.config import DELTA_PATH
from delta.ingestion import ingest_series
from delta.read import read_timeseries_batch
from delta.write import init_delta_table

if __name__ == "__main__":
    # setup
    init_delta_table(DELTA_PATH)

    def create_uuid_from_string(val: str):
        hex_string = hashlib.md5(val.encode("UTF-8")).hexdigest()
        return uuid.UUID(hex=hex_string)

    # synthetic universe
    all_series = [create_uuid_from_string(str(i)) for i in range(100)]

    # ingest
    ingest_series(
        all_series_ids=all_series,
        years=[2024],
        batch_size=20,
    )

    # read
    batch = all_series[:10]
    df = read_timeseries_batch(batch, year=2024)

    print(df)
