
"""
Universal representation
independent of execution engine and concrete human readable syntax
"""
from typing import Sequence, Dict, TypeAlias, List, Literal
from datetime import timedelta

from pydantic import BaseModel, field_validator


class ExprLit(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprLit"] = "ExprLit"
    val: int | float


class ExprStr(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprStr"] = "ExprStr"
    val: str


class ExprBool(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprBool"] = "ExprBool"
    tf: bool


class ExprTimeSeries(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprTimeSeries"] = "ExprTimeSeries"
    series_id: str


class ExprVar(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprVar"] = "ExprVar"
    name: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not (v.isidentifier() & v.endswith("_")):
            raise ValueError(f"Invalid variable name: {v}")
        return v

class ExprLet(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprLet"] = "ExprLet"
    bindings: Dict[str, "Expr"]  # variable_name -> expression
    body: "Expr"  # expression using the bound variables


class ExprSysCall(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprSysCall"] = "ExprSysCall"
    sys_fct_name: str
    args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = dict()


class ExprFctCall(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprFctCall"] = "ExprFctCall"
    fct_name: str
    #args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = dict()


class ExprTimeDelta(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprTimeDelta"] = "ExprTimeDelta"
    """Time delta expression (duration/interval).
    
    Stores a timedelta value representing a duration.
    """
    delta: timedelta


class ExprShift(BaseModel):  # type: ignore [explicit-any]
    kind: Literal["ExprShift"] = "ExprShift"
    shift: "Expr"  # variable_name -> expression
    body: "Expr"  # expression using the bound variables



Expr: TypeAlias = (ExprLit | ExprStr | ExprBool | ExprTimeSeries
                   | ExprVar | ExprSysCall | ExprLet | ExprTimeDelta | ExprShift
                   | ExprFctCall | ExprSysCall
                   )

class TopExpr(BaseModel):    # type: ignore [explicit-any]
    expr: Expr

def substitute_vars(expr: Expr, bindings: dict[str, Expr]=dict()) -> Expr:
    """Substitute all variable references with their bound expressions.

    Recursively traverses the expression tree and replaces ExprVar nodes
    with their corresponding bound expressions from the bindings dict.

    Args:
        expr: Expression to substitute
        bindings: Dict mapping variable names to their bound expressions

    Returns:
        New expression with all variables substituted

    Raises:
        KeyError: If an ExprVar references an unbound variable
    """
    match expr:
        case ExprLit() | ExprStr() | ExprBool() | ExprTimeSeries():
            # These types don't contain variables
            return expr

        case ExprVar(name=name):
            if name not in bindings:
                raise KeyError(f"Unbound variable: '{name}'")
            # Recursively substitute in the bound expression too
            return substitute_vars(bindings[name], bindings)

        case ExprSysCall(sys_fct_name=sys_fun, args=args, kwargs=kwargs):
            # Substitute in arguments and keyword arguments
            new_args = [substitute_vars(arg, bindings) for arg in args]
            new_kwargs = {k: substitute_vars(v, bindings) for k, v in kwargs.items()}
            return ExprSysCall(sys_fct_name=sys_fun, args=new_args, kwargs=new_kwargs)

        case ExprFctCall(fct_name=fct_name, kwargs=kwargs):
            # Substitute in arguments and keyword arguments
            new_kwargs = {k: substitute_vars(v, bindings) for k, v in kwargs.items()}
            return ExprFctCall(fct_name=fct_name, kwargs=new_kwargs)

        case ExprLet(bindings=let_bindings, body=body):
            # Substitute in bindings (accumulating scope as we go)
            #accumulated_bindings = bindings.copy()
            new_bindings = {}
            for var_name, bound_expr in let_bindings.items():
                # Substitute with current scope, then add to scope for next bindings
                substituted = substitute_vars(bound_expr, bindings)
                new_bindings[var_name] = substituted

            accumulated_bindings = bindings.copy() | new_bindings
            # Substitute body with all bindings in scope
            new_body = substitute_vars(body, accumulated_bindings)
            return new_body

        case ExprShift(shift=shift_expr, body=body):
            # Substitute in both shift and body expressions
            new_shift = substitute_vars(shift_expr, bindings)
            new_body = substitute_vars(body, bindings)
            return ExprShift(shift=new_shift, body=new_body)

        case _:
            raise TypeError(f"Unknown expression type: {type(expr)}")

"""
        case ExprLet(bindings=let_bindings, body=body):
            # Substitute in bindings (accumulating scope as we go)
            accumulated_bindings = bindings.copy()
            new_bindings = {}
            for var_name, bound_expr in let_bindings.items():
                # Substitute with current scope, then add to scope for next bindings
                substituted = substitute_vars(bound_expr, accumulated_bindings)
                new_bindings[var_name] = substituted
                accumulated_bindings[var_name] = substituted

            # Substitute body with all bindings in scope
            new_body = substitute_vars(body, accumulated_bindings)
            return ExprLet(bindings=new_bindings, body=new_body)
"""