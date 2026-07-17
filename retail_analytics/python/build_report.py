"""
Build the final executive report for the retail analytics project.

The report is intentionally written as a business-facing project document.
It uses the CSV outputs already included in this package and regenerates:

- reports/executive_report.md
- reports/executive_report.pdf
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
FIGURE_DIR = PROJECT_ROOT / "figures"
REPORT_DIR = PROJECT_ROOT / "reports"
MD_PATH = REPORT_DIR / "executive_report.md"
PDF_PATH = REPORT_DIR / "executive_report.pdf"

BLUE = colors.HexColor("#1F4D78")
DARK = colors.HexColor("#111827")
MUTED = colors.HexColor("#4B5563")
LIGHT_BLUE = colors.HexColor("#E8EEF5")
LIGHT_GRAY = colors.HexColor("#F3F4F6")
MID_GRAY = colors.HexColor("#D1D5DB")
ORANGE = colors.HexColor("#D9822B")


def read_csv(relative_path: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / relative_path)


def money(value: float) -> str:
    value = float(value)
    if abs(value) >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:,.0f}"


def number(value: float, decimals: int = 0) -> str:
    return f"{float(value):,.{decimals}f}"


def pct(value: float, decimals: int = 1) -> str:
    value = float(value)
    if abs(value) <= 1:
        value *= 100
    return f"{value:.{decimals}f}%"


def lookup_metric(metrics: pd.DataFrame, metric_name: str) -> float:
    match = metrics.loc[metrics["metric"] == metric_name, "value"]
    if match.empty:
        raise KeyError(f"Missing metric: {metric_name}")
    return float(match.iloc[0])


def load_report_context() -> dict[str, object]:
    metrics = read_csv("phase_5_eda/phase_5_eda_key_metrics.csv")
    monthly = read_csv("phase_5_eda/sprint1_monthly_revenue.csv")
    stores = read_csv("phase_5_eda/sprint1_store_revenue.csv")
    abc = read_csv("phase_5_eda/sprint2_abc_summary.csv")
    categories = read_csv("phase_5_eda/sprint2_category_summary.csv")
    customers = read_csv("phase_5_eda/sprint3_customer_summary.csv")
    store_returns = read_csv("phase_5_eda/sprint4_store_return_rates.csv")
    category_returns = read_csv("phase_5_eda/sprint4_category_return_rates.csv")
    discount_buckets = read_csv("phase_5_eda/sprint5_discount_bucket_summary.csv")
    hyp = read_csv("phase_6_statistics/outputs/phase6_hypothesis_test_results.csv")
    model_eval = read_csv("phase_6_statistics/outputs/phase6_model_evaluation.csv")
    coefficients = read_csv("phase_6_statistics/models/phase6_model_coefficients.csv")
    pages = read_csv("powerbi/page_specifications.csv")

    monthly_full = monthly.copy()
    if len(monthly_full) > 1 and monthly_full.iloc[-1]["orders"] < monthly_full["orders"].median() * 0.5:
        monthly_full = monthly_full.iloc[:-1]

    repeat_rate = float((customers["order_count"] > 1).mean())
    top_store = stores.sort_values("payment_revenue", ascending=False).iloc[0]
    top_category = categories.sort_values("category_gross_revenue", ascending=False).iloc[0]
    top_return_store = store_returns.sort_values("return_rate_pct", ascending=False).iloc[0]
    top_return_category = category_returns.sort_values("return_rate_pct", ascending=False).iloc[0]
    a_class = abc.loc[abc["abc_class"] == "A"].iloc[0]
    b_class = abc.loc[abc["abc_class"] == "B"].iloc[0]
    c_class = abc.loc[abc["abc_class"] == "C"].iloc[0]

    model_lookup = {row.model: row for row in model_eval.itertuples(index=False)}
    revenue_model = model_lookup["Order Revenue Driver Model"]
    clv_model = model_lookup["Customer CLV Driver Model"]
    return_model = model_lookup["Return Probability Model"]

    top_revenue_drivers = coefficients[
        (coefficients["model"] == "Order Revenue Driver Model")
        & (coefficients["coefficient_type"] == "standardized_feature_units")
    ].copy()
    top_revenue_drivers["abs_coef"] = top_revenue_drivers["coefficient"].abs()
    top_revenue_drivers = top_revenue_drivers.sort_values("abs_coef", ascending=False).head(4)

    clv_drivers = coefficients[
        (coefficients["model"] == "Customer CLV Driver Model")
        & (coefficients["coefficient_type"] == "standardized_feature_units")
    ].copy()
    clv_drivers["abs_coef"] = clv_drivers["coefficient"].abs()
    clv_drivers = clv_drivers.sort_values("abs_coef", ascending=False).head(4)

    return {
        "metrics": metrics,
        "monthly": monthly,
        "monthly_full": monthly_full,
        "stores": stores,
        "abc": abc,
        "categories": categories,
        "customers": customers,
        "store_returns": store_returns,
        "category_returns": category_returns,
        "discount_buckets": discount_buckets,
        "hyp": hyp,
        "model_eval": model_eval,
        "coefficients": coefficients,
        "pages": pages,
        "payment_revenue": lookup_metric(metrics, "Payment Revenue"),
        "gross_revenue": lookup_metric(metrics, "Gross Revenue"),
        "total_orders": lookup_metric(metrics, "Total Orders"),
        "sold_products": lookup_metric(metrics, "Sold Products"),
        "active_customers": lookup_metric(metrics, "Active Customers"),
        "avg_clv": lookup_metric(metrics, "Average Historical CLV"),
        "late_shipment_rate": lookup_metric(metrics, "Late Shipment Rate"),
        "return_rate": lookup_metric(metrics, "Item-Level Return Rate"),
        "refund_amount": lookup_metric(metrics, "Total Refund Amount"),
        "promotion_usage_rate": lookup_metric(metrics, "Promotion Usage Rate"),
        "used_promotions": lookup_metric(metrics, "Used Promotions"),
        "repeat_rate": repeat_rate,
        "top_store": top_store,
        "top_category": top_category,
        "top_return_store": top_return_store,
        "top_return_category": top_return_category,
        "a_class": a_class,
        "b_class": b_class,
        "c_class": c_class,
        "revenue_model": revenue_model,
        "clv_model": clv_model,
        "return_model": return_model,
        "top_revenue_drivers": top_revenue_drivers,
        "clv_drivers": clv_drivers,
    }


def build_markdown(ctx: dict[str, object]) -> str:
    customers = ctx["customers"]
    monthly_full = ctx["monthly_full"]
    hyp = ctx["hyp"]
    pages = ctx["pages"]
    discount_buckets = ctx["discount_buckets"]

    reject_count = int((hyp["decision"] == "Reject H0").sum())
    total_tests = len(hyp)
    median_clv = customers["customer_payment_revenue"].median()
    p95_clv = customers["customer_payment_revenue"].quantile(0.95)
    avg_monthly_revenue = monthly_full["payment_revenue"].mean()
    avg_monthly_orders = monthly_full["orders"].mean()
    highest_discount = discount_buckets.sort_values("avg_discount", ascending=False).iloc[0]

    page_lines = []
    for row in pages.itertuples(index=False):
        page_lines.append(
            f"| {row.page_name} | {row.business_owner} | {row.core_question} | {row.target_decision} |"
        )

    hyp_lines = []
    for row in hyp.itertuples(index=False):
        hyp_lines.append(
            f"| {row.analysis_id} | {row.business_decision_area} | {row.decision} | "
            f"{row.effect_size_interpretation} |"
        )

    report = f"""# Retail Analytics Executive Report

