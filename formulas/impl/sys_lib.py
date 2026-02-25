from typing import Any, Dict, Callable

from formulas.core.runtime.value import Fct
from formulas.core.type import SysFctLib
from syntax.python import Expr


class InMemorySysFctLib(SysFctLib):
    """In-memory library of system functions and operators.
    
    Stores callable functions indexed by string IDs. Useful for managing
    built-in operations, aggregations, and custom user-defined functions.
    """
    
    def __init__(self):
        """Initialize empty function library."""
        self._sys_functions: Dict[str, Callable] = {}
        self._functions: Dict[str, Fct] = {}

    def register_sys_fct(self, fct_id: str, fct: Callable) -> None:
        """Register a function in the library.
        
        Args:
            fct_id: Unique identifier for the function
            fct: Callable function to register
        """
        self._sys_functions[fct_id] = fct

    def register_fct(self, fct_id: str, fct: Callable) -> None:
        self._functions[fct_id] = fct

    def get_sys_fct(self, fct_id: str) -> Callable:
        """Retrieve a function by ID.
        
        Args:
            fct_id: Unique identifier for the function
            
        Returns:
            The callable function
            
        Raises:
            KeyError: If fct_id is not found in library
        """
        if fct_id not in self._sys_functions:
            raise KeyError(f"Function '{fct_id}' not found in library")
        return self._sys_functions[fct_id]

    def get_fct(self, fct_id: str) -> Fct:
        """Retrieve a function by ID.

        Args:
            fct_id: Unique identifier for the function

        Returns:
            The callable function

        Raises:
            KeyError: If fct_id is not found in library
        """
        if fct_id not in self._functions:
            raise KeyError(f"Function '{fct_id}' not found in library")
        return self._functions[fct_id]

    '''
    def list_functions(self) -> list[str]:
        """List all registered function IDs.
        
        Returns:
            List of function IDs
        """
        return list(self._sys_functions.keys())
    '''

# Global singleton instance initialized with built-in operators
_global_sys_fct_lib: SysFctLib | None = None


def get_sys_fct_lib() -> SysFctLib:
    """Get the global singleton system function library.

    Lazily initializes the library on first access with built-in operators.

    Returns:
        The global SysFctLib singleton
    """
    global _global_sys_fct_lib

    if _global_sys_fct_lib is None:
        _global_sys_fct_lib = InMemorySysFctLib()
        # Initialize with operators from simple.py
        from formulas.core.operators.simple import op_add
        _global_sys_fct_lib.register_sys_fct("+", op_add)

        from formulas.core.operators.simple import op_minus
        _global_sys_fct_lib.register_sys_fct("-", op_minus)

        from formulas.core.operators.time import op_make_timedelta
        _global_sys_fct_lib.register_sys_fct("timedelta", op_make_timedelta)

        # register non sys function
        from syntax.functions import f_add
        _global_sys_fct_lib.register_fct("f_add", f_add())
        from syntax.functions import f_sub
        _global_sys_fct_lib.register_fct("f_sub", f_sub())


    return _global_sys_fct_lib

