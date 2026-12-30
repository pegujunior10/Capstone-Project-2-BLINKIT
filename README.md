# Quick-Commerce Delivery SLA Diagnostic

Where do late deliveries come from in Mumbai and Bengaluru? This project cleans four weeks of synthetic orders (2 to 29 November 2026), finds the three largest bottleneck patterns and turns them into a decision memo. The data is synthetic and none of the figures are Blinkit's.

**Answer in brief:** 84.26% of delivered orders arrive within 10 minutes, against a target of 90%. The largest pattern is the Evening (19:00 to 21:59), followed by the Whitefield cluster and Fruits & Vegetables in Mumbai. Ice Cream & Frozen looks weak but is not a bottleneck in its own right.

**How to run** (Python 3 with pandas; SQLite comes with Python):

```
python make_data.py
python clean.py
python pipeline.py
python analysis.py
```

The CSV files are not stored here because the scripts recreate them. `analysis.py` runs every file in `sql/` and prints every figure used below. "Points" always means percentage points.

---

# Part A: Clean Data and the Baseline

## A1. Clean the data

Output of `python clean.py`:

```
                        step  rows
                    Raw rows 20702
Exact duplicate rows removed   240
        Test records removed    30
         Rows after cleaning 20432
                   Cancelled   660
                   Delivered 19772
City spellings before: ['Bangalore', 'Bengaluru', 'Mumbai', 'Mumbai ', 'bengaluru', 'mumbai', 'test']
City spellings after:  ['Bengaluru', 'Mumbai']
```

All six counts match the brief's checkpoints.

| Step | What would go wrong if it were skipped |
|---|---|
| Remove exact duplicates | 240 orders would be counted twice, so every order count and late-order count would be too high, even though compliance barely moves (84.253% instead of 84.256%). |
| Remove test records | 30 fake deliveries of 1.0 minute would count as on time, lifting compliance to 84.279%, making the fastest delivery look like 1.0 minute and adding a city called "test". |
| Replace city from `dark_stores.csv` | Two cities would appear as six spellings, so a count for "Mumbai" would find only 3,380 of the city's delivered orders, and there would be no cluster column to analyse. |

```
== A1 effect of skipping a step ==
          version  rows  compliance_pct
   All steps done 20432          84.256
  Duplicates kept 20672          84.253
Test records kept 20462          84.279

== A1 delivered rows per raw city spelling ==
       city  delivered_rows
'Bangalore'            3379
'Bengaluru'            3283
   'Mumbai'            3380
  'Mumbai '            3320
'bengaluru'            3290
   'mumbai'            3352
     'test'              30
```

## A2. KPI card

| Field | Entry |
|---|---|
| Name | SLA Compliance |
| Definition | The share of delivered orders that reach the doorstep within 10 minutes of being placed |
| Question Answered | Are we keeping the 10-minute promise? |
| Formula | Delivered orders with `delivery_minutes <= 10` ÷ all delivered orders |
| Counted On | Delivered orders, after removing duplicates and test records; cancelled orders are excluded |
| Cut By | City, week, day-part, cluster, category |
| Target | 90% in every city |
| Starting Point | 84.26% overall for 2 to 29 November 2026 (Bengaluru 84.92%, Mumbai 83.60%) |
| Owner | Regional operations director |
| Source | `orders_clean.csv`, built by `clean.py` from `orders_raw.csv` and `dark_stores.csv` |

```
== A2 boundary ==
                  rule  orders  pct_of_delivered
delivery_minutes <= 10   16659             84.26
 delivery_minutes < 10   16486             83.38
          exactly 10.0     173              0.87
```

With `<= 10`, compliance is 84.26%. With `< 10`, it is 83.38%. Exactly 173 delivered orders sit at 10.0 minutes.

**I publish the `<= 10` version**, because the promise counts an order delivered in exactly 10 minutes as on time. One symbol matters because it moves 173 orders from kept promises to broken ones without any delivery changing, so two teams using different symbols would report different results from the same data.

