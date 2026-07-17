# Retail Analytics Executive Report

## Executive Summary

This project reviews a retail business across five areas: sales, merchandise, customers, operations, and promotions. The purpose is not only to calculate KPIs, but to decide which numbers are useful for management and which ones need more evidence before they are used for decisions.

The dataset supports a solid view of revenue, orders, product performance, customer purchasing history, returns, refunds, shipments, discounts, and promotion records. It does not support every question a real retailer would ask. Margin, inventory, store cost, detailed customer demographics, lead time, and a clean promotion control group are not available. I have treated those gaps as part of the analysis rather than hiding them.

The business generated $3.02B in collected payment revenue from 300,000 orders. Item-level gross merchandise revenue was $3.83B. These two numbers are related, but they should not be used interchangeably. The project therefore separates payment revenue, gross merchandise revenue, refunds, customer revenue, and promotion revenue throughout the SQL, Python analysis, statistics, dashboard design, and final recommendations.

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

Payment revenue was $3.02B across 300,000 orders. Gross merchandise revenue was $3.83B. Across the full months in the analysis window, average monthly payment revenue was about $62.8M and average monthly order volume was about 6,246 orders.

The store network is not overly dependent on one flagship location. The highest payment-revenue store in the output is Store 7 in Delhi, with $32.1M from 3,167 orders. That is meaningful, but it is not large enough to suggest the business is carried by one store alone.

The main sales recommendation is to keep an executive dashboard focused on a small set of KPIs: Payment Revenue, Gross Merchandise Revenue, Orders, Payment AOV, Gross AOV, Active Customers, Late Shipment Rate, and Return Rate. More detailed cuts belong in drill-through pages rather than on the first page.

## 7. Merchandise Performance

The merchandise view shows a broad product portfolio. The dataset contains 10,000 sold products. ABC analysis shows that Class A products account for 80.0% of revenue, but this threshold requires 7,505 products. Class B contains 1,788 products and Class C contains 707 products.

This means the business is not a simple "few hero products" story. The top category is Cat_5, with $136.7M in gross merchandise revenue and 53,906 units sold. Several other categories sit close behind it, so category management should focus on portfolio structure rather than only the single top category.

The recommended merchandise workflow is:

- Track category revenue and quantity together.
- Use ABC class to separate core products from long-tail products.
- Review long-tail SKUs for productivity, but avoid cutting products only because they are not top-ranked.
- Add margin data later before making true profitability decisions.

## 8. Customer Analytics

The customer base contains 49,886 active customers. Average historical CLV is $60.5K, while median customer revenue is $57.7K and the 95th percentile is $111.1K. The repeat purchase rate is 98.6%.

The main customer story is not only that repeat customers matter. It is that customer value should be managed as a lifecycle: acquisition, activation, retention, and value. The current dataset is strongest on retention and historical value. It is weaker on acquisition channel, demographic segmentation, and churn risk because those fields are not available.

The CLV model supports this view. The customer CLV driver model achieved an R-squared of 0.755. Order count is the clearest driver in the coefficient output, which is consistent with a practical CRM interpretation: customers who buy more often generate more value. This sounds obvious, but it is exactly the kind of simple relationship that should be monitored before building more complex segmentation.

## 9. Operations and Returns

The item-level return rate is 4.9% and total refund amount is $76.0M. Late shipment rate is 33.3%. The highest return-rate store in the output is Store 25 in Delhi, with a return rate of 5.7%. The highest return-rate category is Cat_11, at 5.3%.

The return rate does not look extreme at the aggregate level, but averages can hide small pockets of risk. For that reason, operations should use store and category exception monitoring. A return rate that is only slightly above average can still matter if the category has high volume or the store has other fulfilment issues.

The current data does not include exact shipment lead time, warehouse information, courier details, or reason codes for returns. Those missing fields are important. Without them, the analysis can identify where risk appears, but it cannot fully explain why the risk exists.

## 10. Marketing and Promotion Analysis

Promotion analysis is the easiest place to overclaim, so I treated it carefully. The promotion fields are useful for monitoring discounts and promotion-linked results, but they do not provide a clean control group. The current key metrics show promotion usage at 100.0% across 50 promotions, which means the project should not claim causal promotion lift.

Discount bucket analysis is still useful. The highest average discount bucket is 04. 30-39, with average discount of 35.2% and AOV of $10.1K. However, a difference in AOV by discount bucket is not the same as proof that discounts caused higher sales. Customers, products, order mix, and campaign timing may all affect the result.

The recommendation is to use the current dashboard for promotion monitoring, then design a better test before making budget decisions. A future promotion test should include either a holdout group, matched control group, or A/B test design.

## 11. Statistical Evidence

The statistical phase tested nine business questions. 3 out of 9 tests rejected the null hypothesis. The important point is not the count itself, but whether each result has practical business meaning.

| Test | Decision area | Decision | Practical effect |
|---|---|---|---|
| HT01 | Executive revenue monitoring | Fail to reject H0 | Negligible practical effect. |
| HT02 | Store network benchmarking | Fail to reject H0 | Small practical effect. |
| HT03 | Category pricing and merchandising | Fail to reject H0 | Negligible practical effect. |
| HT04 | Supplier portfolio management | Reject H0 | Strong explanatory strength. |
| HT05 | Customer retention strategy | Reject H0 | Large difference. |
| HT06 | City-level CRM strategy | Fail to reject H0 | Negligible practical effect. |
| HT07 | Promotion return-risk monitoring | Fail to reject H0 | Negligible association. |
| HT08 | Logistics and fulfilment monitoring | Fail to reject H0 | Negligible association. |
| HT09 | Discount and AOV monitoring | Reject H0 | Negligible practical effect. |

Several tests were not statistically significant or had negligible practical effects. That is still useful. It means the report does not force a story where the data does not support one. For example, monthly revenue and city-level store revenue differences did not show strong evidence of meaningful differences. Supplier portfolio management and customer retention showed stronger evidence and are better candidates for management attention.

## 12. Model Review

The order revenue driver model performed strongly, with R-squared of 0.912 and adjusted R-squared of 0.912. The main drivers were quantity and item price, which is consistent with the business logic of item-level revenue.

The customer CLV model had R-squared of 0.755. It is useful for explaining historical customer value, especially through order count, but it should not be treated as a full churn or lifetime-value forecasting model because acquisition channel, demographics, and future behaviour are missing.

The return probability model did not perform well. Its AUC was 0.501, which is close to random classification. That is an important result. It suggests that the available features are not enough to predict item returns reliably. Instead of forcing a weak predictive model into production, operations should collect better return reason, fulfilment, lead-time, and product-condition fields.

## 13. Dashboard Design

The Power BI dashboard should not be one page of generic charts. It should follow the same business-owner structure used in the analysis.

| Page | Owner | Core question | Decision supported |
|---|---|---|---|
| Executive Sales | Executive Team | How is the business performing overall? | Monitor business scale; concentration; and operating stability |
| Merchandise | Merchandise Manager | What merchandise truly drives revenue? | Prioritize assortment; SKU productivity; and supplier focus |
| Customer | CRM / Customer Analytics Team | Who creates customer value? | Focus retention and segmentation on high-value customers |
| Operations | Operations Manager | Where are the operating risks? | Monitor fulfilment and return risk by exception |
| Marketing | Marketing Manager | Do promotions help? | Report promotion performance carefully because no control group exists |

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
