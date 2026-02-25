
from dataclasses import dataclass, field
from typing import Sequence, Dict, TypeAlias, Protocol
from datetime import timedelta

import formulas.core.ur.expr


# Helpers must be defined before use
def lit(v: int | float):
    """Create numeric literal expression."""
    return PyExprLit(val=v)


def st(v: str):
    """Create string literal expression."""
    return PyExprStr(val=v)


def ts(series_id: str | int):
    """Create time series reference expression."""
    return PyExprTimeSeries(series_id=str(series_id))


def shift(e, td):
    return PyExprShift(shift=td, body=e)


def lift(x) -> "Expr":
    """Lift a Python value to a syntax `Expr`.

    Supports ints, floats, strings, bools and already-formed Expr instances.
    """
    match x:
        case int() | float() as v:
            return lit(v)
        case str() as v:
            return st(v)
        case bool() as v:
            return PyExprBool(tf=v)
        case e if isinstance(e, Expr):
            return e
        case _:
            raise ValueError(f"Cannot lift value of type {type(x)}: {x}")


class StdOpProtocol(Protocol):
    """Protocol adding standard operator helpers for syntax objects."""

    def __add__(self, other):
        return PySysFct("+")(self, lift(other))

    def __radd__(self, other):
        return PySysFct("+")(lift(other), self)

    def __sub__(self, other):
        return PySysFct("-")(self, lift(other))


@dataclass(frozen=True)
class PyExprLit(StdOpProtocol):
    val: int | float


@dataclass(frozen=True)
class PyExprStr(StdOpProtocol):
    val: str


@dataclass(frozen=True)
class PyExprBool(StdOpProtocol):
    tf: bool


@dataclass(frozen=True)
class PyExprTimeSeries(StdOpProtocol):
    series_id: str


@dataclass(frozen=True)
class PyExprTimeDelta(StdOpProtocol):  # type: ignore [explicit-any]
    delta: timedelta


@dataclass(frozen=True)
class PyExprVar(StdOpProtocol):  # type: ignore [explicit-any]
    name: str


@dataclass(frozen=True)
class PyExprLet(StdOpProtocol):  # type: ignore [explicit-any]
    bindings: Dict[str, "Expr"]  # variable_name -> expression
    body: "Expr"  # expression using the bound variables


@dataclass(frozen=True)
class PyExprShift(StdOpProtocol):  # type: ignore [explicit-any]
    shift: "Expr"  # ExprTimeDelta or other time shift expression
    body: "Expr"  # expression to shift in time


@dataclass(frozen=True)
class PySysFct:
    name: str

    def __call__(self, *args, **kwargs):
        return PyExprCall(fct=self, args=args, kwargs=kwargs)


@dataclass(frozen=True)
class PyFct:
    name: str

    def __call__(self, *args, **kwargs):
        return PyExprCall(fct=self, args=args)


@dataclass(frozen=True)
class PyExprCall(StdOpProtocol):
    fct: PySysFct | PyFct
    args: Sequence["Expr"] = field(default_factory=list)
    kwargs: Dict[str, "Expr"] = field(default_factory=dict)



Expr: TypeAlias = PyExprLit | PyExprStr | PyExprBool | PyExprTimeSeries | PyExprTimeDelta | PyExprCall | PyExprLet | PyExprShift | PyExprVar


class _VarRef:
    """Magic variable reference factory using attribute access.
    
    Example:
        >>> let(x=lit(5), y=lit(10), in_=v.x_ + v.y_)
    """

    def __getattr__(self, name: str) -> PyExprVar:
        if name.startswith("_"):
            raise AttributeError(f"Cannot reference private variable '{name}'")
        if not name.endswith("_"):
            raise AttributeError(f"Illegal local variable '{name}'")
        v = PyExprVar(name=name)
        setattr(self, name, v)
        return v

local = _VarRef()
"""Variable reference factory. Use local.name to create ExprVar("name")."""


