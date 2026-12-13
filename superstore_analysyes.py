"""
Superstore Sales Dashboard
--------------------------
Cleans the Superstore dataset, calculates KPIs, builds a dashboard image
and writes data-driven insights.

Usage:
    python superstore_analysis.py                      # uses data/Sample - Superstore.csv
    python superstore_analysis.py path/to/file.csv     # custom path (.csv or .xlsx)

Outputs:
    images/dashboard.png    - dashboard with KPIs and 6 charts
    insights.md             - key findings generated from the data
    data/cleaned_superstore.csv
"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import pandas as pd

DATA_PATH = sys.argv[1] if len(sys.argv) > 1 else "data/Sample - Superstore.csv"
IMG_DIR = "images"
BLUE, GREEN, RED, GREY = "#1f77b4", "#2ca02c", "#d62728", "#555555"


# ---------------------------------------------------------------- 1. LOAD
def load_data(path):
    if not os.path.exists(path):
        sys.exit(f"File not found: {path}\nDownload the Superstore dataset from Kaggle "
                 f"and place it in the data/ folder.")
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    return pd.read_csv(path, encoding="latin-1")


# ---------------------------------------------------------------- 2. CLEAN
def clean_data(df):
    df.columns = (df.columns.str.strip().str.lower()
                  .str.replace(r"[\s\-]+", "_", regex=True))
    df = df.drop_duplicates()
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df = df.dropna(subset=["order_date", "sales", "profit"])
    for col in ["sales", "profit", "discount", "quantity"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["sales", "profit"])
    df["year"] = df["order_date"].dt.year
    df["month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    return df


# ---------------------------------------------------------------- 3. KPIs
def calc_kpis(df):
    total_sales = df["sales"].sum()
    total_profit = df["profit"].sum()
    orders = df["order_id"].nunique()
    return {
        "Total Sales": total_sales,
        "Total Profit": total_profit,
        "Profit Margin %": total_profit / total_sales * 100,
        "Orders": orders,
        "Avg Order Value": total_sales / orders,
    }


def fmt_kpi(name, value):
    if name == "Profit Margin %":
        return f"{value:.1f}%"
    if name == "Orders":
        return f"{value:,.0f}"
    return f"${value:,.0f}"


# ---------------------------------------------------------------- 4. ANALYSIS
def analyse(df):
    r = {}
    r["region"] = df.groupby("region")[["sales", "profit"]].sum().sort_values("profit")
    r["category"] = df.groupby("category")[["sales", "profit"]].sum()
    r["segment"] = df.groupby("segment")["profit"].sum()
    r["monthly"] = df.groupby("month")["sales"].sum()
    r["yearly"] = df.groupby("year")[["sales", "profit"]].sum()

    sub = df.groupby("sub_category")["profit"].sum().sort_values()
    r["sub_category"] = sub

    buckets = pd.cut(df["discount"], [-0.001, 0, 0.1, 0.2, 0.3, 0.5, 1.0],
                     labels=["0%", "1-10%", "11-20%", "21-30%", "31-50%", ">50%"])
    g = df.groupby(buckets, observed=True)[["profit", "sales"]].sum()
    r["discount_margin"] = g["profit"] / g["sales"] * 100
    return r


# ---------------------------------------------------------------- 5. DASHBOARD
def build_dashboard(kpis, r, out_path):
    fig = plt.figure(figsize=(18, 11), facecolor="white")
    gs = GridSpec(3, 3, figure=fig, height_ratios=[0.45, 1, 1],
                  hspace=0.45, wspace=0.3, top=0.93, bottom=0.06,
                  left=0.06, right=0.97)

    fig.suptitle("Superstore Sales Dashboard", fontsize=24, fontweight="bold", y=0.985)

    # KPI row
    ax = fig.add_subplot(gs[0, :])
    ax.axis("off")
    n = len(kpis)
    for i, (name, val) in enumerate(kpis.items()):
        x = (i + 0.5) / n
        ax.text(x, 0.62, fmt_kpi(name, val), ha="center", va="center",
                fontsize=26, fontweight="bold", color=BLUE)
        ax.text(x, 0.15, name, ha="center", va="center", fontsize=13, color=GREY)

    # 1. Profit by region
    ax = fig.add_subplot(gs[1, 0])
    reg = r["region"]["profit"]
    ax.barh(reg.index, reg.values, color=[GREEN if v >= 0 else RED for v in reg.values])
    ax.set_title("Profit by Region", fontweight="bold")
    ax.set_xlabel("Profit ($)")

    # 2. Sales & profit by category
    ax = fig.add_subplot(gs[1, 1])
    cat = r["category"]
    x = range(len(cat))
    ax.bar([i - 0.2 for i in x], cat["sales"], width=0.4, label="Sales", color=BLUE)
    ax.bar([i + 0.2 for i in x], cat["profit"], width=0.4, label="Profit", color=GREEN)
    ax.set_xticks(list(x))
    ax.set_xticklabels(cat.index)
    ax.set_title("Sales vs Profit by Category", fontweight="bold")
    ax.legend()

    # 3. Profit by segment
    ax = fig.add_subplot(gs[1, 2])
    seg = r["segment"]
    ax.bar(seg.index, seg.values, color=BLUE)
    ax.set_title("Profit by Customer Segment", fontweight="bold")
    ax.set_ylabel("Profit ($)")

    # 4. Monthly sales trend
    ax = fig.add_subplot(gs[2, 0])
    ax.plot(r["monthly"].index, r["monthly"].values, color=BLUE, linewidth=2)
    ax.fill_between(r["monthly"].index, r["monthly"].values, alpha=0.15, color=BLUE)
    ax.set_title("Monthly Sales Trend", fontweight="bold")
    ax.tick_params(axis="x", rotation=30)

    # 5. Margin by discount level
    ax = fig.add_subplot(gs[2, 1])
    dm = r["discount_margin"]
    ax.bar(dm.index.astype(str), dm.values, color=[GREEN if v >= 0 else RED for v in dm.values])
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Profit Margin % by Discount Level", fontweight="bold")
    ax.set_ylabel("Margin %")

    # 6. Best and worst sub-categories
    ax = fig.add_subplot(gs[2, 2])
    sub = r["sub_category"]
    pick = pd.concat([sub.head(4), sub.tail(4)])
    ax.barh(pick.index, pick.values, color=[GREEN if v >= 0 else RED for v in pick.values])
    ax.set_title("Top 4 / Bottom 4 Sub-Categories by Profit", fontweight="bold")
    ax.set_xlabel("Profit ($)")

    for a in fig.axes[1:]:
        a.spines[["top", "right"]].set_visible(False)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- 6. INSIGHTS
def write_insights(kpis, r, path):
    reg = r["region"]["profit"]
    sub = r["sub_category"]
    dm = r["discount_margin"]
    yearly = r["yearly"]["sales"]
    cat = r["category"].assign(margin=lambda d: d["profit"] / d["sales"] * 100)

    lines = [
        "# Key Insights\n",
        f"- Overall, the business made **${kpis['Total Sales']:,.0f}** in sales and "
        f"**${kpis['Total Profit']:,.0f}** in profit, a **{kpis['Profit Margin %']:.1f}%** margin.",
        f"- **{reg.idxmax()}** is the most profitable region (${reg.max():,.0f}); "
        f"**{reg.idxmin()}** is the weakest (${reg.min():,.0f}).",
        f"- **{cat['margin'].idxmax()}** has the best margin ({cat['margin'].max():.1f}%) and "
        f"**{cat['margin'].idxmin()}** the lowest ({cat['margin'].min():.1f}%).",
    ]
    losers = sub[sub < 0]
    if len(losers):
        names = ", ".join(f"{k} (${v:,.0f})" for k, v in losers.items())
        lines.append(f"- Loss-making sub-categories: {names}.")
    else:
        lines.append(f"- Weakest sub-category by profit: **{sub.idxmin()}** (${sub.min():,.0f}).")
    if len(dm) > 1:
        lines.append(f"- Discounts hurt margin: orders with no discount earn **{dm.iloc[0]:.1f}%** "
                     f"margin versus **{dm.iloc[-1]:.1f}%** at the highest discount level ({dm.index[-1]}).")
    if len(yearly) > 1:
        growth = (yearly.iloc[-1] / yearly.iloc[-2] - 1) * 100
        lines.append(f"- Sales in {yearly.index[-1]} changed by **{growth:+.1f}%** versus {yearly.index[-2]}.")

    text = "\n".join(lines) + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return text


# ---------------------------------------------------------------- MAIN
def main():
    df = clean_data(load_data(DATA_PATH))
    os.makedirs("data", exist_ok=True)
    df.to_csv("data/cleaned_superstore.csv", index=False)

    kpis = calc_kpis(df)
    results = analyse(df)
    build_dashboard(kpis, results, os.path.join(IMG_DIR, "dashboard.png"))
    text = write_insights(kpis, results, "insights.md")

    print(f"Rows after cleaning: {len(df):,}")
    print("Dashboard saved to images/dashboard.png\n")
    print(text)


if __name__ == "__main__":
    main()
