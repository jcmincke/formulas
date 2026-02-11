
import asyncio
import functools
from asyncio import Future
from dataclasses import dataclass
from typing import Awaitable, Callable, Coroutine, Dict, List, Protocol, Tuple, TypeAlias, TypeVar, cast

import pandas as pd

from formulas.core_type import TimeWindow
from formulas.core_type.runtime.value import Lit, Str, Bool, TimeSeries, Value
from formulas.core_type.ur.expr import ExprLit, ExprStr, ExprBool, ExprTimeSeries, ExprCall, Expr


class Tracer:
    def __hash__(self):
        print(f"__hash__ called on {id(self)}")
        return id(self)
    def __eq__(self, other):
        return self is other

from functools import lru_cache

@lru_cache
def f(x):
    return 42

a = Tracer()
b = Tracer()

f(a)  # prints "__hash__ called"
f(a)  # does not call __hash__ again (cache hit)
f(b)  # calls __hash__ again (new key)


A = TypeVar("A")



async def to_async(v: A) -> A:
    return v

async def to_fut(v: A) -> asyncio.Future:
    fut = asyncio.Future()
    fut.set_result(v)
    return fut

class AsyncCache():

    def __init__(self):
        self.cache = {}

    async def eval(self, ax):
        if id(ax) in self.cache:
            return self.cache[id(ax)]

        x = await ax
        self.cache[id(ax)] = x
        return x

async def f(ax):
    x = await ax
    print(x)
    await asyncio.sleep(1)
    return x





async def run():

    acache = AsyncCache()

    ax = f(to_fut(5))

    #r = await acache.eval(ax)
    #r = await acache.eval(ax)
    r = await (ax)
    print(type(r))
    r = await (ax)
    print(r)


asyncio.run(run())



async def async_cache(ax):
    cache: A|None = []

    async def wrapper():
        match cache:
            case list() if len(cache) == 0:
                x = await ax
                print("eval", x)
                cache.append(x)
                return x
            case _:
                return cache[0]
    return wrapper


