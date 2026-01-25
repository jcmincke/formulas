# config.py
from datetime import timedelta

# -------------------------
# SCALE PARAMETERS
# -------------------------

N_BATCHES = 50                 # scale up later (e.g. 50 → 100)
TS_PER_BATCH = 100             # 100–200 in production
YEAR = 2024

FORECAST_FREQ = timedelta(hours=1)
HORIZON_DAYS = 15
POINT_FREQ = timedelta(hours=1)

# Derived
POINTS_PER_FORECAST = HORIZON_DAYS * 24

# -------------------------
# STORAGE
# -------------------------

DATA_ROOT = "./data"

# -------------------------
# RANDOMNESS
# -------------------------

RANDOM_SEED = 42
