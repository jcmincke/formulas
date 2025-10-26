from dataclasses import dataclass

from pydantic import BaseModel
import pandas as pd
from typing import TypeAlias, Union, List, Tuple, Sequence, Dict, Any


class ExprLit(BaseModel):
    val: int|float

class ExprBool(BaseModel):
    tf: bool

class ExprTimeSeries(BaseModel):
    series_id: str


class ExprCall(BaseModel):
    sys_fun: str
    args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = {}

Expr: TypeAlias = ExprLit|ExprBool|ExprTimeSeries|ExprCall


# runtime values

@dataclass
class Lit:
    val: int|float

@dataclass
class Bool:
    tf: bool

@dataclass
class TimeSeries:
    ts: pd.Series

Value: TypeAlias = Lit|Bool|TimeSeries


class SysFun(BaseModel):
    name: str

class TimeWindow(BaseModel):
    min_index: int   # included
    max_index: int   # excluded