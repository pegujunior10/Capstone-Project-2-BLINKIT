"""Runs every query in sql/ and the pandas work for A1 to E3. Run after clean.py: python analysis.py"""
import math
import sqlite3
from pathlib import Path

import pandas as pd

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)

raw = pd.read_csv("orders_raw.csv")
clean = pd.read_csv("orders_clean.csv")
con = sqlite3.connect(":memory:")
clean.to_sql("orders_clean", con, index=False)

orders = clean[clean["status"] == "delivered"].copy()
orders["late"] = orders["delivery_minutes"] > 10
timestamps = pd.to_datetime(orders["order_ts"])
orders["week"] = (timestamps.dt.normalize() - pd.Timestamp("2026-11-02")).dt.days // 7 + 1
orders["day_part"] = pd.cut(
    timestamps.dt.hour,
    bins=[6, 10, 14, 18, 21, 23],
    labels=["Morning", "Midday", "Afternoon", "Evening", "Night"],
).astype(str)
overall_late_rate = orders["late"].mean()


def show(title, table):
    print(f"\n== {title} ==")
    print(table if isinstance(table, str) else table.to_string(index=False))


def run_sql(name):
    return pd.read_sql(Path("sql", name).read_text(encoding="utf-8"), con)


def segment_table(keys):
    """Orders, late orders, compliance and excess late orders for each segment."""
    table = orders.groupby(keys)["late"].agg(orders="size", late_orders="sum").reset_index()
    table["compliance_pct"] = (100 * (1 - table["late_orders"] / table["orders"])).round(2)
    table["excess_late"] = (table["late_orders"] - table["orders"] * overall_late_rate).round(1)
    return table.sort_values("excess_late", ascending=False)


def gap_ci(label, segment, comparison):
    """Gap in mean minutes with a 95% confidence interval (sample standard deviations)."""
    a, b = segment["delivery_minutes"], comparison["delivery_minutes"]
    gap = a.mean() - b.mean()
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    low, high = gap - 1.96 * se, gap + 1.96 * se
    return {
        "comparison": label, "n1": len(a), "n2": len(b),
        "mean1": round(a.mean(), 3), "mean2": round(b.mean(), 3),
        "gap": round(gap, 3), "se": round(se, 4), "ci_low": round(low, 3), "ci_high": round(high, 3),
        "includes_zero": "yes" if low <= 0 <= high else "no",
    }


# A1: effect of skipping each cleaning step
def compliance(frame):
    delivered = frame[frame["status"] == "delivered"]
    return round(100 * (delivered["delivery_minutes"] <= 10).mean(), 3)


no_tests = raw[raw["customer_id"] != "test_01"]
show("A1 effect of skipping a step", pd.DataFrame(
    [
        ("All steps done", len(clean), compliance(clean)),
        ("Duplicates kept", len(no_tests), compliance(no_tests)),
        ("Test records kept", len(raw.drop_duplicates()), compliance(raw.drop_duplicates())),
    ], columns=["version", "rows", "compliance_pct"]))
raw_cities = raw[raw["status"] == "delivered"].groupby("city").size().reset_index(name="delivered_rows")
raw_cities["city"] = raw_cities["city"].map(repr)
show("A1 delivered rows per raw city spelling", raw_cities)

# A2: the boundary
minutes = orders["delivery_minutes"]
show("A2 boundary", pd.DataFrame(
    [
        ("delivery_minutes <= 10", int((minutes <= 10).sum()), round(100 * (minutes <= 10).mean(), 2)),
        ("delivery_minutes < 10", int((minutes < 10).sum()), round(100 * (minutes < 10).mean(), 2)),
        ("exactly 10.0", int((minutes == 10).sum()), round(100 * (minutes == 10).mean(), 2)),
    ], columns=["rule", "orders", "pct_of_delivered"]))

