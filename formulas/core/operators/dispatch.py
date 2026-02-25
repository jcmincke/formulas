"""Elegant multi-case dispatch decorator for type-checked operators."""

from typing import Callable, Any, Dict, Tuple, Type
from functools import wraps


class MultiCaseDispatcher:
    """Decorator for multi-case type dispatch without explicit match/case boilerplate.
    
    Allows clean registration of handlers for different type combinations,
    performing isinstance checks automatically at runtime.
    
    Example:
        >>> add_op = MultiCaseDispatcher("op_add")
        >>> 
        >>> @add_op.register_sys_fct(Lit, Lit)
        >>> def _(a: Lit, b: Lit) -> Lit:
        ...     return Lit(val=a.val + b.val)
        >>> 
        >>> @add_op.register_sys_fct(TimeSeriesFloat64, TimeSeriesFloat64)
        >>> def _(a: TS, b: TS) -> TS:
        ...     # implement elementwise addition
        ...     ...
        >>> 
        >>> @add_op.register_sys_fct(TimeSeriesFloat64, Lit)
        >>> def _(a: TS, b: Lit) -> TS:
        ...     # add constant to time series
        ...     ...
        >>> 
        >>> # Dispatch automatically by type
        >>> result = add_op(lit_a, lit_b)  # calls first handler
        >>> result = add_op(ts_a, ts_b)    # calls second handler
    """
    
    def __init__(self, name: str):
        """Initialize dispatcher with a name (for error messages).
        
        Args:
            name: Operator name (e.g., "op_add")
        """
        self.name = name
        self.cases: Dict[Tuple[Type, ...], Callable] = {}   #type: ignore [type-arg]
    
    def register(self, *types: Type) -> Callable:           #type: ignore [type-arg]
        """Register a handler for a specific type combination.
        
        Args:
            *types: Type tuple (e.g., Lit, Lit or TimeSeriesFloat64, Lit)
            
        Returns:
            Decorator that registers the handler
        """
        def decorator(func: Callable) -> Callable:      #type: ignore [type-arg]
            self.cases[types] = func
            return func
        return decorator
    
    def __call__(self, *args: Any) -> Any:  #type: ignore  [explicit-any]
        """Dispatch to the appropriate handler based on argument types.
        
        Args:
            *args: Arguments to dispatch
            
        Returns:
            Result from the matched handler
            
        Raises:
            TypeError: If no handler matches the argument types
        """
        # Try to find a matching case
        for types, handler in self.cases.items():
            if len(types) == len(args) and all(isinstance(arg, t) for arg, t in zip(args, types)):
                return handler(*args)
        
        # No match found
        arg_types = ", ".join(type(arg).__name__ for arg in args)
        raise TypeError(
            f"{self.name}() has no handler for types: ({arg_types}). "
            f"Registered handlers: {list(self.cases.keys())}"
        )
