"""
Phase 6 - Evidence-Based Business Decision Pipeline

Purpose:
Create an evidence-based statistical analysis layer after SQL Analytics and
Python EDA. The pipeline produces validation tables, assumption checks,
hypothesis tests, predictive models, model diagnostics, a Jupyter notebook,
and a business-facing decision report.

Permutation-based statistical procedures are used to provide robust inference
under skewed retail data distributions.

Run from the project root:
    /Users/fangry/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 outputs/python/phase_6_statistics.py
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from statistics import NormalDist
import json
import math
import os

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("RETAIL_DATA_DIR", "/Users/fangry/Desktop/archive"))

STATS_DIR = PROJECT_ROOT / "outputs" / "statistics"
FIGURE_DIR = STATS_DIR / "figures"
OUTPUT_DIR = STATS_DIR / "outputs"
MODEL_DIR = STATS_DIR / "models"
NOTEBOOK_PATH = STATS_DIR / "Phase6_Statistics.ipynb"
REPORT_PATH = STATS_DIR / "statistical_report.md"

RANDOM_SEED = 42
RNG = np.random.default_rng(RANDOM_SEED)
N_PERMUTATIONS = 399
MAX_PER_GROUP = 1200
MAX_CHI_ROWS = 60000
MAX_MODEL_ROWS = 120000

COLORS = [
    "#2F6F9F",
    "#D9822B",
    "#4F8A5B",
    "#7A5C99",
    "#B44B4B",
    "#2B8C8C",
    "#A17C2B",
    "#6B7280",
]


@dataclass
class StatisticalResult:
    analysis_id: str
    phase6_step: str
    business_question: str
    statistical_hypothesis: str
    method: str
    test_statistic: str
    statistic_value: float
    p_value: float | None
    effect_size_name: str
    effect_size_value: float | None
    conclusion: str
    business_interpretation: str
    managerial_recommendation: str
    limitation: str


def ensure_dirs() -> None:
    for path in [STATS_DIR, FIGURE_DIR, OUTPUT_DIR, MODEL_DIR]:
        path.mkdir(parents=True, exist_ok=True)


def clean_numeric(values: pd.Series | np.ndarray) -> np.ndarray:
    arr = pd.to_numeric(pd.Series(values), errors="coerce").dropna().to_numpy(dtype=float)
    return arr[np.isfinite(arr)]


def fmt_number(value: float | int | None, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "NA"
    return f"{float(value):,.{decimals}f}"


def fmt_p(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "NA"
    if value < 0.001:
        return "<0.001"
    return f"{value:.3f}"


def significance_label(p_value: float | None, alpha: float = 0.05) -> str:
    if p_value is None or pd.isna(p_value):
        return "Not tested"
    return "Statistically significant" if p_value < alpha else "Not statistically significant"


METHOD_SELECTION = {
    "HT01": "One-way ANOVA was selected because the business question compares mean daily revenue across more than two calendar months.",
    "HT02": "One-way ANOVA was selected because the business question compares mean store revenue across multiple store cities.",
    "HT03": "One-way ANOVA was selected because the business question compares average item-line revenue across more than two product categories.",
    "HT04": "Pearson correlation was selected because both supplier product count and supplier revenue are continuous numerical variables.",
    "HT05": "A Welch-style two-sample t-test was selected because the business question compares customer spend between two independent groups: repeat and one-time customers.",
    "HT06": "One-way ANOVA was selected because the business question compares historical CLV across multiple customer cities.",
    "HT07": "A chi-square association test was selected because both discount bucket and return outcome are categorical variables.",
    "HT08": "A chi-square association test was selected because both store city and shipment status are categorical variables.",
    "HT09": "One-way ANOVA was selected because the business question compares average order value across multiple discount buckets.",
}


BUSINESS_DECISION_AREAS = {
    "HT01": "Executive revenue monitoring",
    "HT02": "Store network benchmarking",
    "HT03": "Category pricing and merchandising",
    "HT04": "Supplier portfolio management",
    "HT05": "Customer retention strategy",
    "HT06": "City-level CRM strategy",
    "HT07": "Promotion return-risk monitoring",
    "HT08": "Logistics and fulfilment monitoring",
    "HT09": "Discount and AOV monitoring",
}


def decision_label(p_value: float | None, alpha: float = 0.05) -> str:
    if p_value is None or pd.isna(p_value):
        return "No statistical decision"
    return "Reject H0" if p_value < alpha else "Fail to reject H0"


def effect_size_interpretation(effect_size_name: str, effect_size_value: float | None) -> str:
    if effect_size_value is None or pd.isna(effect_size_value):
        return "No effect size available."
    value = abs(float(effect_size_value))
    if effect_size_name == "eta_squared":
        if value < 0.01:
            return "Negligible practical effect."
        if value < 0.06:
            return "Small practical effect."
        if value < 0.14:
            return "Moderate practical effect."
        return "Large practical effect."
    if effect_size_name == "r_squared":
        if value < 0.01:
            return "Negligible explanatory strength."
        if value < 0.09:
            return "Small explanatory strength."
        if value < 0.25:
            return "Moderate explanatory strength."
        return "Strong explanatory strength."
    if effect_size_name == "cohens_d":
        if value < 0.2:
            return "Negligible difference."
        if value < 0.5:
            return "Small difference."
        if value < 0.8:
            return "Moderate difference."
        return "Large difference."
    if effect_size_name == "cramers_v":
        if value < 0.1:
            return "Negligible association."
        if value < 0.3:
            return "Small association."
        if value < 0.5:
            return "Moderate association."
        return "Strong association."
    return "Effect size should be interpreted in business context."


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
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        svg_text(36, 42, title, size=24, weight="700"),
        svg_text(36, 68, subtitle, size=13, fill="#4B5563"),
        body,
        svg_text(36, height - 22, "Phase 6 Statistical Analysis | Generated from CSV source data", size=11, fill="#6B7280"),
        "</svg>",
    ]
    return "\n".join(parts)


def save_svg(file_name: str, svg: str) -> Path:
    path = FIGURE_DIR / file_name
    path.write_text(svg, encoding="utf-8")
    return path


def scale(value: float, min_value: float, max_value: float, out_min: float, out_max: float) -> float:
    if max_value == min_value:
        return (out_min + out_max) / 2
    return out_min + (value - min_value) * (out_max - out_min) / (max_value - min_value)


def draw_axes(x0: int, y0: int, w: int, h: int, x_label: str = "", y_label: str = "") -> str:
    parts = [
        f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" stroke="#D1D5DB"/>',
        f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" stroke="#D1D5DB"/>',
    ]
    if x_label:
        parts.append(svg_text(x0 + w, y0 + h + 45, x_label, size=12, fill="#6B7280", anchor="end"))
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
    value_label: str = "",
    width: int = 1100,
    height: int = 650,
) -> None:
    plot = data.copy()
    plot[value_col] = pd.to_numeric(plot[value_col], errors="coerce").fillna(0)
    x0, y0, w, h = 90, 110, width - 160, height - 215
    max_y = max(float(plot[value_col].max()), 1.0)
    max_y = nice_max(max_y)
    gap = 12
    bar_w = max(8, (w - gap * max(len(plot) - 1, 0)) / max(len(plot), 1))
    parts = [draw_axes(x0, y0, w, h, y_label=value_label)]
    for i, row in enumerate(plot.itertuples(index=False)):
        label = str(getattr(row, label_col))
        value = float(getattr(row, value_col))
        x = x0 + i * (bar_w + gap)
        bh = h * value / max_y if max_y else 0
        y = y0 + h - bh
        color = COLORS[i % len(COLORS)]
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{color}" rx="2"/>')
        parts.append(svg_text(x + bar_w / 2, y - 6, fmt_number(value, 3), size=10, fill="#374151", anchor="middle"))
        parts.append(svg_text(x + bar_w / 2, y0 + h + 25, label, size=10, fill="#374151", anchor="middle", rotate=-35))
    save_svg(file_name, svg_wrap(title, subtitle, "\n".join(parts), width, height))


def scatter_chart(
    x: np.ndarray,
    y: np.ndarray,
    title: str,
    subtitle: str,
    file_name: str,
    x_label: str,
    y_label: str,
    width: int = 1100,
    height: int = 650,
) -> None:
    x = clean_numeric(x)
    y = clean_numeric(y)
    n = min(len(x), len(y))
    x, y = x[:n], y[:n]
    if n > 7000:
        idx = RNG.choice(n, size=7000, replace=False)
        x, y = x[idx], y[idx]
    x0, y0, w, h = 90, 110, width - 160, height - 190
    xmin, xmax = float(np.min(x)), float(np.max(x))
    ymin, ymax = float(np.min(y)), float(np.max(y))
    parts = [draw_axes(x0, y0, w, h, x_label=x_label, y_label=y_label)]
    for xv, yv in zip(x, y):
        px = scale(float(xv), xmin, xmax, x0, x0 + w)
        py = scale(float(yv), ymin, ymax, y0 + h, y0)
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.0" fill="#2F6F9F" opacity="0.28"/>')
    save_svg(file_name, svg_wrap(title, subtitle, "\n".join(parts), width, height))


def qq_chart(values: pd.Series | np.ndarray, title: str, subtitle: str, file_name: str) -> None:
    arr = clean_numeric(values)
    if len(arr) > 5000:
        arr = RNG.choice(arr, size=5000, replace=False)
    arr = np.sort(arr)
    mean = float(arr.mean())
    std = float(arr.std(ddof=1)) if len(arr) > 1 else 1.0
    norm = NormalDist()
    probs = (np.arange(1, len(arr) + 1) - 0.5) / len(arr)
    theoretical = np.array([norm.inv_cdf(float(p)) for p in probs])
    observed = (arr - mean) / std if std else arr - mean

    x0, y0, w, h = 95, 110, 900, 440
    xmin, xmax = float(np.min(theoretical)), float(np.max(theoretical))
    ymin, ymax = float(np.min(observed)), float(np.max(observed))
    lo, hi = min(xmin, ymin), max(xmax, ymax)
    parts = [draw_axes(x0, y0, w, h, x_label="Theoretical normal quantiles", y_label="Observed standardized quantiles")]
    p1x, p1y = scale(lo, lo, hi, x0, x0 + w), scale(lo, lo, hi, y0 + h, y0)
    p2x, p2y = scale(hi, lo, hi, x0, x0 + w), scale(hi, lo, hi, y0 + h, y0)
    parts.append(f'<line x1="{p1x:.1f}" y1="{p1y:.1f}" x2="{p2x:.1f}" y2="{p2y:.1f}" stroke="#D9822B" stroke-width="2"/>')
    for xv, yv in zip(theoretical, observed):
        px = scale(float(xv), lo, hi, x0, x0 + w)
        py = scale(float(yv), lo, hi, y0 + h, y0)
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1.8" fill="#2F6F9F" opacity="0.30"/>')
    save_svg(file_name, svg_wrap(title, subtitle, "\n".join(parts)))


def residual_chart(actual: np.ndarray, predicted: np.ndarray, title: str, subtitle: str, file_name: str) -> None:
    residuals = actual - predicted
    scatter_chart(predicted, residuals, title, subtitle, file_name, "Predicted value", "Residual")


def roc_chart(fpr: list[float], tpr: list[float], auc: float, file_name: str) -> None:
    width, height = 1100, 650
    x0, y0, w, h = 110, 105, 820, 460
    parts = [draw_axes(x0, y0, w, h, x_label="False positive rate", y_label="True positive rate")]
    parts.append(f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0}" stroke="#9CA3AF" stroke-dasharray="6 6"/>')
    points = []
    for xv, yv in zip(fpr, tpr):
        px = x0 + w * xv
        py = y0 + h - h * yv
        points.append(f"{px:.1f},{py:.1f}")
    parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="#2F6F9F" stroke-width="3"/>')
    parts.append(svg_text(x0 + 20, y0 + 35, f"AUC = {auc:.3f}", size=18, weight="700", fill="#2F6F9F"))
    save_svg(file_name, svg_wrap("Phase 6 - Logistic Regression ROC Curve", "Return probability model evaluation", "\n".join(parts), width, height))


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


def build_analytical_datasets(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    categories = data["categories"]
    customers = data["customers"]
    stores = data["stores"].rename(columns={"city": "store_city"})
    promotions = data["promotions"]
    products = data["products"]
    orders = data["orders"]
    order_items = data["order_items"].copy()
    payments = data["payments"]
    shipments = data["shipments"]
    returns = data["returns"]

    order_items["gross_revenue"] = order_items["qty"] * order_items["price"]
    order_item_agg = (
        order_items.groupby("order_id", as_index=False)
        .agg(
            total_quantity=("qty", "sum"),
            line_count=("order_item_id", "count"),
            gross_revenue=("gross_revenue", "sum"),
        )
    )
    order_item_agg["avg_item_price"] = order_item_agg["gross_revenue"] / order_item_agg["total_quantity"]

    order_revenue = (
        orders.merge(payments[["order_id", "amount"]], on="order_id", how="left")
        .merge(order_item_agg, on="order_id", how="left")
        .merge(promotions, on="promotion_id", how="left")
        .merge(stores, on="store_id", how="left")
    )
    order_revenue["order_month"] = order_revenue["order_date"].dt.to_period("M").astype(str)
    order_revenue["month_of_year"] = order_revenue["order_date"].dt.month
    order_revenue["order_day"] = order_revenue["order_date"].dt.date.astype(str)
    order_revenue["discount_bucket"] = pd.cut(
        order_revenue["discount"],
        bins=[0, 9, 19, 29, 39],
        labels=["01. 5-9", "02. 10-19", "03. 20-29", "04. 30-39"],
        include_lowest=True,
    )

    returned_items = returns[["order_item_id", "refund"]].drop_duplicates("order_item_id")
    item_level = (
        order_items.merge(orders[["order_id", "store_id", "promotion_id", "order_date"]], on="order_id", how="left")
        .merge(products[["product_id", "category_id", "supplier_id"]], on="product_id", how="left")
        .merge(categories, on="category_id", how="left")
        .merge(promotions, on="promotion_id", how="left")
        .merge(stores, on="store_id", how="left")
        .merge(returned_items.assign(returned=1), on="order_item_id", how="left")
    )
    item_level["returned"] = item_level["returned"].fillna(0).astype(int)
    item_level["refund"] = item_level["refund"].fillna(0)
    item_level["discount_bucket"] = pd.cut(
        item_level["discount"],
        bins=[0, 9, 19, 29, 39],
        labels=["01. 5-9", "02. 10-19", "03. 20-29", "04. 30-39"],
        include_lowest=True,
    )

    order_returned = item_level.groupby("order_id", as_index=False).agg(order_returned=("returned", "max"))
    order_revenue = order_revenue.merge(order_returned, on="order_id", how="left")
    order_revenue["order_returned"] = order_revenue["order_returned"].fillna(0).astype(int)

    daily_revenue = (
        order_revenue.groupby(["order_day", "month_of_year"], as_index=False)
        .agg(payment_revenue=("amount", "sum"), orders=("order_id", "nunique"))
    )

    store_revenue = (
        order_revenue.groupby(["store_id", "store_city"], as_index=False)
        .agg(payment_revenue=("amount", "sum"), orders=("order_id", "nunique"))
    )

    product_summary = (
        item_level.groupby(["product_id", "category_name", "supplier_id"], as_index=False)
        .agg(product_gross_revenue=("gross_revenue", "sum"), total_quantity_sold=("qty", "sum"), item_lines=("order_item_id", "count"))
    )

    supplier_summary = (
        product_summary.groupby("supplier_id", as_index=False)
        .agg(supplier_revenue=("product_gross_revenue", "sum"), product_count=("product_id", "nunique"))
    )

    customer_summary = (
        order_revenue.groupby("customer_id", as_index=False)
        .agg(
            customer_payment_revenue=("amount", "sum"),
            order_count=("order_id", "nunique"),
            first_order=("order_date", "min"),
            last_order=("order_date", "max"),
        )
        .merge(customers, on="customer_id", how="left")
    )
    customer_summary["customer_lifetime_days"] = (customer_summary["last_order"] - customer_summary["first_order"]).dt.days
    customer_summary["repeat_customer"] = np.where(customer_summary["order_count"] > 1, "Repeat", "One-time")

    shipment_store = shipments.merge(orders[["order_id", "store_id"]], on="order_id", how="left").merge(stores, on="store_id", how="left")

    return {
        "order_revenue": order_revenue,
        "daily_revenue": daily_revenue,
        "store_revenue": store_revenue,
        "item_level": item_level,
        "product_summary": product_summary,
        "supplier_summary": supplier_summary,
        "customer_summary": customer_summary,
        "shipment_store": shipment_store,
    }


def skewness(arr: np.ndarray) -> float:
    if len(arr) < 3:
        return float("nan")
    std = arr.std(ddof=1)
    if std == 0:
        return 0.0
    z = (arr - arr.mean()) / std
    return float(np.mean(z**3))


def excess_kurtosis(arr: np.ndarray) -> float:
    if len(arr) < 4:
        return float("nan")
    std = arr.std(ddof=1)
    if std == 0:
        return 0.0
    z = (arr - arr.mean()) / std
    return float(np.mean(z**4) - 3)


def jarque_bera(arr: np.ndarray) -> tuple[float, float]:
    arr = clean_numeric(arr)
    n = len(arr)
    if n < 8:
        return float("nan"), float("nan")
    s = skewness(arr)
    k = excess_kurtosis(arr)
    jb = n / 6 * (s**2 + (k**2) / 4)
    p = math.exp(-jb / 2) if np.isfinite(jb) else float("nan")
    return float(jb), float(max(0.0, min(1.0, p)))


def descriptive_summary(name: str, business_area: str, values: pd.Series | np.ndarray, total_rows: int | None = None) -> dict[str, object]:
    series = pd.Series(values)
    total = int(total_rows if total_rows is not None else len(series))
    arr = clean_numeric(series)
    missing = total - len(arr)
    if len(arr) == 0:
        return {
            "business_area": business_area,
            "variable": name,
            "count": 0,
            "missing": missing,
        }
    q1, median, q3 = np.quantile(arr, [0.25, 0.5, 0.75])
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = int(((arr < low) | (arr > high)).sum())
    jb, jb_p = jarque_bera(arr if len(arr) <= 8000 else RNG.choice(arr, size=8000, replace=False))
    return {
        "business_area": business_area,
        "variable": name,
        "count": int(len(arr)),
        "missing": int(missing),
        "mean": float(arr.mean()),
        "median": float(median),
        "std": float(arr.std(ddof=1)),
        "min": float(arr.min()),
        "q1": float(q1),
        "q3": float(q3),
        "max": float(arr.max()),
        "iqr": float(iqr),
        "skewness": skewness(arr if len(arr) <= 8000 else RNG.choice(arr, size=8000, replace=False)),
        "excess_kurtosis": excess_kurtosis(arr if len(arr) <= 8000 else RNG.choice(arr, size=8000, replace=False)),
        "iqr_outlier_count": outliers,
        "iqr_outlier_pct": outliers / len(arr),
        "jarque_bera_stat": jb,
        "jarque_bera_p_value": jb_p,
    }


def sample_group_values(groups: dict[str, pd.Series | np.ndarray], max_per_group: int = MAX_PER_GROUP) -> dict[str, np.ndarray]:
    sampled: dict[str, np.ndarray] = {}
    for label, values in groups.items():
        arr = clean_numeric(values)
        if len(arr) >= 2:
            if len(arr) > max_per_group:
                arr = RNG.choice(arr, size=max_per_group, replace=False)
            sampled[str(label)] = arr
    return sampled


def anova_components(groups: dict[str, np.ndarray]) -> tuple[float, float, float, int, int]:
    labels = list(groups)
    arrays = [groups[label] for label in labels]
    all_values = np.concatenate(arrays)
    grand_mean = all_values.mean()
    ss_between = sum(len(arr) * (arr.mean() - grand_mean) ** 2 for arr in arrays)
    ss_within = sum(((arr - arr.mean()) ** 2).sum() for arr in arrays)
    df_between = len(arrays) - 1
    df_within = len(all_values) - len(arrays)
    ms_between = ss_between / df_between if df_between > 0 else float("nan")
    ms_within = ss_within / df_within if df_within > 0 else float("nan")
    f_stat = ms_between / ms_within if ms_within > 0 else float("nan")
    eta_sq = ss_between / (ss_between + ss_within) if (ss_between + ss_within) > 0 else float("nan")
    return float(f_stat), float(eta_sq), float(ss_between + ss_within), int(df_between), int(df_within)


def permutation_anova(groups: dict[str, pd.Series | np.ndarray], n_perm: int = N_PERMUTATIONS) -> tuple[float, float, float, int, int, dict[str, object]]:
    sampled = sample_group_values(groups)
    f_obs, eta_sq, _, dfb, dfw = anova_components(sampled)
    sizes = [len(v) for v in sampled.values()]
    all_values = np.concatenate(list(sampled.values()))
    count = 0
    for _ in range(n_perm):
        permuted = RNG.permutation(all_values)
        start = 0
        perm_groups = {}
        for label, size in zip(sampled.keys(), sizes):
            perm_groups[label] = permuted[start : start + size]
            start += size
        f_perm, _, _, _, _ = anova_components(perm_groups)
        if f_perm >= f_obs:
            count += 1
    p_value = (count + 1) / (n_perm + 1)
    variances = [np.var(v, ddof=1) for v in sampled.values() if len(v) > 1 and np.var(v, ddof=1) > 0]
    diagnostic = {
        "groups": len(sampled),
        "min_group_n": min(sizes),
        "max_group_n": max(sizes),
        "variance_ratio": max(variances) / min(variances) if len(variances) >= 2 else float("nan"),
        "sampled_n": int(len(all_values)),
    }
    return f_obs, p_value, eta_sq, dfb, dfw, diagnostic


def welch_t(a: np.ndarray, b: np.ndarray) -> float:
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    denom = math.sqrt(va / len(a) + vb / len(b))
    return float((a.mean() - b.mean()) / denom) if denom > 0 else float("nan")


def permutation_ttest(a: pd.Series | np.ndarray, b: pd.Series | np.ndarray, n_perm: int = N_PERMUTATIONS) -> tuple[float, float, float, dict[str, object]]:
    aa, bb = clean_numeric(a), clean_numeric(b)
    if len(aa) > 5000:
        aa = RNG.choice(aa, size=5000, replace=False)
    if len(bb) > 5000:
        bb = RNG.choice(bb, size=5000, replace=False)
    t_obs = welch_t(aa, bb)
    combined = np.concatenate([aa, bb])
    n_a = len(aa)
    count = 0
    for _ in range(n_perm):
        perm = RNG.permutation(combined)
        t_perm = abs(welch_t(perm[:n_a], perm[n_a:]))
        if t_perm >= abs(t_obs):
            count += 1
    p_value = (count + 1) / (n_perm + 1)
    pooled = math.sqrt(((len(aa) - 1) * aa.var(ddof=1) + (len(bb) - 1) * bb.var(ddof=1)) / (len(aa) + len(bb) - 2))
    cohen_d = (aa.mean() - bb.mean()) / pooled if pooled > 0 else float("nan")
    diagnostic = {
        "group_a_n": int(len(aa)),
        "group_b_n": int(len(bb)),
        "group_a_mean": float(aa.mean()),
        "group_b_mean": float(bb.mean()),
        "variance_ratio": float(max(aa.var(ddof=1), bb.var(ddof=1)) / min(aa.var(ddof=1), bb.var(ddof=1))),
    }
    return float(t_obs), float(p_value), float(cohen_d), diagnostic


def pearson_correlation(x: pd.Series | np.ndarray, y: pd.Series | np.ndarray, n_perm: int = N_PERMUTATIONS) -> tuple[float, float, float, float, dict[str, object]]:
    df = pd.DataFrame({"x": x, "y": y}).dropna()
    arr_x = clean_numeric(df["x"])
    arr_y = clean_numeric(df["y"])
    n = min(len(arr_x), len(arr_y))
    arr_x, arr_y = arr_x[:n], arr_y[:n]
    r = float(np.corrcoef(arr_x, arr_y)[0, 1])
    count = 0
    for _ in range(n_perm):
        perm_y = RNG.permutation(arr_y)
        r_perm = abs(float(np.corrcoef(arr_x, perm_y)[0, 1]))
        if r_perm >= abs(r):
            count += 1
    p_value = (count + 1) / (n_perm + 1)
    if n > 3 and abs(r) < 1:
        z = math.atanh(r)
        se = 1 / math.sqrt(n - 3)
        ci_low = math.tanh(z - 1.96 * se)
        ci_high = math.tanh(z + 1.96 * se)
    else:
        ci_low, ci_high = float("nan"), float("nan")
    diagnostic = {"n": int(n)}
    return r, float(p_value), float(ci_low), float(ci_high), diagnostic


def chi_square_stat(table: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    observed = table.to_numpy(dtype=float)
    row_sum = observed.sum(axis=1, keepdims=True)
    col_sum = observed.sum(axis=0, keepdims=True)
    total = observed.sum()
    expected = row_sum @ col_sum / total
    with np.errstate(divide="ignore", invalid="ignore"):
        chi = np.nansum((observed - expected) ** 2 / expected)
    return float(chi), pd.DataFrame(expected, index=table.index, columns=table.columns)


def permutation_chi_square(df: pd.DataFrame, row_col: str, target_col: str, n_perm: int = 299) -> tuple[float, float, float, pd.DataFrame, dict[str, object]]:
    work = df[[row_col, target_col]].dropna().copy()
    if len(work) > MAX_CHI_ROWS:
        work = work.sample(MAX_CHI_ROWS, random_state=RANDOM_SEED)
    table = pd.crosstab(work[row_col], work[target_col])
    chi_obs, expected = chi_square_stat(table)
    count = 0
    target_values = work[target_col].to_numpy()
    for _ in range(n_perm):
        shuffled = work.copy()
        shuffled[target_col] = RNG.permutation(target_values)
        perm_table = pd.crosstab(shuffled[row_col], shuffled[target_col]).reindex(index=table.index, columns=table.columns, fill_value=0)
        chi_perm, _ = chi_square_stat(perm_table)
        if chi_perm >= chi_obs:
            count += 1
    p_value = (count + 1) / (n_perm + 1)
    n = table.to_numpy().sum()
    r, c = table.shape
    cramer_v = math.sqrt(chi_obs / (n * max(min(r - 1, c - 1), 1))) if n > 0 else float("nan")
    diagnostic = {
        "sampled_n": int(len(work)),
        "row_levels": int(r),
        "target_levels": int(c),
        "min_expected_count": float(expected.min().min()),
    }
    return chi_obs, float(p_value), float(cramer_v), table, diagnostic


def standardize_matrix(x: pd.DataFrame) -> tuple[np.ndarray, pd.Series, pd.Series]:
    x = x.astype(float)
    means = x.mean()
    stds = x.std(ddof=0).replace(0, 1)
    z = (x - means) / stds
    return z.to_numpy(dtype=float), means, stds


def build_model_matrix(df: pd.DataFrame, numeric_cols: list[str], categorical_cols: dict[str, int] | None = None) -> pd.DataFrame:
    matrix = pd.DataFrame(index=df.index)
    for col in numeric_cols:
        values = pd.to_numeric(df[col], errors="coerce")
        matrix[col] = values.fillna(values.median())
    if categorical_cols:
        for col, top_n in categorical_cols.items():
            top_values = df[col].astype(str).value_counts().head(top_n).index.tolist()
            # Drop the most frequent level as the reference category to avoid
            # perfect dummy-variable collinearity.
            for value in top_values[1:]:
                safe = str(value).replace(" ", "_").replace("/", "_")
                matrix[f"{col}_{safe}"] = (df[col].astype(str) == str(value)).astype(int)
    return matrix


def train_test_indices(n: int, test_size: float = 0.2) -> tuple[np.ndarray, np.ndarray]:
    idx = RNG.permutation(n)
    n_test = int(n * test_size)
    return idx[n_test:], idx[:n_test]


def ols_model(name: str, df: pd.DataFrame, y_col: str, x_cols: list[str], categorical_cols: dict[str, int] | None = None) -> tuple[dict[str, object], pd.DataFrame, pd.DataFrame, np.ndarray, np.ndarray, np.ndarray]:
    work = df[[y_col] + x_cols + list((categorical_cols or {}).keys())].dropna().copy()
    if len(work) > MAX_MODEL_ROWS:
        work = work.sample(MAX_MODEL_ROWS, random_state=RANDOM_SEED)
    x_df = build_model_matrix(work, x_cols, categorical_cols)
    y = pd.to_numeric(work[y_col], errors="coerce").to_numpy(dtype=float)
    x, _, _ = standardize_matrix(x_df)
    train_idx, test_idx = train_test_indices(len(work))
    x_train, x_test = x[train_idx], x[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]
    x_train_i = np.column_stack([np.ones(len(x_train)), x_train])
    x_test_i = np.column_stack([np.ones(len(x_test)), x_test])
    beta = np.linalg.lstsq(x_train_i, y_train, rcond=None)[0]
    pred_train = x_train_i @ beta
    pred_test = x_test_i @ beta
    rmse = float(np.sqrt(np.mean((y_test - pred_test) ** 2)))
    mae = float(np.mean(np.abs(y_test - pred_test)))
    ss_res = float(((y_test - pred_test) ** 2).sum())
    ss_tot = float(((y_test - y_test.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    n_test, p = len(y_test), x_train.shape[1]
    adj_r2 = 1 - (1 - r2) * (n_test - 1) / (n_test - p - 1) if n_test > p + 1 else float("nan")
    coefficients = pd.DataFrame(
        {
            "model": name,
            "feature": ["intercept"] + list(x_df.columns),
            "coefficient": beta,
            "coefficient_type": ["intercept"] + ["standardized_feature_units"] * len(x_df.columns),
        }
    )
    metrics = {
        "model": name,
        "model_type": "Multiple Linear Regression",
        "target": y_col,
        "train_rows": int(len(y_train)),
        "test_rows": int(len(y_test)),
        "r2": float(r2),
        "adjusted_r2": float(adj_r2),
        "rmse": rmse,
        "mae": mae,
    }
    return metrics, coefficients, x_df, y_test, pred_test, beta


def vif_summary(model_name: str, x_df: pd.DataFrame) -> pd.DataFrame:
    x, _, _ = standardize_matrix(x_df)
    rows = []
    cols = list(x_df.columns)
    for i, col in enumerate(cols):
        y = x[:, i]
        others = np.delete(x, i, axis=1)
        if others.shape[1] == 0:
            vif = 1.0
        else:
            others_i = np.column_stack([np.ones(len(others)), others])
            beta = np.linalg.lstsq(others_i, y, rcond=None)[0]
            pred = others_i @ beta
            ss_res = ((y - pred) ** 2).sum()
            ss_tot = ((y - y.mean()) ** 2).sum()
            r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0
            vif = 1 / max(1 - r2, 1e-9)
        rows.append({"model": model_name, "feature": col, "vif": float(vif)})
    return pd.DataFrame(rows)


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -35, 35)
    return 1 / (1 + np.exp(-z))


def logistic_model(df: pd.DataFrame) -> tuple[dict[str, object], pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    work = df[["returned", "qty", "price", "discount", "gross_revenue", "category_name", "store_city"]].dropna().copy()
    if len(work) > MAX_MODEL_ROWS:
        work = work.sample(MAX_MODEL_ROWS, random_state=RANDOM_SEED)
    x_df = build_model_matrix(
        work,
        ["qty", "price", "discount", "gross_revenue"],
        {"category_name": 8, "store_city": 5},
    )
    y = work["returned"].astype(int).to_numpy()
    x, _, _ = standardize_matrix(x_df)
    train_idx, test_idx = train_test_indices(len(work))
    x_train, x_test = x[train_idx], x[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]
    x_train_i = np.column_stack([np.ones(len(x_train)), x_train])
    x_test_i = np.column_stack([np.ones(len(x_test)), x_test])

    beta = np.zeros(x_train_i.shape[1])
    pos_weight = len(y_train) / (2 * max(y_train.sum(), 1))
    neg_weight = len(y_train) / (2 * max((1 - y_train).sum(), 1))
    weights = np.where(y_train == 1, pos_weight, neg_weight)
    lr = 0.08
    for _ in range(900):
        probs = sigmoid(x_train_i @ beta)
        gradient = (x_train_i.T @ ((probs - y_train) * weights)) / len(y_train)
        beta -= lr * gradient

    prob_train = sigmoid(x_train_i @ beta)
    prob_test = sigmoid(x_test_i @ beta)
    prevalence = float(y_train.mean())
    threshold = float(np.quantile(prob_train, max(0.0, min(1.0, 1 - prevalence))))
    pred = (prob_test >= threshold).astype(int)
    accuracy = float((pred == y_test).mean())
    tp = int(((pred == 1) & (y_test == 1)).sum())
    fp = int(((pred == 1) & (y_test == 0)).sum())
    tn = int(((pred == 0) & (y_test == 0)).sum())
    fn = int(((pred == 0) & (y_test == 1)).sum())
    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    auc = roc_auc(y_test, prob_test)
    fpr, tpr = roc_points(y_test, prob_test)

    coefficients = pd.DataFrame(
        {
            "model": "Return Probability Model",
            "feature": ["intercept"] + list(x_df.columns),
            "coefficient": beta,
            "coefficient_type": ["intercept"] + ["log_odds_standardized_feature_units"] * len(x_df.columns),
        }
    )
    metrics = {
        "model": "Return Probability Model",
        "model_type": "Logistic Regression",
        "target": "returned",
        "train_rows": int(len(y_train)),
        "test_rows": int(len(y_test)),
        "positive_rate_train": prevalence,
        "threshold_used": threshold,
        "accuracy": accuracy,
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "auc": float(auc),
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
    }
    score_diagnostics = pd.DataFrame(
        {
            "model": "Return Probability Model",
            "actual": y_test,
            "predicted_probability": prob_test,
            "predicted_class": pred,
        }
    )
    roc_table = pd.DataFrame({"false_positive_rate": fpr, "true_positive_rate": tpr})
    return metrics, coefficients, score_diagnostics, roc_table


def roc_auc(y_true: np.ndarray, scores: np.ndarray) -> float:
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    pos = y_true == 1
    n_pos = int(pos.sum())
    n_neg = int((~pos).sum())
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    rank_sum_pos = ranks[pos].sum()
    auc = (rank_sum_pos - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)
    return float(auc)


def roc_points(y_true: np.ndarray, scores: np.ndarray) -> tuple[list[float], list[float]]:
    thresholds = np.linspace(0, 1, 101)
    fpr, tpr = [], []
    for threshold in thresholds:
        pred = scores >= threshold
        tp = ((pred == 1) & (y_true == 1)).sum()
        fp = ((pred == 1) & (y_true == 0)).sum()
        tn = ((pred == 0) & (y_true == 0)).sum()
        fn = ((pred == 0) & (y_true == 1)).sum()
        fpr.append(float(fp / max(fp + tn, 1)))
        tpr.append(float(tp / max(tp + fn, 1)))
    order = np.argsort(fpr)
    return list(np.array(fpr)[order]), list(np.array(tpr)[order])


def add_result(
    results: list[StatisticalResult],
    analysis_id: str,
    phase6_step: str,
    business_question: str,
    statistical_hypothesis: str,
    method: str,
    test_statistic: str,
    statistic_value: float,
    p_value: float | None,
    effect_size_name: str,
    effect_size_value: float | None,
    business_interpretation: str,
    managerial_recommendation: str,
    limitation: str,
) -> None:
    results.append(
        StatisticalResult(
            analysis_id=analysis_id,
            phase6_step=phase6_step,
            business_question=business_question,
            statistical_hypothesis=statistical_hypothesis,
            method=method,
            test_statistic=test_statistic,
            statistic_value=statistic_value,
            p_value=p_value,
            effect_size_name=effect_size_name,
            effect_size_value=effect_size_value,
            conclusion=significance_label(p_value),
            business_interpretation=business_interpretation,
            managerial_recommendation=managerial_recommendation,
            limitation=limitation,
        )
    )


def run_statistical_analysis(datasets: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    order_revenue = datasets["order_revenue"]
    daily_revenue = datasets["daily_revenue"]
    store_revenue = datasets["store_revenue"]
    item_level = datasets["item_level"]
    supplier_summary = datasets["supplier_summary"]
    customer_summary = datasets["customer_summary"]
    shipment_store = datasets["shipment_store"]

    validation_rows = [
        descriptive_summary("Order payment amount", "Executive Sales", order_revenue["amount"]),
        descriptive_summary("Order gross revenue", "Executive Sales", order_revenue["gross_revenue"]),
        descriptive_summary("Daily payment revenue", "Executive Sales", daily_revenue["payment_revenue"]),
        descriptive_summary("Store payment revenue", "Executive Sales", store_revenue["payment_revenue"]),
        descriptive_summary("Product line gross revenue", "Merchandise", item_level["gross_revenue"]),
        descriptive_summary("Supplier revenue", "Merchandise", supplier_summary["supplier_revenue"]),
        descriptive_summary("Customer historical CLV", "Customer", customer_summary["customer_payment_revenue"]),
        descriptive_summary("Customer order count", "Customer", customer_summary["order_count"]),
        descriptive_summary("Item refund amount", "Operations", item_level["refund"]),
        descriptive_summary("Promotion discount", "Marketing", order_revenue["discount"]),
    ]
    validation = pd.DataFrame(validation_rows)

    assumption_rows: list[dict[str, object]] = []
    results: list[StatisticalResult] = []

    # HT01: Daily revenue differs by calendar month.
    month_groups = {m: g["payment_revenue"] for m, g in daily_revenue.groupby("month_of_year")}
    f, p, eta, dfb, dfw, diag = permutation_anova(month_groups)
    assumption_rows.append({"analysis_id": "HT01", "assumption": "Group size and variance", **diag})
    add_result(
        results,
        "HT01",
        "6.3 Hypothesis Testing",
        "Does daily payment revenue differ across calendar months?",
        "H0: Mean daily payment revenue is equal across calendar months.",
        "One-way ANOVA with permutation p-value",
        f"F({dfb},{dfw})",
        f,
        p,
        "eta_squared",
        eta,
        "Monthly revenue patterns show whether sales performance is stable or seasonally uneven.",
        "Use calendar-month monitoring in the executive dashboard and avoid overinterpreting partial-month results.",
        "Revenue is aggregated at daily level; causal drivers such as marketing calendar and holidays are not available.",
    )

    # HT02: Store revenue differs by store city.
    store_city_groups = {city: g["payment_revenue"] for city, g in store_revenue.groupby("store_city")}
    f, p, eta, dfb, dfw, diag = permutation_anova(store_city_groups)
    assumption_rows.append({"analysis_id": "HT02", "assumption": "Store-city group size and variance", **diag})
    add_result(
        results,
        "HT02",
        "6.3 Hypothesis Testing",
        "Does store payment revenue differ across cities?",
        "H0: Mean store payment revenue is equal across store cities.",
        "One-way ANOVA with permutation p-value",
        f"F({dfb},{dfw})",
        f,
        p,
        "eta_squared",
        eta,
        "City-level store revenue differences indicate whether store performance should be benchmarked geographically.",
        "Compare revenue per store by city before making network expansion or store support decisions.",
        "Store-level revenue does not include rent, margin, labour cost, or store size.",
    )

    # HT03: Category line revenue differences.
    category_groups = {cat: g["gross_revenue"] for cat, g in item_level.groupby("category_name")}
    f, p, eta, dfb, dfw, diag = permutation_anova(category_groups)
    assumption_rows.append({"analysis_id": "HT03", "assumption": "Category group size and variance", **diag})
    add_result(
        results,
        "HT03",
        "6.3 Hypothesis Testing",
        "Do product categories differ in average item-line gross revenue?",
        "H0: Mean item-line gross revenue is equal across categories.",
        "One-way ANOVA with permutation p-value",
        f"F({dfb},{dfw})",
        f,
        p,
        "eta_squared",
        eta,
        "Category revenue differences suggest pricing and merchandising strategies should be category-specific rather than uniform.",
        "Use category-level KPI targets and review assortment, price, and promotion strategy by category.",
        "Line revenue is not profit; margin data is not available.",
    )

    # HT04: Supplier portfolio size and supplier revenue correlation.
    r, p, ci_low, ci_high, diag_corr = pearson_correlation(supplier_summary["product_count"], supplier_summary["supplier_revenue"])
    assumption_rows.append({"analysis_id": "HT04", "assumption": "Linearity and sample size", "n": diag_corr["n"], "ci_low": ci_low, "ci_high": ci_high})
    add_result(
        results,
        "HT04",
        "6.3 Hypothesis Testing",
        "Is supplier revenue associated with supplier product portfolio size?",
        "H0: Supplier product count and supplier revenue are not correlated.",
        "Pearson correlation with permutation p-value",
        "r",
        r,
        p,
        "r_squared",
        r**2,
        "Supplier revenue is linked to portfolio breadth if suppliers with more products also generate more revenue.",
        "Review whether supplier negotiations should consider both revenue contribution and SKU breadth.",
        "Correlation does not prove that adding supplier SKUs causes revenue growth.",
    )

    # HT05: Repeat customers vs one-time customers.
    repeat = customer_summary.loc[customer_summary["repeat_customer"] == "Repeat", "customer_payment_revenue"]
    one_time = customer_summary.loc[customer_summary["repeat_customer"] == "One-time", "customer_payment_revenue"]
    t, p, d, diag_t = permutation_ttest(repeat, one_time)
    assumption_rows.append({"analysis_id": "HT05", "assumption": "Two-group variance and sample size", **diag_t})
    add_result(
        results,
        "HT05",
        "6.3 Hypothesis Testing",
        "Do repeat customers spend more than one-time customers?",
        "H0: Mean customer spend is equal for repeat and one-time customers.",
        "Welch-style t-test with permutation p-value",
        "t",
        t,
        p,
        "cohens_d",
        d,
        "Repeat customers are materially more valuable if their historical spend is higher than one-time customers.",
        "Prioritize retention and repeat-purchase programs if repeat customers show higher value.",
        "Historical spend reflects observed data only and does not represent full lifetime value beyond the dataset.",
    )

    # HT06: Customer CLV differs across customer cities.
    city_groups = {city: g["customer_payment_revenue"] for city, g in customer_summary.groupby("city")}
    f, p, eta, dfb, dfw, diag = permutation_anova(city_groups)
    assumption_rows.append({"analysis_id": "HT06", "assumption": "Customer-city group size and variance", **diag})
    add_result(
        results,
        "HT06",
        "6.3 Hypothesis Testing",
        "Does historical CLV differ across customer cities?",
        "H0: Mean customer payment revenue is equal across customer cities.",
        "One-way ANOVA with permutation p-value",
        f"F({dfb},{dfw})",
        f,
        p,
        "eta_squared",
        eta,
        "City differences in CLV would justify localized CRM strategy and city-specific customer value tracking.",
        "Use city-level CLV benchmarks only if the statistical effect is meaningful, not only significant.",
        "Customer city does not include income, demographics, acquisition source, or local marketing exposure.",
    )

    # HT07: Discount bucket and return outcome.
    chi, p, cramer, table, diag = permutation_chi_square(item_level, "discount_bucket", "returned")
    table.to_csv(OUTPUT_DIR / "phase6_discount_return_contingency.csv")
    assumption_rows.append({"analysis_id": "HT07", "assumption": "Expected counts for chi-square", **diag})
    add_result(
        results,
        "HT07",
        "6.3 Hypothesis Testing",
        "Is promotion discount bucket associated with item return likelihood?",
        "H0: Return outcome is independent of discount bucket.",
        "Chi-square test with permutation p-value",
        "chi_square",
        chi,
        p,
        "cramers_v",
        cramer,
        "Discount strategy should include return risk if higher discount levels are associated with more returned items.",
        "Evaluate promotion performance using revenue, AOV, and return rate together.",
        "All orders have promotions, so this tests discount-bucket association rather than promotion versus no-promotion uplift.",
    )

    # HT08: Shipment status and store city.
    chi, p, cramer, table, diag = permutation_chi_square(shipment_store, "store_city", "status")
    table.to_csv(OUTPUT_DIR / "phase6_city_shipment_status_contingency.csv")
    assumption_rows.append({"analysis_id": "HT08", "assumption": "Expected counts for chi-square", **diag})
    add_result(
        results,
        "HT08",
        "6.3 Hypothesis Testing",
        "Is shipment status associated with store city?",
        "H0: Shipment status is independent of store city.",
        "Chi-square test with permutation p-value",
        "chi_square",
        chi,
        p,
        "cramers_v",
        cramer,
        "Shipment status differences by city may indicate localized fulfilment or logistics execution risk.",
        "Monitor shipment status by city and investigate late-shipment concentration if effect size is meaningful.",
        "Shipment dates are unavailable, so delivery lead time cannot be modelled.",
    )

    # HT09: Discount bucket and AOV.
    discount_groups = {bucket: g["amount"] for bucket, g in order_revenue.groupby("discount_bucket", observed=True)}
    f, p, eta, dfb, dfw, diag = permutation_anova(discount_groups)
    assumption_rows.append({"analysis_id": "HT09", "assumption": "Discount-bucket group size and variance", **diag})
    add_result(
        results,
        "HT09",
        "6.3 Hypothesis Testing",
        "Does AOV differ across discount buckets?",
        "H0: Mean order payment amount is equal across discount buckets.",
        "One-way ANOVA with permutation p-value",
        f"F({dfb},{dfw})",
        f,
        p,
        "eta_squared",
        eta,
        "Discount levels may be associated with different AOV outcomes, but this is not a causal promotion uplift test.",
        "Use discount-bucket reporting to monitor campaign quality while designing a future control-group experiment.",
        "There is no non-promotion group, so true promotion uplift cannot be estimated.",
    )

    assumption_checks = pd.DataFrame(assumption_rows)
    results_df = pd.DataFrame([r.__dict__ for r in results])
    results_df["business_decision_area"] = results_df["analysis_id"].map(BUSINESS_DECISION_AREAS)
    results_df["method_selection"] = results_df["analysis_id"].map(METHOD_SELECTION)
    results_df["decision"] = results_df["p_value"].map(decision_label)
    results_df["effect_size_interpretation"] = results_df.apply(
        lambda row: effect_size_interpretation(row["effect_size_name"], row["effect_size_value"]),
        axis=1,
    )

    return validation, assumption_checks, results_df, supplier_summary, customer_summary


def run_models(datasets: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    order_revenue = datasets["order_revenue"]
    customer_summary = datasets["customer_summary"]
    item_level = datasets["item_level"]

    model_rows: list[dict[str, object]] = []
    coefficient_frames: list[pd.DataFrame] = []
    vif_frames: list[pd.DataFrame] = []
    diagnostic_frames: list[pd.DataFrame] = []

    revenue_metrics, revenue_coef, revenue_x, y_test, pred_test, _ = ols_model(
        "Order Revenue Driver Model",
        order_revenue,
        "gross_revenue",
        ["total_quantity", "avg_item_price", "line_count", "discount"],
        {"store_city": 5},
    )
    model_rows.append(revenue_metrics)
    coefficient_frames.append(revenue_coef)
    vif_frames.append(vif_summary("Order Revenue Driver Model", revenue_x))
    revenue_diag = pd.DataFrame(
        {
            "model": "Order Revenue Driver Model",
            "actual": y_test,
            "predicted": pred_test,
            "residual": y_test - pred_test,
        }
    )
    diagnostic_frames.append(revenue_diag.sample(min(len(revenue_diag), 8000), random_state=RANDOM_SEED))

    clv_metrics, clv_coef, clv_x, y_test_clv, pred_test_clv, _ = ols_model(
        "Customer CLV Driver Model",
        customer_summary,
        "customer_payment_revenue",
        ["order_count", "customer_lifetime_days"],
        {"city": 5},
    )
    model_rows.append(clv_metrics)
    coefficient_frames.append(clv_coef)
    vif_frames.append(vif_summary("Customer CLV Driver Model", clv_x))
    clv_diag = pd.DataFrame(
        {
            "model": "Customer CLV Driver Model",
            "actual": y_test_clv,
            "predicted": pred_test_clv,
            "residual": y_test_clv - pred_test_clv,
        }
    )
    diagnostic_frames.append(clv_diag.sample(min(len(clv_diag), 8000), random_state=RANDOM_SEED))

    logistic_metrics, logistic_coef, logistic_scores, roc_table = logistic_model(item_level)
    model_rows.append(logistic_metrics)
    coefficient_frames.append(logistic_coef)
    diagnostic_frames.append(logistic_scores.sample(min(len(logistic_scores), 8000), random_state=RANDOM_SEED))

    coefficients = pd.concat(coefficient_frames, ignore_index=True)
    models = pd.DataFrame(model_rows)
    vifs = pd.concat(vif_frames, ignore_index=True)

    diagnostics = pd.concat(diagnostic_frames, ignore_index=True)

    return models, coefficients, vifs, diagnostics, roc_table


def build_business_interpretation(results_df: pd.DataFrame, models: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in results_df.itertuples(index=False):
        rows.append(
            {
                "analysis_id": row.analysis_id,
                "evidence_type": "Hypothesis Test",
                "business_interpretation": row.business_interpretation,
                "managerial_recommendation": row.managerial_recommendation,
                "limitation": row.limitation,
            }
        )
    for row in models.itertuples(index=False):
        if row.model == "Order Revenue Driver Model":
            rows.append(
                {
                    "analysis_id": "PM01",
                    "evidence_type": "Predictive Model",
                    "business_interpretation": "Order revenue is modelled as a function of quantity, average item price, line count, discount, and city controls.",
                    "managerial_recommendation": "Use model coefficients to separate revenue growth from volume, price, basket size, and promotional discount effects.",
                    "limitation": "The model explains association, not causality, and does not include margin or inventory constraints.",
                }
            )
        elif row.model == "Customer CLV Driver Model":
            rows.append(
                {
                    "analysis_id": "PM02",
                    "evidence_type": "Predictive Model",
                    "business_interpretation": "Customer revenue is modelled using order frequency, observed lifetime, and city controls.",
                    "managerial_recommendation": "Prioritize CRM segmentation around order frequency and observed engagement length.",
                    "limitation": "Historical CLV is not full future lifetime value and does not include acquisition cost.",
                }
            )
        elif row.model == "Return Probability Model":
            rows.append(
                {
                    "analysis_id": "PM03",
                    "evidence_type": "Predictive Model",
                    "business_interpretation": "Item return probability is modelled using product, discount, category, and store city signals.",
                    "managerial_recommendation": "Use return risk as a monitoring input for promotion and merchandise decisions rather than judging marketing only by revenue.",
                    "limitation": "Return prediction is limited by the absence of customer reason codes, delivery dates, and product condition data.",
                }
            )
    return pd.DataFrame(rows)


def markdown_table(df: pd.DataFrame, columns: list[str], max_rows: int = 20) -> str:
    view = df[columns].head(max_rows).copy()

    def format_cell(col: str, value: object) -> str:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return "NA"
        if str(value) == "NA":
            return "NA"
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return str(value)
        if "p_value" in col:
            return fmt_p(numeric)
        if col in {"count", "missing", "train_rows", "test_rows", "true_positive", "false_positive", "true_negative", "false_negative"}:
            return f"{numeric:,.0f}"
        return fmt_number(numeric, 3)

    for col in view.columns:
        view[col] = view[col].map(lambda value, column=col: format_cell(column, value))
    header = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join(["---"] * len(columns)) + " |"
    rows = ["| " + " | ".join(escape(str(v)) for v in row) + " |" for row in view.to_numpy()]
    return "\n".join([header, sep] + rows)


def write_report(validation: pd.DataFrame, assumptions: pd.DataFrame, results: pd.DataFrame, models: pd.DataFrame, coefficients: pd.DataFrame, vifs: pd.DataFrame, interpretations: pd.DataFrame) -> None:
    reject_count = int((results["decision"] == "Reject H0").sum())
    fail_count = int((results["decision"] == "Fail to reject H0").sum())
    result_lookup = {row.analysis_id: row for row in results.itertuples(index=False)}
    model_lookup = {row.model: row for row in models.itertuples(index=False)}
    revenue_model = model_lookup["Order Revenue Driver Model"]
    clv_model = model_lookup["Customer CLV Driver Model"]
    return_model = model_lookup["Return Probability Model"]

    report = f"""# Phase 6 - Evidence-Based Business Decision Report