## A3. Baseline in SQL

Queries: `sql/a3_overall.sql`, `sql/a3_by_city.sql`, `sql/a3_by_week.sql`.

```
== A3 SQL overall ==
 delivered  on_time  compliance_pct
     19772    16659           84.26

== A3 SQL by city ==
     city  delivered  on_time  compliance_pct
Bengaluru       9825     8343           84.92
   Mumbai       9947     8316           83.60

== A3 SQL by week ==
 week  delivered  on_time  compliance_pct
    1       4936     4270           86.51
    2       4960     4242           85.52
    3       4935     4132           83.73
    4       4941     4015           81.26

== A3 compliance_pct by city and week ==
week           1      2      3      4  change
city
Bengaluru  86.83  86.24  84.66  81.86   -4.97
Mumbai     86.18  84.82  82.79  80.68   -5.50

== A3 SQL against pandas ==
    scope  sql_pct  pandas_pct  agree
  Overall    84.26       84.26   True
Bengaluru    84.92       84.92   True
   Mumbai    83.60       83.60   True
```

SQL and pandas agree overall and for both cities. Both cities are below 90%, and both fell from week 1 to week 4: Bengaluru by 4.97 points and Mumbai by 5.50 points. The director's concern is supported by the data.

## A4. Stakeholders

| | Lower interest | Higher interest |
|---|---|---|
| **Higher influence** | **Keep satisfied:** Finance. Action: send a short monthly summary and involve them before any spending request. | **Manage closely:** Regional operations director, City operations heads. Action: review findings together every week and agree decisions. |
| **Lower influence** | **Monitor:** Data team. Action: agree definitions once, then contact them when data or refresh problems appear. | **Keep informed:** Dark-store managers. Action: share each store's results in plain language and ask for feedback from the floor. |

| Ask | Need | Build |
|---|---|---|
| "Find out where the late orders come from in Mumbai and Bengaluru." | Know which times, clusters and products to fix first, and which apparent problems to ignore | A ranked list of the top 3 bottlenecks, a one-page memo and a regional dashboard with a City filter |

**Need sentence:** The regional operations director needs to review the largest sources of late orders every week so that effort goes first to the fixes that recover the most on-time deliveries.

---

# Part B: Segment and Diagnose

All figures use cleaned, delivered orders. A late order has `delivery_minutes > 10`.

## B1. By time of day (SQL)

Query: `sql/b1_day_part.sql`.

```
== B1 SQL day-parts ==
 day_part  orders  late_orders  compliance_pct
  Morning    3509          274           92.19
   Midday    3253          240           92.62
Afternoon    3739          268           92.83
  Evening    7387         2197           70.26
    Night    1884          134           92.89
```

Evening compliance is 70.26%, while the other four day-parts all sit between 92.19% and 92.89%, above the 90% target.

## B2. By dark-store cluster (SQL)

Query: `sql/b2_cluster_rank.sql`. Rank 1 is the worst late rate in the city.

```
== B2 SQL clusters ==
     city      cluster  orders  late_orders  compliance_pct  worst_rank
Bengaluru   Whitefield    2478          633           74.46           1
Bengaluru  Koramangala    2473          289           88.31           2
Bengaluru  Indiranagar    2399          276           88.50           3
Bengaluru   HSR Layout    2475          284           88.53           4
   Mumbai  Lower Parel    2534          420           83.43           1
   Mumbai Andheri West    2466          404           83.62           2
   Mumbai        Powai    2460          402           83.66           3
   Mumbai       Bandra    2487          405           83.72           4

== B2 Mumbai worst minus best late rate ==
Lower Parel minus Bandra: 0.29 points, 95% CI -1.76 to 2.34
```

