# Project Summary

## Goal

The goal of this project was to analyse a retail business from several angles and turn the results into practical business recommendations. I used SQL for the main aggregations, Python for EDA and statistical analysis, and a final report to summarise the findings.

## Analysis areas

1. Sales performance
2. Product and merchandise performance
3. Customer value
4. Operations and returns
5. Promotion analysis

## Key metric decisions

The most important design choice was separating revenue definitions. I used payment revenue for cash collection questions and gross merchandise revenue for product/category questions. Refunds and promotion revenue were handled separately.

This helped avoid a common problem in analytics projects: using one revenue number for several different business questions.

## Main recommendations

| Recommendation | Reason |
|---|---|
| Separate payment revenue and gross merchandise revenue in reporting | These metrics answer different questions |
| Track repeat customers and historical CLV | Customer value is not evenly distributed |
| Monitor high-return products, categories, and stores | Return patterns can point to operational issues |
| Use Pareto and ABC analysis for product planning | Product portfolios need prioritisation |
| Treat promotion results as exploratory unless a control group exists | The current data does not prove causal lift |

## What I would do next

If more data were available, I would add margin analysis, inventory analysis, customer cohort retention, and a proper promotion experiment design.
