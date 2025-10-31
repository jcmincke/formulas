
import asyncio
from asyncio import Future
from typing import Callable, Any, Coroutine, Dict, TypeAlias, Protocol, cast

import pandas as pd
from mypy_extensions import VarArg

from formulas.core import Expr, ExprLit, Lit, ExprBool, Bool, ExprTimeSeries, TimeSeries, ExprCall, TimeWindow, Value
import inspect

#s = pd.Series(data=[1,2], index=[1,2])


#s1 = pd.Series(data=s.values, index=[2,3])

def gg(f: Callable[[VarArg(int)], int]) -> int:
    return f(1)

def f(*args:int) -> int:
    return 778

r = gg(f)

async def aget_tw_ts(series_id: str, tw: TimeWindow) -> pd.Series:

    print("Getting", series_id, tw)
    await asyncio.sleep(0)
    print("Got", series_id)
    index = list(range(tw.min_index, tw.max_index))
    return pd.Series(data=list(index), index=index)

def start_storage():

    l_q = asyncio.Queue()
    #r_q = asyncio.Queue()

    async def load(series_id: str, tw: TimeWindow):
        fut = asyncio.Future()
        await l_q.put((series_id, tw, fut))
        return fut

    async def load_loop():

        async def do_load(series_id, tw, fut):
            ts = await aget_tw_ts(series_id, tw)
            fut.set_result(TimeSeries(ts))

        loads = []
        n = 0
        while True:
            try:
                msg = l_q.get_nowait()
                match msg:
                    case "poison_pill":
                        print("Stopping Storage")
                        return
                    case _:
                        print("pushing ", msg)
                        loads.append(msg)
            except asyncio.QueueEmpty as e:
                n = n + 1
                if n >= 10:
                    if len(loads) > 0:
                        print("Execute ", len(loads))
                        tasks = [do_load(series_id, tw, fut) for series_id, tw, fut in loads]
                        loads = []
                        [asyncio.create_task(t) for t in tasks]
                        n = 0
                #print("queue empty", n)
            except Exception as e:
                raise e
            finally:
                await asyncio.sleep(0)

    asyncio.create_task(load_loop())

    return l_q, load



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
        async def wrapper(l_q: asyncio.Queue, aeval: Any, tw: TimeWindow, *e_args: Expr, **e_kwargs: Expr) -> asyncio.Future[Value]:
            #fut = await aeval(tw, e_args[0])
            #args_ = await asyncio.gather(fut)

            futs = [await aeval(tw, e) for e in e_args]
            args = await asyncio.gather(*futs)
            res = func(*args)
            res_fut = asyncio.Future[Value]()
            res_fut.set_result(res)
            return res_fut
        sys_fct_registry[name] = wrapper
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


"""
"""


def asysfun(name: str) -> Any:
    def decorator(func: Any) -> Any:
        def wrapper(aeval: Any, tw: TimeWindow, *args: Expr, **kwargs: Expr) -> Coroutine[Any, Any, Future[Value]]:
            return cast(Coroutine[Any, Any, Future[Value]], func(aeval, tw, *args, **kwargs))
        sys_fct_registry[name] = wrapper
        return wrapper
    return decorator



"""
@rf
async def add_2(aeval: Any, tw: TimeWindow, ex:Expr, ey:Expr) -> Future[Value]:

    fut_ex = await aeval(tw, ex)
    fut_ey = await aeval(tw, ey)
    #await asyncio.create_task([fut_ey, fut_ey])
    x, y = await asyncio.gather(fut_ex, fut_ey)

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

#sys_fct_registry["+"] = add_2
"""

@asysfun("shift")
async def shift_tw(l_q: asyncio.Queue, aeval: Any, tw: TimeWindow, e: Expr, e_delta: Expr) -> Future[Value]:

    fut_delta = await aeval(tw, e_delta)

    [delta_v] = await asyncio.gather(fut_delta)

    match delta_v:
        case Lit() as lit:
            delta = lit.val

            n_tw = TimeWindow(min_index=int(tw.min_index-delta),
                              max_index=int(tw.max_index-delta))

            fut = await aeval(n_tw, e)
            [x] = await asyncio.gather(fut)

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