Whitefield stands apart at 74.46%, while the other three Bengaluru clusters are at 88.31% or higher; the Mumbai ranks are not meaningful, because the worst and best Mumbai clusters differ by only 0.29 points and the 95% interval for that gap (-1.76 to 2.34) includes zero.

## B3. By category (pandas)

```
== B3 categories ==
                 category  orders  late_orders  compliance_pct  excess_late
      Fruits & Vegetables    3874          772           80.07        162.1
       Ice Cream & Frozen    2387          404           83.07         28.2
Personal Care & Household    1877          285           84.82        -10.5
        Grocery & Staples    5429          784           85.56        -70.8
           Dairy & Bakery    2912          409           85.95        -49.5
       Snacks & Beverages    3293          459           86.06        -59.5

== B3 compliance_pct by category and city ==
city                       Bengaluru  Mumbai
category
Fruits & Vegetables            85.99   74.34
Ice Cream & Frozen             81.89   84.23
Personal Care & Household      84.94   84.69
Grocery & Staples              85.06   86.06
Dairy & Bakery                 84.49   87.41
Snacks & Beverages             85.96   86.17

== B3 compliance_pct by category and period ==
period                     Evening  Other hours
category
Fruits & Vegetables          61.35        88.77
Ice Cream & Frozen           72.34        93.67
Personal Care & Household    70.56        93.49
Grocery & Staples            71.68        93.58
Dairy & Bakery               73.25        93.49
Snacks & Beverages           72.10        93.96

== B3 compliance_pct by category and ['city', 'period'] ==
city                      Bengaluru              Mumbai
period                      Evening Other hours Evening Other hours
category
Fruits & Vegetables           69.93       93.23   53.38       84.37
Ice Cream & Frozen            71.11       92.55   73.54       94.75
Personal Care & Household     72.98       92.29   68.09       94.68
Grocery & Staples             72.72       92.02   70.68       95.15
Dairy & Bakery                72.61       91.62   73.89       95.33
Snacks & Beverages            72.65       93.74   71.53       94.18

== B3 share of each category's orders by period (pct) ==
period                     Evening  Other hours
category
Dairy & Bakery               37.23        62.77
Fruits & Vegetables          31.72        68.28
Grocery & Staples            36.62        63.38
Ice Cream & Frozen           49.69        50.31
Personal Care & Household    37.83        62.17
Snacks & Beverages           36.14        63.86
```

The Fruits & Vegetables weakness (80.07%) survives in Mumbai, where it is the weakest category at 74.34% and stays the weakest both in the Evening (53.38%) and in other hours (84.37%), but it does not survive in Bengaluru, where the category's 85.99% is the highest of the six. The Ice Cream & Frozen weakness (83.07%) does not survive the Evening split, because the category is in line with the others in the Evening (72.34%) and in other hours (93.67%), and only looks weak because 49.69% of its orders fall in the Evening, against 36.62% for Grocery & Staples.

## B4. Top 3 bottleneck patterns

Excess late orders = late orders in the segment − orders in the segment × overall late rate.

