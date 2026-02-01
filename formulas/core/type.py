from typing import Protocol, Sequence, Dict, Any
import polars as pl

from formulas.core.runtime.value import TimeSeriesFloat64


class Storage(Protocol):

    def get_ts(self, ts_ids: Sequence[str]) -> Dict[str, TimeSeriesFloat64]: ...


class SysFctLib(Protocol):

    def get_fct(self, fct_id: str) -> Any: ...

