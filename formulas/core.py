from dataclasses import dataclass
from typing import Dict, Sequence, TypeAlias

import pandas as pd
from pydantic import BaseModel


class ExprLit(BaseModel):  # type: ignore [explicit-any]
    val: int | float


class ExprStr(BaseModel):  # type: ignore [explicit-any]
    val: str


class ExprBool(BaseModel):  # type: ignore [explicit-any]
    tf: bool


class ExprTimeSeries(BaseModel):  # type: ignore [explicit-any]
    series_id: str


class ExprCall(BaseModel):  # type: ignore [explicit-any]
    sys_fun: str
    args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = dict()



Expr: TypeAlias = ExprLit | ExprStr | ExprBool | ExprTimeSeries | ExprCall


# runtime values


@dataclass
class Lit:
    val: int | float

@dataclass
class Str:
    val: str

@dataclass
class Bool:
    tf: bool


@dataclass
class TimeSeries:  # type: ignore [explicit-any]
    ts: pd.Series  # type: ignore [explicit-any]
    def __str__(self):
        return str(list(self.ts))


Value: TypeAlias = Lit | Str | Bool | TimeSeries


class SysFun(BaseModel):  # type: ignore [explicit-any]
    name: str


class TimeWindow(BaseModel, frozen=True):  # type: ignore [explicit-any]
    min_index: int  # included
    max_index: int  # excluded