```
== B4 overall late rate ==
15.744% (3113 late orders)

== B4 day-parts ==
 day_part  orders  late_orders  compliance_pct  excess_late
  Evening    7387         2197           70.26       1034.0
    Night    1884          134           92.89       -162.6
   Midday    3253          240           92.62       -272.2
  Morning    3509          274           92.19       -278.5
Afternoon    3739          268           92.83       -320.7

== B4 clusters ==
     cluster  orders  late_orders  compliance_pct  excess_late
  Whitefield    2478          633           74.46        242.9
 Lower Parel    2534          420           83.43         21.0
Andheri West    2466          404           83.62         15.7
       Powai    2460          402           83.66         14.7
      Bandra    2487          405           83.72         13.4
 Koramangala    2473          289           88.31       -100.4
 Indiranagar    2399          276           88.50       -101.7
  HSR Layout    2475          284           88.53       -105.7

== B4 city x category ==
     city                  category  orders  late_orders  compliance_pct  excess_late
   Mumbai       Fruits & Vegetables    1968          505           74.34        195.1
Bengaluru        Ice Cream & Frozen    1176          213           81.89         27.8
   Mumbai        Ice Cream & Frozen    1211          191           84.23          0.3
Bengaluru            Dairy & Bakery    1451          225           84.49         -3.5
   Mumbai Personal Care & Household     934          143           84.69         -4.1
Bengaluru Personal Care & Household     943          142           84.94         -6.5
Bengaluru         Grocery & Staples    2704          404           85.06        -21.7
Bengaluru        Snacks & Beverages    1645          231           85.96        -28.0
   Mumbai        Snacks & Beverages    1648          228           86.17        -31.5
Bengaluru       Fruits & Vegetables    1906          267           85.99        -33.1
   Mumbai            Dairy & Bakery    1461          184           87.41        -46.0
   Mumbai         Grocery & Staples    2725          380           86.06        -49.0
```

| Rank | Segment | Orders | Compliance | Excess late orders | Pattern | Why (Hypothesis) |
|---|---|---|---|---|---|---|
| 1 | Evening, 19:00 to 21:59 | 7,387 | 70.26% | 1,034.0 | Nearly three in ten Evening orders arrive late, in both cities. | **Hypothesis:** orders arrive faster than stores can pick and dispatch them. |
| 2 | Whitefield cluster | 2,478 | 74.46% | 242.9 | One order in four from Whitefield arrives late, far more than from any other cluster. | **Hypothesis:** its deliveries travel further, on average 1.65 km against 0.92 km elsewhere. |
| 3 | Mumbai, Fruits & Vegetables | 1,968 | 74.34% | 195.1 | Fruit and vegetable orders miss the promise far more often in Mumbai than any other category does. | **Hypothesis:** weighing or quality checks add preparation time in the Mumbai stores. |

The three patterns overlap (an Evening order from Whitefield counts in two), so their excess late orders must not be added together.

## B5. Evidence check

```
== B5 95% confidence intervals (minutes) ==
                       comparison   n1    n2  mean1  mean2    gap     se  ci_low  ci_high includes_zero
       Evening vs other day-parts 7387 12385  8.981  6.904  2.077 0.0388   2.001    2.153            no
     Whitefield vs other clusters 2478 17294  8.853  7.512  1.342 0.0553   1.233    1.450            no
       Mumbai F&V vs other Mumbai 1968  7979  8.757  7.431  1.326 0.0638   1.201    1.451            no
  Ice Cream vs Grocery, all hours 2387  5429  7.773  7.543  0.230 0.0670   0.098    0.361            no
Ice Cream vs Grocery, not Evening 1201  3441  6.672  6.782 -0.110 0.0687  -0.245    0.024           yes
```

| Comparison | Gap (minutes) | 95% CI | Includes zero? |
|---|---|---|---|
| Evening vs all other day-parts | 2.077 | 2.001 to 2.153 | No |
| Whitefield vs all other clusters | 1.342 | 1.233 to 1.450 | No |
| Mumbai Fruits & Vegetables vs other Mumbai categories | 1.326 | 1.201 to 1.451 | No |
| Ice Cream & Frozen vs Grocery & Staples, all hours | 0.230 | 0.098 to 0.361 | No |
| Ice Cream & Frozen vs Grocery & Staples, outside Evening | -0.110 | -0.245 to 0.024 | Yes |

All three bottleneck patterns are slower than their comparison group by a gap that chance alone is unlikely to explain. Ice Cream & Frozen is slower than Grocery & Staples across all hours, but outside the Evening the interval includes zero, so no real difference is shown. **Ice Cream & Frozen is not a bottleneck in its own right:** it looks slow because a larger share of its orders is placed in the Evening.

---

# Part C: Dashboard Specification

The full specification is in the file `dashboard_spec.md`.

