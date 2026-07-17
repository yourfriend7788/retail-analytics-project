/*
Enterprise Retail Analytics - SQL Validation Checks

Purpose:
These checks are designed to detect common data quality and KPI risks before SQL analytics outputs are used in Python, Power BI, or executive reporting.

Note:
Table and column names may need small adjustments depending on the final database schema.
*/

-- ============================================================
-- 1. Duplicate Primary Key Checks
-- ============================================================

SELECT 'orders_duplicate_order_id' AS check_name, order_id, COUNT(*) AS row_count
FROM orders
GROUP BY order_id
HAVING COUNT(*) > 1;

SELECT 'customers_duplicate_customer_id' AS check_name, customer_id, COUNT(*) AS row_count
FROM customers
GROUP BY customer_id
HAVING COUNT(*) > 1;

SELECT 'products_duplicate_product_id' AS check_name, product_id, COUNT(*) AS row_count
FROM products
GROUP BY product_id
HAVING COUNT(*) > 1;

-- ============================================================
-- 2. Missing Key Checks
-- ============================================================

SELECT 'orders_missing_customer_id' AS check_name, COUNT(*) AS issue_count
FROM orders
WHERE customer_id IS NULL;

SELECT 'order_items_missing_order_id' AS check_name, COUNT(*) AS issue_count
FROM order_items
WHERE order_id IS NULL;

SELECT 'order_items_missing_product_id' AS check_name, COUNT(*) AS issue_count
FROM order_items
WHERE product_id IS NULL;

-- ============================================================
-- 3. Orphan Key Checks
-- ============================================================

SELECT 'order_items_orphan_order_id' AS check_name, COUNT(*) AS issue_count
FROM order_items oi
LEFT JOIN orders o ON oi.order_id = o.order_id
WHERE o.order_id IS NULL;

SELECT 'order_items_orphan_product_id' AS check_name, COUNT(*) AS issue_count
FROM order_items oi
LEFT JOIN products p ON oi.product_id = p.product_id
WHERE p.product_id IS NULL;

SELECT 'orders_orphan_customer_id' AS check_name, COUNT(*) AS issue_count
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

-- ============================================================
-- 4. Negative or Invalid Value Checks
-- ============================================================

SELECT 'order_items_non_positive_quantity' AS check_name, COUNT(*) AS issue_count
FROM order_items
WHERE quantity <= 0;

SELECT 'order_items_negative_price' AS check_name, COUNT(*) AS issue_count
FROM order_items
WHERE unit_price < 0;

SELECT 'payments_negative_amount' AS check_name, COUNT(*) AS issue_count
FROM payments
WHERE amount < 0;

-- ============================================================
-- 5. Revenue Sanity Checks
-- ============================================================

SELECT
    'gross_revenue_sanity' AS check_name,
    SUM(quantity * unit_price) AS gross_merchandise_revenue
FROM order_items;

SELECT
    'payment_revenue_sanity' AS check_name,
    SUM(amount) AS payment_revenue
FROM payments;

-- ============================================================
-- 6. Join Multiplication Risk Check
-- ============================================================

WITH order_item_counts AS (
    SELECT order_id, COUNT(*) AS item_lines
    FROM order_items
    GROUP BY order_id
),
payment_counts AS (
    SELECT order_id, COUNT(*) AS payment_lines
    FROM payments
    GROUP BY order_id
)
SELECT
    'orders_with_multiple_items_and_multiple_payments' AS check_name,
    COUNT(*) AS risky_order_count
FROM order_item_counts oi
JOIN payment_counts p ON oi.order_id = p.order_id
WHERE oi.item_lines > 1
  AND p.payment_lines > 1;
