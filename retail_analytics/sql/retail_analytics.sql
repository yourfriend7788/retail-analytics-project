/*
Enterprise Retail Analytics - SQL Analytics Master

Governance References:
- Revenue definitions: 01_governance/Revenue_Governance.md
- Join policy and grain: 02_sql_analytics/SQL_Governance_and_Traceability.md
- Validation checks: 02_sql_analytics/SQL_Validation_Checks.sql

Revenue Definition Summary:
- Gross Merchandise Revenue = SUM(quantity * unit_price)
- Payment Revenue = SUM(payments.amount)
- Refund Amount = refund amount recorded in returns/refunds where supported
- Net Revenue = Gross Merchandise Revenue - Refund Amount where supported

Review Order:
1. Sprint 1-5 SQL are the primary analytics deliverables.
2. Phase 4.0-4.10 SQL files are retained as development appendix for traceability.
*/

-- ============================================================
-- PART A: PRIMARY SPRINT SQL ANALYTICS
-- ============================================================

/*
Sprint SQL 1: sprint_1_executive_sales_dashboard.sql
Source: 01_sql/sprint_1_executive_sales_dashboard.sql
Business Owner: See sprint explanation in Project_Documentation_Master.md
Downstream Use: Phase 5 EDA, Phase 6 statistical validation, Phase 7 dashboard, Phase 8 executive report
*/
/*
Sprint 1 - Executive Sales Dashboard

Business Question:
How is the business performing at the executive sales level?

Scope:
1. Payment Revenue
2. Gross Revenue
3. Orders
4. Payment AOV and Gross AOV
5. Monthly Revenue Trend
6. Revenue by Store

Revenue Definitions:
Payment Revenue = SUM(payments.amount)
Gross Revenue = SUM(order_items.qty * order_items.price)

Important:
Payment Revenue and Gross Revenue are different business concepts.
Payment Revenue is collected order-level revenue.
Gross Revenue is product-line level sales value before reconciling to payment/refund logic.
*/

USE retail_analytics;

/*
Analysis 1: Executive Revenue Summary

Purpose:
Compare collected payment revenue and gross item revenue.
*/

SELECT
    payment_summary.payment_revenue,
    gross_summary.gross_revenue,
    payment_summary.payment_revenue - gross_summary.gross_revenue AS revenue_difference,
    ROUND(
        payment_summary.payment_revenue / gross_summary.gross_revenue * 100,
        2
    ) AS payment_to_gross_revenue_pct
FROM (
    SELECT
        SUM(amount) AS payment_revenue
    FROM payments
) AS payment_summary
CROSS JOIN (
    SELECT
        SUM(qty * price) AS gross_revenue
    FROM order_items
) AS gross_summary;

/*
Analysis 2: Total Orders

Purpose:
Measure total transaction volume.
*/

SELECT
    COUNT(DISTINCT order_id) AS total_orders
FROM orders;

/*
Analysis 3: Average Order Value

Purpose:
Compare Payment AOV and Gross AOV.

Payment AOV = Payment Revenue / Total Orders
Gross AOV = Gross Item Revenue / Orders with item-level records
*/

SELECT
    payment_summary.payment_revenue,
    gross_summary.gross_revenue,
    order_summary.total_orders,
    gross_summary.orders_with_items,
    ROUND(payment_summary.payment_revenue / order_summary.total_orders, 2) AS payment_aov,
    ROUND(gross_summary.gross_revenue / gross_summary.orders_with_items, 2) AS gross_aov
FROM (
    SELECT
        SUM(amount) AS payment_revenue
    FROM payments
) AS payment_summary
CROSS JOIN (
    SELECT
        SUM(qty * price) AS gross_revenue,
        COUNT(DISTINCT order_id) AS orders_with_items
    FROM order_items
) AS gross_summary
CROSS JOIN (
    SELECT
        COUNT(DISTINCT order_id) AS total_orders
    FROM orders
) AS order_summary;

/*
Analysis 4: Monthly Revenue Trend

Purpose:
Track payment revenue, gross revenue, order count, and AOV by month.
*/

SELECT
    DATE_FORMAT(o.order_date, '%Y-%m') AS order_month,
    SUM(p.amount) AS monthly_payment_revenue,
    SUM(COALESCE(order_gross.gross_revenue, 0)) AS monthly_gross_revenue,
    COUNT(DISTINCT o.order_id) AS monthly_orders,
    COUNT(DISTINCT order_gross.order_id) AS monthly_orders_with_items,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS monthly_payment_aov,
    ROUND(
        SUM(COALESCE(order_gross.gross_revenue, 0))
        / COUNT(DISTINCT order_gross.order_id),
        2
    ) AS monthly_gross_aov
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
LEFT JOIN (
    SELECT
        order_id,
        SUM(qty * price) AS gross_revenue
    FROM order_items
    GROUP BY
        order_id
) AS order_gross
    ON o.order_id = order_gross.order_id
GROUP BY
    DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY
    order_month;

/*
Analysis 5: Revenue by Store

Purpose:
Identify store-level revenue contribution.
*/

SELECT
    s.store_id,
    s.city AS store_city,
    SUM(p.amount) AS store_payment_revenue,
    SUM(COALESCE(order_gross.gross_revenue, 0)) AS store_gross_revenue,
    ROUND(
        SUM(p.amount) / MAX(total_payment.total_payment_revenue) * 100,
        2
    ) AS store_payment_revenue_share_pct,
    COUNT(DISTINCT o.order_id) AS store_orders,
    COUNT(DISTINCT order_gross.order_id) AS store_orders_with_items,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS store_payment_aov,
    ROUND(
        SUM(COALESCE(order_gross.gross_revenue, 0))
        / COUNT(DISTINCT order_gross.order_id),
        2
    ) AS store_gross_aov
FROM stores AS s
INNER JOIN orders AS o
    ON s.store_id = o.store_id
INNER JOIN payments AS p
    ON o.order_id = p.order_id
LEFT JOIN (
    SELECT
        order_id,
        SUM(qty * price) AS gross_revenue
    FROM order_items
    GROUP BY
        order_id
) AS order_gross
    ON o.order_id = order_gross.order_id
CROSS JOIN (
    SELECT
        SUM(amount) AS total_payment_revenue
    FROM payments
) AS total_payment
GROUP BY
    s.store_id,
    s.city
ORDER BY
    store_payment_revenue DESC;

/*
Analysis 6: Revenue by Store City

Purpose:
Summarize executive sales performance at city level.
*/

SELECT
    s.city AS store_city,
    COUNT(DISTINCT s.store_id) AS store_count,
    SUM(p.amount) AS city_payment_revenue,
    SUM(COALESCE(order_gross.gross_revenue, 0)) AS city_gross_revenue,
    ROUND(
        SUM(p.amount) / MAX(total_payment.total_payment_revenue) * 100,
        2
    ) AS city_payment_revenue_share_pct,
    ROUND(SUM(p.amount) / COUNT(DISTINCT s.store_id), 2) AS city_payment_revenue_per_store,
    ROUND(
        SUM(COALESCE(order_gross.gross_revenue, 0))
        / COUNT(DISTINCT s.store_id),
        2
    ) AS city_gross_revenue_per_store,
    COUNT(DISTINCT o.order_id) AS city_orders,
    COUNT(DISTINCT order_gross.order_id) AS city_orders_with_items,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS city_payment_aov,
    ROUND(
        SUM(COALESCE(order_gross.gross_revenue, 0))
        / COUNT(DISTINCT order_gross.order_id),
        2
    ) AS city_gross_aov
FROM stores AS s
INNER JOIN orders AS o
    ON s.store_id = o.store_id
INNER JOIN payments AS p
    ON o.order_id = p.order_id
LEFT JOIN (
    SELECT
        order_id,
        SUM(qty * price) AS gross_revenue
    FROM order_items
    GROUP BY
        order_id
) AS order_gross
    ON o.order_id = order_gross.order_id
CROSS JOIN (
    SELECT
        SUM(amount) AS total_payment_revenue
    FROM payments
) AS total_payment
GROUP BY
    s.city
ORDER BY
    city_payment_revenue DESC;

/*
Sprint SQL 2: sprint_2_merchandise_analytics.sql
Source: 01_sql/sprint_2_merchandise_analytics.sql
Business Owner: See sprint explanation in Project_Documentation_Master.md
Downstream Use: Phase 5 EDA, Phase 6 statistical validation, Phase 7 dashboard, Phase 8 executive report
*/
/*
Sprint 2 - Merchandise Analytics

Business Owner:
Merchandise Manager

Business Question:
Which merchandise areas truly drive company revenue?

Scope:
1. Category Revenue
2. Category Quantity Sold
3. Top Revenue Products
4. Top Selling Products
5. Supplier Revenue
6. Supplier Product Portfolio
7. Category Revenue Share
8. Pareto Analysis
9. ABC Classification
10. Long-tail Product Analysis

Revenue Definition:
Gross Merchandise Revenue = SUM(order_items.qty * order_items.price)

Important:
Sprint 2 uses order_items as the central fact table.
Do not use payments.amount for merchandise analytics, because payments are
recorded at order level and would be duplicated across product lines.
*/

USE retail_analytics;

/*
Analysis 1: Category Revenue

Purpose:
Identify which product categories generate the most gross merchandise revenue.
*/

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty * oi.price) AS category_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS orders_with_category,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
GROUP BY
    c.category_id,
    c.category_name
ORDER BY
    category_gross_revenue DESC;

/*
Analysis 2: Category Quantity Sold

Purpose:
Identify which categories generate the highest product demand by units sold.
*/

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty) AS total_quantity_sold,
    SUM(oi.qty * oi.price) AS category_gross_revenue,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
GROUP BY
    c.category_id,
    c.category_name
ORDER BY
    total_quantity_sold DESC;

/*
Analysis 3: Top Revenue Products

Purpose:
Identify the individual products that generate the highest gross revenue.
*/

SELECT
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country AS supplier_country,
    p.price AS product_list_price,
    SUM(oi.qty * oi.price) AS product_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS orders_with_product,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country,
    p.price
ORDER BY
    product_gross_revenue DESC
LIMIT 100;

/*
Analysis 4: Top Selling Products

Purpose:
Identify the individual products with the highest quantity sold.
*/

SELECT
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country AS supplier_country,
    p.price AS product_list_price,
    SUM(oi.qty) AS total_quantity_sold,
    SUM(oi.qty * oi.price) AS product_gross_revenue,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS orders_with_product,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country,
    p.price
ORDER BY
    total_quantity_sold DESC,
    product_gross_revenue DESC
LIMIT 100;

/*
Analysis 5: Supplier Revenue

Purpose:
Identify which suppliers generate the most gross merchandise revenue.
*/

SELECT
    s.supplier_id,
    s.country AS supplier_country,
    SUM(oi.qty * oi.price) AS supplier_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    COUNT(DISTINCT p.category_id) AS distinct_categories_sold,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    s.supplier_id,
    s.country
ORDER BY
    supplier_gross_revenue DESC;

/*
Analysis 6: Supplier Product Portfolio

Purpose:
Evaluate supplier portfolio size, product activation, revenue productivity,
and category coverage.
*/

SELECT
    supplier_catalog.supplier_id,
    supplier_catalog.supplier_country,
    supplier_catalog.catalog_product_count,
    COALESCE(supplier_sales.active_product_count, 0) AS active_product_count,
    COALESCE(supplier_sales.category_count, 0) AS category_count,
    COALESCE(supplier_sales.supplier_gross_revenue, 0) AS supplier_gross_revenue,
    COALESCE(supplier_sales.total_quantity_sold, 0) AS total_quantity_sold,
    ROUND(
        COALESCE(supplier_sales.active_product_count, 0)
        / supplier_catalog.catalog_product_count * 100,
        2
    ) AS active_product_rate_pct,
    ROUND(
        COALESCE(supplier_sales.supplier_gross_revenue, 0)
        / supplier_catalog.catalog_product_count,
        2
    ) AS gross_revenue_per_catalog_product,
    ROUND(
        COALESCE(supplier_sales.supplier_gross_revenue, 0)
        / NULLIF(COALESCE(supplier_sales.active_product_count, 0), 0),
        2
    ) AS gross_revenue_per_active_product
