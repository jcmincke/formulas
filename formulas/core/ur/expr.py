
"""
Universal representation
independent of execution engine and concrete human readable syntax
"""
from typing import Sequence, Dict, TypeAlias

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
