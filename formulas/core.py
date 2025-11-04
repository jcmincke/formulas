from dataclasses import dataclass
from typing import Dict, Sequence, TypeAlias

import pandas as pd
from pydantic import BaseModel


class ExprLit(BaseModel):  # type: ignore [explicit-any]
    val: int | float


class ExprBool(BaseModel):  # type: ignore [explicit-any]
    tf: bool


class ExprTimeSeries(BaseModel):  # type: ignore [explicit-any]
    series_id: str


class ExprCall(BaseModel):  # type: ignore [explicit-any]
    sys_fun: str
    args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = {}


Expr: TypeAlias = ExprLit | ExprBool | ExprTimeSeries | ExprCall


# runtime values


@dataclass
class Lit:
    val: int | float


@dataclass
class Bool:
    tf: bool


@dataclass
class TimeSeries:  # type: ignore [explicit-any]
    ts: pd.Series  # type: ignore [explicit-any]


Value: TypeAlias = Lit | Bool | TimeSeries


class SysFun(BaseModel):  # type: ignore [explicit-any]
    name: str


class TimeWindow(BaseModel):  # type: ignore [explicit-any]
    min_index: int  # included
    max_index: int  # excluded