FROM (
    SELECT
        s.supplier_id,
        s.country AS supplier_country,
        COUNT(DISTINCT p.product_id) AS catalog_product_count
    FROM suppliers AS s
    INNER JOIN products AS p
        ON s.supplier_id = p.supplier_id
    GROUP BY
        s.supplier_id,
        s.country
) AS supplier_catalog
LEFT JOIN (
    SELECT
        p.supplier_id,
        COUNT(DISTINCT oi.product_id) AS active_product_count,
        COUNT(DISTINCT p.category_id) AS category_count,
        SUM(oi.qty * oi.price) AS supplier_gross_revenue,
        SUM(oi.qty) AS total_quantity_sold
    FROM order_items AS oi
    INNER JOIN products AS p
        ON oi.product_id = p.product_id
    GROUP BY
        p.supplier_id
) AS supplier_sales
    ON supplier_catalog.supplier_id = supplier_sales.supplier_id
ORDER BY
    supplier_gross_revenue DESC;

/*
Analysis 7: Category Revenue Share

Purpose:
Measure category contribution to total gross merchandise revenue and quantity.
*/

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty * oi.price) AS category_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    ROUND(SUM(oi.qty * oi.price) / totals.total_gross_revenue * 100, 2) AS revenue_share_pct,
    ROUND(SUM(oi.qty) / totals.total_quantity_sold * 100, 2) AS quantity_share_pct,
    ROUND(
        (SUM(oi.qty * oi.price) / totals.total_gross_revenue * 100)
        - (SUM(oi.qty) / totals.total_quantity_sold * 100),
        2
    ) AS revenue_vs_quantity_share_gap_pct,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
CROSS JOIN (
    SELECT
        SUM(qty * price) AS total_gross_revenue,
        SUM(qty) AS total_quantity_sold
    FROM order_items
) AS totals
GROUP BY
    c.category_id,
    c.category_name,
    totals.total_gross_revenue,
    totals.total_quantity_sold
ORDER BY
    category_gross_revenue DESC;

/*
Analysis 8: Pareto Analysis

Purpose:
Test whether product revenue follows the 80/20 rule.

Compatibility note:
This section uses temporary tables instead of CTEs or window functions so it
can run in older MySQL environments.
*/

DROP TEMPORARY TABLE IF EXISTS product_merchandise_summary;
DROP TEMPORARY TABLE IF EXISTS product_merchandise_ranked;
DROP TEMPORARY TABLE IF EXISTS product_merchandise_cumulative;

CREATE TEMPORARY TABLE product_merchandise_summary AS
SELECT
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country AS supplier_country,
    SUM(oi.qty * oi.price) AS product_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS orders_with_product,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country;

ALTER TABLE product_merchandise_summary
    ADD INDEX idx_product_revenue (product_gross_revenue, product_id);

CREATE TEMPORARY TABLE product_merchandise_ranked (
    product_rank INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    category_name VARCHAR(100),
    supplier_id INT,
    supplier_country VARCHAR(100),
    product_gross_revenue DECIMAL(20, 2),
    total_quantity_sold INT,
    order_item_lines INT,
    orders_with_product INT,
    avg_selling_price DECIMAL(10, 2)
);

INSERT INTO product_merchandise_ranked (
    product_id,
    category_name,
    supplier_id,
    supplier_country,
    product_gross_revenue,
    total_quantity_sold,
    order_item_lines,
    orders_with_product,
    avg_selling_price
)
SELECT
    product_id,
    category_name,
    supplier_id,
    supplier_country,
    product_gross_revenue,
    total_quantity_sold,
    order_item_lines,
    orders_with_product,
    avg_selling_price
FROM product_merchandise_summary
ORDER BY
    product_gross_revenue DESC,
    product_id;

CREATE TEMPORARY TABLE product_merchandise_cumulative AS
SELECT
    ranked.product_rank,
    ranked.product_id,
    ranked.category_name,
    ranked.supplier_id,
    ranked.supplier_country,
    ranked.product_gross_revenue,
    ranked.total_quantity_sold,
    ranked.order_item_lines,
    ranked.orders_with_product,
    ranked.avg_selling_price,
    (
        SELECT
            SUM(previous_products.product_gross_revenue)
        FROM product_merchandise_ranked AS previous_products
        WHERE
            previous_products.product_rank <= ranked.product_rank
    ) AS cumulative_gross_revenue,
    totals.total_gross_revenue,
    totals.total_product_count
FROM product_merchandise_ranked AS ranked
CROSS JOIN (
    SELECT
        SUM(product_gross_revenue) AS total_gross_revenue,
        COUNT(*) AS total_product_count
    FROM product_merchandise_ranked
) AS totals;

ALTER TABLE product_merchandise_cumulative
    ADD INDEX idx_product_rank (product_rank),
    ADD INDEX idx_cumulative_revenue (cumulative_gross_revenue);

SELECT
    product_rank,
    product_id,
    category_name,
    supplier_id,
    supplier_country,
    product_gross_revenue,
    total_quantity_sold,
    cumulative_gross_revenue,
    ROUND(cumulative_gross_revenue / total_gross_revenue * 100, 2) AS cumulative_revenue_pct,
    ROUND(product_rank / total_product_count * 100, 2) AS cumulative_product_pct,
    CASE
        WHEN cumulative_gross_revenue / total_gross_revenue <= 0.80
            THEN 'Pareto Core'
        ELSE 'Long Tail'
    END AS pareto_segment
FROM product_merchandise_cumulative
ORDER BY
    product_rank;

/*
Pareto threshold summary:
Shows the first product rank where cumulative revenue reaches or exceeds 80%.
*/

SELECT
    product_rank AS first_rank_at_or_above_80_pct_revenue,
    ROUND(product_rank / total_product_count * 100, 2) AS product_share_at_or_above_80_pct,
    cumulative_gross_revenue AS cumulative_revenue_at_or_above_80_pct,
    ROUND(cumulative_gross_revenue / total_gross_revenue * 100, 2) AS cumulative_revenue_pct
FROM product_merchandise_cumulative
WHERE
    cumulative_gross_revenue / total_gross_revenue >= 0.80
ORDER BY
    product_rank
LIMIT 1;

/*
Analysis 9: ABC Classification

Purpose:
Classify products into A, B, and C groups based on cumulative revenue.

Definition:
A products: first products contributing up to 80% of gross revenue
B products: next products contributing up to 95% of gross revenue
C products: remaining products contributing the final 5% of gross revenue
*/

SELECT
    abc_class,
    COUNT(*) AS product_count,
    ROUND(COUNT(*) / MAX(total_product_count) * 100, 2) AS product_count_share_pct,
    SUM(product_gross_revenue) AS gross_revenue,
    ROUND(SUM(product_gross_revenue) / MAX(total_gross_revenue) * 100, 2) AS revenue_share_pct,
    SUM(total_quantity_sold) AS total_quantity_sold,
    ROUND(SUM(product_gross_revenue) / COUNT(*), 2) AS gross_revenue_per_product
FROM (
    SELECT
        product_rank,
        product_id,
        product_gross_revenue,
        total_quantity_sold,
        cumulative_gross_revenue,
        total_gross_revenue,
        total_product_count,
        CASE
            WHEN cumulative_gross_revenue / total_gross_revenue <= 0.80
                THEN 'A'
            WHEN cumulative_gross_revenue / total_gross_revenue <= 0.95
                THEN 'B'
            ELSE 'C'
        END AS abc_class
    FROM product_merchandise_cumulative
) AS abc_products
GROUP BY
    abc_class
ORDER BY
    abc_class;

/*
Analysis 10: Long-tail Product Analysis

Purpose:
Identify products outside the core 80% revenue group and evaluate the size of
the long-tail product portfolio.
*/

SELECT
    pareto_segment,
    COUNT(*) AS product_count,
    ROUND(COUNT(*) / MAX(total_product_count) * 100, 2) AS product_count_share_pct,
    SUM(product_gross_revenue) AS gross_revenue,
    ROUND(SUM(product_gross_revenue) / MAX(total_gross_revenue) * 100, 2) AS revenue_share_pct,
    SUM(total_quantity_sold) AS total_quantity_sold,
    ROUND(SUM(product_gross_revenue) / COUNT(*), 2) AS gross_revenue_per_product
FROM (
    SELECT
        product_rank,
        product_id,
        product_gross_revenue,
        total_quantity_sold,
        cumulative_gross_revenue,
        total_gross_revenue,
        total_product_count,
        CASE
            WHEN cumulative_gross_revenue / total_gross_revenue <= 0.80
                THEN 'Pareto Core'
            ELSE 'Long Tail'
        END AS pareto_segment
    FROM product_merchandise_cumulative
) AS pareto_products
GROUP BY
    pareto_segment
ORDER BY
    gross_revenue DESC;

/*
Long-tail detail view:
Shows the lowest-revenue products inside the long tail.
*/

SELECT
    product_rank,
    product_id,
    category_name,
    supplier_id,
    supplier_country,
    product_gross_revenue,
    total_quantity_sold,
    avg_selling_price,
    ROUND(cumulative_gross_revenue / total_gross_revenue * 100, 2) AS cumulative_revenue_pct
FROM (
    SELECT
        product_rank,
        product_id,
        category_name,
        supplier_id,
        supplier_country,
        product_gross_revenue,
        total_quantity_sold,
        avg_selling_price,
        cumulative_gross_revenue,
        total_gross_revenue,
        CASE
            WHEN cumulative_gross_revenue / total_gross_revenue <= 0.80
                THEN 'Pareto Core'
            ELSE 'Long Tail'
        END AS pareto_segment
    FROM product_merchandise_cumulative
) AS long_tail
WHERE
    pareto_segment = 'Long Tail'
ORDER BY
    product_gross_revenue ASC
LIMIT 100;

/*
Sprint SQL 3: sprint_3_customer_analytics.sql
Source: 01_sql/sprint_3_customer_analytics.sql
Business Owner: See sprint explanation in Project_Documentation_Master.md
Downstream Use: Phase 5 EDA, Phase 6 statistical validation, Phase 7 dashboard, Phase 8 executive report
*/
/*
Sprint 3 - Customer Analytics

Business Owner:
Customer Analytics Team

Business Question:
Who is buying, who is most valuable, and how concentrated is customer revenue?

Scope:
1. Customer Count
2. Orders per Customer
3. Repeat Purchase Rate
4. Customer Lifetime Value (Historical)
5. Customer Revenue Ranking
6. Revenue by Customer City
7. Average Customer Spend
8. Customer Segmentation (Basic)
9. Top 100 Customers
10. Customer Contribution - Top 20%

Revenue Definition:
Customer Revenue = SUM(payments.amount)

Important:
Sprint 3 uses payments.amount because CRM analysis focuses on customer-level
revenue contribution at order level.
*/

USE retail_analytics;

/*
Analysis 1: Customer Count

Purpose:
Measure registered customers, active customers, inactive customers, and total orders.
*/

SELECT
    COUNT(DISTINCT c.customer_id) AS registered_customers,
    COUNT(DISTINCT o.customer_id) AS active_customers,
    COUNT(DISTINCT c.customer_id) - COUNT(DISTINCT o.customer_id) AS inactive_customers,
    COUNT(DISTINCT o.order_id) AS total_orders
FROM customers AS c
LEFT JOIN orders AS o
    ON c.customer_id = o.customer_id;

