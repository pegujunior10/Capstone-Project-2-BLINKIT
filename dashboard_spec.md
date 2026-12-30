# Dashboard Specification: Regional Delivery SLA

Audience: regional operations director and city operations heads. Tool: Tableau. Source: `orders_clean.csv`, delivered orders only, 2 to 29 November 2026. Every value below comes from the SQL and pandas output pasted in `README.md`.

Calculated fields used by the worksheets:

| Field | Definition |
|---|---|
| On Time | `IF [delivery_minutes] <= 10 THEN 1 ELSE 0 END` |
| Late | `1 - [On Time]` |
| Compliance | `SUM([On Time]) / COUNT([order_id])` |
| Overall Late Rate | `{FIXED : SUM([Late]) / COUNT([order_id])}` |
| Excess Late Orders | `SUM([Late]) - COUNT([order_id]) * MIN([Overall Late Rate])` |
| Meets Target | `[Compliance] >= 0.90` |

`status = 'delivered'` is a data source filter, so cancelled orders never enter a figure. Overall Late Rate is FIXED so that choosing one city does not change the benchmark.

## C1. Five worksheets

| # | Worksheet | Question answered | Chart type | Columns shelf | Rows shelf | Marks (colour) | Filters | Values shown |
|---|---|---|---|---|---|---|---|---|
| 1 | Compliance vs target | Are we keeping the 10-minute promise? | Big number (text) | None | None | Text: Compliance, with "Target 90%" beneath; red below 90%, green at or above | City | 84.26% (red), target 90% |
| 2 | Compliance by week | Is compliance falling? | Line with a 90% reference line | Week (1 to 4) | Compliance | One neutral blue line; grey target line | City | Week 1 86.51%, week 2 85.52%, week 3 83.73%, week 4 81.26% |
| 3 | Compliance by day-part | When do we miss the promise? | Vertical bars with a 90% reference line | Day-part, in time order | Compliance | Meets Target: green or red | City | Morning 92.19%, Midday 92.62%, Afternoon 92.83%, Evening 70.26% (red), Night 92.89% |
| 4 | Compliance by cluster | Where do we miss the promise? | Horizontal bars, sorted by Excess Late Orders, largest first, with a 90% reference line | Compliance | Cluster | Meets Target: green at or above 90%, red below | City, Top N | Whitefield 74.46%, Lower Parel 83.43%, Andheri West 83.62%, Powai 83.66%, Bandra 83.72%, Koramangala 88.31%, Indiranagar 88.50%, HSR Layout 88.53%. All eight are red |
| 5 | Compliance by category | Which products miss the promise? | Horizontal bars, lowest first, with a 90% reference line | Compliance | Category | Meets Target: green or red | City | Fruits & Vegetables 80.07%, Ice Cream & Frozen 83.07%, Personal Care & Household 84.82%, Grocery & Staples 85.56%, Dairy & Bakery 85.95%, Snacks & Beverages 86.06%. All six are red |

Each bar carries its value as a label, so colour is never the only signal. All eight clusters are red, so readers should use bar length and the labels to see that Whitefield stands apart.

## C2. Interactivity

**City filter.** Field: `city`. Control: single-value list with an "All" option, default "All". Scope: Apply to Worksheets > All Using This Data Source, so all five worksheets change together. Choosing Mumbai shows 83.60% in the big number; choosing Bengaluru shows 84.92%.

**Top-N parameter.**

| Setting | Value |
|---|---|
| Name | Top N Clusters |
| Data type | Integer |
| Current value | 5 |
| Range | Minimum 3, maximum 8, step 1 |
| Used by | Worksheet 4 only |
| Filter calculation | `RANK_UNIQUE([Excess Late Orders], 'desc') <= [Top N Clusters]`, computed along Cluster, keep True |

At the current value of 5 the chart shows Whitefield (242.9 excess late orders), Lower Parel (21.0), Andheri West (15.7), Powai (14.7) and Bandra (13.4). The rank is a table calculation, so it is worked out after the City filter. A single city has four clusters, so values above 4 then show all four.

**Annotations.** The texts describe the "All" cities view.

| Type | Placed on | Exact text | Values referred to |
|---|---|---|---|
| Mark | Worksheet 4, the Whitefield bar | "Whitefield: 74.46% on time, 242.9 excess late orders. The next cluster has 21.0." | Whitefield compliance 74.46% and excess 242.9; Lower Parel excess 21.0 |
| Point | Worksheet 3, on the 90% line above the Evening bar | "Target 90%. Evening is at 70.26%, the only day-part below target." | Target 90%; Evening 70.26% |
| Area | Worksheet 2, the band between the weekly line and the 90% line | "Below target in all four weeks: 86.51% in week 1, 81.26% in week 4." | Week 1 86.51%; week 4 81.26%; target 90% |

## C3. Layout and refresh

Canvas: fixed size, 1200 × 768 pixels. Components in placement order:

| Order | Component | Position (x, y) | Size (w × h) |
|---|---|---|---|
| 1 | Title: "Delivery SLA: share of orders delivered within 10 minutes" | 0, 0 | 1200 × 60 |
| 2 | City filter and Top N Clusters control | 0, 60 | 1200 × 48 |
| 3 | Worksheet 1: Compliance vs target | 0, 108 | 300 × 310 |
| 4 | Worksheet 2: Compliance by week | 300, 108 | 900 × 310 |
| 5 | Worksheet 3: Compliance by day-part | 0, 418 | 400 × 310 |
| 6 | Worksheet 4: Compliance by cluster | 400, 418 | 400 × 310 |
| 7 | Worksheet 5: Compliance by category | 800, 418 | 400 × 310 |
| 8 | Footer: source, period and last refresh time | 0, 728 | 1200 × 40 |

Reason for the order: a reader starts at the top left, so the page first says whether there is a problem, then whether it is getting worse, then when, where and in which products it happens.

**Refresh: once a day, at 06:00, before the first orders at 07:00.** The regional review acts on daily and weekly patterns, so minute-by-minute figures would not change any decision. Real-time refresh would need a streaming feed, an always-on database connection and someone to support it, and that cost buys nothing for this use.
