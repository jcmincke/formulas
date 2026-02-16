from typing import Protocol, Sequence, Dict, Any, Tuple, Callable, ParamSpec

import datetime as dt
import polars as pl
from pydantic import BaseModel

from formulas.core.runtime.value import TimeSeriesFloat64, Value
from formulas.core.ur.expr import Expr


class TimeWindow(BaseModel, frozen=True):  # type: ignore [explicit-any]
    start_time: dt.datetime
    end_time: dt.datetime


class Storage(Protocol):

    def get_ts(self, ts_ids: Sequence[Tuple[str, TimeWindow]]) -> Dict[str, TimeSeriesFloat64]: ...


P = ParamSpec("P")

class SysFctLib(Protocol):

    def get_sys_fct(self, fct_id: str) -> Callable[P, Value]: ...

    def get_fct(self, fct_id: str) -> Callable[P, Expr]: ...


class Interpreter(Protocol):
    """Evaluates UR expressions using provided storage and function library.

    Recursively interprets expression trees, handling:
    - Literal values (int, float, str, bool)
    - Time series references (fetched from storage)
    - Function calls (resolved from function library)

    Note: Variables should be substituted before passing to this interpreter
    using the substitute_vars function.
    """


    def eval(self, expr: Expr, tw: TimeWindow) -> Value:
        """Evaluate a universal representation expression.

        Args:
            expr: An Expr instance (literal, string, bool, time series ref, or function call)
                  All variables should be pre-substituted.

        Returns:
            The evaluated concrete value (Lit, Str, Bool, TimeSeriesFloat64, etc.)

        Raises:
            KeyError: If a time series ID or function ID is not found
            TypeError: If expression type is unrecognized
        """
        ...