/*
Analysis 2: Orders per Customer

Purpose:
Understand purchase frequency by customer.
*/

SELECT
    order_buckets.order_count_bucket,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) / totals.active_customers * 100, 2) AS customer_share_pct
FROM (
    SELECT
        customer_orders.customer_id,
        CASE
            WHEN customer_orders.order_count >= 10 THEN '10+'
            ELSE CAST(customer_orders.order_count AS CHAR)
        END AS order_count_bucket,
        CASE
            WHEN customer_orders.order_count >= 10 THEN 10
            ELSE customer_orders.order_count
        END AS order_count_sort
    FROM (
        SELECT
            customer_id,
            COUNT(DISTINCT order_id) AS order_count
        FROM orders
        GROUP BY
            customer_id
    ) AS customer_orders
) AS order_buckets
CROSS JOIN (
    SELECT
        COUNT(DISTINCT customer_id) AS active_customers
    FROM orders
) AS totals
GROUP BY
    order_buckets.order_count_bucket,
    order_buckets.order_count_sort,
    totals.active_customers
ORDER BY
    order_buckets.order_count_sort;

/*
Analysis 3: Repeat Purchase Rate

Purpose:
Measure how many active customers placed more than one order.
*/

SELECT
    COUNT(*) AS active_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    SUM(CASE WHEN order_count = 1 THEN 1 ELSE 0 END) AS one_time_customers,
    ROUND(SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS repeat_purchase_rate_pct,
    ROUND(SUM(CASE WHEN order_count = 1 THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS one_time_customer_rate_pct
FROM (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS order_count
    FROM orders
    GROUP BY
        customer_id
) AS customer_orders;

/*
Analysis 4: Customer Lifetime Value (Historical)

Purpose:
Calculate historical CLV based on collected payment revenue.

Definition:
Historical CLV = total historical customer payment revenue.
Average Historical CLV = total payment revenue / active customers.
*/

SELECT
    SUM(customer_revenue.customer_payment_revenue) AS total_customer_revenue,
    COUNT(*) AS active_customers,
    ROUND(SUM(customer_revenue.customer_payment_revenue) / COUNT(*), 2) AS avg_historical_clv,
    ROUND(AVG(customer_revenue.order_count), 2) AS avg_orders_per_customer,
    ROUND(
        SUM(customer_revenue.customer_payment_revenue) / SUM(customer_revenue.order_count),
        2
    ) AS avg_revenue_per_order
FROM (
    SELECT
        o.customer_id,
        COUNT(DISTINCT o.order_id) AS order_count,
        SUM(p.amount) AS customer_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
    GROUP BY
        o.customer_id
) AS customer_revenue;

/*
Analysis 5: Customer Revenue Ranking

Purpose:
Rank customers by historical payment revenue.
*/

SELECT
    customer_revenue.customer_id,
    c.city AS customer_city,
    customer_revenue.customer_payment_revenue,
    customer_revenue.order_count,
    ROUND(customer_revenue.customer_payment_revenue / customer_revenue.order_count, 2) AS customer_aov,
    customer_revenue.first_order_date,
    customer_revenue.last_order_date
FROM (
    SELECT
        o.customer_id,
        COUNT(DISTINCT o.order_id) AS order_count,
        SUM(p.amount) AS customer_payment_revenue,
        MIN(o.order_date) AS first_order_date,
        MAX(o.order_date) AS last_order_date
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
    GROUP BY
        o.customer_id
) AS customer_revenue
INNER JOIN customers AS c
    ON customer_revenue.customer_id = c.customer_id
ORDER BY
    customer_payment_revenue DESC,
    customer_id;

/*
Analysis 6: Revenue by Customer City

Purpose:
Compare customer base size, revenue, repeat rate, and CLV by city.
*/

SELECT
    city_summary.customer_city,
    city_summary.registered_customers,
    city_summary.active_customers,
    city_summary.repeat_customers,
    city_summary.total_orders,
    city_summary.city_payment_revenue,
    ROUND(city_summary.city_payment_revenue / totals.total_payment_revenue * 100, 2) AS city_revenue_share_pct,
    ROUND(city_summary.city_payment_revenue / city_summary.active_customers, 2) AS avg_historical_clv,
    ROUND(city_summary.total_orders / city_summary.active_customers, 2) AS avg_orders_per_customer,
    ROUND(city_summary.repeat_customers / city_summary.active_customers * 100, 2) AS repeat_purchase_rate_pct
FROM (
    SELECT
        c.city AS customer_city,
        COUNT(DISTINCT c.customer_id) AS registered_customers,
        COUNT(DISTINCT customer_revenue.customer_id) AS active_customers,
        SUM(CASE WHEN customer_revenue.order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
        SUM(COALESCE(customer_revenue.order_count, 0)) AS total_orders,
        SUM(COALESCE(customer_revenue.customer_payment_revenue, 0)) AS city_payment_revenue
    FROM customers AS c
    LEFT JOIN (
        SELECT
            o.customer_id,
            COUNT(DISTINCT o.order_id) AS order_count,
            SUM(p.amount) AS customer_payment_revenue
        FROM orders AS o
        INNER JOIN payments AS p
            ON o.order_id = p.order_id
        GROUP BY
            o.customer_id
    ) AS customer_revenue
        ON c.customer_id = customer_revenue.customer_id
    GROUP BY
        c.city
) AS city_summary
CROSS JOIN (
    SELECT
        SUM(amount) AS total_payment_revenue
    FROM payments
) AS totals
ORDER BY
    city_payment_revenue DESC;

/*
Analysis 7: Average Customer Spend

Purpose:
Summarize the distribution of historical customer spend.
*/

SELECT
    MIN(customer_payment_revenue) AS min_customer_spend,
    AVG(customer_payment_revenue) AS avg_customer_spend,
    MAX(customer_payment_revenue) AS max_customer_spend,
    SUM(customer_payment_revenue) AS total_customer_revenue,
    COUNT(*) AS active_customers
FROM (
    SELECT
        o.customer_id,
        SUM(p.amount) AS customer_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
    GROUP BY
        o.customer_id
) AS customer_revenue;

/*
Spend distribution buckets:
Groups active customers by historical spend level.
*/

SELECT
    CASE
        WHEN customer_payment_revenue < 25000 THEN '01. Under 25k'
        WHEN customer_payment_revenue < 50000 THEN '02. 25k to 50k'
        WHEN customer_payment_revenue < 75000 THEN '03. 50k to 75k'
        WHEN customer_payment_revenue < 100000 THEN '04. 75k to 100k'
        ELSE '05. 100k+'
    END AS spend_bucket,
    COUNT(*) AS customer_count,
    SUM(customer_payment_revenue) AS bucket_revenue,
    ROUND(COUNT(*) / totals.active_customers * 100, 2) AS customer_share_pct,
    ROUND(SUM(customer_payment_revenue) / totals.total_payment_revenue * 100, 2) AS revenue_share_pct,
    ROUND(AVG(customer_payment_revenue), 2) AS avg_customer_spend
FROM (
    SELECT
        o.customer_id,
        SUM(p.amount) AS customer_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
    GROUP BY
        o.customer_id
) AS customer_revenue
CROSS JOIN (
    SELECT
        COUNT(DISTINCT o.customer_id) AS active_customers,
        SUM(p.amount) AS total_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
) AS totals
GROUP BY
    spend_bucket,
    totals.active_customers,
    totals.total_payment_revenue
ORDER BY
    spend_bucket;

/*
Analysis 8: Customer Segmentation (Basic)

Purpose:
Create a simple CRM segmentation using purchase frequency and historical spend.

Segment logic:
High Value Repeat: repeat customer and spend >= 70,002
Mid Value Repeat: repeat customer and spend >= 45,828 and < 70,002
Low Value Repeat: repeat customer and spend < 45,828
One-time Customer: exactly one order
*/

SELECT
    customer_segment,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) / totals.active_customers * 100, 2) AS customer_share_pct,
    SUM(customer_payment_revenue) AS segment_revenue,
    ROUND(SUM(customer_payment_revenue) / totals.total_payment_revenue * 100, 2) AS revenue_share_pct,
    ROUND(AVG(customer_payment_revenue), 2) AS avg_historical_clv,
    ROUND(AVG(order_count), 2) AS avg_orders_per_customer
FROM (
    SELECT
        customer_revenue.customer_id,
        customer_revenue.order_count,
        customer_revenue.customer_payment_revenue,
        CASE
            WHEN customer_revenue.order_count = 1
                THEN 'One-time Customer'
            WHEN customer_revenue.customer_payment_revenue >= 70002
                THEN 'High Value Repeat'
            WHEN customer_revenue.customer_payment_revenue >= 45828
                THEN 'Mid Value Repeat'
            ELSE 'Low Value Repeat'
        END AS customer_segment
    FROM (
        SELECT
            o.customer_id,
            COUNT(DISTINCT o.order_id) AS order_count,
            SUM(p.amount) AS customer_payment_revenue
        FROM orders AS o
        INNER JOIN payments AS p
            ON o.order_id = p.order_id
        GROUP BY
            o.customer_id
    ) AS customer_revenue
) AS segmented_customers
CROSS JOIN (
    SELECT
        COUNT(DISTINCT o.customer_id) AS active_customers,
        SUM(p.amount) AS total_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
) AS totals
GROUP BY
    customer_segment,
    totals.active_customers,
    totals.total_payment_revenue
ORDER BY
    segment_revenue DESC;

/*
Analysis 9: Top 100 Customers

Purpose:
Create a focused list of the highest-value customers for CRM prioritization.
*/

SELECT
    customer_revenue.customer_id,
    c.city AS customer_city,
    customer_revenue.customer_payment_revenue,
    customer_revenue.order_count,
    ROUND(customer_revenue.customer_payment_revenue / customer_revenue.order_count, 2) AS customer_aov,
    customer_revenue.first_order_date,
    customer_revenue.last_order_date
FROM (
    SELECT
        o.customer_id,
        COUNT(DISTINCT o.order_id) AS order_count,
        SUM(p.amount) AS customer_payment_revenue,
        MIN(o.order_date) AS first_order_date,
        MAX(o.order_date) AS last_order_date
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
    GROUP BY
        o.customer_id
) AS customer_revenue
INNER JOIN customers AS c
    ON customer_revenue.customer_id = c.customer_id
ORDER BY
    customer_payment_revenue DESC,
    customer_id
LIMIT 100;

/*
Analysis 10: Customer Contribution - Top 20%

Purpose:
Measure whether revenue is concentrated among the top 20% of active customers.

Compatibility note:
This section uses temporary tables instead of CTEs or window functions so it
can run in older MySQL environments.
*/

DROP TEMPORARY TABLE IF EXISTS customer_revenue_summary;
DROP TEMPORARY TABLE IF EXISTS customer_revenue_ranked;

CREATE TEMPORARY TABLE customer_revenue_summary AS
SELECT
    o.customer_id,
    c.city AS customer_city,
    COUNT(DISTINCT o.order_id) AS order_count,
    SUM(p.amount) AS customer_payment_revenue,
    MIN(o.order_date) AS first_order_date,
    MAX(o.order_date) AS last_order_date
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
INNER JOIN customers AS c
    ON o.customer_id = c.customer_id
GROUP BY
    o.customer_id,
    c.city;

ALTER TABLE customer_revenue_summary
    ADD INDEX idx_customer_revenue (customer_payment_revenue, customer_id);

CREATE TEMPORARY TABLE customer_revenue_ranked (
    customer_rank INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    customer_id INT,
    customer_city VARCHAR(100),
    order_count INT,
    customer_payment_revenue DECIMAL(20, 2),
    first_order_date DATE,
    last_order_date DATE
);

INSERT INTO customer_revenue_ranked (
    customer_id,
    customer_city,
    order_count,
    customer_payment_revenue,
    first_order_date,
    last_order_date
)
SELECT
    customer_id,
    customer_city,
    order_count,
    customer_payment_revenue,
    first_order_date,
    last_order_date
FROM customer_revenue_summary
ORDER BY
    customer_payment_revenue DESC,
    customer_id;

SELECT
    CASE
        WHEN customer_rank <= CEIL(totals.active_customers * 0.20)
            THEN 'Top 20% Customers'
        ELSE 'Remaining 80% Customers'
    END AS customer_group,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) / totals.active_customers * 100, 2) AS customer_share_pct,
    SUM(customer_payment_revenue) AS group_payment_revenue,
    ROUND(SUM(customer_payment_revenue) / totals.total_payment_revenue * 100, 2) AS revenue_share_pct,
    ROUND(AVG(customer_payment_revenue), 2) AS avg_historical_clv,
    ROUND(AVG(order_count), 2) AS avg_orders_per_customer
