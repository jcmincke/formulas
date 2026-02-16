from typing import Callable

import pandas as pd

from formulas.core.runtime.value import Lit, Bool, TimeSeries
from formulas.core.ur.expr import ExprLit, ExprBool, ExprTimeSeries, ExprSysCall, Expr
from storage import get_ts
from sysfcts import sys_fct_registry


def eval(e: Expr, storage: Callable[[str], pd.Series], sys_fct_registry):

    match e:
        case ExprLit() as v:
            return Lit(v.val)
        case ExprBool() as v:
            return Bool(v.val)
        case ExprTimeSeries() as ts:
            return TimeSeries(storage(ts.series_id))
        case ExprSysCall() as call:
            args = [eval(e, storage, sys_fct_registry) for e in call.args]
            kwargs = {n: eval(e, storage, sys_fct_registry) for n,e in call.kwargs.items()}
            res = sys_fct_registry[call.sys_fct_name](*args, **kwargs)
            return res


e = ExprSysCall(args=[ExprLit(val=5), ExprLit(val=8)], sys_fun="+")

r = eval(e, get_ts, sys_fct_registry)

print(r)