## Executive Summary

This project reviews a retail business across five areas: sales, merchandise, customers, operations, and promotions. The purpose is not only to calculate KPIs, but to decide which numbers are useful for management and which ones need more evidence before they are used for decisions.

The dataset supports a solid view of revenue, orders, product performance, customer purchasing history, returns, refunds, shipments, discounts, and promotion records. It does not support every question a real retailer would ask. Margin, inventory, store cost, detailed customer demographics, lead time, and a clean promotion control group are not available. I have treated those gaps as part of the analysis rather than hiding them.

The business generated {money(ctx["payment_revenue"])} in collected payment revenue from {number(ctx["total_orders"])} orders. Item-level gross merchandise revenue was {money(ctx["gross_revenue"])}. These two numbers are related, but they should not be used interchangeably. The project therefore separates payment revenue, gross merchandise revenue, refunds, customer revenue, and promotion revenue throughout the SQL, Python analysis, statistics, dashboard design, and final recommendations.

The main conclusion is that the business is commercially active and reasonably diversified, but management needs a clearer KPI structure. Merchandise performance is spread across a broad product base, customer value is meaningfully different across buyers, operational risks are manageable but should be monitored by exception, and promotion reporting should remain cautious until the business has a proper control group or experiment design.

## 1. Project Background

The starting business question was:

> How is the retail business performing, and what should management do next based on the evidence?

I designed the project as an end-to-end analytics workflow rather than a single SQL or Python exercise. The workflow moves from business questions to KPI definitions, SQL outputs, Python EDA, statistical checks, Power BI dashboard planning, and final recommendations.

That order matters. In a retail project, the same word can mean different things depending on who is asking. A finance-style revenue question is not the same as a merchandise revenue question. A customer value question is not the same as a store performance question. Defining these differences early reduces the risk of building a dashboard that looks clean but mixes incompatible metrics.

## 2. Scope

### Included

- Sales performance: payment revenue, gross revenue, order count, AOV, monthly trend, store revenue.
- Merchandise performance: category revenue, supplier/product analysis, Pareto curve, ABC classification, long-tail monitoring.
- Customer analysis: active customers, order count, historical CLV, repeat behaviour, city-level customer value.
- Operations: shipments, late shipment rate, returns, refunds, store return rates, category return rates.
- Marketing: discount buckets, promotion records, promotion-linked monitoring, and the limits of promotion interpretation.

### Excluded

- Profitability and gross margin, because product cost and margin are not available.
- Inventory turnover and stockout analysis, because inventory history is not available.
- Store productivity by rent, labour, or store size, because those operating cost fields are not available.
- Demand forecasting, because the project focus is retrospective business analytics.
- Causal promotion lift, because the available data does not contain a valid control group.

## 3. Stakeholders and Questions

| Stakeholder | Main question | Main output |
|---|---|---|
| Executive team | Is the business performing steadily? | Revenue, orders, AOV, customer count, return and shipment risk |
| Merchandise manager | Which products and categories drive sales? | Category revenue, ABC class, top products, supplier view |
| CRM team | Which customers create value? | Historical CLV, repeat behaviour, customer ranking |
| Operations manager | Where are returns and shipment risks appearing? | Store/category return rates, late shipment monitoring, refund amount |
| Marketing manager | Do promotions look useful, and what can we claim? | Discount bucket monitoring and promotion analysis with limitations |

## 4. Method

The project uses a simple division of labour:

| Layer | Role in the project |
|---|---|
| SQL | Build the main business aggregations and keep KPI definitions consistent |
| Python EDA | Explore distributions, concentration, outliers, and relationships |
| Statistics | Test whether selected differences are meaningful and whether models are useful |
| Power BI design | Turn the analysis into pages that different business owners can use |
| Executive report | Summarise the evidence, decisions, limitations, and next steps |

