import asyncio
from typing import Callable

import pandas as pd

from formulas.core.runtime.value import Lit, Bool, TimeSeries
from formulas.core.ur.expr import ExprLit, ExprBool, ExprTimeSeries, ExprSysCall, Expr
from storage import aget_ts
from sysfcts import sys_fct_registry

async def aeval(e: Expr, storage: Callable[[str], pd.Series], sys_fct_registry):
    cache = {}

    async def do_aeval(e: Expr):

        async def aeval_one(e: Expr):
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
                        v = await storage(ts.series_id)
                        fut.set_result(TimeSeries(v))
                        return fut
                    return asyncio.create_task(fetch())
                case ExprSysCall() as call:
                    async def compute():
                        fut = asyncio.Future()

                        arg_tasks = [await do_aeval(e) for e in call.args]
                        #kwargs = {n: aeval(e, storage, sys_fct_registry) for n,e in call.kwargs.items()}
                        futs = await asyncio.gather(*arg_tasks)
                        arg_vals = [fut.result() for fut in futs]
                        res = sys_fct_registry[call.sys_fct_name](*arg_vals)
                        fut.set_result(res)
                        return fut
                    return asyncio.create_task(compute())

        e_id = id(e)
        if e_id in cache:
            return cache[e_id]

        print("Eval ", e_id)
        t = await aeval_one(e)
        cache[e_id] = t
        return t

    return await do_aeval(e)




async def run():
    e5 = ExprLit(val=5)
    print("e5", id(e5))
    e5_2 = ExprLit(val=5)
    print("e5_2", id(e5_2))
    #e = ExprCall(args=[ExprLit(val=5), ExprLit(val=8)], sys_fun="+")
    #e = ExprLit(val=5)
    #e = ExprTimeSeries(series_id="")
    #e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"), ExprTimeSeries(series_id="ts 2")], sys_fun="+")
    e = ExprSysCall(args=[e5, e5_2], sys_fun="+")

    e_ts_1 = ExprTimeSeries(series_id="ts 1")
    e = ExprSysCall(args=[e_ts_1, e_ts_1], sys_fun="+")

    r = await aeval(e, aget_ts, sys_fct_registry)
    fut = await r
    # fut = await asyncio.gather(r)
    print("--------------")
    print(fut.result())


#asyncio.run(run())