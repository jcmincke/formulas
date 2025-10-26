
import asyncio
from asyncio import Future
from typing import Callable, Any, Coroutine, Dict, TypeAlias, Protocol

import pandas as pd
from mypy_extensions import VarArg

from formulas.core import Expr, ExprLit, Lit, ExprBool, Bool, ExprTimeSeries, TimeSeries, ExprCall, TimeWindow, Value


#s = pd.Series(data=[1,2], index=[1,2])


#s1 = pd.Series(data=s.values, index=[2,3])

def gg(f: Callable[[VarArg(int)], int]) -> int:
    return f(1)

def f(x: int, *args:int) -> int:
    return 778

r = gg(f)

async def aget_tw_ts(series_id: str, tw: TimeWindow) -> pd.Series:

    print("Getting", series_id, tw)
    await asyncio.sleep(1)
    print("Got", series_id)
    index = list(range(tw.min_index, tw.max_index))
    return pd.Series(data=list(index), index=index)


class RegisteredFunctionP(Protocol):
    def __call__(self, aeval: Any, tw: TimeWindow, *args: Expr) -> Coroutine[Any, Any, Future[Value]]: ...


#RegisteredFunction: TypeAlias = Callable[[Any, TimeWindow, Expr, ...], ]


sys_fct_registry: Dict[str, RegisteredFunctionP] = {}


"""
def (aeval: Any, 
     tw: formulas.core.TimeWindow, 
     e: formulas.core.ExprLit | formulas.core.ExprBool | formulas.core.ExprTimeSeries | formulas.core.ExprCall,
     e_delta: formulas.core.ExprLit | formulas.core.ExprBool | formulas.core.ExprTimeSeries | formulas.core.ExprCall
     ) -> 
     typing.Coroutine[Any, Any, _asyncio.Future[formulas.core.Lit | formulas.core.Bool | formulas.core.TimeSeries]]"
"""


def sysfun(name: str) -> Any:
    def decorator(func: Any) -> Any:
        async def func_1(aeval: Any, tw: TimeWindow, *e_args: Expr, **e_kwargs: Expr) -> asyncio.Future[Value]:
            tasks = [await aeval(tw, e) for e in e_args]
            arg_futs = await asyncio.gather(*tasks)
            args = [arg_fut.result() for arg_fut in arg_futs]
            res = func(*args)
            res_fut = asyncio.Future[Value]()
            res_fut.set_result(res)
            return res_fut
        sys_fct_registry[name] = func_1

        def wrapper(aeval: Any, tw: TimeWindow, *args: Expr, **kwargs: Expr) -> Coroutine[Any, Any, Future[Value]]:
            return func_1(aeval, tw, *args, **kwargs)
        return wrapper

    return decorator

#reveal_type(sysfun)

@sysfun(name="+")
def add(x: Value, y: Value) -> Value:
    match (x, y):
        case (Lit() as vx, Lit() as vy):
            return Lit(vx.val + vy.val)
        case (Lit() as vx, TimeSeries() as vy):
            return TimeSeries(vx.val + vy.ts)
        case (TimeSeries() as vx, Lit() as vy):
            return TimeSeries(vy.val + vx.ts)
        case (TimeSeries() as vx, TimeSeries() as vy):
            return TimeSeries(vx.ts + vy.ts)
        case _:
            assert False

async def add_2(aeval: Any, tw: TimeWindow, ex:Expr, ey:Expr) -> Future[Value]:

    task_ex = await aeval(tw, ex)
    task_ey = await aeval(tw, ey)
    fut_ex, fut_ey = await asyncio.gather(task_ex, task_ey)
    x = fut_ex.result()
    y = fut_ey.result()

    res_future = asyncio.Future[Value]()
    match (x, y):
        case (Lit() as vx, Lit() as vy):
            res_future.set_result(Lit(vx.val + vy.val))
        case (Lit() as vx, TimeSeries() as vy):
            res_future.set_result(TimeSeries(vx.val + vy.ts))
        case (TimeSeries() as vx, Lit() as vy):
            res_future.set_result(TimeSeries(vy.val + vx.ts))
        case (TimeSeries() as vx, TimeSeries() as vy):
            res_future.set_result(TimeSeries(vx.ts + vy.ts))
        case _:
            assert False
    return res_future

