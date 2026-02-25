"""Expression interpreter for the universal representation (UR).

Evaluates Expr trees by:
1. Resolving literals to concrete runtime values
2. Fetching time series from storage
3. Looking up and calling system functions from the function library
4. Handling variable bindings via let expressions
"""
from itertools import starmap
from typing import Any, Dict, Callable

from formulas.core.ur.expr import (
    Expr,
    ExprLit,
    ExprStr,
    ExprBool,
    ExprTimeSeries,
    ExprTimeDelta,
    ExprSysCall,
    ExprVar,
    ExprLet,
    ExprShift,
    ExprFctCall, substitute_vars,
)
from formulas.core.runtime.value import Lit, Str, Bool, TimeDelta, Value, TimeSeriesFloat64, shift_ts
from formulas.core.runtime.value import create_ts
from formulas.core.type import Storage, SysFctLib, Interpreter, TimeWindow, P


class BasicInterpreter(Interpreter):
    """Evaluates UR expressions using provided storage and function library.
    
    Recursively interprets expression trees, handling:
    - Literal values (int, float, str, bool)
    - Time series references (fetched from storage)
    - Function calls (resolved from function library)
    - Variable bindings via let expressions
    """
    
    def __init__(self, storage: Storage, fct_lib: SysFctLib):
        """Initialize interpreter with storage and function library.
        
        Args:
            storage: Storage backend for retrieving time series by ID
            fct_lib: Function library for resolving system function calls
        """
        self.storage = storage
        self.fct_lib = fct_lib

    def eval(self, expr: Expr, tw: TimeWindow) -> Value:
        canonical_expr = substitute_vars(expr)
        return self.do_eval(canonical_expr, tw)

    def do_eval(self, expr: Expr, tw: TimeWindow) -> Value:
        """Evaluate a universal representation expression.
        
        Args:
            expr: An Expr instance

        Returns:
            The evaluated concrete value (Lit, Str, Bool, TimeSeriesFloat64, etc.)
            
        Raises:
            KeyError: If a time series ID, function ID, or variable is not found
            TypeError: If expression type is unrecognized
        """
        match expr:
            case ExprLit(val=val):
                return Lit(val=val)
            
            case ExprStr(val=val):
                return Str(val=val)
            
            case ExprBool(tf=tf):
                return Bool(tf=tf)

            case ExprTimeSeries(series_id=series_id):
                # Fetch time series from storage
                ts_dict = self.storage.get_ts([(series_id, tw)])
                return ts_dict[series_id]
            
            case ExprTimeDelta(delta=delta):
                # Return TimeDelta value wrapping the timedelta
                return TimeDelta(delta=delta)

            case ExprSysCall(sys_fct_name=sys_fun, args=args, kwargs=kwargs):
                # Look up function
                sfct: Callable[..., Value] = self.fct_lib.get_sys_fct(sys_fun)  # type: ignore  [explicit-any]
                
                # Recursively evaluate positional arguments
                evaluated_args = [self.do_eval(arg, tw) for arg in args]
                
                # Recursively evaluate keyword arguments
                evaluated_kwargs = {k: self.do_eval(v, tw) for k, v in kwargs.items()}
                
                # Call the function with evaluated arguments
                return sfct(*evaluated_args, **evaluated_kwargs)

            case ExprFctCall(fct_name=fct_name, kwargs=kwargs):
                ufct = self.fct_lib.get_fct(fct_name)
                bindings = kwargs
                canonical_expr = substitute_vars(ufct.body, bindings)
                #let_expr = ExprLet(bindings=bindings, body=ufct.body)
                return self.do_eval(canonical_expr, tw)

            case ExprShift(shift=shift_expr, body=body):
                # Evaluate the shift amount and ensure it's a TimeDelta
                shift_val = self.do_eval(shift_expr, tw)

                match shift_val:
                    case TimeDelta(delta=td):
                        pass
                    case _:
                        raise TypeError(f"Shift amount must be TimeDelta, got {type(shift_val)}")

                # Build a new time window shifted by the timedelta
                new_tw = TimeWindow(start_time=tw.start_time + td,
                                    end_time=tw.end_time + td)

                # Evaluate the body expression in the shifted time window
                body_val = self.do_eval(body, new_tw)

                shifted_body_val = shift_ts(body_val, -td)

                # Otherwise, return the evaluated body as-is
                return shifted_body_val
            
            case _:
                raise TypeError(f"Unknown expression type: {type(expr)}")


"""
            case ExprVar(name=name):
                # Look up variable in environment
                if name not in env:
                    raise KeyError(f"Variable '{name}' not found in environment")
                return env[name]


            case ExprLet(bindings=bindings, body=body):
                # Create new environment extending current one
                new_env = env.copy()
                
                # Evaluate and bind each variable
                for var_name, var_expr in bindings.items():
                    new_env[var_name] = self.do_eval(var_expr, tw, new_env)
                
                # Evaluate body in extended environment
                return self.do_eval(body, tw, new_env)
"""