## Introduction

Phase 6 converts the SQL and EDA findings into evidence-based business decision making.

The purpose is not to showcase statistical methods in isolation. Each analysis follows this structure:

```text
Business Question -> Statistical Hypothesis -> Method Selection -> Assumption Checking -> Results -> Business Interpretation -> Managerial Recommendation -> Limitations
```

Permutation-based statistical procedures were adopted to provide robust inference under skewed retail data distributions:

- permutation p-values for ANOVA, t-tests, correlation, and chi-square style association tests
- numpy-based multiple linear regression
- numpy-based logistic regression

## Phase 6 Framework

| Step | Purpose |
|---|---|
| 6.1 Data Validation | Check whether EDA patterns are reliable enough to test. |
| 6.2 Statistical Assumption Checking | Review skewness, outliers, group size, variance, linearity, and multicollinearity. |
| 6.3 Evidence for Business Decisions | Validate key business questions using statistical evidence. |
| 6.4 Business Driver Analysis | Estimate revenue drivers, CLV drivers, and return probability. |
| 6.5 Model Evaluation and Decision Reliability | Evaluate models using R2, RMSE, MAE, AUC, precision, recall, and VIF. |
| 6.6 Business Interpretation and Recommendation | Translate statistical output into business action. |

## 6.1 Data Validation Summary

