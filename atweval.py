import asyncio
from typing import Callable

import pandas as pd

from core import Expr, ExprLit, Lit, ExprBool, Bool, ExprTimeSeries, TimeSeries, ExprCall, TimeWindow
from storage import aget_ts

#s = pd.Series(data=[1,2], index=[1,2])


#s1 = pd.Series(data=s.values, index=[2,3])


async def aget_tw_ts(series_id: str, tw):

    print("Getting", series_id, tw)
    await asyncio.sleep(1)
    print("Got", series_id)
    index = list(range(tw.min_index, tw.max_index))
    return pd.Series(data=list(index), index=index)


sys_fct_registry = {}

def sysfun(name: str):
    def decorator(func):
        async def func_1(aeval, tw: TimeWindow, *e_args, **e_kwargs):
            tasks = [await aeval(tw, e) for e in e_args]
            arg_futs = await asyncio.gather(*tasks)
            args = [arg_fut.result() for arg_fut in arg_futs]
            res = func(*args)
            res_fut = asyncio.Future()
            res_fut.set_result(res)
            return res_fut
        sys_fct_registry[name] = func_1

        def wrapper(aeval, tw: TimeWindow, *args, **kwargs):
            func_1(aeval, tw, *args, **kwargs)
        return wrapper

    return decorator

@sysfun(name="+")
def add(x, y):
    match (x, y):
        case (Lit() as vx, Lit() as vy):
            return Lit(vx.val + vy.val)
        case (Lit() as vx, TimeSeries() as vy):
            return TimeSeries(vx.val + vy.ts)
        case (TimeSeries() as vx, Lit() as vy):
            return add(vy, vx)
        case (TimeSeries() as vx, TimeSeries() as vy):
            return TimeSeries(vx.ts + vy.ts)
        case _:
            assert False
"""
async def add(ex, ey, tw: TimeWindow, aeval):

    task_ex = await aeval(ex, tw)
    task_ey = await aeval(ey, tw)
    fut_ex, fut_ey = await asyncio.gather(task_ex, task_ey)
    x = fut_ex.result()
    y = fut_ey.result()

    res_future = asyncio.Future()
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

sys_fct_registry["+"] = add
"""

async def shift_tw(aeval, tw: TimeWindow, e, e_delta):

    task_delta = await aeval(tw, e_delta)
    [fut_delta] = await asyncio.gather(task_delta)

    match fut_delta.result():
        case Lit() as lit:
            delta = lit.val

            n_tw = TimeWindow(min_index=tw.min_index-delta, max_index=tw.max_index-delta)

            task = await aeval(n_tw, e)
            [fut] = await asyncio.gather(task)
            x = fut.result()

            match x:
                case TimeSeries() as ts:
                    s = TimeSeries(pd.Series(data=ts.ts.values, index=range(tw.min_index, tw.max_index)))
                    fut = asyncio.Future()
                    fut.set_result(s)
                    return fut
                case _:
                    assert False
        case _:
            assert False

sys_fct_registry["shift"] = shift_tw


async def aeval(
        e: Expr,
        storage: Callable[[str], pd.Series],
        sys_fct_registry,
        tw: TimeWindow
        ):
    cache = {}

    async def do_aeval(tw: TimeWindow, e: Expr):

        async def aeval_one(tw: TimeWindow, e: Expr):
            match e:
                case ExprLit() as v:
                    async def f():
                        fut = asyncio.Future()
                        fut.set_result(Lit(v.val))
                        return fut
                    return asyncio.create_task(f())
                case ExprBool() as v:
                    async def f():
                        fut = asyncio.Future()
                        fut.set_result(Bool(v.val))
                        return fut
                    return asyncio.create_task(f())
                case ExprTimeSeries() as ts:
                    async def fetch():
                        fut = asyncio.Future()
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