from pydantic import BaseModel


# runtime values


class SysFun(BaseModel):  # type: ignore [explicit-any]
    name: str


class TimeWindow(BaseModel, frozen=True):  # type: ignore [explicit-any]
    min_index: int  # included
    max_index: int  # excluded