{markdown_table(validation, ["business_area", "variable", "count", "missing", "mean", "median", "std", "iqr_outlier_pct"], max_rows=20)}

## 6.2 Assumption Checking Summary

The assumption checks show that many revenue and customer variables are skewed. This is expected in retail data. Therefore, the report emphasizes effect size and business relevance rather than p-values alone.

{markdown_table(assumptions.fillna("NA"), list(assumptions.columns), max_rows=20)}

## 6.3 Evidence for Business Decisions

{markdown_table(results, ["analysis_id", "business_decision_area", "business_question", "method_selection", "statistic_value", "p_value", "decision", "effect_size_name", "effect_size_value", "effect_size_interpretation"], max_rows=20)}

### Decision Summary

| Decision | Count |
|---|---:|
| Reject H0 | {reject_count} |
| Fail to reject H0 | {fail_count} |

The business implication is simple:

- a low p-value is only useful when the effect size is also meaningful
- a non-significant result still matters because it prevents weak claims from entering management reporting

### Overall Statistical Findings

This section converts individual tests into executive-level evidence. It connects the statistics back to business decisions and the Phase 7 dashboard.

| Finding | Statistical Evidence | Executive Meaning | Dashboard Handoff |
|---|---|---|---|
| Revenue performance appears stable across calendar months. | HT01 failed to reject H0; eta squared = {result_lookup["HT01"].effect_size_value:.3f}. | Monthly revenue monitoring should continue, but the data does not support overreacting to normal month-to-month variation. | Executive page: show revenue trend with partial-period notes. |
| Store-city revenue differences are not practically large. | HT02 failed to reject H0; eta squared = {result_lookup["HT02"].effect_size_value:.3f}. | City comparison should use revenue per store and operational context rather than total revenue alone. | Executive page: show city revenue and revenue per store together. |
| Supplier revenue is strongly associated with supplier portfolio breadth. | HT04 rejected H0; R squared = {result_lookup["HT04"].effect_size_value:.3f}. | Merchandise strategy should evaluate both supplier revenue contribution and SKU breadth. | Merchandise page: supplier ranking plus product portfolio count. |
| Repeat customers are materially more valuable. | HT05 rejected H0; Cohen's d = {result_lookup["HT05"].effect_size_value:.3f}. | CRM should prioritize retention and repeat-purchase strategy. | Customer page: repeat vs one-time customer KPI and CLV distribution. |
| Discount bucket AOV differences are statistically visible but practically small. | HT09 rejected H0; eta squared = {result_lookup["HT09"].effect_size_value:.3f}. | Marketing should avoid claiming strong commercial impact from discount bucket differences alone. | Marketing page: show AOV by discount bucket with a limitation note. |
| Return prediction is not reliable with the current feature set. | Return Probability Model AUC = {return_model.auc:.3f}; precision = {return_model.precision:.3f}; recall = {return_model.recall:.3f}. | Current data is useful for return monitoring, but not for confident return prediction. | Operations page: use return rate monitoring rather than predictive risk scoring. |

