
import asyncio
import functools
from asyncio import Future
from dataclasses import dataclass
from typing import Callable, Any, Coroutine, Dict, TypeAlias, Protocol, cast, Awaitable, Sequence, List, Tuple

from pydantic import BaseModel
import pandas as pd
from mypy_extensions import VarArg

from formulas.core import Expr, ExprLit, Lit, ExprBool, Bool, ExprTimeSeries, TimeSeries, ExprCall, TimeWindow, Value
import inspect

async def to_async(v: Any) -> Any:
    return v


async def aget_tw_ts(series_id: str, tw: TimeWindow) -> pd.Series:

    print("Getting", series_id, tw)
    await asyncio.sleep(1)
    print("Got", series_id)
    index = list(range(tw.min_index, tw.max_index))
    return pd.Series(data=list(index), index=index)


class Storage:
    def __init__(self) -> None:
        self.loads: List[Tuple[str, TimeWindow, asyncio.Future[Value]]] = []

    def load(self, series_id: str, tw: TimeWindow) -> Awaitable[Value]:
        fut = asyncio.Future[Value]()
        self.loads.append((series_id, tw, fut))
        return fut

    def latch(self) -> None:

        async def do_load(series_id: str, tw: TimeWindow, fut: Future[Value]) -> None:
            ts = await aget_tw_ts(series_id, tw)
            fut.set_result(TimeSeries(ts))

        print("Latching  ", len(self.loads))
        if len(self.loads) > 0:
            tasks = [do_load(series_id, tw, fut) for series_id, tw, fut in self.loads]
            self.loads = []
            [asyncio.create_task(t) for t in tasks]



@dataclass
class CPS:
    av: Awaitable[Value]
    k: Callable[[Value], "Result"]
    latch: bool

Result: TypeAlias = Awaitable[Value] | CPS



class RegisteredFunctionP(Protocol):
    def __call__(self,
                 k: Callable[[Awaitable[Value]], "Result"],
                 aeval: Any,
                 tw: TimeWindow,
                 *args: Expr
                 ) -> "Result": ...


sys_fct_registry: Dict[str, RegisteredFunctionP] = {}

def sysfun(name: str) -> Any:
    def decorator(func: Any) -> Any:
        def wrapper(k: Callable[[Awaitable[Value]], Result],
                    aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
                    tw: TimeWindow,
                    *e_args: Expr,
                    **e_kwargs: Expr
                    ) -> Result:

            def k1(func: Any, e_args: List[Expr]) -> Result:
                match e_args:
                    case []:
                        return k(func())
                    case [h, *t]:
                        def k2(ax: Awaitable[Value]) -> Result:
                            return k1(functools.partial(func, ax), t)

                        return aeval(k2, tw, h)
                    case _:
                        assert False

            return k1(func, e_args)
        sys_fct_registry[name] = wrapper
        return wrapper
    return decorator

def cps_sysfun(name: str) -> Any:
    def decorator(func: Any) -> Any:
        def wrapper(k, aeval: Any, tw: TimeWindow, *e_args: Expr, **e_kwargs: Expr) -> asyncio.Future[Value]:

            def k1(func, e_args):
                match e_args:
                    case []:
                        ax = func()
                        return CPS(av=ax, k=k, latch=False)
                    case [h, *t]:
                        def k2(r):
                            match r:
                                case CPS() as cps:
                                    def k22(x):
                                        return k2(cps.k(x))
                                    return CPS(av=cps.av, k=k22, latch=cps.latch)
                                case ax if inspect.isawaitable(ax):
                                    return k1(functools.partial(func, ax), t)
                                case _:
                                    assert False

                        r = aeval(lambda x: x, tw, h)
                        return CPS(av=r, k=k2, latch=False)


            return k1(func, e_args)

        sys_fct_registry[name] = wrapper
        return wrapper
    return decorator


@cps_sysfun(name="+")
async def add(ax: Value, ay: Value) -> Value:
    x = await ax
    y = await ay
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



@sysfun(name="snd")
async def snd(ax: Awaitable[Value], ay: Awaitable[Value]) -> Value:
    x = await ax
    y = await ay
    return y



def asysfun(name: str) -> Any:
    def decorator(func: Any) -> Any:
        def wrapper(storage: Storage, k, aeval: Any, tw: TimeWindow, *args: Expr, **kwargs: Expr) -> Coroutine[Any, Any, Future[Value]]:
            return cast(Coroutine[Any, Any, Future[Value]], func(storage, k, aeval, tw, *args, **kwargs))
        sys_fct_registry[name] = wrapper
        return wrapper
    return decorator



