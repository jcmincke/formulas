from typing import Any, Dict, Callable
from formulas.core.type import SysFctLib


class InMemorySysFctLib(SysFctLib):
    """In-memory library of system functions and operators.
    
    Stores callable functions indexed by string IDs. Useful for managing
    built-in operations, aggregations, and custom user-defined functions.
    """
    
    def __init__(self):
        """Initialize empty function library."""
        self._functions: Dict[str, Callable] = {}
    
    def register(self, fct_id: str, fct: Callable) -> None:
        """Register a function in the library.
        
        Args:
            fct_id: Unique identifier for the function
            fct: Callable function to register
        """
        self._functions[fct_id] = fct
    
    def get_fct(self, fct_id: str) -> Callable:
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
    
    def list_functions(self) -> list[str]:
        """List all registered function IDs.
        
        Returns:
            List of function IDs
        """
        return list(self._functions.keys())