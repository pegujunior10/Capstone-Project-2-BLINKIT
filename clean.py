"""A1: clean orders_raw.csv, write orders_clean.csv and print the reconciliation table."""
import pandas as pd

raw = pd.read_csv("orders_raw.csv")
stores = pd.read_csv("dark_stores.csv")

# Step 1: remove exact duplicate rows
deduped = raw.drop_duplicates()

# Step 2: remove the test records
real = deduped[deduped["customer_id"] != "test_01"]

# Step 3: replace the typed city with the reference city, and bring in the cluster.
# validate= stops the run if a store_id were repeated in dark_stores.csv.
clean = real.drop(columns="city").merge(stores, on="store_id", how="left", validate="many_to_one")
if clean[["city", "cluster"]].isna().any().any():
    raise ValueError("At least one order has a store_id that is missing from dark_stores.csv")

clean.to_csv("orders_clean.csv", index=False)

reconciliation = pd.DataFrame(
    [
        ("Raw rows", len(raw)),
        ("Exact duplicate rows removed", len(raw) - len(deduped)),
        ("Test records removed", len(deduped) - len(real)),
        ("Rows after cleaning", len(clean)),
        ("Cancelled", (clean["status"] == "cancelled").sum()),
        ("Delivered", (clean["status"] == "delivered").sum()),
    ],
    columns=["step", "rows"],
)
print(reconciliation.to_string(index=False))
print("City spellings before:", sorted(raw["city"].unique()))
print("City spellings after: ", sorted(clean["city"].unique()))
