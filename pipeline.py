"""D3: reusable pipeline. Point RAW_FILE at a new export and run: python pipeline.py"""
import pandas as pd

RAW_FILE = "orders_raw.csv"
STORES_FILE = "dark_stores.csv"
PROMISE_MINUTES = 10


def clean(raw, stores):
    """Drop exact duplicates and test records, then take city and cluster from the store list."""
    real = raw.drop_duplicates()
    real = real[real["customer_id"] != "test_01"]
    return real.drop(columns="city").merge(stores, on="store_id", how="left", validate="many_to_one")


def check(raw, clean):
    """Print the reconciliation and stop if the rows do not add up."""
    duplicates = int(raw.duplicated().sum())
    tests = int((raw.drop_duplicates()["customer_id"] == "test_01").sum())
    cancelled = int((clean["status"] == "cancelled").sum())
    delivered = int((clean["status"] == "delivered").sum())
    print("Reconciliation")
    for label, value in [
        ("Raw rows", len(raw)),
        ("Exact duplicate rows removed", duplicates),
        ("Test records removed", tests),
        ("Rows after cleaning", len(clean)),
        ("Cancelled", cancelled),
        ("Delivered", delivered),
    ]:
        print(f"  {label:<30}{value:>8,}")
    if len(raw) - duplicates - tests != len(clean) or cancelled + delivered != len(clean):
        raise ValueError("Reconciliation failed: rows do not add up")
    if clean[["city", "cluster"]].isna().any().any():
        raise ValueError("Reconciliation failed: an order has an unknown store_id")


def summarize(clean):
    """Print overall compliance, compliance by city and the worst cluster."""
    delivered = clean[clean["status"] == "delivered"]
    on_time = delivered["delivery_minutes"] <= PROMISE_MINUTES
    by_cluster = on_time.groupby(delivered["cluster"]).mean()
    print("SLA compliance (delivered orders, <= 10 minutes)")
    print(f"  {'Overall':<30}{on_time.mean():>8.2%}")
    for city, rate in on_time.groupby(delivered["city"]).mean().items():
        print(f"  {city:<30}{rate:>8.2%}")
    print(f"Worst cluster: {by_cluster.idxmin()} ({by_cluster.min():.2%})")


if __name__ == "__main__":
    raw_orders = pd.read_csv(RAW_FILE)
    clean_orders = clean(raw_orders, pd.read_csv(STORES_FILE))
    check(raw_orders, clean_orders)
    summarize(clean_orders)
