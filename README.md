# Quick-Commerce Delivery & Refund Analysis

A business-analysis portfolio project: find out what drives refund requests in a quick-commerce delivery dataset, document requirements, analyse the data (Python, SQL, Excel) and recommend actions.

## 1. Business problem
About **45.8% of orders (INR 27.1M, 45.9% of order value)** end in a refund request. The business needs to know what drives refunds and where to act.

**Initial hypothesis:** late deliveries lower ratings and trigger refunds.
**Result:** *not supported* by this data (see section 5).

## 2. Objective and success metrics
Identify the service failures behind refund requests and define monitoring to reduce them.
KPIs: refund rate · refunded value % of order value · average service rating · late-delivery rate · complaint-type share.

## 3. Dataset
`data/raw/Ecommerce_Delivery_Analytics_New.csv` — 100,000 orders, 9,000 customers, 3 platforms (Blinkit, JioMart, Swiggy Instamart), 6 product categories.

| Column | Meaning |
|---|---|
| Order ID, Customer ID | Identifiers |
| Platform, Product Category | Segments |
| Order Date & Time | Corrupted (see section 4) |
| Delivery Time (Minutes) | Delivery duration |
| Order Value (INR) | Order value |
| Customer Feedback | Templated feedback text (13 distinct values) |
| Service Rating | 1–5 |
| Delivery Delay | Yes/No |
| Refund Requested | Yes/No |

## 4. Data cleaning and data quality
The data is already clean in the usual sense: **0 nulls, 0 duplicate rows, 0 duplicate Order IDs, no out-of-range values.**

Cleaning steps (`src/analysis.py`, `notebooks/`): standardise column names; strip whitespace; convert Yes/No flags to booleans; validate ranges and uniqueness; save `data/processed/ecommerce_clean.csv`.

Issues found:
1. **Order Date & Time is corrupted.** Values look like `19:29.5` (mm:ss.f) with only 60 distinct values. No date or hour exists, so time-trend and peak-hour analysis are impossible. The column is dropped rather than guessed.
2. **Flags are rule-derived.** Delay = delivery time > 40 min and Refund = rating ≤ 2 (both match 100%). These are inferences from the data, not confirmed business rules.
3. **Feedback text maps one-to-one to rating**, which looks templated/synthetic.
4. **"Very late delivery" complaints do not match the delay flag:** 86.2% of those 7,592 complaints are on orders flagged on-time.
5. **A 45.8% refund rate is unusually high.**

Treat the results as a demonstration of method; confirm definitions and data source before acting on them.

## 5. Key findings
| Finding | Evidence |
|---|---|
| Delay does not explain refunds or ratings | Refund rate 46.1% (delayed) vs 45.8% (on-time); avg rating 3.23 vs 3.24; chi-square p = 0.54 (refund), 0.89 (rating) |
| Refund rate is flat across delivery-time bands | 45.2%–46.2% from ≤20 min to 51+ min |
| Refunds are spread evenly across six complaint types | Wrong item 7,738 · Missing items 7,737 · Rude delivery person 7,643 · Very late 7,592 · Not fresh 7,580 · Horrible experience 7,529 |
| Platforms are near-identical | Refund rate 45.7%–45.9%; late rate 13.4%–13.8% |
| Categories are near-identical | Refund rate 45.2% (Snacks) – 46.7% (Grocery) |
| Many customers refund repeatedly | 1,771 customers have refund rate ≥ 60%; 7,950 of 9,000 have ≥ 3 refund requests |

## 6. Recommendations
1. Do not fund delivery-speed programmes on this data alone; first validate how delay and refunds are defined.
2. Prioritise order-accuracy controls (pick/pack verification): wrong and missing items together are 15,475 refunds (about INR 9.2M).
3. Review delivery-partner conduct (rude delivery is the third-largest driver).
4. Track refund rate and refunded value monthly by complaint type — this needs real order timestamps.
5. Review repeat-refund customers for abuse patterns versus genuine service failures.
6. Avoid platform- or category-specific interventions; the data shows no meaningful difference.

## 7. Requirements (user stories)
| ID | Story | Acceptance criteria |
|---|---|---|
| US-01 | As an Operations Manager, I need refund rate and value by platform to compare partners. | Per-platform refund rate and INR value shown; totals reconcile to the data. |
| US-02 | As a Support Lead, I need refunds by complaint type to prioritise fixes. | Each feedback type shows order count, refund rate and refunded INR. |
| US-03 | As an Operations Manager, I need late-delivery rate by platform and category. | Late rate shown with a documented, editable delay rule. |
| US-04 | As a Category Manager, I need refund rate and average order value by category. | Both metrics shown for all 6 categories. |
| US-05 | As a Support Lead, I need customers with repeated refunds. | Customer-level refund count and rate available (SQL query 8, `reports/tables/customer_refunds.csv`). |

Scope — in: delivery, rating, feedback and refund analysis; KPI reporting; recommendations. Out: pricing, marketing, delivery-partner payroll, individual-order root cause.
Stakeholders: Operations head (sponsor), Customer Support, Category managers, Platform managers, BI team.

## 8. Project structure
```
data/raw/            original dataset
data/processed/      cleaned dataset (generated)
notebooks/           Delivery_Refund_Analysis.ipynb (step-by-step analysis)
src/analysis.py      same analysis as a script; writes tables and charts
sql/                 8 analysis queries
excel/               workbook with dashboard, analysis, requirements, data quality
reports/tables/      output tables (CSV)
reports/figures/     charts (PNG)
```

## 9. How to run
```bash
pip install -r requirements.txt
python src/analysis.py                      # from the project root
# or open the notebook (run it from the notebooks/ folder):
cd notebooks && jupyter notebook Delivery_Refund_Analysis.ipynb
```
The SQL file creates an `orders` table and contains queries only; load the CSV into your database first. It was written to match the CSV columns but was not executed against a database.

## 10. Limitations
No usable timestamp; rule-derived flags; templated feedback; unusually high refund rate; no cost, margin or customer-segment data. Findings describe this dataset only.
