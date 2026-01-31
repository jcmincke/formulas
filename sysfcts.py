from formulas.core.runtime.value import Lit, TimeSeries

sys_fct_registry = {}

def sysfun(name: str):
    def decorator(func):
        sys_fct_registry[name] = func
        def wrapper(*args, **kwargs):
            func(*args, **kwargs)
        return wrapper
    return decorator

@sysfun(name="+")
def add(x, y):
    match (x, y):
        case (Lit() as vx, Lit() as vy):
            return Lit(vx.val + vy.val)
        case (Lit() as vx, TimeSeries() as vy):
            return TimeSeries(vx.val + vy.ts)
        case (TimeSeries() as vx, Lit() as vy):
            return add(vy, vx)
        case (TimeSeries() as vx, TimeSeries() as vy):
            return TimeSeries(vx.ts + vy.ts)
        case _:
            assert False

""""
@sysfun(name="hello")
def f(x):
    print("fct")
    return x+1

f(3)
#add = SysFun(name="+", add)


s1 = pd.Series([1,2], index=range(2))
s2 = pd.Series([1,2], index=[0,1])

s1+s2

def sysfun2(name: str):
    def decorator(func):
        def wrapper(*args, **kwargs):

            print("Before the function runs", name)
            func(*args, **kwargs)
            print("After the function runs", name)
        return wrapper
    return decorator
"""