The SQL layer is organised around five business sprints: Executive Sales, Merchandise, Customer, Operations, and Marketing. Python reads the prepared outputs and focuses on exploration and validation. This avoids the common problem where SQL and Python separately calculate the same KPI and produce slightly different numbers.

## 5. Revenue Governance

Revenue is the most important metric in the project, so I kept the definitions separate.

| Metric | Meaning | Used for |
|---|---|---|
| Payment Revenue | Money collected at order level | Executive and finance-style monitoring |
| Gross Merchandise Revenue | Item-level sales value before refunds | Product, category, and supplier analysis |
| Refund Amount | Money returned to customers | Operations and return-risk analysis |
| Customer Revenue | Historical customer spend | CLV and customer ranking |
| Promotion Revenue | Revenue linked to promotion records | Marketing and promotion monitoring |

This is not just a naming choice. A dashboard that uses one generic "revenue" number can easily create confusion. In this project, collected revenue is used when the question is about business scale, while gross merchandise revenue is used when the question is about product or category performance.

## 6. Sales Performance

Payment revenue was {money(ctx["payment_revenue"])} across {number(ctx["total_orders"])} orders. Gross merchandise revenue was {money(ctx["gross_revenue"])}. Across the full months in the analysis window, average monthly payment revenue was about {money(avg_monthly_revenue)} and average monthly order volume was about {number(avg_monthly_orders)} orders.

The store network is not overly dependent on one flagship location. The highest payment-revenue store in the output is Store {int(ctx["top_store"].store_id)} in {ctx["top_store"].city}, with {money(ctx["top_store"].payment_revenue)} from {number(ctx["top_store"].orders)} orders. That is meaningful, but it is not large enough to suggest the business is carried by one store alone.

The main sales recommendation is to keep an executive dashboard focused on a small set of KPIs: Payment Revenue, Gross Merchandise Revenue, Orders, Payment AOV, Gross AOV, Active Customers, Late Shipment Rate, and Return Rate. More detailed cuts belong in drill-through pages rather than on the first page.

## 7. Merchandise Performance

The merchandise view shows a broad product portfolio. The dataset contains {number(ctx["sold_products"])} sold products. ABC analysis shows that Class A products account for {pct(ctx["a_class"].revenue_share_pct)} of revenue, but this threshold requires {number(ctx["a_class"].product_count)} products. Class B contains {number(ctx["b_class"].product_count)} products and Class C contains {number(ctx["c_class"].product_count)} products.

This means the business is not a simple "few hero products" story. The top category is {ctx["top_category"].category_name}, with {money(ctx["top_category"].category_gross_revenue)} in gross merchandise revenue and {number(ctx["top_category"].quantity_sold)} units sold. Several other categories sit close behind it, so category management should focus on portfolio structure rather than only the single top category.

The recommended merchandise workflow is:

- Track category revenue and quantity together.
- Use ABC class to separate core products from long-tail products.
- Review long-tail SKUs for productivity, but avoid cutting products only because they are not top-ranked.
- Add margin data later before making true profitability decisions.

## 8. Customer Analytics

The customer base contains {number(ctx["active_customers"])} active customers. Average historical CLV is {money(ctx["avg_clv"])}, while median customer revenue is {money(median_clv)} and the 95th percentile is {money(p95_clv)}. The repeat purchase rate is {pct(ctx["repeat_rate"])}.

The main customer story is not only that repeat customers matter. It is that customer value should be managed as a lifecycle: acquisition, activation, retention, and value. The current dataset is strongest on retention and historical value. It is weaker on acquisition channel, demographic segmentation, and churn risk because those fields are not available.

The CLV model supports this view. The customer CLV driver model achieved an R-squared of {ctx["clv_model"].r2:.3f}. Order count is the clearest driver in the coefficient output, which is consistent with a practical CRM interpretation: customers who buy more often generate more value. This sounds obvious, but it is exactly the kind of simple relationship that should be monitored before building more complex segmentation.

## 9. Operations and Returns

The item-level return rate is {pct(ctx["return_rate"])} and total refund amount is {money(ctx["refund_amount"])}. Late shipment rate is {pct(ctx["late_shipment_rate"])}. The highest return-rate store in the output is Store {int(ctx["top_return_store"].store_id)} in {ctx["top_return_store"].city}, with a return rate of {pct(ctx["top_return_store"].return_rate_pct)}. The highest return-rate category is {ctx["top_return_category"].category_name}, at {pct(ctx["top_return_category"].return_rate_pct)}.

The return rate does not look extreme at the aggregate level, but averages can hide small pockets of risk. For that reason, operations should use store and category exception monitoring. A return rate that is only slightly above average can still matter if the category has high volume or the store has other fulfilment issues.

The current data does not include exact shipment lead time, warehouse information, courier details, or reason codes for returns. Those missing fields are important. Without them, the analysis can identify where risk appears, but it cannot fully explain why the risk exists.

## 10. Marketing and Promotion Analysis

Promotion analysis is the easiest place to overclaim, so I treated it carefully. The promotion fields are useful for monitoring discounts and promotion-linked results, but they do not provide a clean control group. The current key metrics show promotion usage at {pct(ctx["promotion_usage_rate"])} across {number(ctx["used_promotions"])} promotions, which means the project should not claim causal promotion lift.

Discount bucket analysis is still useful. The highest average discount bucket is {highest_discount.discount_bucket}, with average discount of {pct(highest_discount.avg_discount)} and AOV of {money(highest_discount.aov)}. However, a difference in AOV by discount bucket is not the same as proof that discounts caused higher sales. Customers, products, order mix, and campaign timing may all affect the result.

The recommendation is to use the current dashboard for promotion monitoring, then design a better test before making budget decisions. A future promotion test should include either a holdout group, matched control group, or A/B test design.