# A3: SQL baseline, then the same figures in pandas
overall_sql, city_sql = run_sql("a3_overall.sql"), run_sql("a3_by_city.sql")
show("A3 SQL overall", overall_sql)
show("A3 SQL by city", city_sql)
show("A3 SQL by week", run_sql("a3_by_week.sql"))
city_week = (100 * (1 - orders.pivot_table(index="city", columns="week", values="late"))).round(2)
city_week["change"] = (city_week[4] - city_week[1]).round(2)
show("A3 compliance_pct by city and week", city_week.to_string())
agreement = pd.DataFrame({
    "scope": ["Overall", *city_sql["city"]],
    "sql_pct": [overall_sql["compliance_pct"][0], *city_sql["compliance_pct"]],
    "pandas_pct": [round(100 * (1 - overall_late_rate), 2),
                   *(100 * (1 - orders.groupby("city")["late"].mean())).round(2)],
})
agreement["agree"] = (agreement["sql_pct"] - agreement["pandas_pct"]).abs() < 0.005
show("A3 SQL against pandas", agreement)

# B1 and B2: SQL segments
show("B1 SQL day-parts", run_sql("b1_day_part.sql"))
show("B2 SQL clusters", run_sql("b2_cluster_rank.sql"))
mumbai = orders[orders["city"] == "Mumbai"].groupby("cluster")["late"].agg(["size", "mean"]).sort_values("mean")
best, worst = mumbai.iloc[0], mumbai.iloc[-1]
gap = 100 * (worst["mean"] - best["mean"])
half_width = 196 * math.sqrt(sum(r["mean"] * (1 - r["mean"]) / r["size"] for r in (best, worst)))
show("B2 Mumbai worst minus best late rate",
     f"{mumbai.index[-1]} minus {mumbai.index[0]}: {gap:.2f} points, "
     f"95% CI {gap - half_width:.2f} to {gap + half_width:.2f}")

# B3: categories, then the two weakest split by city and by Evening
by_category = segment_table("category").sort_values("compliance_pct")
show("B3 categories", by_category)
orders["period"] = orders["day_part"].where(orders["day_part"] == "Evening", "Other hours")
for split in ["city", "period", ["city", "period"]]:
    pivot = orders.pivot_table(index="category", columns=split, values="late", aggfunc="mean")
    show(f"B3 compliance_pct by category and {split}", (100 * (1 - pivot)).round(2).loc[by_category["category"]].to_string())
mix = pd.crosstab(orders["category"], orders["period"], normalize="index").mul(100).round(2)
show("B3 share of each category's orders by period (pct)", mix.to_string())

# B4: excess late orders in three families
day_parts, clusters = segment_table("day_part"), segment_table("cluster")
city_categories = segment_table(["city", "category"])
show("B4 overall late rate", f"{100 * overall_late_rate:.3f}% ({int(orders['late'].sum())} late orders)")
show("B4 day-parts", day_parts)
show("B4 clusters", clusters)
show("B4 city x category", city_categories)

# B5: 95% confidence intervals
evening = orders["day_part"] == "Evening"
whitefield = orders["cluster"] == "Whitefield"
in_mumbai = orders["city"] == "Mumbai"
fruit = orders["category"] == "Fruits & Vegetables"
ice_cream = orders["category"] == "Ice Cream & Frozen"
grocery = orders["category"] == "Grocery & Staples"
show("B5 95% confidence intervals (minutes)", pd.DataFrame([
    gap_ci("Evening vs other day-parts", orders[evening], orders[~evening]),
    gap_ci("Whitefield vs other clusters", orders[whitefield], orders[~whitefield]),
    gap_ci("Mumbai F&V vs other Mumbai", orders[in_mumbai & fruit], orders[in_mumbai & ~fruit]),
    gap_ci("Ice Cream vs Grocery, all hours", orders[ice_cream], orders[grocery]),
    gap_ci("Ice Cream vs Grocery, not Evening", orders[ice_cream & ~evening], orders[grocery & ~evening]),
]))

