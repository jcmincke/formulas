import asyncio
import functools

from dataclasses import dataclass, field
from typing import Sequence, Dict, TypeAlias, Protocol

import formulas.core_type.ur.expr
from aeval import aeval
from formulas.atweval import execute
from formulas.core_type import TimeWindow
from storage import aget_ts
from sysfcts import sys_fct_registry
from formulas import core as c

"""
match 6.8:
    case int()|float() as x:
        print("num", x)
"""

import sys
print(sys.getrecursionlimit())

sys.setrecursionlimit(40000)

def lift(x):
    match x:
        case int() | float() as v:
            return lit(v)
        case str() as v:
            return st(v)
        case bool() as v:
            return bool(v)
        case e if isinstance(e, Expr):
            return e
        case _:
            assert False


class NumProtocol(Protocol):
    def __add__(self, other):
        return SysFct("+")(self, lift(other))

    def __radd__(self, other):
        return SysFct("+")(lift(other), self)


@dataclass(frozen=True)
class ExprLit(NumProtocol):
    val: int|float

@dataclass(frozen=True)
class ExprStr:
    val: str

@dataclass(frozen=True)
class ExprBool:
    tf: bool


@dataclass(frozen=True)
class ExprVar(NumProtocol):
    name: str

@dataclass(frozen=True)
class ExprTimeSeries(NumProtocol):
    series_id: str


@dataclass(frozen=True)
class SysFct():
    name: str

    def __call__(self, *args, **kwargs):
        return ExprCall(sys_fct=self, args=args, kwargs=kwargs)

@dataclass(frozen=True)
class UserFct():
    expr: "Expr"

    def __call__(self, **kwargs):
        return UserCall(expr=self.expr, bindings=kwargs)


@dataclass(frozen=True)
class UserCall(NumProtocol):
    expr: "Expr"
    bindings: Dict[str, "Expr"]

@dataclass(frozen=True)
class ExprCall(NumProtocol):
    sys_fct: SysFct
    args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = field(default_factory=dict)

    def __hash__(self):
        print("HASHING", self.sys_fct, id(self))
        return id(self)


Expr: TypeAlias = ExprLit|ExprStr|ExprBool|ExprTimeSeries|ExprCall|ExprVar|UserCall

def f(e):
    return SysFct("force")(lift(e))

def lit(v):
    return ExprLit(val=v)

def st(v):
    return ExprStr(val=v)

def ts(series_id: str):
    return ExprTimeSeries(series_id=series_id)

def shift(e, delta_v):
    return SysFct("shift")(lift(e), lift(delta_v))

def snd(x, y):
    return SysFct("snd")(lift(x), lift(y))

def debug(s, x):
    return SysFct("debug")(lift(s), lift(x))

def force(e: Expr) -> Expr:
    return SysFct("force")(lift(e))

def v(name: str) -> ExprVar:
    return ExprVar(name)


@functools.lru_cache(maxsize=1024)
def compile(e: Expr):
    match e:
        case ExprLit() as v:
            return formulas.core.ur.expr.ExprLit(val=v.val)
        case ExprStr() as v:
            return formulas.core.ur.expr.ExprStr(val=v.val)
        case ExprTimeSeries() as ts:
            return formulas.core.ur.expr.ExprTimeSeries(series_id=ts.series_id)
        case ExprCall() as call:
            compiled_args = [compile(a) for a in call.args]
            return formulas.core.ur.expr.ExprCall(sys_fun=call.sys_fct.name,
                                                  args=compiled_args)
        case UserCall():
            assert False

def replace_variable(e, bindings):
    match e:
        case ExprVar(name=name):
            return bindings[name]
        case ExprLit() as v:
            return v
        case ExprStr() as v:
            return v
        case ExprTimeSeries() as ts:
            return ts
        case ExprCall() as call:
            args = [replace_variable(a, bindings) for a in call.args]
            return ExprCall(sys_fct=call.sys_fct,
                            args=args)
        case UserCall(expr=expr, bindings=u_bindings):
            # first replace vars in arg value, creating new bindings
            # then replace vars in expr using these new bindings
            n_bindings = {n: replace_variable(e, bindings) for (n, e) in u_bindings.items()}
            return replace_variable(expr, n_bindings)


@functools.lru_cache(maxsize=1)
def g(e):
    print("eee")
    return e


user_plus = UserFct(v("x") + v("y"))



async def run():
    e_1 = (1) + lit(2) + 8 # + f(3) + 78  #ts("e")
    #e = e_1  + e_1 # + (e_1)

    e_2 = ts("1") + ts("2") + ts("3")   #ts("e")
    #e = f(e_1)  + e_1 # + (e_1)


    e5 = shift(ts("200"), snd(shift(ts("100"),
                                   snd(e_2, lit(8)+3)),
                             87))
    #e = e_2


    e = (1) + lit(2) + 8

    e = lit(1)
    for i in range(10):
        e = f(e) + f(e)

    ts200 = ts("200") #+ ts("201")

    e1 = debug("====== 1", shift(ts200, 1))
    e2 = debug("====== -1", shift(ts200, -1))

    #e1 = debug("====== 1", ts200)
    #e2 = debug("====== 1", ts200)

    e = (e1 + e2+ e1 + e2)
    #e = debug("======", 6)

    #e = debug("===", lit(6) + lit(6))
    #e = debug("======", 6)
    #e = lit(5)
    #e = e + e
    #e = e + e + (e + e)
    #e = lit(5)+ lit(5)
    #e = f(ts("1") + ts("2")) + ts("3")   #ts("e")

    #e = debug(st("kkk"), 6)

    e = lit(1)
    e = user_plus(x=lit(1), y=lit(2))

    """
    for i in range(6):
        if i % 2 == 0:
            e = (e+e)
        else:
            e = e+e
    """
    #e = (lit(5))
    #e = e + force(lit(5))
    #e = e + force(lit(5))
    #e = e + force(e)
    #e = e + force(e)

    #e = e + force(e)

    b_e = replace_variable(e, {})
    c_e = compile(b_e)
    tw = TimeWindow(min_index=0, max_index=3)
    r = await execute(c_e, tw)
    #r = await aeval(e, aget_ts, sys_fct_registry)
    #fut = await r
    # fut = await asyncio.gather(r)
    print("--------------")
    #print(fut.result())
    print("RES = ", r)

    #await asyncio.sleep(10)


asyncio.run(run())

# [1,2,3] + [-1, 0, 1] = 0, 2, 4