@asysfun("force")
def sys_force(
        k: Callable[[Awaitable[Value]], Result],
        aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
        tw: TimeWindow,
        e: Expr,
        ) -> Result:

    def k2(r):
        match r:
            case CPS() as cps:
                def k22(x):
                    return k2(cps.k(x))

                return CPS(av=cps.av, k=k22, latch=cps.latch)
            case ax if inspect.isawaitable(ax):
                return CPS(av=ax, k=k, latch=True)
            case _:
                assert False

    r = aeval(lambda x: x, tw, e)
    return k2(r)

'''
@asysfun("shift")
def shift_tw(
        storage: Storage,
        k: Callable[[Awaitable[Value]], Result],
        aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
        tw: TimeWindow,
        e: Expr,
        e_delta: Expr
        ) -> Result:

    def k11(delta_v_s) -> Result:
        delta_v = await delta_v_s
        match delta_v:
            case Lit() as lit:
                delta = lit.val

                n_tw = TimeWindow(min_index=int(tw.min_index+delta),
                                  max_index=int(tw.max_index+delta))
                def k22(r) -> Result:
                    match r:
                        case CPS() as cps:
                            def k22(x):
                                return k2(cps.k(x))
                            return CPS(av=cps.av, k=k22, latch=cps.latch)

                        case ax if inspect.isawaitable(ax):
                            async def get(a_s) -> Value:
                                s = await a_s
                                match s:
                                    case TimeSeries() as ts:
                                        s = TimeSeries(
                                            pd.Series(data=ts.ts.values, index=range(tw.min_index, tw.max_index)))
                                        return s
                                    case _:
                                        assert False

                            return CPS(av=ax, k=k11, latch=True)
                        case _:
                            assert False

                    return k(get())
                r = aeval(lambda x: x, n_tw, e)
                return k22(r)

            case _:
                assert False

    def k2(r):
        match r:
            case CPS() as cps:
                def k22(x):
                    return k2(cps.k(x))

                return CPS(av=cps.av, k=k22, latch=cps.latch)
            case ax if inspect.isawaitable(ax):
                return CPS(av=ax, k=k11, latch=True)
            case _:
                assert False

    r = aeval(lambda x: x, tw, e_delta)
    return k2(r)







    def k11(delta_v) -> Result:

        match delta_v:
            case Lit() as lit:
                delta = lit.val

                n_tw = TimeWindow(min_index=int(tw.min_index+delta),
                                  max_index=int(tw.max_index+delta))
                def k22(a_s: Awaitable[Value]) -> Result:
                    async def get() -> Value:
                            s = await a_s
                            match s:
                                case TimeSeries() as ts:
                                    s = TimeSeries(pd.Series(data=ts.ts.values, index=range(tw.min_index, tw.max_index)))
                                    return s
                                case _:
                                    assert False
                    return k(get())
                return aeval(k22, n_tw, e)

            case _:
                assert False

    r = aeval(lambda x: x, tw, e_delta)
    return r
'''

def aeval(
        k: Callable[[Awaitable[Value]], Result],
        e: Expr,
        storage: Storage,
        sys_fct_registry: Dict[str, RegisteredFunctionP],
        tw: TimeWindow
        ) -> Value:

    def aeval_one(k: Callable[[Awaitable[Value]], Result], tw: TimeWindow, e: Expr) -> Result:
            match e:
                case ExprLit() as v:
                    print("Leaf = ", v.val)
                    return k(to_async(Lit(v.val)))
                case ExprBool() as v:
                    return k(to_async(Bool(v.tf)))
                case ExprTimeSeries() as ts:
                    fut = storage.load(ts.series_id, tw)
                    return k(fut)
                case ExprCall() as call:
                    k_or_cps = sys_fct_registry[call.sys_fun](k, aeval_one, tw, *call.args)
                    return k_or_cps
                case _:
                    assert False

    fut = aeval_one(k, tw, e)
    return fut


def force(e):
    return ExprCall(args=[e], sys_fun="force")