# D2: proof for each error in the draft
draft_checks = [
    ("1 unique real orders", clean["order_id"].nunique()),
    ("2 Mumbai delivered, clean", int(in_mumbai.sum())),
    ("2 raw rows spelled exactly 'Mumbai', delivered", len(raw.query("city == 'Mumbai' and status == 'delivered'"))),
    ("3 satisfaction or rating columns", [c for c in raw.columns if "satis" in c or "rating" in c]),
    ("4 mean minutes", round(minutes.mean(), 2)),
    ("4 late orders", int(orders["late"].sum())),
    ("4 late pct", round(100 * overall_late_rate, 2)),
    ("5 fastest real delivery, minutes", minutes.min()),
    ("5 customers with a 1.0 minute delivery", raw.loc[raw["delivery_minutes"] == 1.0, "customer_id"].unique().tolist()),
]
weekly = 100 * (1 - orders.groupby("week")["late"].mean())
draft_checks += [
    ("6 week 1 to week 4 change, points", round(weekly[4] - weekly[1], 2)),
    ("6 week 1 to week 4 change, relative pct", round(100 * (weekly[4] / weekly[1] - 1), 2)),
    ("7 all columns", list(raw.columns)),
]
show("D2 checks", "\n".join(f"{name}: {value}" for name, value in draft_checks))
by_week = (100 * (1 - orders.pivot_table(index="cluster", columns="week", values="late"))).round(2)
by_week["change"] = (by_week[4] - by_week[1]).round(2)
show("D2 check 8: compliance_pct by cluster and week", by_week.to_string())
by_week = (100 * (1 - orders.pivot_table(index="day_part", columns="week", values="late"))).round(2)
by_week["change"] = (by_week[4] - by_week[1]).round(2)
show("D2 check 8: compliance_pct by day-part and week", by_week.to_string())

# E1: what fixing each pattern would be worth, and how far the patterns overlap
target_late = 0.10 * len(orders)
patterns = [("Evening", evening), ("Whitefield", whitefield), ("Mumbai Fruits & Vegetables", in_mumbai & fruit)]
show("E1 late orders to remove to reach 90%",
     f"{int(orders['late'].sum())} late, {target_late:.0f} allowed at 90%, gap {orders['late'].sum() - target_late:.0f}")
evening_late_allowed = target_late - orders.loc[~evening, "late"].sum()
show("E1 Evening compliance needed for 90% overall, other hours unchanged",
     f"{100 * (1 - evening_late_allowed / evening.sum()):.2f}%")
show("E1 mean distance_km",
     f"Whitefield {orders.loc[whitefield, 'distance_km'].mean():.2f}, "
     f"other clusters {orders.loc[~whitefield, 'distance_km'].mean():.2f}")
any_pattern = evening | whitefield | (in_mumbai & fruit)
show("E1 pattern coverage", pd.DataFrame(
    [(name, int(mask.sum()), int(orders.loc[mask, "late"].sum()),
      round(100 * orders.loc[mask, "late"].sum() / orders["late"].sum(), 1),
      round(100 * (1 - orders.loc[mask, "late"].mean()), 2))
     for name, mask in [*patterns, ("Any of the three", any_pattern), ("None of the three", ~any_pattern)]],
    columns=["orders_in", "orders", "late_orders", "share_of_late_pct", "compliance_pct"]))

# E3 (X3): Evening share against Evening compliance
show("E3 SQL Evening trend", run_sql("e3_evening_trend.sql"))
is_on_time = ~orders["late"]
share = evening.groupby(orders["week"]).mean()
evening_rate = is_on_time[evening].groupby(orders["week"]).mean()
other_rate = is_on_time[~evening].groupby(orders["week"]).mean()


def blended(share_week, evening_week, other_week):
    """Compliance (pct) if each ingredient is taken from the given week."""
    weight = share[share_week]
    return 100 * (weight * evening_rate[evening_week] + (1 - weight) * other_rate[other_week])


start = blended(1, 1, 1)
changes = [
    ("Only the Evening share moves", blended(4, 1, 1) - start),
    ("Only Evening compliance moves", blended(1, 4, 1) - start),
    ("Only compliance in other hours moves", blended(1, 1, 4) - start),
]
total = blended(4, 4, 4) - start
changes += [("Left over (moves acting together)", total - sum(c for _, c in changes)), ("Total change", total)]
show("E3 change one thing at a time, week 1 to week 4 (points)",
     pd.DataFrame(changes, columns=["scenario", "change"]).round(2))
