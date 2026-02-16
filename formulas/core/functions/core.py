from formulas.core.runtime.value import Fct
from formulas.core.ur.expr import Expr, ExprVar, ExprSysCall


def f_add():

    f = Fct(
        args=["a", "b"],
        body=ExprSysCall(sys_fct_name="+", args=[ExprVar(name="a"), ExprVar(name="b")])
    )

    return f

