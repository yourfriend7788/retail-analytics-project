# SQL Governance, Join Policy, and Traceability

## Purpose

This document records the SQL governance rules used in the project. It was added after the enterprise audit to make grain, joins, revenue definitions, validation, performance, and downstream traceability explicit.

## Grain Policy

| Analytical Object | Grain | Notes |
|---|---|---|
| Orders | One row per order | Used for order count, order date, customer, store, and promotion flags |
| Order Items | One row per item line | Used for gross merchandise revenue, product, category, supplier, and item-level returns |
| Payments | One row per payment transaction where supported | Used for payment revenue and payment method analysis |
| Returns | One row per return event or return item where supported | Used for return rate and refund analysis |
| Customers | One row per customer | Used for CLV, repeat purchase, ranking, and segmentation |
| Products | One row per product | Used as a dimension for category, supplier, and product portfolio analysis |

## Join Policy

| Relationship | Expected Cardinality | Business Use |
|---|---|---|
| Customers -> Orders | 1 to many | Customer order history and CLV |
| Stores -> Orders | 1 to many | Store performance and operations |
| Orders -> Order Items | 1 to many | Item-level revenue and product analytics |
| Products -> Order Items | 1 to many | Category, supplier, and product analysis |
| Orders -> Payments | 1 to many or 1 to 1 depending on data | Payment revenue and payment method analysis |
| Order Items -> Returns | 1 to 0/1 or 1 to many depending on data | Item-level return analysis |
| Orders -> Shipments | 1 to 0/1 or 1 to many depending on data | Shipment status and fulfilment analysis |

## Join Risk Controls

1. Do not join `orders`, `order_items`, and `payments` in the same aggregation unless payment grain is controlled first.
2. Use item-level grain for product, category, supplier, and return analysis.
3. Use payment-level or order-level aggregation for payment revenue to avoid multiplying payment amounts by item count.
4. Use `COUNT(DISTINCT order_id)` when order count is calculated after joining to item-level tables.
5. Aggregate to the correct grain in CTEs before joining summary outputs.

## Recommended SQL Header Standard

```sql
/*
Sprint:
Business Owner:
Business Question:
KPI Definition:
Input Tables:
Output Grain:
Downstream Use:
Revenue Governance Reference: 01_governance/Revenue_Governance.md
*/
```

## Performance Notes

For larger enterprise datasets, recommended indexes would include:

- `orders.order_id`
- `orders.customer_id`
- `orders.store_id`
- `orders.order_date`
- `order_items.order_id`
- `order_items.product_id`
- `payments.order_id`
- `returns.order_item_id`
- `shipments.order_id`

## Downstream Traceability

| SQL Output Area | Downstream Phase 5 / 6 / 7 Use |
|---|---|
| Monthly revenue | Revenue trend EDA, executive dashboard trend |
| Store revenue | Store revenue distribution, store dashboard view |
| Category revenue | Category EDA, ANOVA planning, merchandise dashboard |
| Product revenue | Pareto, ABC analysis, long-tail analysis |
| Customer CLV | Customer distribution EDA, CLV modelling, CRM dashboard |
| Return rate | Operations EDA, chi-square testing, operations dashboard |
| Promotion AOV / revenue | Promotion comparison EDA, t-test/regression planning, marketing dashboard |