## C1. Five worksheets

One table row per worksheet, with shelves, colours, filters and values: compliance against target, by week, by day-part, by cluster and by category.

## C2. Interactivity

A City filter on all worksheets, a Top N Clusters parameter (integer, current value 5, range 3 to 8) ranked by excess late orders, and one mark, one point and one area annotation with their exact text.

## C3. Layout and refresh

Placement order on a 1200 × 768 canvas with the reason for it, and a daily refresh at 06:00 with the cost reason for not using real time.

---

# Part D: AI-Assisted Analysis with Verification

## D1. First-read prompt

**Task:** Give me a first read of the attached file, orders_raw.csv.

**Context:** One row per order record. Text columns: order_id, customer_id, store_id, city, category, status. Timestamp: order_ts. Whole numbers: items, order_value_inr (INR). Decimals: distance_km, delivery_minutes. Status is "delivered" or "cancelled"; cancelled orders have a blank delivery_minutes. A delivered order is on time when delivery_minutes <= 10.

**Constraints:** Use only the listed columns. Compute everything with code. List assumptions instead of guessing. If a number cannot be computed, say so. Do not state causes. Report problems; do not fix them silently.

**Format:**
1. Rows, columns, date range.
2. Column profile: type, blanks, distinct values, minimum, maximum.
3. Quality issues, with row counts: duplicates, test records, inconsistent spellings.
4. Three headline numbers, each with the code used.
5. Questions for the data owner.

## D2. Audit of the draft

`raw` is `orders_raw.csv`; `clean` is `orders_clean.csv`; `orders` is the delivered rows of `clean`, with `late`, `week` and `day_part` added in `analysis.py`.

| # | Quoted claim | Correct statement or figure | Proof (pandas) | Error type |
|---|---|---|---|---|
| 1 | "The file holds 20,702 orders" | 20,702 is the number of raw rows. After removing 240 duplicates and 30 test records there are 20,432 orders. | `len(raw), clean['order_id'].nunique()` | Uncleaned data: rows counted as orders |
| 2 | "Mumbai delivered 3,380 orders." | Mumbai delivered 9,947 orders. 3,380 is only the raw rows spelled exactly "Mumbai". | `(raw.query("city == 'Mumbai' and status == 'delivered'").shape[0], orders['city'].eq('Mumbai').sum())` | Inconsistent labels: spelling variants missed |
| 3 | "Average customer satisfaction is 4.2 out of 5 across all clusters." | This cannot be computed: the file has no satisfaction or rating column. | `[c for c in raw.columns if 'satis' in c or 'rating' in c]` | Invented figure |
| 4 | "The average delivery takes 7.7 minutes, so the 10-minute promise is met for almost every order." | The average is right (7.68), but the conclusion is not: 3,113 delivered orders (15.74%) were late. | `orders['delivery_minutes'].mean().round(2), orders['late'].sum(), round(100 * orders['late'].mean(), 2)` | Misleading average |
| 5 | "The fastest delivery took 1.0 minute, a new record." | The fastest real delivery took 2.6 minutes. Every 1.0 minute row belongs to customer test_01, and there is no earlier data to call anything a record. | `raw.loc[raw['delivery_minutes'] == 1.0, 'customer_id'].unique().tolist(), orders['delivery_minutes'].min()` | Test data treated as real |
| 6 | "Compliance fell from 86.5% in week 1 to 81.3% in week 4, a 12-point drop." | The two percentages are right, but the drop is 5.25 points (6.07% in relative terms). | `(100 * (1 - orders.groupby('week')['late'].mean())).round(2).to_dict(), round(100 * (orders.query('week == 1')['late'].mean() - orders.query('week == 4')['late'].mean()), 2)` | Arithmetic error |
| 7 | "Late deliveries are caused by a shortage of riders." | Cause unknown. The file has no rider or staffing column, so this can only be a hypothesis. | `[c for c in raw.columns if 'rider' in c or 'staff' in c]` | Unsupported cause |
| 8 | "Delays are skyrocketing everywhere, so the worst cluster should be closed." | The fall is in the Evening only (75.81% to 64.91%); compliance in the other day-parts changed by between -0.85 and 2.02 points. Whitefield, the worst cluster, fell least of all eight (-3.30 points). Nothing here supports closing it. | `(100 * (1 - orders.pivot_table(index='day_part', columns='week', values='late'))).round(2)[[1, 4]]` | Exaggeration and unsupported recommendation |

