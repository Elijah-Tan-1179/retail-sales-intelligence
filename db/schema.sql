
BEGIN;

CREATE TABLE products (
    product_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_code TEXT NOT NULL UNIQUE,
    department_code TEXT NOT NULL,
    category_code TEXT NOT NULL
);

CREATE TABLE stores (
    store_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    store_code TEXT NOT NULL UNIQUE,
    state_code TEXT NOT NULL
);

CREATE TABLE retail_weeks (
    week_id INTEGER PRIMARY KEY
);

CREATE TABLE calendar_days (
    calendar_date DATE PRIMARY KEY,
    day_code TEXT NOT NULL UNIQUE,
    week_id INTEGER NOT NULL REFERENCES retail_weeks(week_id),
    event_name_1 TEXT,
    event_type_1 TEXT,
    event_name_2 TEXT,
    event_type_2 TEXT,
    snap_ca BOOLEAN NOT NULL,
    snap_tx BOOLEAN NOT NULL,
    snap_wi BOOLEAN NOT NULL
);

CREATE TABLE daily_sales (
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    store_id INTEGER NOT NULL REFERENCES stores(store_id),
    sales_date DATE NOT NULL REFERENCES calendar_days(calendar_date),
    units_sold INTEGER NOT NULL CHECK (units_sold >= 0),

    PRIMARY KEY (product_id, sales_date, store_id)
);

CREATE TABLE weekly_prices (
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    store_id INTEGER NOT NULL REFERENCES stores(store_id),
    week_id INTEGER NOT NULL REFERENCES retail_weeks(week_id),
    sell_price NUMERIC NOT NULL CHECK (sell_price > 0),

    PRIMARY KEY (product_id, store_id, week_id)
);

COMMIT;
