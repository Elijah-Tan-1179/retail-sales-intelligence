import argparse
from io import StringIO
from contextlib import closing

import pandas as pd

from db_connection import get_connection, DATA_DIR


SALES_CHUNK_SIZE = 500
PRICE_CHUNK_SIZE = 250_000


def bulk_copy(cur, df, table, columns):
    buffer = StringIO()

    df.to_csv(
        buffer,
        columns=columns,
        index=False,
        header=False
    )

    buffer.seek(0)

    cur.copy_expert(
        f"""
        COPY {table} ({", ".join(columns)})
        FROM STDIN WITH (FORMAT CSV)
        """,
        buffer
    )

    buffer.close()


def load_sales(cur, product_map, store_map, day_map, test=False):
    path = DATA_DIR / "sales_train_evaluation.csv"

    header = pd.read_csv(path, nrows=0)
    days = [col for col in header.columns if col.startswith("d_")]

    if not set(days).issubset(day_map):
        raise ValueError("Unmapped sales dates.")

    chunks = pd.read_csv(
        path,
        usecols=["item_id", "store_id"] + days,
        dtype={day: "int64" for day in days},
        chunksize=SALES_CHUNK_SIZE,
        nrows=100 if test else None
    )

    total = 0

    for chunk in chunks:
        chunk["product_id"] = chunk["item_id"].map(product_map)
        chunk["store_id"] = chunk["store_id"].map(store_map)

        if chunk[["product_id", "store_id"]].isna().any().any():
            raise ValueError("Unmapped product or store.")

        if (chunk[days] < 0).any().any():
            raise ValueError("Negative sales quantities.")

        # Convert wide-format sales into daily observations
        transformed = chunk.melt(
            id_vars=["product_id", "store_id"],
            value_vars=days,
            var_name="day_code",
            value_name="units_sold"
        )

        transformed["sales_date"] = transformed["day_code"].map(day_map)

        bulk_copy(
            cur,
            transformed,
            "daily_sales",
            ["product_id", "store_id", "sales_date", "units_sold"]
        )

        total += len(transformed)
        print(f"Sales records processed: {total:,}", flush=True)

    return total


def load_prices(cur, product_map, store_map, test=False):
    chunks = pd.read_csv(
        DATA_DIR / "sell_prices.csv",
        dtype={"sell_price": "string"},
        chunksize=PRICE_CHUNK_SIZE,
        nrows=20_000 if test else None
    )

    total = 0

    for chunk in chunks:
        chunk["product_id"] = chunk["item_id"].map(product_map)
        chunk["store_id"] = chunk["store_id"].map(store_map)

        if chunk[["product_id", "store_id"]].isna().any().any():
            raise ValueError("Unmapped product or store.")

        prices = pd.to_numeric(chunk["sell_price"], errors="raise")

        if prices.isna().any() or not (
            (prices > 0) & (prices < float("inf"))
        ).all():
            raise ValueError("Invalid selling price.")

        chunk = chunk.rename(columns={"wm_yr_wk": "week_id"})

        bulk_copy(
            cur,
            chunk,
            "weekly_prices",
            ["product_id", "store_id", "week_id", "sell_price"]
        )

        total += len(chunk)
        print(f"Price records processed: {total:,}", flush=True)

    return total


def load_facts(test=False):
    with closing(get_connection()) as conn:
        try:
            with conn.cursor() as cur:
                # Prevent accidental duplicate ingestion
                cur.execute("""
                    SELECT EXISTS (SELECT 1 FROM daily_sales)
                        OR EXISTS (SELECT 1 FROM weekly_prices)
                """)

                if cur.fetchone()[0]:
                    raise RuntimeError("Fact tables must be empty.")

                # Retrieve surrogate ID mappings
                cur.execute("SELECT item_code, product_id FROM products")
                product_map = dict(cur.fetchall())

                cur.execute("SELECT store_code, store_id FROM stores")
                store_map = dict(cur.fetchall())

                cur.execute("SELECT day_code, calendar_date FROM calendar_days")
                day_map = dict(cur.fetchall())

                if not product_map or not store_map or not day_map:
                    raise RuntimeError("Dimension tables are not populated.")

                sales_count = load_sales(
                    cur, product_map, store_map, day_map, test
                )

                price_count = load_prices(
                    cur, product_map, store_map, test
                )

                if test:
                    conn.rollback()
                    print("Test successful. Changes rolled back.")
                else:
                    if sales_count != 59_181_090:
                        raise ValueError("Unexpected sales record count.")

                    if price_count != 6_841_121:
                        raise ValueError("Unexpected price record count.")

                    conn.commit()
                    print("Fact ingestion successful.")

        except Exception:
            conn.rollback()
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    load_facts(test=args.test)