FROM customer_revenue_ranked
CROSS JOIN (
    SELECT
        COUNT(*) AS active_customers,
        SUM(customer_payment_revenue) AS total_payment_revenue
    FROM customer_revenue_ranked
) AS totals
GROUP BY
    customer_group,
    totals.active_customers,
    totals.total_payment_revenue
ORDER BY
    group_payment_revenue DESC;

/*
Sprint SQL 4: sprint_4_operations_analytics.sql
Source: 01_sql/sprint_4_operations_analytics.sql
Business Owner: See sprint explanation in Project_Documentation_Master.md
Downstream Use: Phase 5 EDA, Phase 6 statistical validation, Phase 7 dashboard, Phase 8 executive report
*/
/*
Sprint 4 - Operations Analytics

Business Owner:
Operations Manager

Business Question:
How efficient is the company's operational performance?

Scope:
1. Shipment Status
2. Shipment Performance by Store
3. Return Rate (Item Level)
4. Refund Amount
5. Top Returned Products
6. Category Return Rate
7. Store Return Rate
8. Payment Method Analysis / Payment Coverage
9. Payment Success Rate / Payment Completeness
10. Operational KPI Summary

Important Dataset Limitation:
The payments table contains payment_id, order_id, and amount only.
It does not contain payment_method or payment_status.
Therefore, payment method usage and true payment success rate cannot be
calculated from the current dataset. This sprint provides payment coverage
and payment completeness checks instead.
*/

USE retail_analytics;

/*
Analysis 1: Shipment Status

Purpose:
Understand the distribution of shipment statuses.
*/

SELECT
    sh.status AS shipment_status,
    COUNT(*) AS shipment_count,
    ROUND(COUNT(*) / totals.total_shipments * 100, 2) AS shipment_share_pct
FROM shipments AS sh
CROSS JOIN (
    SELECT
        COUNT(*) AS total_shipments
    FROM shipments
) AS totals
GROUP BY
    sh.status,
    totals.total_shipments
ORDER BY
    shipment_count DESC;

/*
Analysis 2: Shipment Performance by Store

Purpose:
Identify stores with higher late shipment rates.
*/

