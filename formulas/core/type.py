from typing import Protocol, Sequence, Dict, Any, Tuple

import datetime as dt
import polars as pl
from pydantic import BaseModel

from formulas.core.runtime.value import TimeSeriesFloat64


class TimeWindow(BaseModel, frozen=True):  # type: ignore [explicit-any]
    start_time: dt.datetime
    end_time: dt.datetime


class Storage(Protocol):

    def get_ts(self, ts_ids: Sequence[Tuple[str, TimeWindow]]) -> Dict[str, TimeSeriesFloat64]: ...


class SysFctLib(Protocol):

    def get_fct(self, fct_id: str) -> Any: ...

