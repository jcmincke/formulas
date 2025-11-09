
import asyncio
import functools
import inspect
from asyncio import Future
from dataclasses import dataclass
from typing import Awaitable, Callable, Coroutine, Dict, List, Protocol, Tuple, TypeAlias, TypeVar, cast, Any

import pandas as pd

from formulas.core import Bool, Expr, ExprBool, ExprCall, ExprLit, ExprTimeSeries, Lit, TimeSeries, TimeWindow, Value, \
    ExprStr, Str


A = TypeVar("A")


async def to_async(v: A) -> A:
    return v

@dataclass
class Ref:
    fct: str
    val: Awaitable[Value] | None = None

    def __call__(self) -> Awaitable[Value]:
        assert self.val is not None
        return self.val

class AsyncCache():

    def __init__(self) -> None:
        self.cache: Dict[int, Value] = {}

    async def eval(self, ax: Awaitable[Value]) -> Value:
        if id(ax) in self.cache:
            print("async cache HIT", id(ax), self.cache[id(ax)])
            return self.cache[id(ax)]

        x = await ax
        print("async cache MISS", id(ax), x)
        self.cache[id(ax)] = x
        return x


class Cache():
    def __init__(self) -> None:
        self.the_cache: Dict[Tuple[int, TimeWindow], Awaitable[Value] | Ref | None] = dict()

    def cache(self, e: Expr, tw: TimeWindow, ax:Awaitable[Value]|Ref) -> None:
        oid = id(e)
        if (oid, tw) in self.the_cache:
            return None  #self._cache[(oid, tw)]
        print("caching ", oid)
        self.the_cache[(oid, tw)] = ax

    def lookup(self, e: Expr, tw: TimeWindow) -> Awaitable[Value]|Ref|None:
        oid = id(e)
        r = self.the_cache.get((oid, tw), None)
        print("look up", oid, r)
        return r

    def clear(self) -> None:
        self.the_cache = dict()

the_cache = Cache()
the_async_cache = AsyncCache()

async def f(ax: Awaitable[int]) -> int:
    x = await ax
    return x



async def aget_tw_ts(series_id: str, tw: TimeWindow) -> pd.Series:  # type: ignore [explicit-any]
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


@dataclass
class CPSLatch:
    av: Awaitable[Value]
    k: Callable[[Value], "Result"]


Result: TypeAlias = Awaitable[Value] | CPSLatch | Ref


class ValueFunctionP(Protocol):
    def __call__(
        self,
        *args: Value,
        **kwargs: Value,
    ) -> Value: ...


class ValueAsyncFunctionP(Protocol):
    def __call__(
        self,
        *args: Awaitable[Value],
        **kwargs: Awaitable[Value],
    ) -> Coroutine[None, None, Value]: ...


class RegisteredFunctionP(Protocol):
    def __call__(
        self,
        the_ref: Ref,
        k: Callable[[Awaitable[Value]], Result],
        aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
        tw: TimeWindow,
        *args: Expr,
        **kwargs: Expr,
    ) -> Result: ...


sys_fct_registry: Dict[str, RegisteredFunctionP] = {}


def cps_sysfun(name: str) -> Callable[[ValueFunctionP], RegisteredFunctionP]:
    def decorator(func: ValueFunctionP) -> RegisteredFunctionP:
        def make_async(func: ValueFunctionP) -> ValueAsyncFunctionP:
            async def inner(*a_args: Awaitable[Value]|Ref, **_: Awaitable[Value]|Ref) -> Value:
                args = []
                for a_arg in a_args:
                    match a_arg:
                        case ax if inspect.isawaitable(ax):
                            x = await the_async_cache.eval(ax)
                            args.append(x)
                        case Ref() as ref:
                            x = await the_async_cache.eval(ref())
                            args.append(x)
                return func(*args)

            return inner

        a_func = make_async(func)

        def wrapper(
            the_ref: Ref,
            k: Callable[[Awaitable[Value]], Result],
            aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
            tw: TimeWindow,
            *e_args: Expr,
            **_: Expr,
        ) -> Result:
            def k1(a_func: ValueAsyncFunctionP, *e_args: Expr) -> Result:
                match e_args:
                    case []:
                        ax = a_func()
                        the_ref.val = ax
                        print("setting ref ", the_ref)
                        return k(ax)
                    case [h, *t]:

                        def k2(ax: Awaitable[Value]) -> Result:
                            return k1(functools.partial(a_func, ax), *t)

                        r = aeval(k2, tw, h)
                        return r
                    case _:
                        assert False

            return k1(a_func, *e_args)

        sys_fct_registry[name] = wrapper
        return wrapper

    return decorator


@cps_sysfun(name="+")
def add(*args: Value, **_: Value) -> Value:
    [x, y] = args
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


@cps_sysfun(name="snd")
def snd(*args: Value, **kwargs: Value) -> Value:
    [_, y] = args
    return y



