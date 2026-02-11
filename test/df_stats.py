from typing import Optional, Dict



import polars as pl


def report_memory_layout(df: pl.DataFrame, schema: Optional[Dict[str, pl.DataType]] = None) -> None:
    """
    Print a memory layout report for a Polars DataFrame.

    Parameters
    ----------
    df : pl.DataFrame
        DataFrame to inspect
    schema : Optional[Dict[str, pl.DataType]]
        Optional target schema for type validation
    """
    print("=" * 40)
    print(f"DataFrame shape: {df.shape}")
    print(f"Estimated memory usage: {df.estimated_size() / 1024:.2f} KB")
    print("-" * 40)

    for col_name in df.columns:
        s = df[col_name]
        dtype = s.dtype
        null_count = s.null_count()
        n_chunks = s.n_chunks()

        print(f"Column: {col_name}")
        print(f"  dtype: {dtype}")
        if schema and col_name in schema:
            expected_dtype = schema[col_name]
            if dtype != expected_dtype:
                print(f"  ⚠ dtype mismatch! expected {expected_dtype}")
        print(f"  null_count: {null_count}")
        if null_count > 0:
            print(f"  ⚠ contains nulls")
        print(f"  n_chunks: {n_chunks}")
        if n_chunks > 1:
            print(f"  ⚠ multiple chunks, consider consolidating for performance")
        # Datetime check
        if isinstance(dtype, pl.Datetime):
            print(f"  unit: {dtype}, tz: {dtype.time_zone}")
        print("-" * 40)

    # Overall summary
    total_nulls = sum(df[col].null_count() for col in df.columns)
    total_chunks = sum(df[col].n_chunks for col in df.columns)
    print(f"Total nulls: {total_nulls}")
    print(f"Total chunks: {total_chunks}")
    if total_chunks > len(df.columns):
        print(f"⚠ Some columns are chunked; consider consolidating with df.clone() or df.select()")
    print("=" * 40)


