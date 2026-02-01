"""Expression interpreter for the universal representation (UR).

Evaluates Expr trees by:
1. Resolving literals to concrete runtime values
2. Fetching time series from storage
3. Looking up and calling system functions from the function library
"""

from typing import Any

from formulas.core.ur.expr import Expr, ExprLit, ExprStr, ExprBool, ExprTimeSeries, ExprCall
from formulas.core.runtime.value import Lit, Str, Bool
from formulas.core.type import Storage, SysFctLib


class Interpreter:
    """Evaluates UR expressions using provided storage and function library.
    
    Recursively interprets expression trees, handling:
    - Literal values (int, float, str, bool)
    - Time series references (fetched from storage)
    - Function calls (resolved from function library)
    """
    
    def __init__(self, storage: Storage, fct_lib: SysFctLib):
        """Initialize interpreter with storage and function library.
        
        Args:
            storage: Storage backend for retrieving time series by ID
            fct_lib: Function library for resolving system function calls
        """
        self.storage = storage
        self.fct_lib = fct_lib
    
    def eval(self, expr: Expr) -> Any:
        """Evaluate a universal representation expression.
        
        Args:
            expr: An Expr instance (literal, string, bool, time series ref, or function call)
            
        Returns:
            The evaluated concrete value (Lit, Str, Bool, TimeSeriesFloat64, etc.)
            
        Raises:
            KeyError: If a time series ID or function ID is not found
            TypeError: If expression type is unrecognized
        """
        if isinstance(expr, ExprLit):
            return Lit(val=expr.val)
        
        elif isinstance(expr, ExprStr):
            return Str(val=expr.val)
        
        elif isinstance(expr, ExprBool):
            return Bool(tf=expr.tf)
        
        elif isinstance(expr, ExprTimeSeries):
            # Fetch time series from storage
            ts_dict = self.storage.get_ts([expr.series_id])
            return ts_dict[expr.series_id]
        
        elif isinstance(expr, ExprCall):
            # Look up function and evaluate arguments
            fct = self.fct_lib.get_fct(expr.sys_fun)
            
            # Recursively evaluate positional arguments
            args = [self.eval(arg) for arg in expr.args]
            
            # Recursively evaluate keyword arguments
            kwargs = {k: self.eval(v) for k, v in expr.kwargs.items()}
            
            # Call the function with evaluated arguments
            return fct(*args, **kwargs)
        
        else:
            raise TypeError(f"Unknown expression type: {type(expr)}")
