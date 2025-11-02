
import asyncio
import functools
from asyncio import Future
from dataclasses import dataclass
from typing import Callable, Any, Coroutine, Dict, TypeAlias, Protocol, cast

from pydantic import BaseModel
import pandas as pd
from mypy_extensions import VarArg

from formulas.core import Expr, ExprLit, Lit, ExprBool, Bool, ExprTimeSeries, TimeSeries, ExprCall, TimeWindow, Value
import inspect

#s = pd.Series(data=[1,2], index=[1,2])


#s1 = pd.Series(data=s.values, index=[2,3])

# todo simlify
def to_async(v):
    async def f():
        return v
    return f()

async def g(x, y):
    x = await x
    y = await y
    return x+y

co = g(to_async(7), to_async(10))
print(asyncio.run(co))
print("===============")


def gg(f: Callable[[VarArg(int)], int]) -> int:
    return f(1)

def f(*args:int) -> int:
    return 778

r = gg(f)

async def aget_tw_ts(series_id: str, tw: TimeWindow) -> pd.Series:

    print("Getting", series_id, tw)
    await asyncio.sleep(0.3)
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
                    case "latch":
                        if len(loads) > 0:
                            print("Execute ", len(loads))
                            tasks = [do_load(series_id, tw, fut) for series_id, tw, fut in loads]
                            loads = []
                            [asyncio.create_task(t) for t in tasks]
                    case _:
                        print("pushing ", msg)
                        loads.append(msg)
            except asyncio.QueueEmpty as e:
                pass
            except Exception as e:
                raise e
            finally:
                await asyncio.sleep(0)

    asyncio.create_task(load_loop())

    return l_q, load

class Storage:
    def __init__(self):
        self.loads = []

    def load(self, series_id: str, tw: TimeWindow):
        fut = asyncio.Future()
        self.loads.append((series_id, tw, fut))
        return fut

    def latch(self):

        async def do_load(series_id, tw, fut):
            ts = await aget_tw_ts(series_id, tw)
            fut.set_result(TimeSeries(ts))

        if len(self.loads) > 0:
            print("Latching  ", len(self.loads))
            tasks = [do_load(series_id, tw, fut) for series_id, tw, fut in self.loads]
            self.loads = []
            [asyncio.create_task(t) for t in tasks]


class RegisteredFunctionP(Protocol):
    def __call__(self, aeval: Any, tw: TimeWindow, *args: Expr) -> Coroutine[Any, Any, Future[Value]]: ...


#RegisteredFunction: TypeAlias = Callable[[Any, TimeWindow, Expr, ...], ]


sys_fct_registry: Dict[str, RegisteredFunctionP] = {}


@dataclass
class CPS:
    v: Any
    k: Callable[[Any], "Ret"]

Ret: TypeAlias = Value | CPS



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
        def wrapper(k, aeval: Any, tw: TimeWindow, *e_args: Expr, **e_kwargs: Expr) -> asyncio.Future[Value]:

            def k1(func, e_args):
                match e_args:
                    case []:
                        return k(func())
                    case [h, *t]:
                        def k2(x):
                            return k1(functools.partial(func, x), t)

                        return aeval(k2, tw, h)

            return k1(func, e_args)
        sys_fct_registry[name] = wrapper
        return wrapper
    return decorator


def cps_sysfun(name: str) -> Any:
    def decorator(func: Any) -> Any:
        async def wrapper(k, aeval: Any, tw: TimeWindow, *e_args: Expr, **e_kwargs: Expr) -> asyncio.Future[Value]:

            async def k1(func, e_args):
                match e_args:
                    case []:
                        return await k(func())
                    case [h, *t]:
                        async def ct():
                            async def k2(x):
                                return await k1(functools.partial(func, x), t)

                            return await aeval(k2, tw, h)
                        return CPS(k=ct)

            return await k1(func, e_args)

        sys_fct_registry[name] = wrapper
        return wrapper
    return decorator

#reveal_type(sysfun)
@sysfun(name="+")
async def add(x: Value, y: Value) -> Value:
    x = await x
    y = await y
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
async def add(x: Value, y: Value) -> Value:
    x = await x
    y = await y
    return y

"""
"""