Output of the proof lines, run exactly as shown in the table:

```
1: 20702, 20432
2: 3380, 9947
3: []
4: 7.68, 3113, 15.74
5: ['test_01'], 2.6
6: {1: 86.51, 2: 85.52, 3: 83.73, 4: 81.26}, -5.25
7: []
8:
week           1      4
day_part
Afternoon  92.92  92.07
Evening    75.81  64.91
Midday     92.15  92.28
Morning    92.49  92.65
Night      91.03  93.05
```

Supporting output from `analysis.py`:

```
== D2 checks ==
1 unique real orders: 20432
2 Mumbai delivered, clean: 9947
2 raw rows spelled exactly 'Mumbai', delivered: 3380
3 satisfaction or rating columns: []
4 mean minutes: 7.68
4 late orders: 3113
4 late pct: 15.74
5 fastest real delivery, minutes: 2.6
5 customers with a 1.0 minute delivery: ['test_01']
6 week 1 to week 4 change, points: -5.25
6 week 1 to week 4 change, relative pct: -6.07
7 all columns: ['order_id', 'customer_id', 'store_id', 'city', 'order_ts', 'category', 'items', 'order_value_inr', 'distance_km', 'delivery_minutes', 'status']

== D2 check 8: compliance_pct by cluster and week ==
week              1      2      3      4  change
cluster
Andheri West  87.73  86.12  80.06  80.54   -7.19
Bandra        85.01  84.80  85.45  79.68   -5.33
HSR Layout    91.71  90.79  87.56  84.01   -7.70
Indiranagar   89.30  88.98  89.73  85.84   -3.46
Koramangala   90.50  89.66  88.79  84.35   -6.15
Lower Parel   86.52  83.78  81.82  81.65   -4.87
Powai         85.49  84.59  83.99  80.80   -4.69
Whitefield    76.50  75.83  72.05  73.20   -3.30

== D2 check 8: compliance_pct by day-part and week ==
week           1      2      3      4  change
day_part
Afternoon  92.92  93.63  92.65  92.07   -0.85
Evening    75.81  72.17  69.03  64.91  -10.90
Midday     92.15  92.86  93.17  92.28    0.13
Morning    92.49  92.38  91.27  92.65    0.16
Night      91.03  93.42  94.36  93.05    2.02
```

## D3. Reusable pipeline

`pipeline.py` contains `clean(raw, stores)`, `check(raw, clean)` and `summarize(clean)`. The raw file name is set in one line, `RAW_FILE = "orders_raw.csv"`. Output of `python pipeline.py`:

```
Reconciliation
  Raw rows                        20,702
  Exact duplicate rows removed       240
  Test records removed                30
  Rows after cleaning             20,432
  Cancelled                          660
  Delivered                       19,772
SLA compliance (delivered orders, <= 10 minutes)
  Overall                         84.26%
  Bengaluru                       84.92%
  Mumbai                          83.60%
Worst cluster: Whitefield (74.46%)
```

This reproduces the A1 reconciliation and the A3 overall and by-city figures. `check` stops the run with an error if the rows do not add up or an order has an unknown store.

---

# Part E: Decision, Explainer, Extension and Quality

## E1. Decision memo

**To:** Regional Operations Director
**Subject:** Where our late deliveries come from

### Decision Required

