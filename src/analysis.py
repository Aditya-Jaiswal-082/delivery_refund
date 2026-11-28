"""Quick-commerce delivery & refund analysis.
Run from the project root:  python src/analysis.py
Reads data/raw, writes data/processed, reports/tables and reports/figures.
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import chi2_contingency

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/Ecommerce_Delivery_Analytics_New.csv"
OUT_DATA = ROOT / "data/processed/ecommerce_clean.csv"
TABLES = ROOT / "reports/tables"
FIGS = ROOT / "reports/figures"


def load_and_clean(path=RAW):
    df = pd.read_csv(path)
    df.columns = (df.columns.str.strip().str.lower()
                  .str.replace(r"[^a-z0-9]+", "_", regex=True).str.strip("_"))
    df = df.rename(columns={"delivery_time_minutes": "delivery_minutes",
                            "order_value_inr": "order_value",
                            "order_date_time": "order_time_raw"})
    for col in ["platform", "product_category", "customer_feedback",
                "delivery_delay", "refund_requested"]:
        df[col] = df[col].astype(str).str.strip()
    df["is_delayed"] = df["delivery_delay"].map({"Yes": True, "No": False})
    df["is_refund"] = df["refund_requested"].map({"Yes": True, "No": False})

    # validation
    assert df[["is_delayed", "is_refund"]].notna().all().all()
    assert df["order_id"].is_unique
    assert df["service_rating"].between(1, 5).all()
    assert (df["delivery_minutes"] > 0).all() and (df["order_value"] > 0).all()
    # inferred business rules (confirm with the data owner)
    assert (df["is_delayed"] == (df["delivery_minutes"] > 40)).all()
    assert (df["is_refund"] == (df["service_rating"] <= 2)).all()

    # order_time_raw looks like 'mm:ss.f' (no date/hour): not usable, so dropped
    return df.drop(columns=["order_time_raw"])


def summarise(df, by):
    return (df.groupby(by, observed=True)
              .agg(orders=("order_id", "count"), late_rate=("is_delayed", "mean"),
                   avg_rating=("service_rating", "mean"), refund_rate=("is_refund", "mean"),
                   avg_minutes=("delivery_minutes", "mean"), avg_order_value=("order_value", "mean")))


def main():
    for d in (OUT_DATA.parent, TABLES, FIGS):
        d.mkdir(parents=True, exist_ok=True)
    df = load_and_clean()
    df.to_csv(OUT_DATA, index=False)

    kpi = pd.Series({
        "orders": len(df), "total_value_inr": df.order_value.sum(),
        "late_rate": df.is_delayed.mean(), "avg_rating": df.service_rating.mean(),
        "refund_rate": df.is_refund.mean(),
        "refunded_value_inr": df.loc[df.is_refund, "order_value"].sum()})
    kpi["refunded_value_pct"] = kpi.refunded_value_inr / kpi.total_value_inr
    kpi.to_csv(TABLES / "kpis.csv", header=["value"])

    by_platform = summarise(df, "platform")
    by_category = summarise(df, "product_category")
    bands = pd.cut(df.delivery_minutes, [0, 20, 30, 40, 50, 200],
                   labels=["<=20", "21-30", "31-40", "41-50", "51+"])
    by_band = df.groupby(bands, observed=True).agg(
        orders=("order_id", "count"), avg_rating=("service_rating", "mean"),
        refund_rate=("is_refund", "mean"))
    drivers = (df[df.is_refund].groupby("customer_feedback")
               .agg(refund_orders=("order_id", "count"), refunded_value_inr=("order_value", "sum"))
               .sort_values("refund_orders", ascending=False))
    drivers["pct_of_refunds"] = drivers.refund_orders / drivers.refund_orders.sum()
    by_delay = df.groupby("is_delayed").agg(
        orders=("order_id", "count"), refund_rate=("is_refund", "mean"),
        avg_rating=("service_rating", "mean"))
    cust = df.groupby("customer_id").agg(orders=("order_id", "count"), refunds=("is_refund", "sum"))
    cust["refund_rate"] = cust.refunds / cust.orders
    cust = cust.sort_values(["refund_rate", "refunds"], ascending=False)

    for name, t in [("by_platform", by_platform), ("by_category", by_category),
                    ("by_delivery_band", by_band), ("refund_drivers", drivers),
                    ("delay_vs_outcomes", by_delay), ("customer_refunds", cust)]:
        t.to_csv(TABLES / f"{name}.csv")

    p_refund = chi2_contingency(pd.crosstab(df.is_delayed, df.is_refund))[1]
    p_rating = chi2_contingency(pd.crosstab(df.is_delayed, df.service_rating))[1]
    late = df[df.customer_feedback == "Very late delivery, not happy."]

    print(kpi.to_string()); print(); print(by_delay); print()
    print(f"chi-square p: delay vs refund={p_refund:.3f}, delay vs rating={p_rating:.3f}")
    print(drivers); print(by_platform.round(3).to_string()); print(by_category.round(3).to_string()); print(by_band.round(3))
    print(f"'very late' complaints: {len(late)}, on-time flagged: {(~late.is_delayed).mean():.1%}")
    print(f"customers={len(cust)}, refund_rate>=60%: {(cust.refund_rate>=.6).sum()}, >=3 refunds: {(cust.refunds>=3).sum()}")

    fig, ax = plt.subplots(figsize=(7, 4))
    by_band.refund_rate.plot.bar(ax=ax, ylim=(0, 1), color="#1F3864")
    ax.set_title("Refund rate by delivery-time band"); ax.set_ylabel("Refund rate"); ax.set_xlabel("Minutes")
    plt.xticks(rotation=0); plt.tight_layout(); fig.savefig(FIGS / "refund_rate_by_delivery_band.png", dpi=150); plt.close()

    fig, ax = plt.subplots(figsize=(8, 4))
    drivers.refund_orders.sort_values().plot.barh(ax=ax, color="#1F3864")
    ax.set_title("Refund requests by complaint type"); ax.set_xlabel("Refund requests"); ax.set_ylabel("")
    plt.tight_layout(); fig.savefig(FIGS / "refunds_by_complaint_type.png", dpi=150); plt.close()

    fig, ax = plt.subplots(figsize=(7, 4))
    by_platform.late_rate.plot.bar(ax=ax, ylim=(0, 0.3), color="#1F3864")
    ax.set_title("Late-delivery rate by platform"); ax.set_ylabel("Late rate"); ax.set_xlabel("")
    plt.xticks(rotation=0); plt.tight_layout(); fig.savefig(FIGS / "late_rate_by_platform.png", dpi=150); plt.close()


if __name__ == "__main__":
    main()