def let(**kwargs) -> PyExprLet:
    """Create a let expression with named variable bindings.

    Usage:
        let(x=lit(5), y=lit(10), in_=v("x") + v("y"))

    Args:
        **kwargs: Binding definitions (name=expr) plus required 'in_' keyword for body

    Returns:
        PyExprLet: A let expression binding variables for use in body

    Raises:
        ValueError: If 'in_' is not provided or no bindings given

    Note:
        Use 'in_' instead of 'in' (which is a Python keyword) for the body expression.
    """
    if "in_" not in kwargs:
        raise ValueError("let() requires 'in_=' keyword argument for body expression")
    body = kwargs.pop("in_")
    bindings = {n:lift(v) for n, v in kwargs.items()}

    if not bindings:
        raise ValueError("let() requires at least one binding")

    return PyExprLet(bindings=bindings, body=body)


def f(e: Expr) -> Expr:
    return PySysFct("force")(lift(e))

def timedelta(
    days: Expr = PyExprLit(0),
    seconds: Expr = PyExprLit(0),
    microseconds: Expr = PyExprLit(0),
    milliseconds: Expr = PyExprLit(0),
    minutes: Expr = PyExprLit(0),
    hours: Expr = PyExprLit(0),
    weeks: Expr = PyExprLit(0),
    ) -> Expr:
    return PySysFct("timedelta")(days=lift(days),
                                 seconds=lift(seconds),
                                 microseconds=lift(microseconds),
                                 milliseconds=lift(milliseconds),
                                 minutes=lift(minutes),
                                 hours=lift(hours),
                                 weeks=lift(weeks),
                                 )

def compile(e: Expr) -> formulas.core.ur.expr.Expr:
    """Compile a syntax `Expr` into the universal representation (UR) Expr."""
    match e:
        case PyExprLit(val=val):
            return formulas.core.ur.expr.ExprLit(val=val)

        case PyExprStr(val=val):
            return formulas.core.ur.expr.ExprStr(val=val)

        case PyExprBool(tf=tf):
            return formulas.core.ur.expr.ExprBool(tf=tf)

        case PyExprTimeSeries(series_id=series_id):
            return formulas.core.ur.expr.ExprTimeSeries(series_id=series_id)

        case PyExprTimeDelta(delta=delta):
            return formulas.core.ur.expr.ExprTimeDelta(delta=delta)

        case PyExprCall(PySysFct(name=name), args=args, kwargs=kwargs):
            compiled_args = [compile(arg) for arg in args]
            compiled_kwargs = {k: compile(v) for k, v in kwargs.items()}
            return formulas.core.ur.expr.ExprSysCall(
                sys_fct_name=name,
                args=compiled_args,
                kwargs=compiled_kwargs,
            )

        case PyExprCall(PyFct(name=name), args=args, kwargs=kwargs):
            compiled_args = [compile(arg) for arg in args]
            compiled_kwargs = {k: compile(v) for k, v in kwargs.items()}
            return formulas.core.ur.expr.ExprFctCall(
                fct_name=name,
                args=compiled_args,
                kwargs=compiled_kwargs,
            )

        case PyExprLet(bindings=bindings, body=body):
            compiled_bindings = {k: compile(v) for k, v in bindings.items()}
            compiled_body = compile(body)
            return formulas.core.ur.expr.ExprLet(
                bindings=compiled_bindings,
                body=compiled_body,
            )

        case PyExprShift(shift=shift_expr, body=body):
            compiled_shift = compile(shift_expr)
            compiled_body = compile(body)
            return formulas.core.ur.expr.ExprShift(
                shift=compiled_shift,
                body=compiled_body,
            )

        case PyExprVar(name=name):
            return formulas.core.ur.expr.ExprVar(name=name)

        case _:
            raise ValueError(f"Unknown expression type: {type(e)}")

def f_add(**kwargs):
    return PyExprCall(PyFct(name="f_add"), kwargs={f"{n}_":lift(v) for n,v in kwargs.items()})

def f_sub(**kwargs):
    return PyExprCall(PyFct(name="f_sub"), kwargs={f"{n}_":lift(v) for n,v in kwargs.items()})