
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

def fct(fct):
    def wrapper():
        args = _VarRef()
        #print(args.__dict__)
        e = compile(fct(args))
        #print(args.__dict__)
        #print(list(args.__dict__.keys()))
        f = Fct(
            args=list(args.__dict__.keys()),
            body=e
        )

        return f
    return wrapper

@fct
def f_add(args):
    return args.a_ + args.b_

@fct
def f_sub(args):
    return args.a_ - args.b_



"""
def f_add():

    args = _VarRef()

    f = Fct(
        args=["a", "b"],
        body=compile(args.a + args.b)
    )

    return f

"""