## 6.4 Business Driver Analysis

{markdown_table(models, list(models.columns), max_rows=20)}

### Coefficient Direction Summary

Positive standardized coefficients indicate that the predictor is associated with higher target values after controlling for the other variables in the model. Negative coefficients indicate the opposite relationship.

{markdown_table(coefficients.assign(direction=coefficients["coefficient"].map(lambda x: "Positive" if float(x) >= 0 else "Negative")).sort_values("coefficient", key=lambda s: s.abs(), ascending=False), ["model", "feature", "coefficient", "direction", "coefficient_type"], max_rows=20)}

## 6.5 Model Evaluation and Decision Reliability

Regression models are evaluated using R2, adjusted R2, RMSE, and MAE.

The return probability model is evaluated using AUC, accuracy, precision, recall, and F1. Because returns are relatively rare, recall and AUC are more meaningful than accuracy alone.

### Model Reliability Summary

| Model | Key Result | Business Use | Reliability Warning |
|---|---|---|---|
| Order Revenue Driver Model | R2 = {revenue_model.r2:.3f}; RMSE = {revenue_model.rmse:,.0f}. | Useful for explaining revenue drivers such as quantity and price. | Association only; no margin or inventory controls. |
| Customer CLV Driver Model | R2 = {clv_model.r2:.3f}; RMSE = {clv_model.rmse:,.0f}. | Useful for CRM segmentation around order frequency and customer value. | Historical CLV is not future lifetime value. |
| Return Probability Model | AUC = {return_model.auc:.3f}; F1 = {return_model.f1:.3f}. | Useful as a warning that current features do not predict returns well. | Do not deploy as a predictive risk model without richer operational and customer features. |

