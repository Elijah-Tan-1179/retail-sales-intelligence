from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# 1. Load datasets
sales = pd.read_csv(DATA_DIR / "sales_train_evaluation.csv")
prices = pd.read_csv(DATA_DIR / "sell_prices.csv")
calendar = pd.read_csv(DATA_DIR / "calendar.csv")

# 2. General dataset profiling
datasets = {
    "Sales": sales,
    "Prices": prices,
    "Calendar": calendar
}

for name, df in datasets.items():
    print(f"\n===== {name} =====")
    print("Shape:", df.shape)
    print("Columns:", df.columns.tolist()[:25])

    print("\nData types:")
    print(df.dtypes.value_counts())

    missing = df.isna().sum()
    print("\nMissing values:")
    print(missing[missing > 0])


# 3. Candidate primary key validation
print("\n===== Duplicate Keys =====")

print("Sales:",
      sales.duplicated(["item_id", "store_id"]).sum())

print("Prices:",
      prices.duplicated(
          ["item_id", "store_id", "wm_yr_wk"]
      ).sum())

print("Calendar:",
      calendar.duplicated(["d"]).sum())


# 4. Sales and price validation
print("\n===== Data Quality =====")

day_columns = [
    col for col in sales.columns if col.startswith("d_")
]

print("Number of sales days:", len(day_columns))
print("Number of products:", sales["item_id"].nunique())
print("Number of stores:", sales["store_id"].nunique())

print("Negative sales values:",
      (sales[day_columns] < 0).sum().sum())

print("Non-positive prices:",
      (prices["sell_price"] <= 0).sum())

print("Calendar date range:",
      calendar["date"].min(), "to", calendar["date"].max())


# 5. Cross-dataset relationships
print("\n===== Relationships =====")

print("Sales days missing from calendar:",
      len(set(day_columns) - set(calendar["d"])))

print("Price weeks missing from calendar:",
      len(set(prices["wm_yr_wk"]) - set(calendar["wm_yr_wk"])))

sales_pairs = set(zip(sales["item_id"], sales["store_id"]))
price_pairs = set(zip(prices["item_id"], prices["store_id"]))

print("Sales product-store pairs missing from prices:",
      len(sales_pairs - price_pairs))

print("Price product-store pairs missing from sales:",
      len(price_pairs - sales_pairs))
