from contextlib import closing
import pandas as pd

from db_connection import get_connection, DATA_DIR

source_total = 0

chunks = pd.read_csv(
    DATA_DIR / "sales_train_evaluation.csv",
    usecols=lambda col: col.startswith("d_"),
    chunksize=500
)

for chunk in chunks:
    source_total += int(chunk.sum().sum())

with closing(get_connection()) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT SUM(units_sold) FROM daily_sales")
        database_total = cur.fetchone()[0]

print(f"Source total units:   {source_total:,}")
print(f"Database total units: {database_total:,}")

if source_total != database_total:
    raise ValueError("Sales totals do not match.")

print("Sales validation passed.")
