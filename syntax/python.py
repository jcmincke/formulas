import asyncio

from dataclasses import dataclass, field
from typing import Sequence, Dict, TypeAlias, Protocol

from pydantic import BaseModel

from aeval import aeval
from storage import aget_ts
from sysfcts import sys_fct_registry
import core as c

class NumProtocol(Protocol):
    def __add__(self, other):
        return SysFct("+")(self, other)

@dataclass
class ExprLit(NumProtocol):
    val: int|float

@dataclass
class ExprBool:
    tf: bool

@dataclass
class ExprTimeSeries(NumProtocol):
    series_id: str


@dataclass
class SysFct():
    name: str

    def __call__(self, *args, **kwargs):
        return ExprCall(sys_fct=self, args=args, kwargs=kwargs)

@dataclass
class ExprCall(NumProtocol):
    sys_fct: SysFct
    args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = field(default_factory=dict)


Expr: TypeAlias = ExprLit|ExprBool|ExprTimeSeries|ExprCall



def lit(v):
    return ExprLit(val=v)

def ts(series_id: str):
    return ExprTimeSeries(series_id=series_id)


def compile(e: Expr):
    match e:
        case ExprLit() as v:
            return c.ExprLit(val=v.val)
        case ExprTimeSeries() as ts:
            return c.ExprTimeSeries(series_id=ts.series_id)
        case ExprCall() as call:
            compiled_args = [compile(a) for a in call.args]
            return c.ExprCall(sys_fun=call.sys_fct.name,
                              args=compiled_args)


async def run():
    e_1 = ts("e") + lit(5)
    e = e_1 + e_1

    c_e = compile(e)
    r = await aeval(e, aget_ts, sys_fct_registry)
    fut = await r
    # fut = await asyncio.gather(r)
    print("--------------")
    print(fut.result())


asyncio.run(run())

