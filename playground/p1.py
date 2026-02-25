
import datetime as dt
import polars as pl


from formulas.core.runtime.value import create_ts, TimeSeriesClassFloat64
from formulas.core.type import TimeWindow
from formulas.core.ur.expr import TopExpr
from formulas.evaluators.basic import BasicInterpreter
from formulas.impl.storage.local_db.parquet_storage import ParquetStorage
from formulas.impl.storage.memory.storage import InMemoryStorage
from formulas.impl.sys_lib import get_sys_fct_lib
from syntax.python import lit, compile, let, local, ts, timedelta, shift, f_add, f_sub
import sys
import os
print(os.getcwd())
print(sys.getrecursionlimit())


sys.setrecursionlimit(40000)

# create some time period
n_days = 700
first_date = dt.datetime(2025, 1, 1, tzinfo=dt.UTC)
datetimes = [first_date + dt.timedelta(days=n) for n in range(n_days+1)]
df = pl.DataFrame({"ts_id": "ts_1n", "time": datetimes, "value": map(float, range(n_days+1))})

parquet_file = "./data/storage.parquet"
df.write_parquet(parquet_file)

#ts1 = create_ts(TimeSeriesClassFloat64, df)



storage = ParquetStorage(parquet_file)



# create some TS


def run():
    tw = TimeWindow(start_time=dt.datetime(2025, 11, 1, tzinfo=dt.UTC),
                    end_time=dt.datetime(2026, 1, 1, tzinfo=dt.UTC),
                    )

    e_1 = (1) + lit(2) + 8  # = 11
    #e = (1) + lit(2) + 8

    #e = e_2
    td10 = timedelta(days=10)
    td5 = timedelta(days=5)
    e_1 = ts("ts_1n")
    e_2 = shift(e_1, td10)
    #e_3 = shift(shift(e_1, td5), td5)
    e_3 = (shift(e_1, td5))

    e = e_2-e_3

    e_1 = let(x_=1, y_= 2, in_=let(z_=lit(8), in_=local.x_ + local.y_))

    e = e_1
    e = f_sub(a=e_2, b=e_3)
    c_e = compile(e)

    print(c_e)
    te = TopExpr(expr=c_e)
    ds = te.model_dump()
    te2 = TopExpr(**ds)
    te==te2

    interpreter = BasicInterpreter(storage=storage, fct_lib=get_sys_fct_lib())

    r = interpreter.eval(c_e, tw)

    print(r)


if __name__ == "__main__":
    run()