## 11. Statistical Evidence

The statistical phase tested nine business questions. {reject_count} out of {total_tests} tests rejected the null hypothesis. The important point is not the count itself, but whether each result has practical business meaning.

| Test | Decision area | Decision | Practical effect |
|---|---|---|---|
{chr(10).join(hyp_lines)}

Several tests were not statistically significant or had negligible practical effects. That is still useful. It means the report does not force a story where the data does not support one. For example, monthly revenue and city-level store revenue differences did not show strong evidence of meaningful differences. Supplier portfolio management and customer retention showed stronger evidence and are better candidates for management attention.

## 12. Model Review

The order revenue driver model performed strongly, with R-squared of {ctx["revenue_model"].r2:.3f} and adjusted R-squared of {ctx["revenue_model"].adjusted_r2:.3f}. The main drivers were quantity and item price, which is consistent with the business logic of item-level revenue.

The customer CLV model had R-squared of {ctx["clv_model"].r2:.3f}. It is useful for explaining historical customer value, especially through order count, but it should not be treated as a full churn or lifetime-value forecasting model because acquisition channel, demographics, and future behaviour are missing.

The return probability model did not perform well. Its AUC was {ctx["return_model"].auc:.3f}, which is close to random classification. That is an important result. It suggests that the available features are not enough to predict item returns reliably. Instead of forcing a weak predictive model into production, operations should collect better return reason, fulfilment, lead-time, and product-condition fields.

## 13. Dashboard Design

The Power BI dashboard should not be one page of generic charts. It should follow the same business-owner structure used in the analysis.

| Page | Owner | Core question | Decision supported |
|---|---|---|---|
{chr(10).join(page_lines)}

The first page should be kept simple: KPI cards, revenue trend, store/city view, and a short insight panel. The deeper analysis belongs in the Merchandise, Customer, Operations, and Marketing pages. Drill-through pages should support Store Detail, Product Detail, Category Detail, Customer Detail, and Promotion Detail views.

## 14. Recommendations

| Priority | Recommendation | Owner | Why it matters |
|---|---|---|---|
| High | Lock revenue definitions before dashboard publishing | Executive / BI | Prevents payment revenue, gross revenue, refunds, and promotion revenue from being mixed |
| High | Build a repeat-customer and CLV monitoring view | CRM | Customer value is uneven and order count is a strong CLV driver |
| High | Redesign promotion measurement before claiming uplift | Marketing | Current promotion data does not support causal claims |
| Medium | Use ABC and long-tail monitoring for merchandise review | Merchandise | Revenue is spread across many products, not only a small hero group |
| Medium | Monitor return and shipment exceptions by store and category | Operations | Aggregate return rate is manageable, but store/category pockets need review |
| Long term | Add margin, inventory, and customer demographics | Leadership | These fields are needed for profitability, inventory, churn, and deeper segmentation |

## 15. Limitations

The report is useful, but it has clear boundaries:

- No margin or cost data, so the project cannot answer profitability questions.
- No inventory data, so it cannot calculate inventory turnover, stockouts, or sell-through.
- No true promotion control group, so it cannot claim causal promotion lift.
- No detailed customer demographics or acquisition channels, so customer modelling is limited.
- No fulfilment lead time, courier, warehouse, or return reason fields, so operational root-cause analysis is incomplete.
- The analysis is based on available historical data and should be updated if new business rules or source-system definitions change.

## 16. Next Steps

The next version of the project should focus less on adding more charts and more on improving the decision layer:

1. Build the Power BI dashboard from the current page specifications and measure catalogue.
2. Add margin and inventory tables if available.
3. Create a retention cohort view for customer lifecycle analysis.
4. Design a proper promotion test with a control group.
5. Add operational reason codes for returns and late shipments.
6. Add lightweight automated checks for revenue definitions and key SQL outputs.

## 17. Final Project Outcome

The final value of the project is the full workflow. SQL defines the business metrics, Python explores the patterns, statistics checks the evidence, the dashboard translates the analysis for business owners, and this report turns the findings into management actions.