async def execute(e):
    storage = Storage()
    tw = TimeWindow(min_index=1, max_index=3)

    fut = (aeval(lambda x: x, e, storage, sys_fct_registry, tw))
    while True:
        match fut:
            case CPS() as cps:
                if cps.latch:
                    storage.latch()
                fut = cps.k(cps.av)
            case x:
                print("fin")
                storage.latch()
                res = await x
                return res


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

    e = ExprCall(args=[e5, e5_2], sys_fun="+")
    #e = ExprTimeSeries(series_id="ts 187")
    e = e5
    e = ExprCall(args=[e, e], sys_fun="+")
    #e = ExprCall(args=[ExprTimeSeries(series_id="ts -1"), ExprLit(val=0)], sys_fun="snd")
    e = ExprCall(args=[ExprTimeSeries(series_id="ts 187"), ExprTimeSeries(series_id="ts 223")], sys_fun="+")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"), ExprLit(val=10)], sys_fun="shift")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"),
                       ExprCall(args=[ExprTimeSeries(series_id="ts -1"), ExprLit(val=-1)], sys_fun="snd")],
                 sys_fun="shift")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 2"), e], sys_fun="+")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 187"), ExprTimeSeries(series_id="ts 223")], sys_fun="+")

    #e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"), ExprLit(val=0)],
    #             sys_fun="shift")
    #e = ExprCall(args=[e5, e5_2], sys_fun="+")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts -1"), ExprLit(val=-1)], sys_fun="snd")
    #e = ExprTimeSeries(series_id="ts 1")
    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"),
                       ExprCall(args=[ExprTimeSeries(series_id="ts -1"), ExprLit(val=-1)], sys_fun="snd")],
                 sys_fun="shift")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"),  ExprLit(val=-10)], sys_fun="shift")
    e = ExprCall(args=[ExprTimeSeries(series_id="ts -1"), ExprLit(val=-1)], sys_fun="snd")

    e = ExprCall(args=[ExprLit(val=12), ExprCall(args=[ExprLit(val=12), ExprLit(val=12)], sys_fun="+")] , sys_fun="+")
    e = ExprCall(args=[ExprTimeSeries(series_id="ts 187"), ExprTimeSeries(series_id="ts 223")], sys_fun="+")

    e1_ts = ExprCall(args=[ExprTimeSeries(series_id="ts 187"),
                           ExprCall(args=[ExprTimeSeries(series_id="ts 145"),
                                          ExprTimeSeries(series_id="ts 223")],
                                    sys_fun="+")],
                     sys_fun="+")

    e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"),
                       ExprCall(args=[e1_ts, ExprLit(val=20)], sys_fun="snd")],
                 sys_fun="shift")

    e = ExprCall(args=[e, e], sys_fun="+")
    e = ExprCall(args=[e, e1_ts], sys_fun="+")


    e1 = ExprCall(args=[ExprTimeSeries(series_id="ts 1"),
                        ExprLit(val=20)],
                  sys_fun="shift")
    e2 = ExprCall(args=[e1, ExprLit(val=20)],
                  sys_fun="snd")
    e3 = ExprCall(args=[ExprTimeSeries(series_id="ts 1"),
                        e2],
                  sys_fun="shift")

    e = ExprCall(args=[force(ExprLit(val=1)), ExprLit(val=2)], sys_fun="+")
    #e = ExprCall(args=[ExprTimeSeries(series_id="ts 1"), ExprTimeSeries(series_id="ts 2")], sys_fun="+")

    #e = e1_ts

    #l_q, load_ts = start_storage()
    storage = Storage()
    tw = TimeWindow(min_index=1, max_index=3)

    def k(x):
        #print("Reached final k", x)
        y =  x
        #print("Reached final Y=", y)
        return y

    fut = (aeval(k, e, storage, sys_fct_registry, tw))
    while True:
        match fut:
            case CPS() as cps:
                if cps.latch:
                    storage.latch()
                #v = await cps.av
                fut = cps.k(cps.av)
            case x:
                storage.latch()
                res = await x
                print("res=", res)
                return res


#asyncio.run(run())
'''

'''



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

"""
def k(func, e_args):
    match e_args:
        case []:
            func()
        case [h, *t]:
            v = aeval(tw, h)
            match v:
                case Value():
                    g = lambda: k(functools.partial(func, v), t)
                    return CPS(k=g)
                case CPS() as cps:
                    def g():
                        v = cps.k()
                        return k(functools.partial(func, v), t)
                    return CPS(k=g)
return k(func, e_args)
"""


"""
                def k22(fut_s):
                    async def get():
                            s = await fut_s
                            match s:
                                case TimeSeries() as ts:
                                    s = TimeSeries(pd.Series(data=ts.ts.values, index=range(tw.min_index, tw.max_index)))
                                    return s
                                case _:
                                    assert False
                    return k(get())
"""