SELECT
    s.store_id,
    s.city AS store_city,
    COUNT(*) AS total_shipments,
    SUM(CASE WHEN sh.status = 'delivered' THEN 1 ELSE 0 END) AS delivered_shipments,
    SUM(CASE WHEN sh.status = 'shipped' THEN 1 ELSE 0 END) AS shipped_orders,
    SUM(CASE WHEN sh.status = 'late' THEN 1 ELSE 0 END) AS late_shipments,
    ROUND(SUM(CASE WHEN sh.status = 'late' THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS late_shipment_rate_pct,
    ROUND(SUM(CASE WHEN sh.status = 'delivered' THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS delivered_rate_pct
FROM shipments AS sh
INNER JOIN orders AS o
    ON sh.order_id = o.order_id
INNER JOIN stores AS s
    ON o.store_id = s.store_id
GROUP BY
    s.store_id,
    s.city
ORDER BY
    late_shipment_rate_pct DESC,
    total_shipments DESC;

/*
Analysis 3: Return Rate (Item Level)

Purpose:
Measure return rate at order-item line level.

Definition:
Item-level return rate = distinct returned order item lines / total order item lines
*/

SELECT
    item_summary.total_order_item_lines,
    return_summary.return_records,
    return_summary.returned_order_item_lines,
    ROUND(return_summary.returned_order_item_lines / item_summary.total_order_item_lines * 100, 2) AS item_level_return_rate_pct,
    ROUND(return_summary.return_records / item_summary.total_order_item_lines * 100, 2) AS return_record_rate_pct
FROM (
    SELECT
        COUNT(*) AS total_order_item_lines
    FROM order_items
) AS item_summary
CROSS JOIN (
    SELECT
        COUNT(*) AS return_records,
        COUNT(DISTINCT order_item_id) AS returned_order_item_lines
    FROM returns
) AS return_summary;

/*
Order-level return rate:
Measures how many orders contain at least one returned item.
*/

SELECT
    order_summary.total_orders,
    return_summary.orders_with_returns,
    ROUND(return_summary.orders_with_returns / order_summary.total_orders * 100, 2) AS order_level_return_rate_pct
FROM (
    SELECT
        COUNT(DISTINCT order_id) AS total_orders
    FROM orders
) AS order_summary
CROSS JOIN (
    SELECT
        COUNT(DISTINCT oi.order_id) AS orders_with_returns
    FROM returns AS r
    INNER JOIN order_items AS oi
        ON r.order_item_id = oi.order_item_id
) AS return_summary;

/*
Analysis 4: Refund Amount

Purpose:
Measure total refund exposure and average refund amount.
*/

SELECT
    COUNT(*) AS return_records,
    COUNT(DISTINCT order_item_id) AS returned_order_item_lines,
    SUM(refund) AS total_refund_amount,
    ROUND(AVG(refund), 2) AS avg_refund_amount,
    MIN(refund) AS min_refund_amount,
    MAX(refund) AS max_refund_amount
FROM returns;

/*
Analysis 5: Top Returned Products

Purpose:
Identify products with the highest number of returned item lines.
*/

SELECT
    product_returns.product_id,
    c.category_name,
    product_returns.order_item_lines,
    product_returns.returned_order_item_lines,
    ROUND(product_returns.returned_order_item_lines / product_returns.order_item_lines * 100, 2) AS product_return_rate_pct,
    product_returns.total_refund_amount,
    ROUND(product_returns.total_refund_amount / NULLIF(product_returns.returned_order_item_lines, 0), 2) AS avg_refund_per_returned_item
FROM (
    SELECT
        item_summary.product_id,
        item_summary.order_item_lines,
        COALESCE(return_summary.returned_order_item_lines, 0) AS returned_order_item_lines,
        COALESCE(return_summary.total_refund_amount, 0) AS total_refund_amount
    FROM (
        SELECT
            product_id,
            COUNT(*) AS order_item_lines
        FROM order_items
        GROUP BY
            product_id
    ) AS item_summary
    LEFT JOIN (
        SELECT
            oi.product_id,
            COUNT(DISTINCT r.order_item_id) AS returned_order_item_lines,
            SUM(r.refund) AS total_refund_amount
        FROM returns AS r
        INNER JOIN order_items AS oi
            ON r.order_item_id = oi.order_item_id
        GROUP BY
            oi.product_id
    ) AS return_summary
        ON item_summary.product_id = return_summary.product_id
) AS product_returns
INNER JOIN products AS p
    ON product_returns.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
WHERE
    product_returns.returned_order_item_lines > 0
ORDER BY
    product_returns.returned_order_item_lines DESC,
    product_returns.total_refund_amount DESC
LIMIT 100;

/*
Analysis 6: Category Return Rate

Purpose:
Identify categories with higher item-level return rates and refund exposure.
*/

SELECT
    category_summary.category_id,
    category_summary.category_name,
    category_summary.order_item_lines,
    COALESCE(category_returns.returned_order_item_lines, 0) AS returned_order_item_lines,
    ROUND(
        COALESCE(category_returns.returned_order_item_lines, 0)
        / category_summary.order_item_lines * 100,
        2
    ) AS category_return_rate_pct,
    COALESCE(category_returns.total_refund_amount, 0) AS total_refund_amount,
    ROUND(
        COALESCE(category_returns.total_refund_amount, 0)
        / category_summary.category_gross_revenue * 100,
        2
    ) AS refund_to_gross_revenue_pct,
    ROUND(
        COALESCE(category_returns.total_refund_amount, 0)
        / NULLIF(category_returns.returned_order_item_lines, 0),
        2
    ) AS avg_refund_per_returned_item
FROM (
    SELECT
        c.category_id,
        c.category_name,
        COUNT(*) AS order_item_lines,
        SUM(oi.qty * oi.price) AS category_gross_revenue
    FROM order_items AS oi
    INNER JOIN products AS p
        ON oi.product_id = p.product_id
    INNER JOIN categories AS c
        ON p.category_id = c.category_id
    GROUP BY
        c.category_id,
        c.category_name
) AS category_summary
LEFT JOIN (
    SELECT
        c.category_id,
        COUNT(DISTINCT r.order_item_id) AS returned_order_item_lines,
        SUM(r.refund) AS total_refund_amount
    FROM returns AS r
    INNER JOIN order_items AS oi
        ON r.order_item_id = oi.order_item_id
    INNER JOIN products AS p
        ON oi.product_id = p.product_id
    INNER JOIN categories AS c
        ON p.category_id = c.category_id
    GROUP BY
        c.category_id
) AS category_returns
    ON category_summary.category_id = category_returns.category_id
ORDER BY
    category_return_rate_pct DESC,
    total_refund_amount DESC;

/*
Analysis 7: Store Return Rate

Purpose:
Identify stores with higher return rates and refund exposure.
*/

SELECT
    store_summary.store_id,
    store_summary.store_city,
    store_summary.order_item_lines,
    COALESCE(store_returns.returned_order_item_lines, 0) AS returned_order_item_lines,
    ROUND(
        COALESCE(store_returns.returned_order_item_lines, 0)
        / store_summary.order_item_lines * 100,
        2
    ) AS store_item_return_rate_pct,
    store_summary.total_orders,
    COALESCE(store_returns.orders_with_returns, 0) AS orders_with_returns,
    ROUND(
        COALESCE(store_returns.orders_with_returns, 0)
        / store_summary.total_orders * 100,
        2
    ) AS store_order_return_rate_pct,
    COALESCE(store_returns.total_refund_amount, 0) AS total_refund_amount
FROM (
    SELECT
        s.store_id,
        s.city AS store_city,
        COUNT(*) AS order_item_lines,
        COUNT(DISTINCT o.order_id) AS total_orders
    FROM stores AS s
    INNER JOIN orders AS o
        ON s.store_id = o.store_id
    INNER JOIN order_items AS oi
        ON o.order_id = oi.order_id
    GROUP BY
        s.store_id,
        s.city
) AS store_summary
LEFT JOIN (
    SELECT
        s.store_id,
        COUNT(DISTINCT r.order_item_id) AS returned_order_item_lines,
        COUNT(DISTINCT o.order_id) AS orders_with_returns,
        SUM(r.refund) AS total_refund_amount
    FROM returns AS r
    INNER JOIN order_items AS oi
        ON r.order_item_id = oi.order_item_id
    INNER JOIN orders AS o
        ON oi.order_id = o.order_id
    INNER JOIN stores AS s
        ON o.store_id = s.store_id
    GROUP BY
        s.store_id
) AS store_returns
    ON store_summary.store_id = store_returns.store_id
ORDER BY
    store_item_return_rate_pct DESC,
    store_summary.order_item_lines DESC;

/*
Analysis 8: Payment Method Analysis / Payment Coverage

Purpose:
Check payment data coverage.

Dataset limitation:
The current payments table does not contain payment_method.
*/

SELECT
    order_summary.total_orders,
    payment_summary.payment_records,
    payment_summary.orders_with_payment,
    order_summary.total_orders - payment_summary.orders_with_payment AS orders_without_payment,
    ROUND(payment_summary.orders_with_payment / order_summary.total_orders * 100, 2) AS payment_coverage_rate_pct,
    payment_summary.total_payment_amount,
    ROUND(payment_summary.total_payment_amount / payment_summary.payment_records, 2) AS avg_payment_amount
FROM (
    SELECT
        COUNT(DISTINCT order_id) AS total_orders
    FROM orders
) AS order_summary
CROSS JOIN (
    SELECT
        COUNT(*) AS payment_records,
        COUNT(DISTINCT order_id) AS orders_with_payment,
        SUM(amount) AS total_payment_amount
    FROM payments
) AS payment_summary;

/*
Analysis 9: Payment Success Rate / Payment Completeness

Purpose:
Provide a payment completeness proxy because payment_status is not available.

Dataset limitation:
The current payments table does not contain payment_status, failed payments,
or attempted payments. Therefore true payment success rate cannot be calculated.
*/

SELECT
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT p.order_id) AS orders_with_payment_record,
    COUNT(DISTINCT o.order_id) - COUNT(DISTINCT p.order_id) AS orders_missing_payment_record,
    ROUND(COUNT(DISTINCT p.order_id) / COUNT(DISTINCT o.order_id) * 100, 2) AS payment_record_completeness_pct,
    SUM(CASE WHEN p.amount IS NULL THEN 1 ELSE 0 END) AS joined_rows_without_payment_amount,
    SUM(CASE WHEN p.amount <= 0 THEN 1 ELSE 0 END) AS non_positive_payment_records
FROM orders AS o
LEFT JOIN payments AS p
    ON o.order_id = p.order_id;

/*
Analysis 10: Operational KPI Summary

Purpose:
Provide a one-row executive summary of shipment, return, refund, and payment KPIs.
*/

SELECT
    shipment_summary.total_shipments,
    shipment_summary.late_shipments,
    ROUND(shipment_summary.late_shipments / shipment_summary.total_shipments * 100, 2) AS late_shipment_rate_pct,
    shipment_summary.delivered_shipments,
    ROUND(shipment_summary.delivered_shipments / shipment_summary.total_shipments * 100, 2) AS delivered_rate_pct,
    return_summary.total_order_item_lines,
    return_summary.returned_order_item_lines,
    ROUND(return_summary.returned_order_item_lines / return_summary.total_order_item_lines * 100, 2) AS item_level_return_rate_pct,
    refund_summary.total_refund_amount,
    payment_summary.total_orders,
    payment_summary.orders_with_payment,
    ROUND(payment_summary.orders_with_payment / payment_summary.total_orders * 100, 2) AS payment_coverage_rate_pct
FROM (
    SELECT
        COUNT(*) AS total_shipments,
        SUM(CASE WHEN status = 'late' THEN 1 ELSE 0 END) AS late_shipments,
        SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END) AS delivered_shipments
    FROM shipments
) AS shipment_summary
CROSS JOIN (
    SELECT
        item_summary.total_order_item_lines,
        return_summary.returned_order_item_lines
    FROM (
        SELECT
            COUNT(*) AS total_order_item_lines
        FROM order_items
    ) AS item_summary
    CROSS JOIN (
        SELECT
            COUNT(DISTINCT order_item_id) AS returned_order_item_lines
        FROM returns
    ) AS return_summary
) AS return_summary
CROSS JOIN (
    SELECT
        SUM(refund) AS total_refund_amount
    FROM returns
) AS refund_summary
CROSS JOIN (
    SELECT
        order_summary.total_orders,
        payment_summary.orders_with_payment
    FROM (
        SELECT
            COUNT(DISTINCT order_id) AS total_orders
        FROM orders
    ) AS order_summary
    CROSS JOIN (
        SELECT
            COUNT(DISTINCT order_id) AS orders_with_payment
        FROM payments
    ) AS payment_summary
) AS payment_summary;

/*
Sprint SQL 5: sprint_5_marketing_analytics.sql
Source: 01_sql/sprint_5_marketing_analytics.sql
Business Owner: See sprint explanation in Project_Documentation_Master.md
Downstream Use: Phase 5 EDA, Phase 6 statistical validation, Phase 7 dashboard, Phase 8 executive report
*/
/*
Sprint 5 - Marketing Analytics

Business Owner:
Marketing Manager

Business Question:
Do promotions appear to improve revenue, orders, AOV, or return outcomes?

Scope:
1. Promotion Usage Rate
2. Promotion Revenue
3. Promotion Orders
4. Promotion AOV
5. Promotion vs Non-Promotion Revenue
6. Promotion by Store
7. Promotion by Category
8. Promotion ROI / Discount Performance
9. Promotion and Return Rate
10. Promotion Performance Summary

Important Dataset Limitations:
1. Every order in the current dataset has a promotion_id.
   Therefore, there is no true non-promotion comparison group.
2. The promotions table contains promotion_id and discount only.
   It does not contain campaign cost, so true ROI cannot be calculated.

Revenue Definition:
Promotion Payment Revenue = SUM(payments.amount)
*/

USE retail_analytics;

/*
Analysis 1: Promotion Usage Rate

Purpose:
Measure how many orders are associated with promotions.
*/

SELECT
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT CASE WHEN o.promotion_id IS NOT NULL THEN o.order_id END) AS promotion_orders,
    COUNT(DISTINCT CASE WHEN o.promotion_id IS NULL THEN o.order_id END) AS non_promotion_orders,
    ROUND(
        COUNT(DISTINCT CASE WHEN o.promotion_id IS NOT NULL THEN o.order_id END)
        / COUNT(DISTINCT o.order_id) * 100,
        2
    ) AS promotion_usage_rate_pct,
    ROUND(
        COUNT(DISTINCT CASE WHEN o.promotion_id IS NULL THEN o.order_id END)
        / COUNT(DISTINCT o.order_id) * 100,
        2
    ) AS non_promotion_order_rate_pct,
    COUNT(DISTINCT pr.promotion_id) AS available_promotions,
    COUNT(DISTINCT o.promotion_id) AS used_promotions
FROM orders AS o
LEFT JOIN promotions AS pr
    ON o.promotion_id = pr.promotion_id;

/*
Analysis 2: Promotion Revenue

Purpose:
Rank promotions by associated payment revenue.
*/

SELECT
    pr.promotion_id,
    pr.discount,
    COUNT(DISTINCT o.order_id) AS promotion_orders,
    SUM(p.amount) AS promotion_payment_revenue,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS promotion_aov,
    ROUND(SUM(p.amount) / totals.total_payment_revenue * 100, 2) AS revenue_share_pct,
    COUNT(DISTINCT o.customer_id) AS customers_using_promotion,
    COUNT(DISTINCT o.store_id) AS stores_using_promotion
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
INNER JOIN promotions AS pr
    ON o.promotion_id = pr.promotion_id
CROSS JOIN (
    SELECT
        SUM(amount) AS total_payment_revenue
    FROM payments
) AS totals
GROUP BY
    pr.promotion_id,
    pr.discount,
    totals.total_payment_revenue
ORDER BY
    promotion_payment_revenue DESC;

/*
Analysis 3: Promotion Orders

Purpose:
Rank promotions by order volume.
*/

SELECT
    pr.promotion_id,
    pr.discount,
    COUNT(DISTINCT o.order_id) AS promotion_orders,
    ROUND(COUNT(DISTINCT o.order_id) / totals.total_orders * 100, 2) AS order_share_pct,
    SUM(p.amount) AS promotion_payment_revenue,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS promotion_aov,
    ROUND(SUM(p.amount) / totals.total_payment_revenue * 100, 2) AS revenue_share_pct
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
INNER JOIN promotions AS pr
    ON o.promotion_id = pr.promotion_id
CROSS JOIN (
    SELECT
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(p.amount) AS total_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
) AS totals
GROUP BY
    pr.promotion_id,
    pr.discount,
    totals.total_orders,
    totals.total_payment_revenue
ORDER BY
    promotion_orders DESC,
    promotion_payment_revenue DESC;

/*
Analysis 4: Promotion AOV

Purpose:
Identify promotions associated with higher average order value.
*/

SELECT
    pr.promotion_id,
    pr.discount,
    COUNT(DISTINCT o.order_id) AS promotion_orders,
    SUM(p.amount) AS promotion_payment_revenue,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS promotion_aov
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
INNER JOIN promotions AS pr
    ON o.promotion_id = pr.promotion_id
GROUP BY
    pr.promotion_id,
    pr.discount
ORDER BY
    promotion_aov DESC,
    promotion_orders DESC;

/*
Analysis 5: Promotion vs Non-Promotion Revenue

Purpose:
Compare promoted and non-promoted orders if both groups exist.

Dataset limitation:
In the current dataset, every order has a promotion_id. Therefore the
non-promotion comparison group has zero orders.
*/

SELECT
    CASE
        WHEN o.promotion_id IS NULL THEN 'Non-Promotion'
        ELSE 'Promotion'
    END AS promotion_flag,
    COUNT(DISTINCT o.order_id) AS orders,
    SUM(p.amount) AS payment_revenue,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS aov,
    ROUND(COUNT(DISTINCT o.order_id) / totals.total_orders * 100, 2) AS order_share_pct,
    ROUND(SUM(p.amount) / totals.total_payment_revenue * 100, 2) AS revenue_share_pct
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
CROSS JOIN (
    SELECT
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(p.amount) AS total_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
) AS totals
GROUP BY
    promotion_flag,
    totals.total_orders,
    totals.total_payment_revenue
ORDER BY
    payment_revenue DESC;

/*
Data support check for non-promotion comparison.
*/

SELECT
    CASE
        WHEN COUNT(DISTINCT CASE WHEN promotion_id IS NULL THEN order_id END) = 0
            THEN 'No non-promotion orders available'
        ELSE 'Promotion and non-promotion comparison is supported'
    END AS non_promotion_comparison_status,
    COUNT(DISTINCT CASE WHEN promotion_id IS NOT NULL THEN order_id END) AS promotion_orders,
    COUNT(DISTINCT CASE WHEN promotion_id IS NULL THEN order_id END) AS non_promotion_orders
FROM orders;

/*
Analysis 6: Promotion by Store

Purpose:
Measure promotion-associated revenue and AOV by store.
*/

SELECT
    s.store_id,
    s.city AS store_city,
    COUNT(DISTINCT o.order_id) AS promotion_orders,
    SUM(p.amount) AS promotion_payment_revenue,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS promotion_aov,
    COUNT(DISTINCT o.promotion_id) AS distinct_promotions_used,
    ROUND(AVG(pr.discount), 2) AS avg_discount
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
INNER JOIN stores AS s
    ON o.store_id = s.store_id
INNER JOIN promotions AS pr
    ON o.promotion_id = pr.promotion_id
GROUP BY
    s.store_id,
    s.city
ORDER BY
    promotion_payment_revenue DESC;

/*
Analysis 7: Promotion by Category

Purpose:
Analyze gross item revenue and quantity by product category for promoted orders.

Important:
Because all orders are promoted in the current dataset, this is effectively
category performance within promoted orders rather than a promoted vs
non-promoted category comparison.
*/

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty * oi.price) AS promoted_gross_revenue,
    SUM(oi.qty) AS promoted_quantity_sold,
    COUNT(DISTINCT o.order_id) AS promoted_orders,
    ROUND(SUM(oi.qty * oi.price) / totals.total_gross_revenue * 100, 2) AS category_revenue_share_pct,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price,
    COUNT(DISTINCT o.promotion_id) AS distinct_promotions_used,
    ROUND(AVG(pr.discount), 2) AS avg_discount