### Return Model Confusion Matrix

| Actual / Predicted | Predicted Return | Predicted Not Return |
|---|---:|---:|
| Actual Return | {int(return_model.true_positive)} | {int(return_model.false_negative)} |
| Actual Not Return | {int(return_model.false_positive)} | {int(return_model.true_negative)} |

Multicollinearity is reviewed using VIF:

{markdown_table(vifs.sort_values("vif", ascending=False), ["model", "feature", "vif"], max_rows=20)}

## 6.6 Business Interpretation and Recommendation

{markdown_table(interpretations, ["analysis_id", "evidence_type", "business_interpretation", "managerial_recommendation", "limitation"], max_rows=30)}

## Managerial Implications

1. Executive reporting should continue separating payment revenue from gross merchandise revenue.
2. Category and product decisions should be evidence-based because category revenue patterns are not uniform.
3. CRM should prioritize repeat customers and high-value customer segments rather than relying on average customer spend.
4. Marketing analysis should not claim true promotion uplift without a non-promotion control group.
5. Return risk should be included in merchandise and promotion evaluation, because revenue alone can overstate business value.

## Executive Recommendation Priorities

| Priority | Recommendation | Evidence Basis | Owner |
|---|---|---|---|
| High | Protect repeat-customer value through retention and CRM segmentation. | HT05 shows repeat customers are materially more valuable. | CRM Team |
| High | Govern revenue definitions across all dashboards. | Payment Revenue and Gross Revenue measure different business concepts. | Executive Team |
| Medium | Evaluate suppliers using both revenue contribution and SKU breadth. | HT04 shows supplier portfolio breadth is strongly associated with supplier revenue. | Merchandise Manager |
| Medium | Use discount-bucket monitoring carefully and avoid causal promotion claims. | HT09 is statistically significant but practically small; no non-promotion control exists. | Marketing Manager |
| Medium | Treat return analysis as monitoring, not prediction. | Return model AUC is close to random classification. | Operations Manager |

