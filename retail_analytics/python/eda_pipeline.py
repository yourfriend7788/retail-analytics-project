"""
Phase 5 - Python Analytics (EDA)

Purpose:
Create exploratory data analysis outputs for the five SQL analytics sprints.

This script uses pandas for data preparation. It writes SVG charts directly so
the project can generate figures even when matplotlib or plotly is not
installed in the local Python environment.

Run from the project root:
    python3 outputs/python/phase_5_eda.py

If your system Python does not have pandas, use the Codex bundled Python shown
in the Phase 5 documentation.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
import math
import os

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("RETAIL_DATA_DIR", "/Users/fangry/Desktop/archive"))
FIGURE_DIR = PROJECT_ROOT / "outputs" / "figures" / "phase_5_eda"
DATA_OUT_DIR = PROJECT_ROOT / "outputs" / "data" / "phase_5_eda"


COLORS = [
    "#2F6F9F",
    "#D9822B",
    "#4F8A5B",
    "#7A5C99",
    "#B44B4B",
    "#2B8C8C",
    "#A17C2B",
    "#6B7280",
    "#4C78A8",
    "#F58518",
]


@dataclass
class ChartRecord:
    sprint: str
    chart_name: str
    file_name: str
    business_question: str
    interpretation_note: str
    statistical_follow_up: str


chart_records: list[ChartRecord] = []
metric_records: list[dict[str, object]] = []


STATISTICAL_FOLLOW_UPS = {
    "sprint1_revenue_trend.svg": "Trend and seasonality review; exclude partial months before executive reporting.",
    "sprint1_revenue_distribution.svg": "Skewness and outlier review; assess whether median AOV should be reported alongside mean AOV.",
    "sprint1_store_revenue_histogram.svg": "Store benchmarking and city-level ANOVA if store/city performance differences need formal testing.",
    "sprint2_pareto_curve.svg": "Revenue concentration analysis using cumulative contribution, concentration ratio, or Gini-style measures.",
    "sprint2_abc_chart.svg": "ABC class productivity review; compare SKU counts, revenue share, and long-tail contribution.",
    "sprint2_category_treemap.svg": "One-way ANOVA or non-parametric testing for category revenue differences if product-level assumptions are suitable.",
    "sprint2_product_revenue_boxplot.svg": "Distribution comparison across ABC classes; use non-parametric tests because product revenue is likely skewed.",
    "sprint2_revenue_quantity_scatter.svg": "Pearson or Spearman correlation between quantity sold and product revenue.",
    "sprint3_clv_distribution.svg": "Normality and skewness assessment; consider percentile-based segmentation for CLV.",
    "sprint3_customer_spend_by_city_boxplot.svg": "One-way ANOVA or Kruskal-Wallis test for customer spend differences by city.",
    "sprint3_customer_lifetime_histogram.svg": "Cohort or retention analysis if order dates support a longer customer lifecycle view.",
    "sprint4_shipment_status.svg": "Chi-square goodness-of-fit or store-level shipment status association testing.",
    "sprint4_category_return_rate.svg": "Chi-square test of independence between category and return outcome.",
    "sprint4_store_return_rate_histogram.svg": "Store-level return risk benchmarking; logistic regression if item, product, and store predictors are available.",
    "sprint5_promotion_vs_non_promotion_aov_boxplot.svg": "Independent samples t-test only after a valid non-promotion control group is available.",
    "sprint5_discount_bucket_aov.svg": "ANOVA or Kruskal-Wallis test for AOV differences across discount buckets.",
    "sprint5_promotion_return_rate.svg": "Chi-square test between promotion or discount bucket and return outcome; logistic regression for return likelihood.",
}


def fmt_number(value: float | int, decimals: int = 0) -> str:
    if pd.isna(value):
        return "NA"
    return f"{value:,.{decimals}f}"


def fmt_pct(value: float, decimals: int = 2) -> str:
    if pd.isna(value):
        return "NA"
    return f"{value * 100:.{decimals}f}%"


def ensure_dirs() -> None:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    DATA_OUT_DIR.mkdir(parents=True, exist_ok=True)


def add_metric(sprint: str, metric: str, value: object, note: str = "") -> None:
    metric_records.append(
        {
            "sprint": sprint,
            "metric": metric,
            "value": value,
            "note": note,
        }
    )


def add_chart(
    sprint: str,
    chart_name: str,
    file_name: str,
    business_question: str,
    interpretation_note: str,
) -> None:
    statistical_follow_up = STATISTICAL_FOLLOW_UPS.get(
        file_name,
        "Define the statistical follow-up once the business question and data grain are confirmed.",
    )
    chart_records.append(
        ChartRecord(
            sprint=sprint,
            chart_name=chart_name,
            file_name=file_name,
            business_question=business_question,
            interpretation_note=interpretation_note,
            statistical_follow_up=statistical_follow_up,
        )
    )


def svg_text(
    x: float,
    y: float,
    text: object,
    size: int = 14,
    fill: str = "#111827",
    anchor: str = "start",
    weight: str = "400",
    rotate: float | None = None,
) -> str:
    rotate_attr = f' transform="rotate({rotate:.1f} {x:.1f} {y:.1f})"' if rotate else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
        f'font-family="Arial, Helvetica, sans-serif" text-anchor="{anchor}" '
        f'font-weight="{weight}"{rotate_attr}>{escape(str(text))}</text>'
    )


def svg_wrap(title: str, subtitle: str, body: str, width: int = 1100, height: int = 650) -> str:
    header = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        svg_text(36, 42, title, size=24, weight="700"),
        svg_text(36, 68, subtitle, size=13, fill="#4B5563"),
    ]
    footer = [
        svg_text(36, height - 22, "Phase 5 Python EDA | Generated from CSV source data", size=11, fill="#6B7280"),
        "</svg>",
    ]
    return "\n".join(header + [body] + footer)


def save_svg(file_name: str, svg: str) -> Path:
    path = FIGURE_DIR / file_name
    path.write_text(svg, encoding="utf-8")
    return path


def nice_max(value: float) -> float:
    if value <= 0:
        return 1.0
    exponent = math.floor(math.log10(value))
    base = 10 ** exponent
    ratio = value / base
    if ratio <= 1:
        nice = 1
    elif ratio <= 2:
        nice = 2
    elif ratio <= 5:
        nice = 5
    else:
        nice = 10
    return nice * base


def draw_axes(x0: int, y0: int, w: int, h: int, max_y: float, y_label: str = "") -> str:
    parts = [
        f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" stroke="#D1D5DB"/>',
        f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" stroke="#D1D5DB"/>',
    ]
    for i in range(5):
        y = y0 + h - h * i / 4
        val = max_y * i / 4
        parts.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + w}" y2="{y:.1f}" stroke="#EEF2F7"/>')
        parts.append(svg_text(x0 - 8, y + 4, fmt_number(val, 0), size=11, fill="#6B7280", anchor="end"))
    if y_label:
        parts.append(svg_text(x0, y0 - 12, y_label, size=12, fill="#6B7280"))
    return "\n".join(parts)


def bar_chart(
    data: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    top_n: int | None = None,
    value_decimals: int = 0,
    color: str = "#2F6F9F",
    width: int = 1100,
    height: int = 650,
) -> None:
    if top_n:
        data = data.head(top_n).copy()
    data = data.copy()
    data[value_col] = pd.to_numeric(data[value_col], errors="coerce").fillna(0)
    x0, y0, w, h = 90, 105, width - 150, height - 210
    max_y = nice_max(float(data[value_col].max()))
    bar_gap = 8
    bar_w = max(6, (w - bar_gap * (len(data) - 1)) / max(len(data), 1))
    parts = [draw_axes(x0, y0, w, h, max_y)]
    for i, row in enumerate(data.itertuples(index=False)):
        label = str(getattr(row, label_col))
        value = float(getattr(row, value_col))
        bh = 0 if max_y == 0 else h * value / max_y
        x = x0 + i * (bar_w + bar_gap)
        y = y0 + h - bh
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{color}" rx="2"/>')
        parts.append(svg_text(x + bar_w / 2, y - 6, fmt_number(value, value_decimals), size=10, fill="#374151", anchor="middle"))
        if len(data) <= 12:
            parts.append(svg_text(x + bar_w / 2, y0 + h + 20, label, size=11, fill="#4B5563", anchor="middle", rotate=-25))
        else:
            parts.append(svg_text(x + bar_w / 2, y0 + h + 20, label, size=10, fill="#4B5563", anchor="middle", rotate=-65))
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def horizontal_bar_chart(
    data: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    top_n: int = 10,
    value_decimals: int = 0,
    color: str = "#2F6F9F",
    width: int = 1100,
    height: int = 650,
) -> None:
    data = data.head(top_n).copy()
    data[value_col] = pd.to_numeric(data[value_col], errors="coerce").fillna(0)
    x0, y0, w, h = 230, 105, width - 310, height - 165
    max_x = nice_max(float(data[value_col].max()))
    row_h = h / max(len(data), 1)
    parts = [
        f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" stroke="#D1D5DB"/>',
        f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" stroke="#D1D5DB"/>',
    ]
    for i, row in enumerate(data.itertuples(index=False)):
        label = str(getattr(row, label_col))
        value = float(getattr(row, value_col))
        bw = 0 if max_x == 0 else w * value / max_x
        y = y0 + i * row_h + row_h * 0.18
        parts.append(svg_text(x0 - 12, y + row_h * 0.42, label, size=12, fill="#374151", anchor="end"))
        parts.append(f'<rect x="{x0}" y="{y:.1f}" width="{bw:.1f}" height="{row_h * 0.58:.1f}" fill="{color}" rx="3"/>')
        parts.append(svg_text(x0 + bw + 8, y + row_h * 0.42, fmt_number(value, value_decimals), size=11, fill="#374151"))
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def histogram_chart(
    values: pd.Series,
    bins: int,
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    color: str = "#2F6F9F",
    width: int = 1100,
    height: int = 650,
) -> None:
    clean = pd.to_numeric(values, errors="coerce").dropna()
    counts, edges = np.histogram(clean, bins=bins)
    labels = [f"{edges[i] / 1000:.0f}k" if edges[-1] > 1000 else f"{edges[i]:.0f}" for i in range(len(edges) - 1)]
    df = pd.DataFrame({"bin": labels, "count": counts})
    bar_chart(
        df,
        "bin",
        "count",
        title,
        subtitle,
        file_name,
        sprint,
        business_question,
        interpretation_note,
        color=color,
        width=width,
        height=height,
    )


def multi_line_chart(
    data: pd.DataFrame,
    x_col: str,
    series: list[tuple[str, str, str]],
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    width: int = 1100,
    height: int = 650,
) -> None:
    x0, y0, w, h = 90, 105, width - 150, height - 195
    max_y = nice_max(max(float(data[col].max()) for col, _, _ in series))
    parts = [draw_axes(x0, y0, w, h, max_y)]
    n = len(data)
    for col, label, color in series:
        points = []
        for i, value in enumerate(data[col].astype(float)):
            x = x0 + (w * i / max(n - 1, 1))
            y = y0 + h - h * value / max_y
            points.append(f"{x:.1f},{y:.1f}")
        parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<rect x="{x0 + len(parts) * 8}" y="{height - 80}" width="14" height="14" fill="{color}"/>')
        parts.append(svg_text(x0 + len(parts) * 8 + 20, height - 68, label, size=12, fill="#374151"))
    step = max(1, n // 8)
    for i, label in enumerate(data[x_col].astype(str)):
        if i % step == 0 or i == n - 1:
            x = x0 + (w * i / max(n - 1, 1))
            parts.append(svg_text(x, y0 + h + 24, label, size=11, fill="#4B5563", anchor="middle", rotate=-35))
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def scatter_chart(
    data: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    x_label: str,
    y_label: str,
    color: str = "#2F6F9F",
    width: int = 1100,
    height: int = 650,
) -> None:
    plot = data[[x_col, y_col]].dropna().copy()
    x0, y0, w, h = 90, 105, width - 150, height - 185
    max_x = nice_max(float(plot[x_col].max()))
    max_y = nice_max(float(plot[y_col].max()))
    parts = [draw_axes(x0, y0, w, h, max_y, y_label=y_label)]
    parts.append(svg_text(x0 + w, y0 + h + 45, x_label, size=12, fill="#6B7280", anchor="end"))
    for row in plot.itertuples(index=False):
        x_val = float(getattr(row, x_col))
        y_val = float(getattr(row, y_col))
        x = x0 + w * x_val / max_x
        y = y0 + h - h * y_val / max_y
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="{color}" opacity="0.32"/>')
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def boxplot_chart(
    grouped_values: dict[str, pd.Series],
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    y_label: str,
    width: int = 1100,
    height: int = 650,
) -> None:
    stats = []
    for label, values in grouped_values.items():
        clean = pd.to_numeric(values, errors="coerce").dropna()
        if clean.empty:
            continue
        stats.append(
            {
                "label": label,
                "min": clean.quantile(0.05),
                "q1": clean.quantile(0.25),
                "median": clean.quantile(0.50),
                "q3": clean.quantile(0.75),
                "max": clean.quantile(0.95),
            }
        )
    x0, y0, w, h = 90, 105, width - 150, height - 190
    max_y = nice_max(max(item["max"] for item in stats) if stats else 1)
    parts = [draw_axes(x0, y0, w, h, max_y, y_label=y_label)]
    gap = w / max(len(stats), 1)
    for i, item in enumerate(stats):
        cx = x0 + gap * (i + 0.5)

        def sy(v: float) -> float:
            return y0 + h - h * v / max_y

        y_min, y_q1, y_med, y_q3, y_max = [sy(item[k]) for k in ["min", "q1", "median", "q3", "max"]]
        box_w = min(90, gap * 0.45)
        color = COLORS[i % len(COLORS)]
        parts.append(f'<line x1="{cx:.1f}" y1="{y_max:.1f}" x2="{cx:.1f}" y2="{y_min:.1f}" stroke="{color}" stroke-width="2"/>')
        parts.append(f'<rect x="{cx - box_w / 2:.1f}" y="{y_q3:.1f}" width="{box_w:.1f}" height="{max(1, y_q1 - y_q3):.1f}" fill="{color}" opacity="0.35" stroke="{color}"/>')
        parts.append(f'<line x1="{cx - box_w / 2:.1f}" y1="{y_med:.1f}" x2="{cx + box_w / 2:.1f}" y2="{y_med:.1f}" stroke="{color}" stroke-width="3"/>')
        parts.append(svg_text(cx, y0 + h + 24, item["label"], size=11, fill="#374151", anchor="middle", rotate=-25))
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def pareto_chart(
    ranked: pd.DataFrame,
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    width: int = 1100,
    height: int = 650,
) -> None:
    x0, y0, w, h = 90, 105, width - 150, height - 190
    parts = [
        draw_axes(x0, y0, w, h, 100, y_label="Cumulative revenue %"),
        svg_text(x0 + w, y0 + h + 45, "Cumulative product %", size=12, fill="#6B7280", anchor="end"),
    ]
    points = []
    for row in ranked.itertuples(index=False):
        x = x0 + w * float(row.cumulative_product_pct) / 100
        y = y0 + h - h * float(row.cumulative_revenue_pct) / 100
        points.append(f"{x:.1f},{y:.1f}")
    parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="#2F6F9F" stroke-width="3"/>')
    x20 = x0 + w * 0.20
    y80 = y0 + h - h * 0.80
    parts.append(f'<line x1="{x20:.1f}" y1="{y0}" x2="{x20:.1f}" y2="{y0 + h}" stroke="#D9822B" stroke-dasharray="6 6"/>')
    parts.append(f'<line x1="{x0}" y1="{y80:.1f}" x2="{x0 + w}" y2="{y80:.1f}" stroke="#D9822B" stroke-dasharray="6 6"/>')
    parts.append(svg_text(x20 + 8, y0 + 20, "20% products", size=12, fill="#D9822B"))
    parts.append(svg_text(x0 + 8, y80 - 8, "80% revenue", size=12, fill="#D9822B"))
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def treemap_layout(items: list[dict[str, object]], x: float, y: float, w: float, h: float, horizontal: bool = True) -> list[dict[str, object]]:
    if not items:
        return []
    if len(items) == 1:
        item = dict(items[0])
        item.update({"x": x, "y": y, "w": w, "h": h})
        return [item]
    total = sum(float(item["value"]) for item in items)
    half = total / 2
    running = 0.0
    split_idx = 1
    for i, item in enumerate(items):
        if running + float(item["value"]) <= half or i == 0:
            running += float(item["value"])
            split_idx = i + 1
        else:
            break
    first = items[:split_idx]
    second = items[split_idx:]
    first_total = sum(float(item["value"]) for item in first)
    if not second:
        return treemap_layout(first, x, y, w, h, not horizontal)
    if horizontal:
        w1 = w * first_total / total
        return treemap_layout(first, x, y, w1, h, not horizontal) + treemap_layout(second, x + w1, y, w - w1, h, not horizontal)
    h1 = h * first_total / total
    return treemap_layout(first, x, y, w, h1, not horizontal) + treemap_layout(second, x, y + h1, w, h - h1, not horizontal)


def treemap_chart(
    data: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    width: int = 1100,
    height: int = 650,
) -> None:
    top = data.sort_values(value_col, ascending=False).head(30)
    items = [{"label": str(r[label_col]), "value": float(r[value_col])} for _, r in top.iterrows()]
    rects = treemap_layout(items, 50, 105, width - 100, height - 165)
    parts = []
    total = sum(float(item["value"]) for item in items)
    for i, rect in enumerate(rects):
        color = COLORS[i % len(COLORS)]
        parts.append(
            f'<rect x="{rect["x"]:.1f}" y="{rect["y"]:.1f}" width="{rect["w"]:.1f}" height="{rect["h"]:.1f}" '
            f'fill="{color}" opacity="0.82" stroke="#ffffff" stroke-width="2"/>'
        )
        area = float(rect["w"]) * float(rect["h"])
        if area > 8000:
            label = f'{rect["label"]} ({float(rect["value"]) / total * 100:.1f}%)'
            parts.append(svg_text(float(rect["x"]) + 8, float(rect["y"]) + 22, label, size=12, fill="#ffffff", weight="700"))
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def note_chart(
    title: str,
    subtitle: str,
    file_name: str,
    sprint: str,
    business_question: str,
    interpretation_note: str,
    notes: list[str],
    width: int = 1100,
    height: int = 650,
) -> None:
    parts = [
        '<rect x="80" y="130" width="940" height="340" rx="8" fill="#F9FAFB" stroke="#D1D5DB"/>',
        svg_text(110, 175, "Data Support Note", size=22, weight="700"),
    ]
    y = 220
    for note in notes:
        parts.append(svg_text(120, y, f"- {note}", size=16, fill="#374151"))
        y += 34
    svg = svg_wrap(title, subtitle, "\n".join(parts), width=width, height=height)
    save_svg(file_name, svg)
    add_chart(sprint, title, file_name, business_question, interpretation_note)


def load_data() -> dict[str, pd.DataFrame]:
    required = [
        "categories",
        "customers",
        "stores",
        "suppliers",
        "promotions",
        "products",
        "orders",
        "order_items",
        "payments",
        "shipments",
        "returns",
    ]
    missing = [name for name in required if not (DATA_DIR / f"{name}.csv").exists()]
    if missing:
        raise FileNotFoundError(f"Missing CSV files in {DATA_DIR}: {missing}")
    data = {name: pd.read_csv(DATA_DIR / f"{name}.csv") for name in required}
    data["orders"]["order_date"] = pd.to_datetime(data["orders"]["order_date"])
    data["customers"]["signup_date"] = pd.to_datetime(data["customers"]["signup_date"])
    return data


def main() -> None:
    ensure_dirs()
    data = load_data()

    categories = data["categories"]
    customers = data["customers"]
    stores = data["stores"]
    suppliers = data["suppliers"]
    promotions = data["promotions"]
    products = data["products"]
    orders = data["orders"]
    order_items = data["order_items"].copy()
    payments = data["payments"]
    shipments = data["shipments"]
    returns = data["returns"]

    order_items["gross_revenue"] = order_items["qty"] * order_items["price"]

    order_revenue = orders.merge(payments[["order_id", "amount"]], on="order_id", how="left")
    order_revenue["order_month"] = order_revenue["order_date"].dt.to_period("M").astype(str)
    order_gross = order_items.groupby("order_id", as_index=False)["gross_revenue"].sum()
    order_revenue = order_revenue.merge(order_gross, on="order_id", how="left")
    order_revenue["gross_revenue"] = order_revenue["gross_revenue"].fillna(0)

    item_sales = (
        order_items.merge(products, on="product_id", how="left", suffixes=("", "_product"))
        .merge(categories, on="category_id", how="left")
        .merge(suppliers, on="supplier_id", how="left")
    )

    # Sprint 1 - Executive Sales EDA
    monthly = (
        order_revenue.groupby("order_month", as_index=False)
        .agg(payment_revenue=("amount", "sum"), gross_revenue=("gross_revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values("order_month")
    )
    store_revenue = (
        order_revenue.merge(stores, on="store_id", how="left")
        .groupby(["store_id", "city"], as_index=False)
        .agg(payment_revenue=("amount", "sum"), orders=("order_id", "nunique"))
    )

    add_metric("Sprint 1", "Payment Revenue", float(order_revenue["amount"].sum()), "Collected order-level revenue")
    add_metric("Sprint 1", "Gross Revenue", float(order_revenue["gross_revenue"].sum()), "Item-level gross revenue")
    add_metric("Sprint 1", "Total Orders", int(order_revenue["order_id"].nunique()), "")

    multi_line_chart(
        monthly,
        "order_month",
        [("payment_revenue", "Payment revenue", "#2F6F9F"), ("gross_revenue", "Gross revenue", "#D9822B")],
        "Sprint 1 - Revenue Trend",
        "Monthly payment revenue and gross item revenue",
        "sprint1_revenue_trend.svg",
        "Sprint 1 - Executive Sales",
        "How does revenue trend over time?",
        "Payment revenue and gross revenue should be monitored as separate executive KPIs because collected cash and item-level merchandise value measure different business outcomes.",
    )
    histogram_chart(
        order_revenue["amount"],
        30,
        "Sprint 1 - Order Revenue Distribution",
        "Distribution of order-level payment amount",
        "sprint1_revenue_distribution.svg",
        "Sprint 1 - Executive Sales",
        "How is order-level payment revenue distributed?",
        "Order revenue is not evenly distributed, so management should avoid relying on average order value alone when assessing transaction quality.",
        color="#4F8A5B",
    )
    histogram_chart(
        store_revenue["payment_revenue"],
        20,
        "Sprint 1 - Store Revenue Histogram",
        "Distribution of store-level payment revenue",
        "sprint1_store_revenue_histogram.svg",
        "Sprint 1 - Executive Sales",
        "Are store revenues concentrated or evenly distributed?",
        "Revenue is broadly distributed across stores, indicating that the retail network is not overly dependent on a small number of flagship locations.",
        color="#7A5C99",
    )

    # Sprint 2 - Merchandise EDA
    product_summary = (
        item_sales.groupby(["product_id", "category_name", "supplier_id", "country"], as_index=False)
        .agg(product_gross_revenue=("gross_revenue", "sum"), total_quantity_sold=("qty", "sum"), order_item_lines=("order_item_id", "count"))
        .sort_values(["product_gross_revenue", "product_id"], ascending=[False, True])
        .reset_index(drop=True)
    )
    product_summary["product_rank"] = product_summary.index + 1
    product_summary["cumulative_revenue"] = product_summary["product_gross_revenue"].cumsum()
    total_product_revenue = product_summary["product_gross_revenue"].sum()
    product_summary["cumulative_revenue_pct"] = product_summary["cumulative_revenue"] / total_product_revenue * 100
    product_summary["cumulative_product_pct"] = product_summary["product_rank"] / len(product_summary) * 100
    product_summary["abc_class"] = np.where(
        product_summary["cumulative_revenue_pct"] <= 80,
        "A",
        np.where(product_summary["cumulative_revenue_pct"] <= 95, "B", "C"),
    )
    category_summary = (
        item_sales.groupby("category_name", as_index=False)
        .agg(category_gross_revenue=("gross_revenue", "sum"), quantity_sold=("qty", "sum"))
        .sort_values("category_gross_revenue", ascending=False)
    )
    abc_summary = (
        product_summary.groupby("abc_class", as_index=False)
        .agg(product_count=("product_id", "count"), revenue=("product_gross_revenue", "sum"))
        .sort_values("abc_class")
    )
    abc_summary["revenue_share_pct"] = abc_summary["revenue"] / total_product_revenue * 100

    add_metric("Sprint 2", "Sold Products", int(product_summary["product_id"].nunique()), "")
    add_metric("Sprint 2", "A-Class Products", int((product_summary["abc_class"] == "A").sum()), "Products before 80% cumulative revenue threshold")

    pareto_chart(
        product_summary,
        "Sprint 2 - Product Pareto Curve",
        "Cumulative product share vs cumulative gross revenue share",
        "sprint2_pareto_curve.svg",
        "Sprint 2 - Merchandise",
        "Does product revenue follow the 80/20 rule?",
        "Revenue is generated by a broad product base rather than a small hero-SKU group, reducing single-product dependency but increasing assortment management complexity.",
    )
    bar_chart(
        abc_summary,
        "abc_class",
        "revenue_share_pct",
        "Sprint 2 - ABC Revenue Share",
        "Revenue share by ABC product class",
        "sprint2_abc_chart.svg",
        "Sprint 2 - Merchandise",
        "How much revenue does each ABC class contribute?",
        "The A-class assortment is wide, which suggests the business relies on many revenue-contributing SKUs rather than a narrow set of best sellers.",
        value_decimals=2,
        color="#D9822B",
    )
    treemap_chart(
        category_summary,
        "category_name",
        "category_gross_revenue",
        "Sprint 2 - Category Revenue Treemap",
        "Category contribution to gross merchandise revenue",
        "sprint2_category_treemap.svg",
        "Sprint 2 - Merchandise",
        "Which categories drive merchandise revenue?",
        "Revenue is spread across multiple categories, reducing dependence on any single merchandise category and lowering portfolio concentration risk.",
    )
    boxplot_chart(
        {
            "A": product_summary.loc[product_summary["abc_class"] == "A", "product_gross_revenue"],
            "B": product_summary.loc[product_summary["abc_class"] == "B", "product_gross_revenue"],
            "C": product_summary.loc[product_summary["abc_class"] == "C", "product_gross_revenue"],
        },
        "Sprint 2 - Product Revenue Boxplot by ABC Class",
        "Distribution of product revenue across ABC classes",
        "sprint2_product_revenue_boxplot.svg",
        "Sprint 2 - Merchandise",
        "How does product revenue vary across ABC classes?",
        "Product revenue differs across ABC classes, giving the merchandise team a practical basis for prioritizing inventory control, replenishment, and review cadence.",
        y_label="Product revenue",
    )
    scatter_chart(
        product_summary,
        "total_quantity_sold",
        "product_gross_revenue",
        "Sprint 2 - Product Revenue vs Quantity",
        "Each point represents one sold product",
        "sprint2_revenue_quantity_scatter.svg",
        "Sprint 2 - Merchandise",
        "Is product revenue mainly driven by quantity sold?",
        "The relationship between quantity sold and gross revenue helps distinguish volume-driven products from higher-value products that generate revenue through price or mix.",
        x_label="Quantity sold",
        y_label="Gross revenue",
        color="#2B8C8C",
    )

    # Sprint 3 - Customer EDA
    customer_summary = (
        order_revenue.groupby("customer_id", as_index=False)
        .agg(customer_payment_revenue=("amount", "sum"), order_count=("order_id", "nunique"), first_order=("order_date", "min"), last_order=("order_date", "max"))
        .merge(customers, on="customer_id", how="left")
    )
    customer_summary["customer_lifetime_days"] = (customer_summary["last_order"] - customer_summary["first_order"]).dt.days

    add_metric("Sprint 3", "Active Customers", int(customer_summary["customer_id"].nunique()), "")
    add_metric("Sprint 3", "Average Historical CLV", float(customer_summary["customer_payment_revenue"].mean()), "")

    histogram_chart(
        customer_summary["customer_payment_revenue"],
        30,
        "Sprint 3 - CLV Distribution",
        "Historical payment revenue by active customer",
        "sprint3_clv_distribution.svg",
        "Sprint 3 - Customer",
        "How is historical CLV distributed?",
        "Customer value is right-skewed, meaning a smaller group of higher-value customers contributes disproportionately to revenue and should be protected through CRM strategy.",
        color="#2F6F9F",
    )
    boxplot_chart(
        {city: group["customer_payment_revenue"] for city, group in customer_summary.groupby("city")},
        "Sprint 3 - Customer Spend by City",
        "Historical customer spend distribution by customer city",
        "sprint3_customer_spend_by_city_boxplot.svg",
        "Sprint 3 - Customer",
        "Do customer cities differ in spend distribution?",
        "Customer spend appears broadly comparable across cities, but formal testing is needed before deciding whether city-specific CRM strategies are justified.",
        y_label="Customer spend",
    )
    histogram_chart(
        customer_summary["customer_lifetime_days"],
        30,
        "Sprint 3 - Customer Lifetime Histogram",
        "Days between first and last observed order",
        "sprint3_customer_lifetime_histogram.svg",
        "Sprint 3 - Customer",
        "How long do customers remain active in the observed data?",
        "Customer lifetime distribution helps separate one-time or short-window buyers from customers with longer observed engagement, which is important for retention planning.",
        color="#D9822B",
    )

    # Sprint 4 - Operations EDA
    shipment_summary = shipments["status"].value_counts().reset_index()
    shipment_summary.columns = ["status", "shipment_count"]
    return_items = returns[["order_item_id", "refund"]].drop_duplicates("order_item_id")
    item_returns = order_items.merge(return_items.assign(returned=1), on="order_item_id", how="left")
    item_returns["returned"] = item_returns["returned"].fillna(0)
    item_returns = item_returns.merge(products[["product_id", "category_id"]], on="product_id", how="left").merge(categories, on="category_id", how="left")
    category_returns = (
        item_returns.groupby("category_name", as_index=False)
        .agg(order_item_lines=("order_item_id", "count"), returned_items=("returned", "sum"))
    )
    category_returns["return_rate_pct"] = category_returns["returned_items"] / category_returns["order_item_lines"] * 100
    store_items = order_items.merge(orders[["order_id", "store_id"]], on="order_id", how="left").merge(stores, on="store_id", how="left")
    store_items = store_items.merge(return_items.assign(returned=1), on="order_item_id", how="left")
    store_items["returned"] = store_items["returned"].fillna(0)
    store_returns = (
        store_items.groupby(["store_id", "city"], as_index=False)
        .agg(order_item_lines=("order_item_id", "count"), returned_items=("returned", "sum"))
    )
    store_returns["return_rate_pct"] = store_returns["returned_items"] / store_returns["order_item_lines"] * 100

    add_metric("Sprint 4", "Late Shipment Rate", float((shipments["status"] == "late").mean()), "")
    add_metric("Sprint 4", "Item-Level Return Rate", float(item_returns["returned"].mean()), "")
    add_metric("Sprint 4", "Total Refund Amount", float(returns["refund"].sum()), "")

    bar_chart(
        shipment_summary,
        "status",
        "shipment_count",
        "Sprint 4 - Shipment Status",
        "Shipment count by status",
        "sprint4_shipment_status.svg",
        "Sprint 4 - Operations",
        "What is the shipment status distribution?",
        "A meaningful late-shipment share creates operational service risk and should be monitored as part of the executive operations dashboard.",
        color="#4F8A5B",
    )
    horizontal_bar_chart(
        category_returns.sort_values("return_rate_pct", ascending=False),
        "category_name",
        "return_rate_pct",
        "Sprint 4 - Category Return Rate",
        "Top categories by item-level return rate",
        "sprint4_category_return_rate.svg",
        "Sprint 4 - Operations",
        "Which categories have higher return risk?",
        "Return-rate variation across categories may signal product quality, expectation mismatch, or category-specific fulfilment issues that need operational review.",
        value_decimals=2,
        color="#B44B4B",
    )
    histogram_chart(
        store_returns["return_rate_pct"],
        20,
        "Sprint 4 - Store Return Rate Histogram",
        "Distribution of item-level return rate by store",
        "sprint4_store_return_rate_histogram.svg",
        "Sprint 4 - Operations",
        "Are store return rates concentrated or broadly distributed?",
        "Most stores operate near the network return-rate range, while higher-risk stores should be investigated for process, product mix, or local customer behaviour differences.",
        color="#7A5C99",
    )

    # Sprint 5 - Marketing EDA
    promo_orders = order_revenue.merge(promotions, on="promotion_id", how="left")
    promo_orders["promotion_flag"] = np.where(promo_orders["promotion_id"].notna(), "Promotion", "Non-Promotion")
    promo_orders["discount_bucket"] = pd.cut(
        promo_orders["discount"],
        bins=[0, 9, 19, 29, 39],
        labels=["01. 5-9", "02. 10-19", "03. 20-29", "04. 30-39"],
        include_lowest=True,
    )
    discount_bucket = (
        promo_orders.groupby("discount_bucket", observed=True, as_index=False)
        .agg(orders=("order_id", "nunique"), payment_revenue=("amount", "sum"), aov=("amount", "mean"), avg_discount=("discount", "mean"))
    )
    promo_return = (
        order_items.merge(orders[["order_id", "promotion_id"]], on="order_id", how="left")
        .merge(return_items.assign(returned=1), on="order_item_id", how="left")
    )
    promo_return["returned"] = promo_return["returned"].fillna(0)
    promo_return_rate = (
        promo_return.groupby("promotion_id", as_index=False)
        .agg(order_item_lines=("order_item_id", "count"), returned_items=("returned", "sum"))
        .merge(promotions, on="promotion_id", how="left")
    )
    promo_return_rate["return_rate_pct"] = promo_return_rate["returned_items"] / promo_return_rate["order_item_lines"] * 100

    add_metric("Sprint 5", "Promotion Usage Rate", float((orders["promotion_id"].notna()).mean()), "No non-promotion baseline in current data")
    add_metric("Sprint 5", "Used Promotions", int(orders["promotion_id"].nunique()), "")

    if promo_orders["promotion_flag"].nunique() < 2:
        note_chart(
            "Sprint 5 - Promotion vs Non-Promotion AOV",
            "No non-promotion comparison group is available in the current dataset",
            "sprint5_promotion_vs_non_promotion_aov_boxplot.svg",
            "Sprint 5 - Marketing",
            "Do promoted orders have higher AOV than non-promoted orders?",
            "Promotion uplift cannot be claimed because the dataset does not contain a non-promotion control group; this is a measurement design limitation rather than a SQL issue.",
            [
                "Every order has a promotion_id.",
                "Non-promotion orders = 0.",
                "Promotion uplift cannot be proven with this dataset alone.",
                "Use this sprint as promotion performance reporting, not causal impact analysis.",
            ],
        )
    else:
        boxplot_chart(
            {flag: group["amount"] for flag, group in promo_orders.groupby("promotion_flag")},
            "Sprint 5 - Promotion vs Non-Promotion AOV",
            "Order payment amount by promotion flag",
            "sprint5_promotion_vs_non_promotion_aov_boxplot.svg",
            "Sprint 5 - Marketing",
            "Do promoted orders have higher AOV than non-promoted orders?",
            "Promotion and non-promotion AOV can be compared only when both groups exist and are analytically comparable.",
            y_label="Order payment amount",
        )
    bar_chart(
        discount_bucket,
        "discount_bucket",
        "aov",
        "Sprint 5 - AOV by Discount Bucket",
        "Average order value by promotion discount bucket",
        "sprint5_discount_bucket_aov.svg",
        "Sprint 5 - Marketing",
        "Do higher discount buckets show higher AOV?",
        "AOV differences by discount bucket should be treated as directional evidence only until statistical testing confirms whether the differences are meaningful.",
        value_decimals=2,
        color="#D9822B",
    )
    horizontal_bar_chart(
        promo_return_rate.sort_values("return_rate_pct", ascending=False),
        "promotion_id",
        "return_rate_pct",
        "Sprint 5 - Promotion Return Rate",
        "Top promotions by item-level return rate",
        "sprint5_promotion_return_rate.svg",
        "Sprint 5 - Marketing",
        "Are some promotions associated with higher returns?",
        "Promotions with higher return rates may reduce net business value even if they generate orders, so marketing performance should include return risk as well as revenue.",
        value_decimals=2,
        color="#B44B4B",
    )

    # Save analytical tables for review and future modelling.
    monthly.to_csv(DATA_OUT_DIR / "sprint1_monthly_revenue.csv", index=False)
    store_revenue.to_csv(DATA_OUT_DIR / "sprint1_store_revenue.csv", index=False)
    product_summary.to_csv(DATA_OUT_DIR / "sprint2_product_summary.csv", index=False)
    abc_summary.to_csv(DATA_OUT_DIR / "sprint2_abc_summary.csv", index=False)
    category_summary.to_csv(DATA_OUT_DIR / "sprint2_category_summary.csv", index=False)
    customer_summary.to_csv(DATA_OUT_DIR / "sprint3_customer_summary.csv", index=False)
    category_returns.to_csv(DATA_OUT_DIR / "sprint4_category_return_rates.csv", index=False)
    store_returns.to_csv(DATA_OUT_DIR / "sprint4_store_return_rates.csv", index=False)
    discount_bucket.to_csv(DATA_OUT_DIR / "sprint5_discount_bucket_summary.csv", index=False)
    promo_return_rate.to_csv(DATA_OUT_DIR / "sprint5_promotion_return_rates.csv", index=False)

    pd.DataFrame(metric_records).to_csv(DATA_OUT_DIR / "phase_5_eda_key_metrics.csv", index=False)
    pd.DataFrame([record.__dict__ for record in chart_records]).to_csv(DATA_OUT_DIR / "phase_5_eda_chart_index.csv", index=False)

    print(f"Phase 5 EDA complete.")
    print(f"Figures written to: {FIGURE_DIR}")
    print(f"Data outputs written to: {DATA_OUT_DIR}")
    print(f"Charts generated: {len(chart_records)}")


if __name__ == "__main__":
    main()
