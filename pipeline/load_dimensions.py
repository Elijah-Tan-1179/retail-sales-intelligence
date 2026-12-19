from contextlib import closing

import pandas as pd
from psycopg2.extras import execute_values

from db_connection import get_connection, DATA_DIR


def load_dimensions():
    # Extract product and store metadata
    sales = pd.read_csv(
        DATA_DIR / "sales_train_evaluation.csv",
        usecols=[
            "item_id", "dept_id", "cat_id",
            "store_id", "state_id"
        ]
    )

    products = sales[
        ["item_id", "dept_id", "cat_id"]
    ].drop_duplicates()

    stores = sales[
        ["store_id", "state_id"]
    ].drop_duplicates()

    # Validate metadata consistency
    if sales.isna().any().any():
        raise ValueError("Missing product or store metadata.")

    if products["item_id"].duplicated().any():
        raise ValueError("Inconsistent product metadata.")

    if stores["store_id"].duplicated().any():
        raise ValueError("Inconsistent store metadata.")

    # Extract calendar data
    calendar_columns = [
        "date", "d", "wm_yr_wk",
        "event_name_1", "event_type_1",
        "event_name_2", "event_type_2",
        "snap_CA", "snap_TX", "snap_WI"
    ]

    calendar = pd.read_csv(
        DATA_DIR / "calendar.csv"
    )[calendar_columns]

    calendar["date"] = pd.to_datetime(
        calendar["date"], errors="raise"
    ).dt.date

    required_columns = ["date", "d", "wm_yr_wk"]

    if calendar[required_columns].isna().any().any():
        raise ValueError("Missing calendar identifiers.")

    if calendar["date"].duplicated().any() or calendar["d"].duplicated().any():
        raise ValueError("Duplicate calendar identifiers.")

    weeks = [
        (int(week),)
        for week in calendar["wm_yr_wk"].unique()
    ]

    # Convert SNAP indicators to booleans
    snap_columns = ["snap_CA", "snap_TX", "snap_WI"]

    if not calendar[snap_columns].isin([0, 1]).all().all():
        raise ValueError("Invalid SNAP indicators.")

    calendar[snap_columns] = calendar[snap_columns].astype(bool)

    # Convert pandas missing values to SQL-compatible NULLs
    calendar = calendar.astype(object).where(
        calendar.notna(), None
    )

    # Load dimensions within one transaction
    with closing(get_connection()) as conn:
        with conn, conn.cursor() as cur:

            execute_values(cur, """
                INSERT INTO products
                    (item_code, department_code, category_code)
                VALUES %s
                ON CONFLICT (item_code) DO UPDATE SET
                    department_code = EXCLUDED.department_code,
                    category_code = EXCLUDED.category_code
            """, list(products.itertuples(index=False, name=None)))

            execute_values(cur, """
                INSERT INTO stores
                    (store_code, state_code)
                VALUES %s
                ON CONFLICT (store_code) DO UPDATE SET
                    state_code = EXCLUDED.state_code
            """, list(stores.itertuples(index=False, name=None)))

            execute_values(cur, """
                INSERT INTO retail_weeks (week_id)
                VALUES %s
                ON CONFLICT (week_id) DO NOTHING
            """, weeks)

            execute_values(cur, """
                INSERT INTO calendar_days (
                    calendar_date, day_code, week_id,
                    event_name_1, event_type_1,
                    event_name_2, event_type_2,
                    snap_ca, snap_tx, snap_wi
                )
                VALUES %s
                ON CONFLICT (calendar_date) DO UPDATE SET
                    day_code = EXCLUDED.day_code,
                    week_id = EXCLUDED.week_id,
                    event_name_1 = EXCLUDED.event_name_1,
                    event_type_1 = EXCLUDED.event_type_1,
                    event_name_2 = EXCLUDED.event_name_2,
                    event_type_2 = EXCLUDED.event_type_2,
                    snap_ca = EXCLUDED.snap_ca,
                    snap_tx = EXCLUDED.snap_tx,
                    snap_wi = EXCLUDED.snap_wi
            """, list(calendar.itertuples(index=False, name=None)))

    print(f"Products processed: {len(products)}")
    print(f"Stores processed: {len(stores)}")
    print(f"Weeks processed: {len(weeks)}")
    print(f"Calendar days processed: {len(calendar)}")
    print("Dimension ingestion successful.")


if __name__ == "__main__":
    load_dimensions()
