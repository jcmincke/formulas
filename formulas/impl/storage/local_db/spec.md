# Timeseries Storage Specification

## 1. Authority
This document defines the authoritative rules for the timeseries storage system.
All code, refactoring, planning, and generation performed by Claude must follow
this specification. If a request contradicts this spec, Claude must warn the user
and ask for clarification.

The system is implemented in **Python**, using **Polars** for data handling and
**Parquet** as the storage format.

---

## 2. Core Concepts

### 2.1 Timeseries (TS)
A timeseries is defined as a sequence of `(t, v)` pairs:

- `t`: a `datetime` in **UTC**
- `v`: a `float64`

A timeseries is uniquely identified by a **string ID**.

### 2.2 Storage Format
All timeseries are stored in a **single Parquet file**.

The Parquet file must contain at least the following columns:

| Column | Type | Description |
|--------|------|-------------|
| `ts_id` | `str` | Identifier of the timeseries |
| `t` | `datetime[UTC]` | Timestamp |
| `v` | `float64` | Value |

Additional metadata columns may be added only if explicitly approved.

---

## 3. Storage API

### 3.1 Storage Protocol
The system must implement a `Storage` protocol with the following responsibilities:

- Store a timeseries (append or overwrite)
- Load a timeseries by ID
- List available timeseries IDs
- Delete a timeseries by ID (optional if not needed)

Claude has access to all existing source code and type definitions, so the
implementation must conform to the existing `Storage` protocol.

### 3.2 Behavior Rules
- All writes must preserve Parquet column types.
- Writes must be atomic (write to temp file, then replace).
- Loading a TS must return a Polars `DataFrame` with columns `t` and `v`.
- If a TS ID does not exist, the storage must raise a well‑defined exception.

---

## 4. Timeseries Generation Utilities

### 4.1 Input Definition
A timeseries can be generated from the following inputs:

- `start`: UTC datetime
- `end`: UTC datetime
- `interval`: a `timedelta`
- `value_fn`: a callable `f(t: datetime) -> float`

### 4.2 Generation Rules
- The generator must produce timestamps from `start` to `end` **inclusive**.
- Timestamps must be strictly increasing.
- The generator must call `value_fn(t)` for each timestamp.
- The output must be a Polars `DataFrame` with columns:
  - `t`: datetime[UTC]
  - `v`: float64

### 4.3 Storage Integration
A helper function must exist to:

1. Generate a timeseries from the inputs above.
2. Store it in the Parquet file under a given TS ID.

If the TS ID already exists:
- Overwrite behavior is allowed unless otherwise specified.
- The function must not silently merge or append unless explicitly requested.

---

## 5. File Layout and Architecture

### 5.1 Recommended File Structure


storage_protocol.py
parquet_storage.py
ts_generation/
    generator.py


### 5.2 Module Responsibilities
- `storage_protocol.py`: defines the `Storage` protocol
- `parquet_storage.py`: implements the protocol using Polars + Parquet
- `generator.py`: utilities to generate timeseries and store them

---

## 6. Coding Standards

### 6.1 General
- Use type hints everywhere.
- Use Polars expressions, not Python loops, whenever possible.
- All timestamps must be timezone‑aware UTC datetimes.
- No global state.

### 6.2 Naming
- Functions: `snake_case`
- Classes: `PascalCase`
- Modules: `snake_case`
- Timeseries IDs: strings, no whitespace

---

## 7. AI Workflow Rules (Claude in VS Code)

### Ask Mode
Claude:
- Answers questions using this spec as the source of truth.
- Must not invent APIs or behavior not defined here.

### Edit Mode
Claude:
- Must apply this spec when modifying code.
- Must correct violations of the spec.
- Must not introduce new features unless requested.

### Plan Mode
Claude:
- Must create multi-step plans that follow this spec.
- Must identify missing information before proceeding.
- Must not propose steps that contradict the spec.

---

## 8. Open Questions

Storage merge behavior: Section 4.3 says overwrite is allowed unless otherwise specified. Should there be a flag/parameter to control this, or is overwrite always the default?

>It is simpler. Consider that all TS are created in memory and saved as whole 
in the parquet file. No update.

Delete operation: Section 3.1 lists delete as optional. Should I assume it's not needed for now, or implement it?
> No delete operation.

Value function errors: What should happen if value_fn(t) raises an exception during generation? Should we propagate it, skip that timestamp, or fail the entire operation?
> expect no exception

Timestamps beyond end: If the interval doesn't divide evenly into [start, end], should the last timestamp be ≤ end (truncate) or allow one timestamp > end?
> allow one timestamp > end

Empty timeseries: Is storing a TS with zero (t, v) pairs allowed, or should generation fail?
Not allowed

File atomicity: For atomic writes, should I use a temp file in the same directory with rename, or a temp directory? Any preference?
> no atomicity

File path handling: Should ParquetStorage validate that directory exists, or create it? → Create parent directories if needed (idempotent).
> yes

Parquet codec: Use default (snappy) or specify explicitly? → Use default for simplicity.
> use default

Pandera schema in storage: Reuse value.py:80 schema, or define locally? → Reuse existing schema class.
yes reuse