Approve an Evening recovery plan as the first priority, with two smaller, targeted reviews: Whitefield, and Fruits & Vegetables in Mumbai.

### What We Found

From 2 to 29 November 2026, 84.26% of delivered orders arrived within 10 minutes, against the 90% target. Both cities miss it: Bengaluru is at 84.92% and Mumbai at 83.60%. Compliance fell from 86.51% in week 1 to 81.26% in week 4.

The fall is an Evening problem (19:00 to 21:59). Evening compliance dropped from 75.81% to 64.91% between weeks 1 and 4, while all other hours held steady (92.29% to 92.44%).

Ice Cream & Frozen is not a bottleneck. It looks weak at 83.07%, against 84.26% overall, because about half of its orders are placed in the Evening.

### Evidence

| Pattern | Orders | Compliance (target 90%) | Excess late orders (vs overall late rate) | Slower by, minutes (95% CI) | Compared with |
|---|---|---|---|---|---|
| 1. Evening | 7,387 | 70.26% | 1,034.0 | 2.077 (2.001 to 2.153) | All other day-parts |
| 2. Whitefield | 2,478 | 74.46% | 242.9 | 1.342 (1.233 to 1.450) | All other clusters |
| 3. Mumbai Fruits & Vegetables | 1,968 | 74.34% | 195.1 | 1.326 (1.201 to 1.451) | Other Mumbai categories |

### Recommendation

1. **Pilot** extra Evening picking and dispatch capacity in one store per city. Owner: city operations heads. Due: 29 January 2027.
2. **Review** Whitefield's delivery area and distances. Owner: Bengaluru operations head. Due: 22 January 2027.
3. **Time** each preparation step for Fruits & Vegetables in Mumbai stores. Owner: Mumbai operations head. Due: 22 January 2027.

### Next Steps

- **Add** picking, dispatch and staffing times to the order data. Owner: data team. Due: 15 January 2027.
- **Decide** on a wider Evening rollout from the pilot results. Owner: regional operations director. Due: 5 February 2027.

If other hours stay as they are, Evening compliance must reach 85.63% for the region to reach 90%.

### Limitations

- Cause unknown for all three patterns: the data has no rider, weather or staffing columns.
- The patterns overlap, so their excess late orders cannot be added together.
- Four weeks of synthetic data cannot show seasonal effects.
- Mumbai's clusters perform alike, so ranking them would mislead.

Output behind the memo's figures:

```
== E1 late orders to remove to reach 90% ==
3113 late, 1977 allowed at 90%, gap 1136

== E1 Evening compliance needed for 90% overall, other hours unchanged ==
85.63%

== E1 mean distance_km ==
Whitefield 1.65, other clusters 0.92

== E1 pattern coverage ==
                 orders_in  orders  late_orders  share_of_late_pct  compliance_pct
                   Evening    7387         2197               70.6           70.26
                Whitefield    2478          633               20.3           74.46
Mumbai Fruits & Vegetables    1968          505               16.2           74.34
          Any of the three   10248         2627               84.4           74.37
         None of the three    9524          486               15.6           94.90
```

## E2. Explainer for a dark-store manager

**What "84% compliance" means.** Out of every 100 orders we delivered, about 84 reached the customer within 10 minutes. The other 16 were late. Our target is 90 out of 100.

**Why a good average is not enough.** Our average delivery takes 7.68 minutes, which sounds safe. But an average blends quick and slow orders. Two deliveries of 4 and 11 minutes average 7.5, yet one customer still waited too long. We promise 10 minutes to each customer, not to the average customer, so we count how many orders kept the promise.

**What a 95% interval tells you.** Our figures come from four weeks of orders, and another four weeks would give slightly different ones. An interval shows the range the true figure plausibly sits in. Evening orders took about 2 minutes longer than other orders, with an interval of 2.001 to 2.153 minutes. The whole range is above zero, so the Evening delay is very unlikely to be luck. If a range includes zero, there may be no real difference, so do not act on that number alone.