@cps_sysfun(name="debug")
def sys_debug(*args: Value, **_: Value) -> Value:
    [s, x] = args
    match s:
        case Str() as vx:
            print(f"{s}: {x}")
            return x
        case _:
            assert False


def asysfun(name: str) -> Callable[[RegisteredFunctionP], RegisteredFunctionP]:
    def decorator(func: RegisteredFunctionP) -> RegisteredFunctionP:
        def wrapper(
            the_ref: Ref,
            k: Callable[[Awaitable[Value]], Result],
            aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
            tw: TimeWindow,
            *args: Expr,
            **kwargs: Expr,
        ) -> Result:
            return cast(Result, func(k, aeval, tw, *args, **kwargs))

        sys_fct_registry[name] = wrapper
        return wrapper

    return decorator



@asysfun("force")
def sys_force(
    k: Callable[[Awaitable[Value]], Result],
    aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
    tw: TimeWindow,
    *args: Expr,
    **kwargs: Expr,
) -> Result:
    [e] = args

    def k2(ax: Awaitable[Value]) -> Result:
        return CPSLatch(av=ax, k=lambda x: k(to_async(x)))

    r = aeval(k2, tw, e)
    return r


@asysfun("shift")
def shift_tw(
    k: Callable[[Awaitable[Value]], Result],
    aeval: Callable[[Callable[[Awaitable[Value]], Result], TimeWindow, Expr], Result],
    tw: TimeWindow,
    *args: Expr,
    **kwargs: Expr,
) -> Result:
    [e, e_delta] = args

    def k11(delta_v: Value) -> Result:
        match delta_v:
            case Lit() as lit:
                delta = lit.val

                n_tw = TimeWindow(min_index=int(tw.min_index + delta), max_index=int(tw.max_index + delta))

                def k22(ax: Awaitable[Value]) -> Result:
                    # ax = resultat de type serie ou autre
                    async def get() -> Value:
                        s = await ax
                        match s:
                            case TimeSeries() as ts:
                                s = TimeSeries(pd.Series(data=ts.ts.values, index=range(tw.min_index, tw.max_index)))
                                return s
                            case _:
                                assert False

                    return k(get())

                r = aeval(k22, n_tw, e)
                return r
            case _:
                assert False

    def k2(ax: Awaitable[Value]) -> Result:
        return CPSLatch(av=ax, k=k11)

    r = aeval(k2, tw, e_delta)
    return r


def aeval(
    k: Callable[[Awaitable[Value]], Result],
    e: Expr,
    storage: Storage,
    sys_fct_registry: Dict[str, RegisteredFunctionP],
    tw: TimeWindow,
) -> Result:
    def aeval_one(k: Callable[[Awaitable[Value]], Result], tw: TimeWindow, e: Expr) -> Result:
        match e:
            case ExprLit() as v:
                return k(to_async(Lit(v.val)))
            case ExprStr() as v:
                return k(to_async(Str(v.val)))
            case ExprBool() as v:
                return k(to_async(Bool(v.tf)))
            case ExprTimeSeries() as ts:
                fut = storage.load(ts.series_id, tw)
                return k(fut)
            case ExprCall() as call:
                print("call id", id(call))
                #reveal_type(the_cache.lookup(call, tw))
                match the_cache.lookup(call, tw):
                    case None:
                        print("create ref ", call.sys_fun)
                        the_ref = Ref(call.sys_fun)
                        the_cache.cache(call, tw, the_ref)
                        def k1(ax: Awaitable[Value]) -> Result:
                            print("storing ref ", the_ref.fct)
                            the_ref.val = ax
                            return k(ax)
                        k_or_cps = sys_fct_registry[call.sys_fun](the_ref, k, aeval_one, tw, *call.args)
                        #print("==== ", type(k_or_cps), " ====")
                        #reveal_type(k_or_cps)
                        #the_cache.cache(call, tw, k_or_cps)
                        match k_or_cps:
                            case ax if inspect.isawaitable(ax):
                                return ax
                            case CPSLatch():
                                return k_or_cps
                            case Ref() as ref:
                                return ref
                            case _:
                                assert False
                    case Ref() as ref:
                        print("found cached ref", ref)
                        return k(ref)
            case _:
                assert False
        #return to_async(Lit(5))

    fut = aeval_one(k, tw, e)
    return fut


def force(e: Expr) -> Expr:
    return ExprCall(args=[e], sys_fun="force")


async def execute(e: Expr, tw: TimeWindow) -> Value:
    storage = Storage()

    fut = aeval(lambda x: x, e, storage, sys_fct_registry, tw)
    while True:
        match fut:
            # case CPS() as cps:
            #    fut = cps.k(cps.av)
            case CPSLatch() as cps:
                storage.latch()
                v = await cps.av
                fut = cps.k(v)
            case Ref() as ref:
                print("fin ref", ref)
                storage.latch()
                res = await ref()
                return res
            case x:
                print("fin")
                storage.latch()
                res = await x
                return res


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


"""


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
