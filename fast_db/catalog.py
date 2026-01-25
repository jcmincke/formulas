# catalog.py
import uuid
import random
from config import N_BATCHES, TS_PER_BATCH, RANDOM_SEED

random.seed(RANDOM_SEED)

def generate_catalog():
    """
    Returns:
        dict[int, list[uuid.UUID]]
    """
    catalog = {}

    for batch_id in range(N_BATCHES):
        series_ids = [uuid.uuid4() for _ in range(TS_PER_BATCH)]
        catalog[batch_id] = series_ids

    return catalog
