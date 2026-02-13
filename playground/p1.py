
import datetime as dt
import polars as pl

from formulas.core.runtime.value import create_ts, TimeSeriesClass, TimeSeriesFloat64, TimeSeriesClassFloat64
from formulas.core.type import Interpreter, TimeWindow
from formulas.evaluators.basic import BasicInterpreter
from formulas.impl.in_memory_storage import InMemoryStorage
from formulas.impl.sys_lib import get_sys_fct_lib
from syntax.python import lit, compile, let, local, ts, timedelta, shift

import sys
print(sys.getrecursionlimit())

sys.setrecursionlimit(40000)

# create some time period
n_days = 700
first_date = dt.datetime(2025, 1, 1, tzinfo=dt.UTC)
datetimes = [first_date + dt.timedelta(days=n) for n in range(n_days+1)]
df = pl.DataFrame({"time": datetimes, "value": map(float, range(n_days+1))})

ts1 = create_ts(TimeSeriesClassFloat64, df)

storage = InMemoryStorage()

storage.put("ts_1n", ts1)


# create some TS


def run():
    tw = TimeWindow(start_time=dt.datetime(2025, 11, 1, tzinfo=dt.UTC),
                    end_time=dt.datetime(2026, 1, 1, tzinfo=dt.UTC),
                    )

    e_1 = (1) + lit(2) + 8  # = 11
    #e = (1) + lit(2) + 8

    e_2 = let(x=e_1, y=e_1 + 2, in_=let(x=lit(8), in_=local.x + local.y))
    e = e_2
    td1 = timedelta(days=1)
    e_1 = ts("ts_1n")
    e = shift(e_1, td1)
    c_e = compile(e)

    print(c_e)

    interpreter = BasicInterpreter(storage=storage, fct_lib=get_sys_fct_lib())

    r = interpreter.eval(c_e, tw)

    print(r)


if __name__ == "__main__":
    run()
