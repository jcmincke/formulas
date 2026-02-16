from formulas.core.runtime.value import Fct
from syntax.python import _VarRef, compile


"""
todo:
consider f_add():
write a decorator that would accept the expression: args.a + args.b
compile it into an expression.
and extract 'a' and 'b' from it.
Then the decorator would create a function
in a similar as f_add with args=_VarRef()
"""

def f_add():

    args = _VarRef()

    f = Fct(
        args=["a", "b"],
        body=compile(args.a + args.b)
    )

    return f