## E3. Extension: X3, trend

Query: `sql/e3_evening_trend.sql`. The second table starts from week 1 and moves one ingredient at a time to its week 4 value.

```
== E3 SQL Evening trend ==
 week  delivered  evening_orders  evening_share_pct  evening_compliance_pct  other_compliance_pct  compliance_pct
    1       4936            1732              35.09                   75.81                 92.29           86.51
    2       4960            1786              36.01                   72.17                 93.04           85.52
    3       4935            1863              37.75                   69.03                 92.64           83.73
    4       4941            2006              40.60                   64.91                 92.44           81.26

== E3 change one thing at a time, week 1 to week 4 (points) ==
                            scenario  change
        Only the Evening share moves   -0.91
       Only Evening compliance moves   -3.83
Only compliance in other hours moves    0.09
   Left over (moves acting together)   -0.61
                        Total change   -5.25
```

**Conclusion: both, but mainly falling Evening compliance.** From week 1 to week 4, the Evening share of orders rose from 35.09% to 40.60% and Evening compliance fell from 75.81% to 64.91%. Outside the Evening, compliance did not fall (92.29% to 92.44%). Of the total change of -5.25 points, falling Evening compliance alone accounts for -3.83 and the rising Evening share alone for -0.91. A further -0.61 comes from the two happening together, and other hours contribute 0.09. The data shows where the fall happens; its cause is unknown.

## E4. AI-use log

Claude Code was used for this project. It wrote the code and SQL, ran them, and drafted the dashboard specification and written answers from the brief. Every reported figure comes from script output, not from the AI's own estimate. TO COMPLETE: one or two sentences in your own words on how you reviewed the work.

| Tool | Task | Prompt summary | What it got wrong | What was changed |
|---|---|---|---|---|
| Claude Code (Claude Opus 5.6) | Set up the project and copy `make_data.py` | Pasted the full project brief | Its first attempt to copy the script failed, because it matched two pieces of text | The match was narrowed to the brief's script; the output then matched every checkpoint |
| Claude Code (Claude Opus 5.6) | Write `clean.py`, `pipeline.py`, `analysis.py` and `sql/` | "Follow all the instructions carefully" | The first E3 breakdown used rounded percentages and gave a total change that was off by 0.01 points | It was rewritten to use unrounded rates and now gives -5.25, matching the weekly table |
| Claude Code (Claude Opus 5.6) | Draft `dashboard_spec.md` and the README answers | Same request | TO COMPLETE: errors you found | TO COMPLETE: edits you made |

**Validation note**

- **Sources:** the project brief and the two files written by `make_data.py`. No outside data.
- **AI Usage:** code, queries, dashboard specification and first drafts of the written answers, as listed above.
- **Manual Checks:** TO COMPLETE: the checks you did yourself, for example recounting one cluster in a spreadsheet.
- **Automated checks:** row counts compared with the brief's checkpoints, SQL compared with pandas in A3, and the scripts run in order from an empty folder.
- **Changes Made:** the E3 correction above. TO COMPLETE: your own edits.
- **Analysis Limits:** synthetic data, four weeks only, and no rider, weather or staffing columns, so every cause is a hypothesis.

## E5. Engineering and documentation quality

| File | Purpose |
|---|---|
| `make_data.py` | Supplied script, unchanged; writes the two raw CSV files |
| `clean.py` | A1 cleaning and reconciliation; writes `orders_clean.csv` |
| `pipeline.py` | D3 reusable functions |
| `analysis.py` | Runs every SQL file and all pandas work for Parts A, B, D and E |
| `sql/` | Six queries, each opening with the question it answers |
| `dashboard_spec.md` | Part C |

Run order from a clean checkout: `make_data.py`, `clean.py`, `pipeline.py`, `analysis.py`. No edits, accounts or keys are needed.