def asysfun(name: str) -> Any:
    def decorator(func: Any) -> Any:
        def wrapper(aeval: Any, tw: TimeWindow, *args: Expr, **kwargs: Expr) -> Coroutine[Any, Any, Future[Value]]:
            return cast(Coroutine[Any, Any, Future[Value]], func(aeval, tw, *args, **kwargs))
        sys_fct_registry[name] = wrapper
        return wrapper
    return decorator


async def eval_fut_or_cps(fut_or_cps):

    match fut_or_cps:
        case asyncio.Future() as fut:
            r = await fut
            return r
        case CPS() as cps:
            r = await(cps.k())
            return r
        case _:
            assert False


@asysfun("shift")
def shift_tw(k, aeval: Any, tw: TimeWindow, e: Expr, e_delta: Expr) -> Future[Value]:

    """
                        def ct():
                            def k2(x):
                                return k1(functools.partial(func, x), t)

                            return aeval(k2, tw, h)
                        return CPS(k=ct)
    """


    async def k11(delta_v_fut):
        delta_v = await delta_v_fut
        match delta_v:
            case Lit() as lit:
                delta = lit.val

                n_tw = TimeWindow(min_index=int(tw.min_index+delta),
                                  max_index=int(tw.max_index+delta))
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
                return aeval(k22, n_tw, e)

            case _:
                assert False

    def kk(x):
        return x
    v = aeval(kk, tw, e_delta)
    return CPS(v=v, k=k11(v))


#reveal_type(shift_tw)

#@asysfun("snd")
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
        k,
        e: Expr,
        storage: Storage,
        sys_fct_registry: Dict[str, Any],
        tw: TimeWindow
        ) -> Future[Value]:

    def aeval_one(k, tw: TimeWindow, e: Expr) -> Future[Value]:
            match e:
                case ExprLit() as v:
                    return k(to_async(Lit(v.val)))
                    #fut = asyncio.Future[Value]()
                    #fut.set_result(Lit(v.val))
                    #return fut
                case ExprBool() as v:
                    return k(to_async(Bool(v.tf)))
                    #fut = asyncio.Future[Value]()
                    #fut.set_result(Bool(v.tf))
                    #return fut
                case ExprTimeSeries() as ts:
                    #print("NODE TS", ts)
                    fut = storage.load(ts.series_id, tw)
                    return k(fut)
                case ExprCall() as call:
                    k_or_cps = sys_fct_registry[call.sys_fun](k, aeval_one, tw, *call.args)
                    return k_or_cps
                case x:
                    assert False

    fut = aeval_one(k, tw, e)

    while True:
        match fut:
            case CPS() as cps:
                storage.latch()
                #v = await cps.v
                fut = await cps.k  #(cps.v)
            case x:
                print("--------------")
                storage.latch()
                res = await x
                return res

    return fut_or_cps
    """
    while True:
        match fut_or_cps:
            case CPS() as cps:
                #storage.latch()
                #fut_or_cps = await cps.k()

            case Value() as v:
                #storage.latch()
                return v
            case _:
                assert False
    """
"""        
            case k if callable(k):
                await l_q.put("latch")
                fut = await k()
                return fut
"""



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

    #e = e1_ts

    #l_q, load_ts = start_storage()
    storage = Storage()
    tw = TimeWindow(min_index=1, max_index=3)

    async def k(x):
        print("Reached final k", x)
        y = await x
        print("Reached final Y=", y)
        return y

    res = await (aeval(k, e, storage, sys_fct_registry, tw))
    print("res=", res)
    """
    while True:
        match fut:
            case CPS() as cps:
                storage.latch()
                #v = await cps.v
                fut = await cps.k  #(cps.v)
            case x:
                print("--------------")
                storage.latch()
                res = await x
                print("res=", res)
                #res2 = await res
                #print("res2=", res2)
                break
    """
    # fut = await asyncio.gather(r)
    #print("--------------")
    #res = fut #fut.result()
    #print("res", res)
    #await l_q.put("poison_pill")
    #print(res.ts)
    #print(res.ts.index)


asyncio.run(run())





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


async def k22(fut_s):
    s = await fut_s
    match s:
        case TimeSeries() as ts:
            s = TimeSeries(pd.Series(data=ts.ts.values, index=range(tw.min_index, tw.max_index)))
            return k(to_async(s))
        case _:
            assert False