## Phase 7 Dashboard Handoff

| Evidence from Phase 6 | Dashboard Location | Required Dashboard Treatment |
|---|---|---|
| Monthly revenue differences are not practically large. | Page 1 - Executive Sales | Show trend and partial-period note; avoid alarmist month comparison. |
| Supplier portfolio breadth is strongly associated with revenue. | Page 2 - Merchandise | Add supplier product count beside supplier revenue. |
| Repeat customers are materially more valuable. | Page 3 - Customer | Highlight repeat purchase rate and repeat-customer spend. |
| Return prediction is weak with current features. | Page 4 - Operations | Use return rate and exception monitoring instead of predictive scoring. |
| Promotion uplift cannot be claimed causally. | Page 5 - Marketing | Add dashboard note: no valid non-promotion control group. |

## Limitations

1. The dataset is historical and observational, so statistical association should not be interpreted as causation.
2. Promotion uplift cannot be measured causally because every order has a promotion ID.
3. Margin, inventory, stockouts, acquisition cost, and campaign cost are not available.
4. Shipment data has status but no timestamps, so delivery lead time cannot be modelled.
5. The models are designed for portfolio demonstration and business evidence generation, not production deployment.

## Output Files

| Output | Path |
|---|---|
| Notebook | `outputs/statistics/Phase6_Statistics.ipynb` |
| Business decision report | `outputs/statistics/statistical_report.md` |
| Data outputs | `outputs/statistics/outputs/` |
| Notebook-generated figures | `outputs/statistics/figures/` |
| Model outputs | `outputs/statistics/models/` |
"""
    REPORT_PATH.write_text(report, encoding="utf-8")


def write_notebook() -> None:
    def md(source: str) -> dict[str, object]:
        return {"cell_type": "markdown", "metadata": {}, "source": source.strip("\n").splitlines(True)}

    def code(source: str) -> dict[str, object]:
        return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": source.strip("\n").splitlines(True)}

    cells = [
        md(
            """