FROM orders AS o
INNER JOIN order_items AS oi
    ON o.order_id = oi.order_id
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN promotions AS pr
    ON o.promotion_id = pr.promotion_id
CROSS JOIN (
    SELECT
        SUM(qty * price) AS total_gross_revenue
    FROM order_items
) AS totals
GROUP BY
    c.category_id,
    c.category_name,
    totals.total_gross_revenue
ORDER BY
    promoted_gross_revenue DESC;

/*
Analysis 8: Promotion ROI / Discount Performance

Purpose:
Evaluate performance by discount bucket.

Dataset limitation:
True ROI cannot be calculated because promotion cost is not available.
This query provides discount-level revenue, order, and AOV performance.
*/

SELECT
    CASE
        WHEN pr.discount < 10 THEN '01. 5-9'
        WHEN pr.discount < 20 THEN '02. 10-19'
        WHEN pr.discount < 30 THEN '03. 20-29'
        ELSE '04. 30-39'
    END AS discount_bucket,
    COUNT(DISTINCT o.order_id) AS orders,
    ROUND(COUNT(DISTINCT o.order_id) / totals.total_orders * 100, 2) AS order_share_pct,
    SUM(p.amount) AS payment_revenue,
    ROUND(SUM(p.amount) / totals.total_payment_revenue * 100, 2) AS revenue_share_pct,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS aov,
    ROUND(AVG(pr.discount), 2) AS avg_discount
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
INNER JOIN promotions AS pr
    ON o.promotion_id = pr.promotion_id
CROSS JOIN (
    SELECT
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(p.amount) AS total_payment_revenue
    FROM orders AS o
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
) AS totals
GROUP BY
    discount_bucket,
    totals.total_orders,
    totals.total_payment_revenue
ORDER BY
    discount_bucket;

/*
Analysis 9: Promotion and Return Rate

Purpose:
Measure return rate and refund exposure by promotion.
*/

SELECT
    promotion_items.promotion_id,
    promotion_items.discount,
    promotion_items.order_item_lines,
    COALESCE(promotion_returns.returned_order_item_lines, 0) AS returned_order_item_lines,
    ROUND(
        COALESCE(promotion_returns.returned_order_item_lines, 0)
        / promotion_items.order_item_lines * 100,
        2
    ) AS item_level_return_rate_pct,
    promotion_items.promotion_orders,
    COALESCE(promotion_returns.orders_with_returns, 0) AS orders_with_returns,
    ROUND(
        COALESCE(promotion_returns.orders_with_returns, 0)
        / promotion_items.promotion_orders * 100,
        2
    ) AS order_level_return_rate_pct,
    COALESCE(promotion_returns.total_refund_amount, 0) AS total_refund_amount
FROM (
    SELECT
        pr.promotion_id,
        pr.discount,
        COUNT(*) AS order_item_lines,
        COUNT(DISTINCT o.order_id) AS promotion_orders
    FROM orders AS o
    INNER JOIN order_items AS oi
        ON o.order_id = oi.order_id
    INNER JOIN promotions AS pr
        ON o.promotion_id = pr.promotion_id
    GROUP BY
        pr.promotion_id,
        pr.discount
) AS promotion_items
LEFT JOIN (
    SELECT
        pr.promotion_id,
        COUNT(DISTINCT r.order_item_id) AS returned_order_item_lines,
        COUNT(DISTINCT o.order_id) AS orders_with_returns,
        SUM(r.refund) AS total_refund_amount
    FROM returns AS r
    INNER JOIN order_items AS oi
        ON r.order_item_id = oi.order_item_id
    INNER JOIN orders AS o
        ON oi.order_id = o.order_id
    INNER JOIN promotions AS pr
        ON o.promotion_id = pr.promotion_id
    GROUP BY
        pr.promotion_id
) AS promotion_returns
    ON promotion_items.promotion_id = promotion_returns.promotion_id
ORDER BY
    item_level_return_rate_pct DESC,
    total_refund_amount DESC;

/*
Analysis 10: Promotion Performance Summary

Purpose:
Provide a one-row marketing KPI summary.
*/

SELECT
    usage_summary.total_orders,
    usage_summary.promotion_orders,
    ROUND(usage_summary.promotion_orders / usage_summary.total_orders * 100, 2) AS promotion_usage_rate_pct,
    usage_summary.used_promotions,
    revenue_summary.payment_revenue,
    ROUND(revenue_summary.payment_revenue / usage_summary.total_orders, 2) AS overall_aov,
    discount_summary.avg_discount,
    return_summary.orders_with_returns,
    ROUND(return_summary.orders_with_returns / usage_summary.total_orders * 100, 2) AS order_level_return_rate_pct,
    return_summary.total_refund_amount
FROM (
    SELECT
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT CASE WHEN promotion_id IS NOT NULL THEN order_id END) AS promotion_orders,
        COUNT(DISTINCT promotion_id) AS used_promotions
    FROM orders
) AS usage_summary
CROSS JOIN (
    SELECT
        SUM(amount) AS payment_revenue
    FROM payments
) AS revenue_summary
CROSS JOIN (
    SELECT
        ROUND(AVG(pr.discount), 2) AS avg_discount
    FROM orders AS o
    INNER JOIN promotions AS pr
        ON o.promotion_id = pr.promotion_id
) AS discount_summary
CROSS JOIN (
    SELECT
        COUNT(DISTINCT o.order_id) AS orders_with_returns,
        SUM(r.refund) AS total_refund_amount
    FROM returns AS r
    INNER JOIN order_items AS oi
        ON r.order_item_id = oi.order_item_id
    INNER JOIN orders AS o
        ON oi.order_id = o.order_id
) AS return_summary;


-- ============================================================
-- PART B: APPENDIX - DEVELOPMENT KPI SQL FROM PHASE 4.0 TO 4.10
-- ============================================================

/*
Appendix SQL 1: phase_4_0_mysql_setup.sql
Source: 01_sql/phase_4_0_mysql_setup.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.0 - MySQL Database Setup

Purpose:
Create the retail analytics database, define all tables, and load CSV files.

Important:
1. Run this setup before running Phase 4 analytics SQL files.
2. This script assumes the CSV files are stored in:
   /Users/fangry/Desktop/archive/
3. If LOAD DATA LOCAL INFILE is disabled in your MySQL client, enable "local infile"
   or import the CSV files through your database tool's CSV import wizard.
*/

CREATE DATABASE IF NOT EXISTS retail_analytics;
USE retail_analytics;

CREATE TABLE IF NOT EXISTS categories (
    category_id INT PRIMARY KEY,
    category_name VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id INT PRIMARY KEY,
    city VARCHAR(100),
    signup_date DATE
);

CREATE TABLE IF NOT EXISTS stores (
    store_id INT PRIMARY KEY,
    city VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INT PRIMARY KEY,
    country VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS promotions (
    promotion_id INT PRIMARY KEY,
    discount DECIMAL(10, 2)
);

CREATE TABLE IF NOT EXISTS products (
    product_id INT PRIMARY KEY,
    category_id INT,
    supplier_id INT,
    price DECIMAL(10, 2),
    FOREIGN KEY (category_id) REFERENCES categories(category_id),
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id INT PRIMARY KEY,
    customer_id INT,
    store_id INT,
    order_date DATE,
    promotion_id INT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id),
    FOREIGN KEY (promotion_id) REFERENCES promotions(promotion_id)
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INT PRIMARY KEY,
    order_id INT,
    product_id INT,
    qty INT,
    price DECIMAL(10, 2),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id INT PRIMARY KEY,
    order_id INT,
    amount DECIMAL(10, 2),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

CREATE TABLE IF NOT EXISTS shipments (
    shipment_id INT PRIMARY KEY,
    order_id INT,
    status VARCHAR(50),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

CREATE TABLE IF NOT EXISTS returns (
    return_id INT PRIMARY KEY,
    order_item_id INT,
    refund DECIMAL(10, 2),
    FOREIGN KEY (order_item_id) REFERENCES order_items(order_item_id)
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id INT PRIMARY KEY,
    store_id INT,
    salary DECIMAL(10, 2),
    FOREIGN KEY (store_id) REFERENCES stores(store_id)
);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/categories.csv'
INTO TABLE categories
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(category_id, category_name);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/customers.csv'
INTO TABLE customers
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(customer_id, city, signup_date);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/stores.csv'
INTO TABLE stores
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(store_id, city);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/suppliers.csv'
INTO TABLE suppliers
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(supplier_id, country);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/promotions.csv'
INTO TABLE promotions
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(promotion_id, discount);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/products.csv'
INTO TABLE products
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(product_id, category_id, supplier_id, price);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/orders.csv'
INTO TABLE orders
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_id, customer_id, store_id, order_date, promotion_id);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/order_items.csv'
INTO TABLE order_items
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_item_id, order_id, product_id, qty, price);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/payments.csv'
INTO TABLE payments
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(payment_id, order_id, amount);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/shipments.csv'
INTO TABLE shipments
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(shipment_id, order_id, status);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/returns.csv'
INTO TABLE returns
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(return_id, order_item_id, refund);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/employees.csv'
INTO TABLE employees
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(employee_id, store_id, salary);

SELECT 'categories' AS table_name, COUNT(*) AS row_count FROM categories
UNION ALL
SELECT 'customers', COUNT(*) FROM customers
UNION ALL
SELECT 'stores', COUNT(*) FROM stores
UNION ALL
SELECT 'suppliers', COUNT(*) FROM suppliers
UNION ALL
SELECT 'promotions', COUNT(*) FROM promotions
UNION ALL
SELECT 'products', COUNT(*) FROM products
UNION ALL
SELECT 'orders', COUNT(*) FROM orders
UNION ALL
SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL
SELECT 'payments', COUNT(*) FROM payments
UNION ALL
SELECT 'shipments', COUNT(*) FROM shipments
UNION ALL
SELECT 'returns', COUNT(*) FROM returns
UNION ALL
SELECT 'employees', COUNT(*) FROM employees;

/*
Appendix SQL 2: phase_4_0_to_4_10_all_sql.sql
Source: 01_sql/phase_4_0_to_4_10_all_sql.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/


/* ============================================================
   FILE: outputs/sql/phase_4_0_mysql_setup.sql
   ============================================================ */

/*
Phase 4.0 - MySQL Database Setup

Purpose:
Create the retail analytics database, define all tables, and load CSV files.

Important:
1. Run this setup before running Phase 4 analytics SQL files.
2. This script assumes the CSV files are stored in:
   /Users/fangry/Desktop/archive/
3. If LOAD DATA LOCAL INFILE is disabled in your MySQL client, enable "local infile"
   or import the CSV files through your database tool's CSV import wizard.
*/

CREATE DATABASE IF NOT EXISTS retail_analytics;
USE retail_analytics;

CREATE TABLE IF NOT EXISTS categories (
    category_id INT PRIMARY KEY,
    category_name VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id INT PRIMARY KEY,
    city VARCHAR(100),
    signup_date DATE
);

