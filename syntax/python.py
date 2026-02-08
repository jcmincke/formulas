from dataclasses import dataclass, field
from typing import Sequence, Dict, TypeAlias, Protocol

import formulas.core.ur.expr


# Helpers must be defined before use
def lit(v: int | float):
    """Create numeric literal expression."""
    return ExprLit(val=v)


def st(v: str):
    """Create string literal expression."""
    return ExprStr(val=v)


def ts(series_id: str | int):
    """Create time series reference expression."""
    return ExprTimeSeries(series_id=str(series_id))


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
            return ExprBool(tf=v)
        case e if isinstance(e, Expr):
            return e
        case _:
            raise ValueError(f"Cannot lift value of type {type(x)}: {x}")


class StdOpProtocol(Protocol):
    """Protocol adding standard operator helpers for syntax objects."""

    def __add__(self, other):
        return SysFct("+")(self, lift(other))

    def __radd__(self, other):
        return SysFct("+")(lift(other), self)


@dataclass(frozen=True)
class ExprLit(StdOpProtocol):
    val: int | float


@dataclass(frozen=True)
class ExprStr(StdOpProtocol):
    val: str


@dataclass(frozen=True)
class ExprBool(StdOpProtocol):
    tf: bool


@dataclass(frozen=True)
class ExprTimeSeries(StdOpProtocol):
    series_id: str


@dataclass(frozen=True)
class SysFct:
    name: str

    def __call__(self, *args, **kwargs):
        return ExprCall(sys_fct=self, args=args, kwargs=kwargs)


@dataclass(frozen=True)
class ExprCall(StdOpProtocol):
    sys_fct: SysFct
    args: Sequence["Expr"]
    kwargs: Dict[str, "Expr"] = field(default_factory=dict)


Expr: TypeAlias = ExprLit | ExprStr | ExprBool | ExprTimeSeries | ExprCall


def f(e: Expr):
    return SysFct("force")(lift(e))


def compile(e: Expr) -> formulas.core.ur.expr.Expr:
    """Compile a syntax `Expr` into the universal representation (UR) Expr."""
    match e:
        case ExprLit(val=val):
            return formulas.core.ur.expr.ExprLit(val=val)

        case ExprStr(val=val):
            return formulas.core.ur.expr.ExprStr(val=val)

        case ExprBool(tf=tf):
            return formulas.core.ur.expr.ExprBool(tf=tf)

        case ExprTimeSeries(series_id=series_id):
            return formulas.core.ur.expr.ExprTimeSeries(series_id=series_id)

        case ExprCall(sys_fct=sys_fct, args=args, kwargs=kwargs):
            compiled_args = [compile(arg) for arg in args]
            compiled_kwargs = {k: compile(v) for k, v in kwargs.items()}
            return formulas.core.ur.expr.ExprCall(
                sys_fun=sys_fct.name,
                args=compiled_args,
                kwargs=compiled_kwargs,
            )

        case _:
            raise ValueError(f"Unknown expression type: {type(e)}")