#sys_fct_registry["+"] = add


async def shift_tw(aeval: Any, tw: TimeWindow, e: Expr, e_delta: Expr) -> Future[Value]:

    task_delta = await aeval(tw, e_delta)
    [fut_delta] = await asyncio.gather(task_delta)

    match fut_delta.result():
        case Lit() as lit:
            delta = lit.val

            n_tw = TimeWindow(min_index=int(tw.min_index-delta),
                              max_index=int(tw.max_index-delta))

            task = await aeval(n_tw, e)
            [fut] = await asyncio.gather(task)
            x = fut.result()

            match x:
                case TimeSeries() as ts:
                    s = TimeSeries(pd.Series(data=ts.ts.values, index=range(tw.min_index, tw.max_index)))
                    fut = asyncio.Future[Value]()
                    fut.set_result(s)
                    return fut
                case _:
                    assert False
        case _:
            assert False

class RegisteredFunctionP(Protocol):
    def __call__(self, aeval: Any, tw: TimeWindow, *args: Expr) -> Coroutine[Any, Any, Future[Value]]: ...

#class RegisteredFunction(RegisteredFunctionP):
#    def __init__(self):

reveal_type(shift_tw)
sys_fct_registry["shift"] = shift_tw




async def aeval(
        e: Expr,
        storage: Callable[[str], pd.Series],
        sys_fct_registry: Dict[str, Any],
        tw: TimeWindow
        ) -> int:
    #cache = {}

    async def do_aeval(tw: TimeWindow, e: Expr):

        async def aeval_one(tw: TimeWindow, e: Expr):
            match e:
                case ExprLit() as v:
                    async def f():
                        fut = asyncio.Future[Value]()
                        fut.set_result(Lit(v.val))
                        return fut
                    return asyncio.create_task(f())
                case ExprBool() as v:
                    async def f():
                        fut = asyncio.Future[Value]()
                        fut.set_result(Bool(v.tf))
                        return fut
                    return asyncio.create_task(f())
                case ExprTimeSeries() as ts:
                    async def fetch():
                        fut = asyncio.Future[Value]()
                        v = await storage(ts.series_id, tw)
                        fut.set_result(TimeSeries(v))
                        return fut
                    return asyncio.create_task(fetch())
                case ExprCall() as call:
                    async def compute():
                        #f = sys_fct_registry[call.sys_fun]
                        res_fut = await sys_fct_registry[call.sys_fun](do_aeval, tw, *call.args)
                        return res_fut
                    return asyncio.create_task(compute())
                case x:
                    assert False
        """
        e_id = id(e)
        if e_id in cache:
            return cache[e_id]

        print("Eval ", e_id)
        """
        t = await aeval_one(tw, e)
        #cache[e_id] = t
        return t

    return await do_aeval(tw, e)




async def run():
    e5 = ExprLit(val=5)
    print("e5", id(e5))
    e5_2 = ExprLit(val=5)
    print("e5_2", id(e5_2))
    #e = ExprCall(args=[ExprLit(val=5), ExprLit(val=8)], sys_fun="+")
    #e = ExprLit(val=5)
    #e = ExprTimeSeries(series_id="")
    e = ExprCall(args=[e5, e5_2], sys_fun="+")
    #e = ExprCall(args=[e, e], sys_fun="+")
    #e_ts_1 = ExprTimeSeries(series_id="ts 1")
    #e = ExprCall(args=[e_ts_1, e_ts_1], sys_fun="+")

    #e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"), ExprTimeSeries(series_id="ts 2")], sys_fun="+")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"), ExprLit(val=10)], sys_fun="shift")
    e = ExprCall(args=[e, e], sys_fun="+")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"), ExprTimeSeries(series_id="ts 2")], sys_fun="+")


    tw = TimeWindow(min_index=1, max_index=3)
    r = await aeval(e, aget_tw_ts, sys_fct_registry, tw)
    fut = await r
    # fut = await asyncio.gather(r)
    print("--------------")
    res = fut.result()
    print("res", res)
    #print(res.ts)
    #print(res.ts.index)


asyncio.run(run())