That is the main portfolio point: this is not just a collection of SQL queries or charts. It is a retail analytics workflow that starts with business questions and ends with decisions.
"""
    return report


def make_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=30,
            textColor=BLUE,
            alignment=TA_CENTER,
            spaceAfter=16,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=16,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=18,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=BLUE,
            spaceBefore=14,
            spaceAfter=7,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=DARK,
            spaceBefore=10,
            spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=13.3,
            textColor=DARK,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.4,
            textColor=MUTED,
        ),
        "quote": ParagraphStyle(
            "Quote",
            parent=base["BodyText"],
            fontName="Helvetica-Oblique",
            fontSize=10,
            leading=14,
            textColor=DARK,
            leftIndent=16,
            rightIndent=16,
            borderColor=LIGHT_BLUE,
            borderWidth=1,
            borderPadding=8,
            spaceBefore=8,
            spaceAfter=10,
        ),
        "table": ParagraphStyle(
            "Table",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.2,
            leading=9.2,
            textColor=DARK,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.1,
            leading=8.8,
            textColor=colors.white,
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)


def bullet_list(items: list[str], styles: dict[str, ParagraphStyle]) -> ListFlowable:
    rows = [[p(f"- {item}", styles["body"])] for item in items]
    t = Table(rows, colWidths=[6.35 * inch], hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return t


def table(
    rows: list[list[object]],
    widths: list[float],
    styles: dict[str, ParagraphStyle],
    header: bool = True,
    font_size: float | None = None,
) -> Table:
    cell_style = styles["table"]
    header_style = styles["table_header"]
    if font_size is not None:
        cell_style = ParagraphStyle(
            f"Table{font_size}",
            parent=cell_style,
            fontSize=font_size,
            leading=font_size + 2,
        )
    data = []
    for r_index, row in enumerate(rows):
        style = header_style if header and r_index == 0 else cell_style
        data.append([p(str(cell), style) for cell in row])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE if header else colors.white),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white if header else DARK),
                ("GRID", (0, 0), (-1, -1), 0.35, MID_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
            ]
        )
    )
    return t


def metric_table(ctx: dict[str, object], styles: dict[str, ParagraphStyle]) -> Table:
    rows = [
        ["Metric", "Value", "Why it matters"],
        ["Payment Revenue", money(ctx["payment_revenue"]), "Collected order-level revenue"],
        ["Gross Merchandise Revenue", money(ctx["gross_revenue"]), "Item-level merchandise value"],
        ["Orders", number(ctx["total_orders"]), "Business transaction volume"],
        ["Sold Products", number(ctx["sold_products"]), "Breadth of active merchandise"],
        ["Active Customers", number(ctx["active_customers"]), "Customer base in the analysis"],
        ["Item Return Rate", pct(ctx["return_rate"]), "Operational risk signal"],
    ]
    return table(rows, [1.65 * inch, 1.25 * inch, 3.25 * inch], styles)


def add_image(story: list, path: Path, caption: str, styles: dict[str, ParagraphStyle], max_width: float = 6.6 * inch) -> None:
    if not path.exists():
        return
    img = Image(str(path))
    scale = min(max_width / img.drawWidth, 1)
    img.drawWidth *= scale
    img.drawHeight *= scale
    story.append(Spacer(1, 5))
    story.append(img)
    story.append(p(caption, styles["small"]))
    story.append(Spacer(1, 6))


def build_pdf(ctx: dict[str, object]) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    styles = make_styles()
    story = []

    monthly_full = ctx["monthly_full"]
    customers = ctx["customers"]
    hyp = ctx["hyp"]
    pages = ctx["pages"]
    discount_buckets = ctx["discount_buckets"]

    median_clv = customers["customer_payment_revenue"].median()
    p95_clv = customers["customer_payment_revenue"].quantile(0.95)
    avg_monthly_revenue = monthly_full["payment_revenue"].mean()
    avg_monthly_orders = monthly_full["orders"].mean()
    highest_discount = discount_buckets.sort_values("avg_discount", ascending=False).iloc[0]
    reject_count = int((hyp["decision"] == "Reject H0").sum())

    story.append(Spacer(1, 0.65 * inch))
    story.append(p("Retail Analytics Executive Report", styles["title"]))
    story.append(
        p(
            "Sales, merchandise, customer, operations, and promotion analysis based on SQL, Python, statistical checks, and dashboard planning.",
            styles["subtitle"],
        )
    )
    story.append(metric_table(ctx, styles))
    story.append(Spacer(1, 14))
    story.append(
        p(
            "The report is written for portfolio review and for a business audience. It focuses on what the numbers mean, what should be monitored, and where the data is not strong enough to support a claim.",
            styles["body"],
        )
    )
    story.append(PageBreak())

    story.append(p("Executive Summary", styles["h1"]))
    story.append(
        p(
            f"This project reviews a retail business across sales, merchandise, customers, operations, and promotions. The business generated {money(ctx['payment_revenue'])} in collected payment revenue from {number(ctx['total_orders'])} orders, with {money(ctx['gross_revenue'])} in gross merchandise revenue. These two numbers are deliberately kept separate because they answer different management questions.",
            styles["body"],
        )
    )
    story.append(
        p(
            "The analysis shows a commercially active business with a broad product base, meaningful differences in customer value, manageable but visible operational risk, and promotion data that should be treated carefully. The strongest recommendation is to keep KPI definitions clear before the dashboard is used for management decisions.",
            styles["body"],
        )
    )
    story.append(
        p(
            "The main caution is that several attractive business questions cannot be answered from the available fields. Margin, inventory, store cost, fulfilment lead time, customer demographics, and a promotion control group are missing. Those gaps do not weaken the project; they define the boundary of what can be claimed responsibly.",
            styles["body"],
        )
    )
    story.append(p("Project Background", styles["h1"]))
    story.append(p("How is the retail business performing, and what should management do next based on the evidence?", styles["quote"]))
    story.append(
        p(
            "I designed the project as an end-to-end analytics workflow rather than a single SQL or Python exercise. The workflow moves from business questions to KPI definitions, SQL outputs, Python EDA, statistical checks, Power BI dashboard planning, and final recommendations.",
            styles["body"],
        )
    )
    story.append(
        p(
            "That order matters. A finance-style revenue question is not the same as a merchandise revenue question. A customer value question is not the same as a store performance question. Defining these differences early reduces the risk of building a dashboard that looks clean but mixes incompatible metrics.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Scope and Stakeholders", styles["h1"]))
    story.append(p("Included in the analysis", styles["h2"]))
    story.append(
        bullet_list(
            [
                "Sales performance: payment revenue, gross revenue, orders, AOV, monthly trend, and store revenue.",
                "Merchandise performance: category revenue, supplier/product analysis, Pareto curve, ABC class, and long-tail monitoring.",
                "Customer analysis: active customers, order count, historical CLV, repeat behaviour, and city-level customer value.",
                "Operations: shipments, late shipment rate, returns, refunds, store return rates, and category return rates.",
                "Marketing: discount buckets, promotion records, promotion-linked monitoring, and promotion-analysis limitations.",
            ],
            styles,
        )
    )
    story.append(p("Excluded from the analysis", styles["h2"]))
    story.append(
        bullet_list(
            [
                "Profitability and gross margin, because product cost and margin are not available.",
                "Inventory turnover and stockout analysis, because inventory history is not available.",
                "Demand forecasting, because the project focus is retrospective business analytics.",
                "Causal promotion lift, because the available data does not contain a valid control group.",
            ],
            styles,
        )
    )
    stakeholder_rows = [
        ["Stakeholder", "Main question", "Main output"],
        ["Executive team", "Is the business performing steadily?", "Revenue, orders, AOV, customers, risk KPIs"],
        ["Merchandise manager", "Which products and categories drive sales?", "Category revenue, ABC class, top products"],
        ["CRM team", "Which customers create value?", "Historical CLV, repeat behaviour, customer ranking"],
        ["Operations manager", "Where are returns and shipment risks appearing?", "Store/category return rates, refunds"],
        ["Marketing manager", "Do promotions look useful, and what can we claim?", "Discount monitoring and promotion limits"],
    ]
    story.append(table(stakeholder_rows, [1.35 * inch, 2.55 * inch, 2.35 * inch], styles))

    story.append(PageBreak())
    story.append(p("Method and Data Flow", styles["h1"]))
    story.append(
        p(
            "The project uses a practical division of labour. SQL builds the main business aggregations and keeps KPI definitions consistent. Python explores distributions, concentration, outliers, and relationships. Statistics checks whether selected differences are meaningful and whether models are useful. The dashboard design translates the analysis into pages for different business owners.",
            styles["body"],
        )
    )
    method_rows = [
        ["Layer", "Role in the project"],
        ["SQL", "Build the main business aggregations and maintain KPI definitions"],
        ["Python EDA", "Explore patterns, distribution shape, concentration, and chart outputs"],
        ["Statistics", "Test selected business questions and review model usefulness"],
        ["Power BI plan", "Design dashboard pages, measures, owners, and drill-through views"],
        ["Executive report", "Summarise the evidence, decisions, limitations, and next steps"],
    ]
    story.append(table(method_rows, [1.45 * inch, 4.8 * inch], styles))
    story.append(p("Revenue Governance", styles["h1"]))
    revenue_rows = [
        ["Metric", "Meaning", "Used for"],
        ["Payment Revenue", "Money collected at order level", "Executive and finance-style monitoring"],
        ["Gross Merchandise Revenue", "Item-level sales value before refunds", "Product, category, and supplier analysis"],
        ["Refund Amount", "Money returned to customers", "Operations and return-risk analysis"],
        ["Customer Revenue", "Historical customer spend", "CLV and customer ranking"],
        ["Promotion Revenue", "Revenue linked to promotion records", "Marketing and promotion monitoring"],
    ]
    story.append(table(revenue_rows, [1.55 * inch, 2.45 * inch, 2.25 * inch], styles))
    story.append(
        p(
            "This is the most important governance choice in the project. Collected revenue is used when the question is about business scale, while gross merchandise revenue is used when the question is about product or category performance.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Sales Performance", styles["h1"]))
    story.append(
        p(
            f"Payment revenue was {money(ctx['payment_revenue'])} across {number(ctx['total_orders'])} orders. Gross merchandise revenue was {money(ctx['gross_revenue'])}. Across the full months in the analysis window, average monthly payment revenue was about {money(avg_monthly_revenue)} and average monthly order volume was about {number(avg_monthly_orders)} orders.",
            styles["body"],
        )
    )
    story.append(
        p(
            f"The highest payment-revenue store in the output is Store {int(ctx['top_store'].store_id)} in {ctx['top_store'].city}, with {money(ctx['top_store'].payment_revenue)} from {number(ctx['top_store'].orders)} orders. This is meaningful, but it does not suggest that the business is carried by one store alone.",
            styles["body"],
        )
    )
    add_image(
        story,
        FIGURE_DIR / "phase_8_report_png" / "phase8_revenue_evidence.png",
        "Revenue evidence snapshot used in the final reporting layer.",
        styles,
    )
    story.append(
        p(
            "Management action: keep the executive dashboard focused on Payment Revenue, Gross Merchandise Revenue, Orders, AOV, Active Customers, Late Shipment Rate, and Return Rate. Put the detailed cuts into drill-through pages.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Merchandise Performance", styles["h1"]))
    story.append(
        p(
            f"The merchandise view shows a broad product portfolio. The dataset contains {number(ctx['sold_products'])} sold products. Class A products account for {pct(ctx['a_class'].revenue_share_pct)} of revenue, but this threshold requires {number(ctx['a_class'].product_count)} products. Class B contains {number(ctx['b_class'].product_count)} products and Class C contains {number(ctx['c_class'].product_count)} products.",
            styles["body"],
        )
    )
    story.append(
        p(
            f"The top category is {ctx['top_category'].category_name}, with {money(ctx['top_category'].category_gross_revenue)} in gross merchandise revenue and {number(ctx['top_category'].quantity_sold)} units sold. Several categories sit close behind it, so category management should focus on portfolio structure rather than only the single top category.",
            styles["body"],
        )
    )
    abc_rows = [["ABC class", "Product count", "Revenue", "Revenue share"]]
    for row in ctx["abc"].itertuples(index=False):
        abc_rows.append([row.abc_class, number(row.product_count), money(row.revenue), pct(row.revenue_share_pct)])
    story.append(table(abc_rows, [1.1 * inch, 1.5 * inch, 1.65 * inch, 1.55 * inch], styles))
    story.append(p("Recommended merchandise workflow", styles["h2"]))
    story.append(
        bullet_list(
            [
                "Track category revenue and quantity together.",
                "Use ABC class to separate core products from long-tail products.",
                "Review long-tail SKUs for productivity, but avoid cutting products only because they are not top-ranked.",
                "Add margin data before making true profitability decisions.",
            ],
            styles,
        )
    )

    story.append(PageBreak())
    story.append(p("Customer Analytics", styles["h1"]))
    story.append(
        p(
            f"The customer base contains {number(ctx['active_customers'])} active customers. Average historical CLV is {money(ctx['avg_clv'])}, while median customer revenue is {money(median_clv)} and the 95th percentile is {money(p95_clv)}. The repeat purchase rate is {pct(ctx['repeat_rate'])}.",
            styles["body"],
        )
    )
    story.append(
        p(
            "The main customer story is a lifecycle story: acquisition, activation, retention, and value. The current dataset is strongest on retention and historical value. It is weaker on acquisition channel, demographics, and churn risk because those fields are not available.",
            styles["body"],
        )
    )
    story.append(
        p(
            f"The customer CLV driver model achieved an R-squared of {ctx['clv_model'].r2:.3f}. Order count is the clearest driver in the coefficient output, which supports a practical CRM interpretation: customers who buy more often generate more value.",
            styles["body"],
        )
    )
    clv_rows = [["Driver", "Standardized coefficient"]]
    for row in ctx["clv_drivers"].itertuples(index=False):
        clv_rows.append([row.feature, f"{row.coefficient:.2f}"])
    story.append(table(clv_rows, [3.2 * inch, 2.0 * inch], styles))
    story.append(
        p(
            "Management action: build a repeat-customer and CLV monitoring view before moving into advanced churn modelling. The available data supports historical value monitoring better than true churn prediction.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Operations and Returns", styles["h1"]))
    story.append(
        p(
            f"The item-level return rate is {pct(ctx['return_rate'])} and total refund amount is {money(ctx['refund_amount'])}. Late shipment rate is {pct(ctx['late_shipment_rate'])}. The highest return-rate store is Store {int(ctx['top_return_store'].store_id)} in {ctx['top_return_store'].city}, with a return rate of {pct(ctx['top_return_store'].return_rate_pct)}. The highest return-rate category is {ctx['top_return_category'].category_name}, at {pct(ctx['top_return_category'].return_rate_pct)}.",
            styles["body"],
        )
    )
    return_rows = [
        ["Area", "Highest-risk item in current output", "Rate"],
        ["Store", f"Store {int(ctx['top_return_store'].store_id)} - {ctx['top_return_store'].city}", pct(ctx["top_return_store"].return_rate_pct)],
        ["Category", ctx["top_return_category"].category_name, pct(ctx["top_return_category"].return_rate_pct)],
        ["Overall", "Item-level return rate", pct(ctx["return_rate"])],
    ]
    story.append(table(return_rows, [1.2 * inch, 3.2 * inch, 1.35 * inch], styles))
    story.append(
        p(
            "The aggregate return rate is manageable, but averages can hide pockets of risk. Operations should monitor stores and categories as exceptions, especially where return rate and volume are both high.",
            styles["body"],
        )
    )
    story.append(
        p(
            "The current data does not include exact shipment lead time, courier, warehouse, or return reason fields. The analysis can identify where risk appears, but it cannot fully explain why it exists.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Marketing and Promotion Analysis", styles["h1"]))
    story.append(
        p(
            f"Promotion analysis is the easiest place to overclaim, so this report treats it carefully. The promotion fields are useful for monitoring discounts and promotion-linked results, but the data does not provide a clean control group. Current key metrics show promotion usage at {pct(ctx['promotion_usage_rate'])} across {number(ctx['used_promotions'])} promotions.",
            styles["body"],
        )
    )
    story.append(
        p(
            f"Discount bucket analysis is still useful. The highest average discount bucket is {highest_discount.discount_bucket}, with average discount of {pct(highest_discount.avg_discount)} and AOV of {money(highest_discount.aov)}. However, a difference in AOV by discount bucket is not proof that the discount caused the difference.",
            styles["body"],
        )
    )
    discount_rows = [["Discount bucket", "Orders", "Payment revenue", "AOV", "Avg discount"]]
    for row in discount_buckets.itertuples(index=False):
        discount_rows.append([row.discount_bucket, number(row.orders), money(row.payment_revenue), money(row.aov), pct(row.avg_discount)])
    story.append(table(discount_rows, [1.15 * inch, 1.0 * inch, 1.5 * inch, 1.05 * inch, 1.05 * inch], styles, font_size=6.8))
    story.append(
        p(
            "Management action: use the current dashboard for promotion monitoring, then design a holdout group, matched control group, or A/B test before making budget decisions based on promotion uplift.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Statistical Evidence", styles["h1"]))
    story.append(
        p(
            f"The statistical phase tested nine business questions. {reject_count} out of {len(hyp)} tests rejected the null hypothesis. The important point is not the count itself, but whether each result has practical business meaning.",
            styles["body"],
        )
    )
    hyp_rows = [["Test", "Decision area", "Decision", "Practical effect"]]
    for row in hyp.itertuples(index=False):
        hyp_rows.append([row.analysis_id, row.business_decision_area, row.decision, row.effect_size_interpretation])
    story.append(table(hyp_rows, [0.55 * inch, 2.15 * inch, 1.2 * inch, 2.15 * inch], styles, font_size=6.3))
    story.append(
        p(
            "Several tests were not statistically significant or had negligible practical effects. That is useful because it prevents the report from forcing a story that the data does not support. Supplier portfolio management and customer retention showed stronger evidence and are better candidates for management attention.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Model Review", styles["h1"]))
    story.append(
        p(
            f"The order revenue driver model performed strongly, with R-squared of {ctx['revenue_model'].r2:.3f} and adjusted R-squared of {ctx['revenue_model'].adjusted_r2:.3f}. The main drivers were quantity and item price, which matches the business logic of item-level revenue.",
            styles["body"],
        )
    )
    story.append(
        p(
            f"The customer CLV model had R-squared of {ctx['clv_model'].r2:.3f}. It is useful for explaining historical customer value, especially through order count, but it should not be treated as a full churn or lifetime-value forecasting model.",
            styles["body"],
        )
    )
    story.append(
        p(
            f"The return probability model had AUC of {ctx['return_model'].auc:.3f}, close to random classification. This is an important result. It suggests the available fields are not enough to predict returns reliably, so the next step should be better operational data rather than a more complicated model.",
            styles["body"],
        )
    )
    driver_rows = [["Revenue driver", "Standardized coefficient"]]
    for row in ctx["top_revenue_drivers"].itertuples(index=False):
        driver_rows.append([row.feature, f"{row.coefficient:.2f}"])
    story.append(table(driver_rows, [3.2 * inch, 2.0 * inch], styles))
    add_image(
        story,
        FIGURE_DIR / "phase_8_report_png" / "phase8_model_evidence.png",
        "Model evidence snapshot. Revenue and CLV models explain a useful amount of variance; the return model is weak.",
        styles,
    )

    story.append(PageBreak())
    story.append(p("Dashboard Design", styles["h1"]))
    story.append(
        p(
            "The Power BI dashboard should not be one page of generic charts. It should follow the same business-owner structure used in the analysis: Executive Sales, Merchandise, Customer, Operations, and Marketing.",
            styles["body"],
        )
    )
    page_rows = [["Page", "Owner", "Core question", "Decision supported"]]
    for row in pages.itertuples(index=False):
        page_rows.append([row.page_name, row.business_owner, row.core_question, row.target_decision])
    story.append(table(page_rows, [1.2 * inch, 1.35 * inch, 2.0 * inch, 1.75 * inch], styles, font_size=6.3))
    story.append(
        p(
            "The first page should stay simple: KPI cards, revenue trend, store/city view, and a short insight panel. Detailed exploration belongs in the later pages and drill-through views.",
            styles["body"],
        )
    )

    story.append(PageBreak())
    story.append(p("Recommendations", styles["h1"]))
    recommendation_rows = [
        ["Priority", "Recommendation", "Owner", "Why it matters"],
        ["High", "Lock revenue definitions before dashboard publishing", "Executive / BI", "Prevents payment revenue, gross revenue, refunds, and promotion revenue from being mixed"],
        ["High", "Build a repeat-customer and CLV monitoring view", "CRM", "Customer value is uneven and order count is a strong CLV driver"],
        ["High", "Redesign promotion measurement before claiming uplift", "Marketing", "Current promotion data does not support causal claims"],
        ["Medium", "Use ABC and long-tail monitoring for merchandise review", "Merchandise", "Revenue is spread across many products, not only a small hero group"],
        ["Medium", "Monitor return and shipment exceptions by store and category", "Operations", "Aggregate return rate is manageable, but pockets need review"],
        ["Long term", "Add margin, inventory, and customer demographics", "Leadership", "Needed for profitability, inventory, churn, and deeper segmentation"],
    ]
    story.append(table(recommendation_rows, [0.8 * inch, 2.05 * inch, 1.0 * inch, 2.15 * inch], styles, font_size=6.4))
    add_image(
        story,
        FIGURE_DIR / "phase_8_report_png" / "phase8_recommendation_roadmap.png",
        "Recommendation roadmap used to translate findings into short-term and long-term actions.",
        styles,
    )

    story.append(PageBreak())
    story.append(p("Limitations", styles["h1"]))
    story.append(
        bullet_list(
            [
                "No margin or cost data, so the project cannot answer profitability questions.",
                "No inventory data, so it cannot calculate inventory turnover, stockouts, or sell-through.",
                "No true promotion control group, so it cannot claim causal promotion lift.",
                "No detailed customer demographics or acquisition channels, so customer modelling is limited.",
                "No fulfilment lead time, courier, warehouse, or return reason fields, so operational root-cause analysis is incomplete.",
                "The analysis is based on available historical data and should be updated if source-system definitions change.",
            ],
            styles,
        )
    )
    story.append(p("Next Steps", styles["h1"]))
    story.append(
        bullet_list(
            [
                "Build the Power BI dashboard from the current page specifications and measure catalogue.",
                "Add margin and inventory tables if available.",
                "Create a retention cohort view for customer lifecycle analysis.",
                "Design a promotion test with a control group.",
                "Add operational reason codes for returns and late shipments.",
                "Add lightweight automated checks for revenue definitions and key SQL outputs.",
            ],
            styles,
        )
    )
    story.append(p("Final Project Outcome", styles["h1"]))
    story.append(
        p(
            "The final value of the project is the full workflow. SQL defines the business metrics, Python explores the patterns, statistics checks the evidence, the dashboard translates the analysis for business owners, and this report turns the findings into management actions.",
            styles["body"],
        )
    )
    story.append(
        p(
            "That is the main portfolio point: this is not just a collection of SQL queries or charts. It is a retail analytics workflow that starts with business questions and ends with decisions.",
            styles["body"],
        )
    )

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.62 * inch,
        title="Retail Analytics Executive Report",
        author="Retail Analytics Portfolio",
    )

    def draw_footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(MID_GRAY)
        canvas.setLineWidth(0.4)
        canvas.line(0.55 * inch, 0.42 * inch, A4[0] - 0.55 * inch, 0.42 * inch)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(0.55 * inch, 0.25 * inch, "Retail Analytics Executive Report")
        canvas.drawRightString(A4[0] - 0.55 * inch, 0.25 * inch, f"Page {doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ctx = load_report_context()
    MD_PATH.write_text(build_markdown(ctx), encoding="utf-8")
    build_pdf(ctx)
    print(f"Wrote {MD_PATH}")
    print(f"Wrote {PDF_PATH}")


if __name__ == "__main__":
    main()