@asysfun("snd")
async def snd_sf(l_q: asyncio.Queue, aeval: Any, tw: TimeWindow, e_first: Expr, e_snd: Expr) -> Future[Value]:

    fut_first = await aeval(tw, e_first)
    _ = await asyncio.gather(fut_first)
    fut_snd = await aeval(tw, e_snd)
    [snd] = await asyncio.gather(fut_snd)

    fut = asyncio.Future[Value]()
    fut.set_result(snd)
    return fut


#class RegisteredFunctionP(Protocol):
#    def __call__(self, aeval: Any, tw: TimeWindow, *args: Expr) -> Coroutine[Any, Any, Future[Value]]: ...

#class RegisteredFunction(RegisteredFunctionP):
#    def __init__(self):

#reveal_type(shift_tw)
#sys_fct_registry["shift"] = shift_tw




async def aeval(
        e: Expr,
        l_q: asyncio.Queue,
        storage: Callable[[str, TimeWindow], pd.Series],
        sys_fct_registry: Dict[str, Any],
        tw: TimeWindow
        ) -> Future[Value]:
    #cache = {}

    async def do_aeval(tw: TimeWindow, e: Expr) -> Future[Value]:

        async def aeval_one(tw: TimeWindow, e: Expr) -> Future[Value]:
            match e:
                case ExprLit() as v:
                    fut = asyncio.Future[Value]()
                    fut.set_result(Lit(v.val))
                    return fut
                case ExprBool() as v:
                    fut = asyncio.Future[Value]()
                    fut.set_result(Bool(v.tf))
                    return fut
                case ExprTimeSeries() as ts:
                    print("NODE TS", ts)
                    fut = await storage(ts.series_id, tw)
                    return fut
                case ExprCall() as call:
                    res_fut = asyncio.Future[Value]()
                    async def compute() -> None:
                        r = await sys_fct_registry[call.sys_fun](l_q, aeval_one, tw, *call.args)
                        res_fut.set_result(r.result())

                    asyncio.create_task(compute())
                    return res_fut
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

    fut = await do_aeval(tw, e)
    return fut




async def run() -> None:
    e5 = ExprLit(val=1)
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

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 187"), ExprTimeSeries(series_id="ts 223")], sys_fun="+")
    e = ExprCall(args=[e, e], sys_fun="+")

    #e = ExprCall(args=[e5, e5_2], sys_fun="+")
    #e = ExprTimeSeries(series_id="ts 187")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"),
                       ExprCall(args=[ExprTimeSeries(series_id="ts -1"), ExprLit(val=0)], sys_fun="snd")],
                 sys_fun="shift")

    e1 = ExprCall(args=[ExprTimeSeries(series_id="ts 2"), e], sys_fun="+")
    e2 = ExprCall(args=[ExprTimeSeries(series_id="ts 3"), e], sys_fun="+")
    e3 = ExprCall(args=[ExprTimeSeries(series_id="ts 187"), ExprTimeSeries(series_id="ts 223")], sys_fun="+")

    e4 = ExprCall(args=[e1, e2], sys_fun="+")
    e = ExprCall(args=[e3, e4], sys_fun="+")

    e = e5
    for i in range(15):
        e = ExprCall(args=[e, e], sys_fun="+")


    l_q, load_ts = start_storage()
    tw = TimeWindow(min_index=1, max_index=3)
    fut = await aeval(e, l_q, load_ts, sys_fct_registry, tw)
    # fut = await asyncio.gather(r)
    print("--------------")
    res = await fut #fut.result()
    print("res", res)
    await l_q.put("poison_pill")
    #print(res.ts)
    #print(res.ts.index)


asyncio.run(run())