import asyncio

import pandas as pd

def get_ts(series_id: str):

    return pd.Series([1,2], index=[1,2])

async def aget_ts(series_id: str):

    print("Getting", series_id)
    await asyncio.sleep(1)
    print("Got", series_id)
    return pd.Series([1,2], index=[1,2])