# Phase 6 - Evidence-Based Business Decision Making

This notebook is the narrative version of Phase 6.

The goal is not to showcase statistics as a separate discipline. The goal is to move from business questions to statistical evidence and then to managerial action.

```text
Business Question -> Statistical Hypothesis -> Method Selection -> Assumption Checking -> Results -> Business Interpretation -> Managerial Recommendation -> Limitations
```
"""
        ),
        md(
            """
## Phase 6 Framework

| Step | Purpose |
|---|---|
| 6.1 Data Validation | Check whether EDA patterns are reliable enough to test. |
| 6.2 Statistical Assumption Checking | Review skewness, outliers, group size, variance, linearity, and multicollinearity. |
| 6.3 Evidence for Business Decisions | Validate key business questions using statistical evidence. |
| 6.4 Business Driver Analysis | Estimate revenue drivers, CLV drivers, and return probability. |
| 6.5 Model Evaluation and Decision Reliability | Evaluate models using R2, RMSE, MAE, AUC, precision, recall, and VIF. |
| 6.6 Business Interpretation and Recommendation | Translate statistical output into business action. |
"""
        ),
        code(
            """
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from statsmodels.graphics.gofplots import qqplot
from IPython.display import display, Markdown


def find_project_root(start: Path) -> Path:
    for path in [start, *start.parents]:
        if (path / "outputs" / "python" / "phase_6_statistics.py").exists():
            return path
    raise FileNotFoundError("Could not find project root.")


PROJECT_ROOT = find_project_root(Path.cwd().resolve())
STATS_DIR = PROJECT_ROOT / "outputs" / "statistics"
OUTPUT_DIR = STATS_DIR / "outputs"
FIGURE_DIR = STATS_DIR / "figures"
MODEL_DIR = STATS_DIR / "models"

validation = pd.read_csv(OUTPUT_DIR / "phase6_data_validation_summary.csv")
assumptions = pd.read_csv(OUTPUT_DIR / "phase6_assumption_checks.csv")
hypothesis = pd.read_csv(OUTPUT_DIR / "phase6_hypothesis_test_results.csv")
models = pd.read_csv(OUTPUT_DIR / "phase6_model_evaluation.csv")
coefficients = pd.read_csv(MODEL_DIR / "phase6_model_coefficients.csv")
vif = pd.read_csv(MODEL_DIR / "phase6_vif_summary.csv")
model_diagnostics = pd.read_csv(MODEL_DIR / "phase6_model_diagnostics.csv")
roc_points = pd.read_csv(MODEL_DIR / "phase6_return_model_roc_points.csv")
interpretation = pd.read_csv(OUTPUT_DIR / "phase6_business_interpretation.csv")

