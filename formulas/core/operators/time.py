import datetime

from formulas.core.runtime.value import Value, TimeDelta, Lit


def op_make_timedelta(
    days: Value,
    seconds: Value,
    microseconds: Value,
    milliseconds: Value,

    minutes: Value,
    hours: Value,
    weeks: Value,
) -> TimeDelta:
    """Construct a TimeDelta from integer Lit components.

    Args:
        days: Value representing days (must be Lit with int)
        seconds: Value representing seconds (must be Lit with int)
        microseconds: Value representing microseconds (must be Lit with int)
        milliseconds: Value representing milliseconds (must be Lit with int)
        minutes: Value representing minutes (must be Lit with int)
        hours: Value representing hours (must be Lit with int)
        weeks: Value representing weeks (must be Lit with int)

    Returns:
        TimeDelta: Combined timedelta

    Raises:
        TypeError: If any component is not Lit with integer value
        ValueError: If any component value is not an integer type
    """
    def extract_int(val: Value, name: str) -> int:
        match val:
            case Lit(val=v) if isinstance(v, int):
                return v
            case Lit(val=v):
                raise ValueError(f"{name} must be an int, got Lit({type(v).__name__}: {v})")
            case _:
                raise TypeError(f"{name} must be an int, got {type(val).__name__}")

    return TimeDelta(delta=datetime.timedelta(
        days=extract_int(days, "days"),
        seconds=extract_int(seconds, "seconds"),
        microseconds=extract_int(microseconds, "microseconds"),
        milliseconds=extract_int(milliseconds, "milliseconds"),
        minutes=extract_int(minutes, "minutes"),
        hours=extract_int(hours, "hours"),
        weeks=extract_int(weeks, "weeks"),
    ))