CREATE TABLE IF NOT EXISTS stores (
    store_id INT PRIMARY KEY,
    city VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INT PRIMARY KEY,
    country VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS promotions (
    promotion_id INT PRIMARY KEY,
    discount DECIMAL(10, 2)
);

CREATE TABLE IF NOT EXISTS products (
    product_id INT PRIMARY KEY,
    category_id INT,
    supplier_id INT,
    price DECIMAL(10, 2),
    FOREIGN KEY (category_id) REFERENCES categories(category_id),
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id INT PRIMARY KEY,
    customer_id INT,
    store_id INT,
    order_date DATE,
    promotion_id INT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id),
    FOREIGN KEY (promotion_id) REFERENCES promotions(promotion_id)
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INT PRIMARY KEY,
    order_id INT,
    product_id INT,
    qty INT,
    price DECIMAL(10, 2),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id INT PRIMARY KEY,
    order_id INT,
    amount DECIMAL(10, 2),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

CREATE TABLE IF NOT EXISTS shipments (
    shipment_id INT PRIMARY KEY,
    order_id INT,
    status VARCHAR(50),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

CREATE TABLE IF NOT EXISTS returns (
    return_id INT PRIMARY KEY,
    order_item_id INT,
    refund DECIMAL(10, 2),
    FOREIGN KEY (order_item_id) REFERENCES order_items(order_item_id)
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id INT PRIMARY KEY,
    store_id INT,
    salary DECIMAL(10, 2),
    FOREIGN KEY (store_id) REFERENCES stores(store_id)
);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/categories.csv'
INTO TABLE categories
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(category_id, category_name);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/customers.csv'
INTO TABLE customers
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(customer_id, city, signup_date);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/stores.csv'
INTO TABLE stores
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(store_id, city);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/suppliers.csv'
INTO TABLE suppliers
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(supplier_id, country);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/promotions.csv'
INTO TABLE promotions
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(promotion_id, discount);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/products.csv'
INTO TABLE products
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(product_id, category_id, supplier_id, price);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/orders.csv'
INTO TABLE orders
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_id, customer_id, store_id, order_date, promotion_id);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/order_items.csv'
INTO TABLE order_items
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_item_id, order_id, product_id, qty, price);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/payments.csv'
INTO TABLE payments
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(payment_id, order_id, amount);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/shipments.csv'
INTO TABLE shipments
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(shipment_id, order_id, status);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/returns.csv'
INTO TABLE returns
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(return_id, order_item_id, refund);

LOAD DATA LOCAL INFILE '/Users/fangry/Desktop/archive/employees.csv'
INTO TABLE employees
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(employee_id, store_id, salary);

SELECT 'categories' AS table_name, COUNT(*) AS row_count FROM categories
UNION ALL
SELECT 'customers', COUNT(*) FROM customers
UNION ALL
SELECT 'stores', COUNT(*) FROM stores
UNION ALL
SELECT 'suppliers', COUNT(*) FROM suppliers
UNION ALL
SELECT 'promotions', COUNT(*) FROM promotions
UNION ALL
SELECT 'products', COUNT(*) FROM products
UNION ALL
SELECT 'orders', COUNT(*) FROM orders
UNION ALL
SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL
SELECT 'payments', COUNT(*) FROM payments
UNION ALL
SELECT 'shipments', COUNT(*) FROM shipments
UNION ALL
SELECT 'returns', COUNT(*) FROM returns
UNION ALL
SELECT 'employees', COUNT(*) FROM employees;



/* ============================================================
   FILE: outputs/sql/phase_4_1_total_payment_revenue.sql
   ============================================================ */

/*
Phase 4.1 - Sales Analytics
Analysis 1: Total Payment Revenue

Business Question:
How much revenue did the business collect from all orders?

KPI:
Total Payment Revenue

Metric Definition:
Total Payment Revenue = SUM(payments.amount)

SQL Logic:
1. Use the payments table as the source of order-level collected revenue.
2. Sum the amount column across all payment records.
3. Do not join to order_items, because order_items is product-line level and would duplicate payment amounts.

Expected Output:
One row with the total payment revenue.
*/

USE retail_analytics;

SELECT
    SUM(amount) AS total_payment_revenue
FROM payments;


/* ============================================================
   FILE: outputs/sql/phase_4_2_total_orders.sql
   ============================================================ */

/*
Phase 4.2 - Sales Analytics
Analysis 2: Total Orders

Business Question:
How many orders did the business receive?

KPI:
Total Orders

Metric Definition:
Total Orders = COUNT(DISTINCT orders.order_id)

SQL Logic:
1. Use the orders table because it has one row per order.
2. Count distinct order_id values to avoid possible duplication in future joins.
3. Do not use order_items for this KPI because one order can contain multiple product lines.

Expected Output:
One row with the total number of orders.
*/

USE retail_analytics;

SELECT
    COUNT(DISTINCT order_id) AS total_orders
FROM orders;



/* ============================================================
   FILE: outputs/sql/phase_4_3_average_order_value.sql
   ============================================================ */

/*
Phase 4.3 - Sales Analytics
Analysis 3: Average Order Value

Business Question:
How much revenue does each order generate on average?

KPI:
Average Order Value (AOV)

Metric Definition:
AOV = SUM(payments.amount) / COUNT(DISTINCT orders.order_id)

SQL Logic:
1. Use orders as the order-level base table.
2. Join payments to bring in collected revenue.
3. Sum payment amount for total payment revenue.
4. Count distinct order_id values for total orders.
5. Divide revenue by orders to calculate AOV.

Expected Output:
One row with total payment revenue, total orders, and average order value.
*/

USE retail_analytics;

SELECT
    SUM(p.amount) AS total_payment_revenue,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS average_order_value
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id;



/* ============================================================
   FILE: outputs/sql/phase_4_4_revenue_trend_by_month.sql
   ============================================================ */

/*
Phase 4.4 - Sales Analytics
Analysis 4: Revenue Trend by Month

Business Question:
How does payment revenue change over time?

KPI:
Monthly Payment Revenue

Metric Definition:
Monthly Payment Revenue = SUM(payments.amount) grouped by order month

SQL Logic:
1. Use orders as the date source because order_date belongs to the order.
2. Join payments to bring in order-level collected revenue.
3. Group by order month.
4. Return monthly revenue, monthly orders, and monthly AOV for context.

Expected Output:
One row per order month.
*/

USE retail_analytics;

SELECT
    DATE_FORMAT(o.order_date, '%Y-%m') AS order_month,
    SUM(p.amount) AS monthly_payment_revenue,
    COUNT(DISTINCT o.order_id) AS monthly_orders,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS monthly_aov
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
GROUP BY
    DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY
    order_month;



/* ============================================================
   FILE: outputs/sql/phase_4_5_revenue_by_store.sql
   ============================================================ */

/*
Phase 4.5 - Sales Analytics
Analysis 5: Revenue by Store

Business Question:
Which stores contribute the most payment revenue?

KPI:
Store Payment Revenue

Metric Definition:
Store Payment Revenue = SUM(payments.amount) grouped by store

SQL Logic:
1. Use orders to connect each order to a store.
2. Join payments to bring in collected payment revenue.
3. Join stores to bring in store location information.
4. Group by store_id and city.
5. Calculate store revenue, order count, AOV, revenue share, and store rank.

Expected Output:
One row per store, ordered by payment revenue descending.
*/

USE retail_analytics;

WITH store_revenue AS (
    SELECT
        s.store_id,
        s.city AS store_city,
        SUM(p.amount) AS store_payment_revenue,
        COUNT(DISTINCT o.order_id) AS store_orders,
        ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS store_aov
    FROM stores AS s
    INNER JOIN orders AS o
        ON s.store_id = o.store_id
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
    GROUP BY
        s.store_id,
        s.city
)

SELECT
    store_id,
    store_city,
    store_payment_revenue,
    store_orders,
    store_aov,
    ROUND(
        store_payment_revenue / SUM(store_payment_revenue) OVER () * 100,
        2
    ) AS revenue_share_pct,
    RANK() OVER (
        ORDER BY store_payment_revenue DESC
    ) AS revenue_rank
FROM store_revenue
ORDER BY
    store_payment_revenue DESC;



/* ============================================================
   FILE: outputs/sql/phase_4_6_gross_revenue_by_category.sql
   ============================================================ */

/*
Phase 4.6 - Sales Analytics / Product Analytics
Analysis 6: Gross Revenue by Category

Business Question:
Which product categories generate the most gross item revenue?

KPI:
Category Gross Item Revenue

Metric Definition:
Category Gross Item Revenue = SUM(order_items.qty * order_items.price) grouped by category

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to map each product to a category.
3. Join categories to bring in category names.
4. Calculate gross item revenue using qty * transaction price.
5. Return category revenue, quantity sold, and product coverage.

Expected Output:
One row per product category, ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty * oi.price) AS category_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
GROUP BY
    c.category_id,
    c.category_name
ORDER BY
    category_gross_revenue DESC;


/* ============================================================
   FILE: outputs/sql/phase_4_7_gross_revenue_by_supplier.sql
   ============================================================ */

/*
Phase 4.7 - Sales Analytics / Product Analytics
Analysis 7: Gross Revenue by Supplier

Business Question:
Which suppliers generate the most gross item revenue?

KPI:
Supplier Gross Item Revenue

Metric Definition:
Supplier Gross Item Revenue = SUM(order_items.qty * order_items.price) grouped by supplier

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to map each product to a supplier.
3. Join suppliers to bring in supplier country information.
4. Calculate gross item revenue using qty * transaction price.
5. Return supplier revenue, quantity sold, order item lines, product coverage, and average selling price.

Expected Output:
One row per supplier, ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    s.supplier_id,
    s.country AS supplier_country,
    SUM(oi.qty * oi.price) AS supplier_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    s.supplier_id,
    s.country
ORDER BY
    supplier_gross_revenue DESC;



/* ============================================================
   FILE: outputs/sql/phase_4_8_product_revenue_ranking.sql
   ============================================================ */

/*
Phase 4.8 - Product Analytics
Analysis 8: Product Revenue Ranking

Business Question:
Which individual products generate the most gross item revenue?

KPI:
Product Gross Item Revenue

Metric Definition:
Product Gross Item Revenue = SUM(order_items.qty * order_items.price) grouped by product

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to bring in product attributes.
3. Join categories to identify each product category.
4. Join suppliers to identify supplier country.
5. Calculate gross item revenue using qty * transaction price.
6. Return the top 100 products by gross item revenue.

Expected Output:
Top 100 products ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country AS supplier_country,
    p.price AS product_list_price,
    SUM(oi.qty * oi.price) AS product_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country,
    p.price
ORDER BY
    product_gross_revenue DESC
LIMIT 100;



/* ============================================================
   FILE: outputs/sql/phase_4_9_product_quantity_ranking.sql
   ============================================================ */

/*
Phase 4.9 - Product Analytics
Analysis 9: Product Quantity Ranking

Business Question:
Which individual products sell the highest quantity?

KPI:
Total Quantity Sold by Product

Metric Definition:
Product Quantity Sold = SUM(order_items.qty) grouped by product

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to bring in product attributes.
3. Join categories to identify each product category.
4. Join suppliers to identify supplier country.
5. Calculate total quantity sold using SUM(qty).
6. Return the top 100 products by quantity sold.

Expected Output:
Top 100 products ordered by total quantity sold descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country AS supplier_country,
    p.price AS product_list_price,
    SUM(oi.qty) AS total_quantity_sold,
    SUM(oi.qty * oi.price) AS product_gross_revenue,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country,
    p.price
ORDER BY
    total_quantity_sold DESC,
    product_gross_revenue DESC
LIMIT 100;



/* ============================================================
   FILE: outputs/sql/phase_4_10_product_mix_by_category.sql
   ============================================================ */