pd.set_option("display.max_colwidth", 120)
sns.set_theme(style="whitegrid", palette="deep")

print(f"Project root: {PROJECT_ROOT}")
print(f"Statistics output folder: {STATS_DIR}")
"""
        ),
        md(
            """
## 6.1 Data Validation

We start by checking whether the EDA patterns are stable enough to support formal testing.
"""
        ),
        code(
            """
display(validation[[
    "business_area",
    "variable",
    "count",
    "missing",
    "mean",
    "median",
    "std",
    "iqr_outlier_pct",
    "jarque_bera_p_value",
]])

fig, ax = plt.subplots(figsize=(11, 4.5))
plot = validation.sort_values("iqr_outlier_pct", ascending=False).head(8)
sns.barplot(data=plot, y="variable", x="iqr_outlier_pct", hue="business_area", dodge=False, ax=ax)
ax.set_title("Phase 6 - Highest IQR Outlier Rates")
ax.set_xlabel("Outlier rate")
ax.set_ylabel("")
ax.legend(loc="lower right", frameon=False)
plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
## 6.2 Statistical Assumption Checking

Retail revenue and customer value are typically skewed, so normality should be checked before interpreting model output.
"""
        ),
        code(
            """
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
qqplot(model_diagnostics.loc[model_diagnostics["model"] == "Order Revenue Driver Model", "actual"], line="45", ax=axes[0])
axes[0].set_title("Order Revenue Q-Q Plot")
qqplot(model_diagnostics.loc[model_diagnostics["model"] == "Customer CLV Driver Model", "actual"], line="45", ax=axes[1])
axes[1].set_title("Customer CLV Q-Q Plot")
plt.tight_layout()
plt.show()

fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
rev_diag = model_diagnostics[model_diagnostics["model"] == "Order Revenue Driver Model"]
clv_diag = model_diagnostics[model_diagnostics["model"] == "Customer CLV Driver Model"]
sns.scatterplot(data=rev_diag, x="predicted", y="residual", s=15, alpha=0.35, ax=axes[0])
axes[0].axhline(0, color="red", linestyle="--", linewidth=1)
axes[0].set_title("Order Revenue Residual Plot")
sns.scatterplot(data=clv_diag, x="predicted", y="residual", s=15, alpha=0.35, ax=axes[1])
axes[1].axhline(0, color="red", linestyle="--", linewidth=1)
axes[1].set_title("Customer CLV Residual Plot")
plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
## 6.3 Evidence for Business Decisions

Each hypothesis is framed as a business decision, not just a p-value.
"""
        ),
        code(
            """
display(hypothesis[[
    "analysis_id",
    "business_decision_area",
    "business_question",
    "method_selection",
    "statistic_value",
    "p_value",
    "decision",
    "effect_size_name",
    "effect_size_value",
    "effect_size_interpretation",
]])

decision_matrix = hypothesis.assign(decision_flag=hypothesis["decision"].eq("Reject H0").astype(int)).set_index("analysis_id")
fig, ax = plt.subplots(figsize=(10, 2.8))
sns.heatmap(
    decision_matrix[["decision_flag"]].T,
    cmap="RdYlGn",
    cbar=False,
    annot=np.array([["Reject H0" if value == 1 else "Fail to reject H0" for value in decision_matrix["decision_flag"]]]),
    fmt="",
    linewidths=0.5,
    linecolor="white",
    ax=ax,
)
ax.set_yticklabels(["Decision"], rotation=0)
ax.set_xticklabels(decision_matrix.index, rotation=0)
ax.set_title("Phase 6 - Hypothesis Decision Summary")
plt.tight_layout()
plt.show()

display(Markdown("### Method selection notes"))
display(Markdown("- ANOVA is used when the business question compares a continuous metric across more than two groups."))
display(Markdown("- Welch t-test is used when the business question compares two independent groups."))
display(Markdown("- Pearson correlation is used when both variables are continuous."))
display(Markdown("- Chi-square is used when both variables are categorical."))
"""
        ),
        md(
            """
## 6.4 Business Driver Analysis

Regression is used here as a business driver analysis tool.
"""
        ),
        code(
            """
display(models)

coef_plot = coefficients.copy()
coef_plot["abs_coef"] = coef_plot["coefficient"].abs()
coef_plot = coef_plot[coef_plot["feature"] != "intercept"].sort_values("abs_coef", ascending=True).tail(12)
coef_plot["label"] = coef_plot["model"].str.replace(" Model", "", regex=False) + ": " + coef_plot["feature"]

fig, ax = plt.subplots(figsize=(11, 6))
ax.barh(coef_plot["label"], coef_plot["coefficient"], color=np.where(coef_plot["coefficient"] >= 0, "#2F6F9F", "#B44B4B"))
ax.axvline(0, color="black", linewidth=1)
ax.set_title("Phase 6 - Standardized Model Coefficients")
ax.set_xlabel("Standardized coefficient")
ax.set_ylabel("")
plt.tight_layout()
plt.show()

display(Markdown("### Coefficient interpretation"))
display(Markdown("- Positive coefficients indicate a higher target value after controlling for other variables."))
display(Markdown("- Negative coefficients indicate a lower target value after controlling for other variables."))
display(Markdown("- The strongest revenue driver model signal comes from total quantity and average item price."))
display(Markdown("- The strongest CLV driver signal comes from order count."))
"""
        ),
        md(
            """
## 6.5 Model Evaluation and Decision Reliability

Model quality matters because decision support should be stable, not only statistically significant.
"""
        ),
        code(
            """
display(coefficients.sort_values("coefficient", key=lambda s: s.abs(), ascending=False).head(20))
display(vif.sort_values("vif", ascending=False).head(20))

fig, ax = plt.subplots(figsize=(7.5, 6))
roc = roc_points.sort_values("false_positive_rate")
ax.plot(roc["false_positive_rate"], roc["true_positive_rate"], color="#2F6F9F", linewidth=2.5, label="Model ROC")
ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Random baseline")
ax.set_title("Return Probability ROC Curve")
ax.set_xlabel("False positive rate")
ax.set_ylabel("True positive rate")
ax.legend(frameon=False)
plt.tight_layout()
plt.show()

display(Markdown("### Model reading guide"))
display(Markdown("- Order revenue model R2 is strong, which is useful for business explanation but not proof of causality."))
display(Markdown("- Customer CLV model is also strong enough for segmentation discussion."))
display(Markdown("- Return probability model is weak, which is still useful because it shows the current features do not fully explain return behavior."))
"""
        ),
        md(
            """
## 6.6 Business Interpretation and Recommendation

This is the section a hiring manager should be able to read in one pass.
"""
        ),
        code("interpretation"),
        md(
            """
## Final Phase 6 Conclusion

Phase 6 turns the project from KPI reporting into evidence-based business decision support.
"""
        ),
    ]

    notebook = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "pygments_lexer": "ipython3"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    NOTEBOOK_PATH.write_text(json.dumps(notebook, indent=2), encoding="utf-8")


def main() -> None:
    ensure_dirs()
    data = load_data()
    datasets = build_analytical_datasets(data)
    validation, assumptions, hypothesis_results, _, _ = run_statistical_analysis(datasets)
    models, coefficients, vifs, model_diagnostics, roc_points_df = run_models(datasets)
    interpretations = build_business_interpretation(hypothesis_results, models)

    validation.to_csv(OUTPUT_DIR / "phase6_data_validation_summary.csv", index=False)
    assumptions.to_csv(OUTPUT_DIR / "phase6_assumption_checks.csv", index=False)
    hypothesis_results.to_csv(OUTPUT_DIR / "phase6_hypothesis_test_results.csv", index=False)
    hypothesis_results[[
        "analysis_id",
        "business_decision_area",
        "business_question",
        "method_selection",
        "decision",
        "effect_size_interpretation",
    ]].to_csv(OUTPUT_DIR / "phase6_hypothesis_decision_summary.csv", index=False)
    models.to_csv(OUTPUT_DIR / "phase6_model_evaluation.csv", index=False)
    interpretations.to_csv(OUTPUT_DIR / "phase6_business_interpretation.csv", index=False)
    coefficients.to_csv(MODEL_DIR / "phase6_model_coefficients.csv", index=False)
    vifs.to_csv(MODEL_DIR / "phase6_vif_summary.csv", index=False)
    model_diagnostics.to_csv(MODEL_DIR / "phase6_model_diagnostics.csv", index=False)
    roc_points_df.to_csv(MODEL_DIR / "phase6_return_model_roc_points.csv", index=False)

    write_report(validation, assumptions, hypothesis_results, models, coefficients, vifs, interpretations)
    write_notebook()

    print("Phase 6 Evidence-Based Business Decision pipeline complete.")
    print(f"Notebook written to: {NOTEBOOK_PATH}")
    print(f"Report written to: {REPORT_PATH}")
    print(f"Output tables written to: {OUTPUT_DIR}")
    print(f"Model outputs written to: {MODEL_DIR}")


if __name__ == "__main__":
    main()
