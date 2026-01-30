import pyarrow.parquet as pq

def print_parquet_meta(file_path, show_columns=None):
    """
    Print detailed Parquet metadata similar to 'meta':
    - Row groups
    - Row group size in bytes
    - Column encodings
    - Min/Max statistics
    - Number of values
    """
    pq_file = pq.ParquetFile(file_path)
    n_row_groups = pq_file.num_row_groups
    print(f"File: {file_path}")
    print(f"Number of row groups: {n_row_groups}")
    print(f"Schema:\n{pq_file.schema}\n")

    for rg_index in range(n_row_groups):
        row_group = pq_file.metadata.row_group(rg_index)
        print(f"Row group {rg_index}:")
        print(f"  Row group size: {row_group.total_byte_size} bytes")

        for col_index in range(row_group.num_columns):
            col_meta = row_group.column(col_index)
            col_name = col_meta.path_in_schema

            if show_columns and col_name not in show_columns:
                continue  # Skip columns not requested

            stats = col_meta.statistics
            min_val = stats.min if stats else "N/A"
            max_val = stats.max if stats else "N/A"
            encodings = col_meta.encodings

            print(
                f"  Column '{col_name}': "
                f"encodings={encodings}, "
                f"min={min_val}, max={max_val}, "
                f"num_values={col_meta.num_values}"
            )
        print("-" * 50)


# Example usage
file_path = "data/year=2024/batch=000/ts_part_000.parquet"
print_parquet_meta(file_path, show_columns=["series_id"])