/*
Phase 4.10 - Product Analytics
Analysis 10: Product Mix by Category

Business Question:
How are revenue and quantity distributed across product categories?

KPI:
Category Revenue Mix and Quantity Mix

Metric Definitions:
Revenue Mix % = Category Gross Revenue / Total Gross Revenue
Quantity Mix % = Category Quantity Sold / Total Quantity Sold
Mix Gap % = Revenue Mix % - Quantity Mix %

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products and categories to map order items to categories.
3. Calculate category gross revenue and category quantity sold.
4. Cross join total revenue and total quantity to calculate mix percentages.
5. Compare revenue mix and quantity mix.

Expected Output:
One row per category, ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty * oi.price) AS category_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price,
    ROUND(SUM(oi.qty * oi.price) / totals.total_gross_revenue * 100, 2) AS revenue_mix_pct,
    ROUND(SUM(oi.qty) / totals.total_quantity_sold * 100, 2) AS quantity_mix_pct,
    ROUND(
        (SUM(oi.qty * oi.price) / totals.total_gross_revenue * 100)
        - (SUM(oi.qty) / totals.total_quantity_sold * 100),
        2
    ) AS mix_gap_pct
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
CROSS JOIN (
    SELECT
        SUM(qty * price) AS total_gross_revenue,
        SUM(qty) AS total_quantity_sold
    FROM order_items
) AS totals
GROUP BY
    c.category_id,
    c.category_name,
    totals.total_gross_revenue,
    totals.total_quantity_sold
ORDER BY
    category_gross_revenue DESC;

/*
Appendix SQL 3: phase_4_1_total_payment_revenue.sql
Source: 01_sql/phase_4_1_total_payment_revenue.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.1 - Sales Analytics
Analysis 1: Total Payment Revenue

Business Question:
How much revenue did the business collect from all orders?

KPI:
Total Payment Revenue

Metric Definition:
Total Payment Revenue = SUM(payments.amount)

SQL Logic:
1. Use the payments table as the source of order-level collected revenue.
2. Sum the amount column across all payment records.
3. Do not join to order_items, because order_items is product-line level and would duplicate payment amounts.

Expected Output:
One row with the total payment revenue.
*/

USE retail_analytics;

SELECT
    SUM(amount) AS total_payment_revenue
FROM payments;

/*
Appendix SQL 4: phase_4_2_total_orders.sql
Source: 01_sql/phase_4_2_total_orders.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.2 - Sales Analytics
Analysis 2: Total Orders

Business Question:
How many orders did the business receive?

KPI:
Total Orders

Metric Definition:
Total Orders = COUNT(DISTINCT orders.order_id)

SQL Logic:
1. Use the orders table because it has one row per order.
2. Count distinct order_id values to avoid possible duplication in future joins.
3. Do not use order_items for this KPI because one order can contain multiple product lines.

Expected Output:
One row with the total number of orders.
*/

USE retail_analytics;

SELECT
    COUNT(DISTINCT order_id) AS total_orders
FROM orders;

/*
Appendix SQL 5: phase_4_3_average_order_value.sql
Source: 01_sql/phase_4_3_average_order_value.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.3 - Sales Analytics
Analysis 3: Average Order Value

Business Question:
How much revenue does each order generate on average?

KPI:
Average Order Value (AOV)

Metric Definition:
AOV = SUM(payments.amount) / COUNT(DISTINCT orders.order_id)

SQL Logic:
1. Use orders as the order-level base table.
2. Join payments to bring in collected revenue.
3. Sum payment amount for total payment revenue.
4. Count distinct order_id values for total orders.
5. Divide revenue by orders to calculate AOV.

Expected Output:
One row with total payment revenue, total orders, and average order value.
*/

USE retail_analytics;

SELECT
    SUM(p.amount) AS total_payment_revenue,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS average_order_value
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id;

/*
Appendix SQL 6: phase_4_4_revenue_trend_by_month.sql
Source: 01_sql/phase_4_4_revenue_trend_by_month.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.4 - Sales Analytics
Analysis 4: Revenue Trend by Month

Business Question:
How does payment revenue change over time?

KPI:
Monthly Payment Revenue

Metric Definition:
Monthly Payment Revenue = SUM(payments.amount) grouped by order month

SQL Logic:
1. Use orders as the date source because order_date belongs to the order.
2. Join payments to bring in order-level collected revenue.
3. Group by order month.
4. Return monthly revenue, monthly orders, and monthly AOV for context.

Expected Output:
One row per order month.
*/

USE retail_analytics;

SELECT
    DATE_FORMAT(o.order_date, '%Y-%m') AS order_month,
    SUM(p.amount) AS monthly_payment_revenue,
    COUNT(DISTINCT o.order_id) AS monthly_orders,
    ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS monthly_aov
FROM orders AS o
INNER JOIN payments AS p
    ON o.order_id = p.order_id
GROUP BY
    DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY
    order_month;

/*
Appendix SQL 7: phase_4_5_revenue_by_store.sql
Source: 01_sql/phase_4_5_revenue_by_store.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.5 - Sales Analytics
Analysis 5: Revenue by Store

Business Question:
Which stores contribute the most payment revenue?

KPI:
Store Payment Revenue

Metric Definition:
Store Payment Revenue = SUM(payments.amount) grouped by store

SQL Logic:
1. Use orders to connect each order to a store.
2. Join payments to bring in collected payment revenue.
3. Join stores to bring in store location information.
4. Group by store_id and city.
5. Calculate store revenue, order count, AOV, revenue share, and store rank.

Expected Output:
One row per store, ordered by payment revenue descending.
*/

USE retail_analytics;

WITH store_revenue AS (
    SELECT
        s.store_id,
        s.city AS store_city,
        SUM(p.amount) AS store_payment_revenue,
        COUNT(DISTINCT o.order_id) AS store_orders,
        ROUND(SUM(p.amount) / COUNT(DISTINCT o.order_id), 2) AS store_aov
    FROM stores AS s
    INNER JOIN orders AS o
        ON s.store_id = o.store_id
    INNER JOIN payments AS p
        ON o.order_id = p.order_id
    GROUP BY
        s.store_id,
        s.city
)

SELECT
    store_id,
    store_city,
    store_payment_revenue,
    store_orders,
    store_aov,
    ROUND(
        store_payment_revenue / SUM(store_payment_revenue) OVER () * 100,
        2
    ) AS revenue_share_pct,
    RANK() OVER (
        ORDER BY store_payment_revenue DESC
    ) AS revenue_rank
FROM store_revenue
ORDER BY
    store_payment_revenue DESC;

/*
Appendix SQL 8: phase_4_6_gross_revenue_by_category.sql
Source: 01_sql/phase_4_6_gross_revenue_by_category.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.6 - Sales Analytics / Product Analytics
Analysis 6: Gross Revenue by Category

Business Question:
Which product categories generate the most gross item revenue?

KPI:
Category Gross Item Revenue

Metric Definition:
Category Gross Item Revenue = SUM(order_items.qty * order_items.price) grouped by category

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to map each product to a category.
3. Join categories to bring in category names.
4. Calculate gross item revenue using qty * transaction price.
5. Return category revenue, quantity sold, and product coverage.

Expected Output:
One row per product category, ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty * oi.price) AS category_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
GROUP BY
    c.category_id,
    c.category_name
ORDER BY
    category_gross_revenue DESC;

/*
Appendix SQL 9: phase_4_7_gross_revenue_by_supplier.sql
Source: 01_sql/phase_4_7_gross_revenue_by_supplier.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.7 - Sales Analytics / Product Analytics
Analysis 7: Gross Revenue by Supplier

Business Question:
Which suppliers generate the most gross item revenue?

KPI:
Supplier Gross Item Revenue

Metric Definition:
Supplier Gross Item Revenue = SUM(order_items.qty * order_items.price) grouped by supplier

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to map each product to a supplier.
3. Join suppliers to bring in supplier country information.
4. Calculate gross item revenue using qty * transaction price.
5. Return supplier revenue, quantity sold, order item lines, product coverage, and average selling price.

Expected Output:
One row per supplier, ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    s.supplier_id,
    s.country AS supplier_country,
    SUM(oi.qty * oi.price) AS supplier_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    s.supplier_id,
    s.country
ORDER BY
    supplier_gross_revenue DESC;

/*
Appendix SQL 10: phase_4_8_product_revenue_ranking.sql
Source: 01_sql/phase_4_8_product_revenue_ranking.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.8 - Product Analytics
Analysis 8: Product Revenue Ranking

Business Question:
Which individual products generate the most gross item revenue?

KPI:
Product Gross Item Revenue

Metric Definition:
Product Gross Item Revenue = SUM(order_items.qty * order_items.price) grouped by product

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to bring in product attributes.
3. Join categories to identify each product category.
4. Join suppliers to identify supplier country.
5. Calculate gross item revenue using qty * transaction price.
6. Return the top 100 products by gross item revenue.

Expected Output:
Top 100 products ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country AS supplier_country,
    p.price AS product_list_price,
    SUM(oi.qty * oi.price) AS product_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country,
    p.price
ORDER BY
    product_gross_revenue DESC
LIMIT 100;

/*
Appendix SQL 11: phase_4_9_product_quantity_ranking.sql
Source: 01_sql/phase_4_9_product_quantity_ranking.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.9 - Product Analytics
Analysis 9: Product Quantity Ranking

Business Question:
Which individual products sell the highest quantity?

KPI:
Total Quantity Sold by Product

Metric Definition:
Product Quantity Sold = SUM(order_items.qty) grouped by product

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products to bring in product attributes.
3. Join categories to identify each product category.
4. Join suppliers to identify supplier country.
5. Calculate total quantity sold using SUM(qty).
6. Return the top 100 products by quantity sold.

Expected Output:
Top 100 products ordered by total quantity sold descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country AS supplier_country,
    p.price AS product_list_price,
    SUM(oi.qty) AS total_quantity_sold,
    SUM(oi.qty * oi.price) AS product_gross_revenue,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.order_id) AS distinct_orders,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
INNER JOIN suppliers AS s
    ON p.supplier_id = s.supplier_id
GROUP BY
    oi.product_id,
    c.category_name,
    p.supplier_id,
    s.country,
    p.price
ORDER BY
    total_quantity_sold DESC,
    product_gross_revenue DESC
LIMIT 100;

/*
Appendix SQL 12: phase_4_10_product_mix_by_category.sql
Source: 01_sql/phase_4_10_product_mix_by_category.sql
Purpose: Development-stage KPI query retained for audit traceability.
*/
/*
Phase 4.10 - Product Analytics
Analysis 10: Product Mix by Category

Business Question:
How are revenue and quantity distributed across product categories?

KPI:
Category Revenue Mix and Quantity Mix

Metric Definitions:
Revenue Mix % = Category Gross Revenue / Total Gross Revenue
Quantity Mix % = Category Quantity Sold / Total Quantity Sold
Mix Gap % = Revenue Mix % - Quantity Mix %

SQL Logic:
1. Use order_items as the item-level sales fact table.
2. Join products and categories to map order items to categories.
3. Calculate category gross revenue and category quantity sold.
4. Cross join total revenue and total quantity to calculate mix percentages.
5. Compare revenue mix and quantity mix.

Expected Output:
One row per category, ordered by gross item revenue descending.

Compatibility Note:
This basic version avoids CTEs, window functions, and variables so it can run on older MySQL versions.
*/

USE retail_analytics;

SELECT
    c.category_id,
    c.category_name,
    SUM(oi.qty * oi.price) AS category_gross_revenue,
    SUM(oi.qty) AS total_quantity_sold,
    COUNT(*) AS order_item_lines,
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    ROUND(SUM(oi.qty * oi.price) / SUM(oi.qty), 2) AS avg_selling_price,
    ROUND(SUM(oi.qty * oi.price) / totals.total_gross_revenue * 100, 2) AS revenue_mix_pct,
    ROUND(SUM(oi.qty) / totals.total_quantity_sold * 100, 2) AS quantity_mix_pct,
    ROUND(
        (SUM(oi.qty * oi.price) / totals.total_gross_revenue * 100)
        - (SUM(oi.qty) / totals.total_quantity_sold * 100),
        2
    ) AS mix_gap_pct
FROM order_items AS oi
INNER JOIN products AS p
    ON oi.product_id = p.product_id
INNER JOIN categories AS c
    ON p.category_id = c.category_id
CROSS JOIN (
    SELECT
        SUM(qty * price) AS total_gross_revenue,
        SUM(qty) AS total_quantity_sold
    FROM order_items
) AS totals
GROUP BY
    c.category_id,
    c.category_name,
    totals.total_gross_revenue,
    totals.total_quantity_sold
ORDER BY
    category_gross_revenue DESC;
