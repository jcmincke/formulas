from formulas.evaluators.basic import Interpreter
from formulas.impl.sys_lib import get_sys_fct_lib
from syntax.python import lit, compile


import sys
print(sys.getrecursionlimit())

sys.setrecursionlimit(40000)


def run():
    e_1 = (1) + lit(2) + 8
    #e = (1) + lit(2) + 8

    e = e_1
    c_e = compile(e)

    print(c_e)

    interpreter = Interpreter(storage=None, fct_lib=get_sys_fct_lib())

    r = interpreter.eval(c_e)

    print(r)


if __name__ == "__main__":
    run()
