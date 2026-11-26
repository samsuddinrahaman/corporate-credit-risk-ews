# Power BI Star Schema & Manual Assembly Guide

> **Validation Status:** Power BI Desktop is not installed in the local Windows build environment. Therefore, no `.pbix` binary has been fabricated. Instead, verified Power BI-ready star schema CSVs (`powerbi/datasets/`), DAX measures (`powerbi/dax/dax_measures.dax`), Power Query M scripts (`powerbi/power_query/transformations.pq`), and the banking JSON theme (`powerbi/themes/creditwatch_banking_theme.json`) are provided for direct assembly in Power BI Desktop.

## 1. Star Schema Design

| Table | Type | Grain | Primary / Foreign Keys |
|---|---|---|---|
| `Dim_Borrowers` | Dimension | 1 row per corporate borrower | PK: `borrower_id`, FK: `industry_id`, `geography_id` |
| `Dim_Industries` | Dimension | 1 row per industry sector | PK: `industry_id` |
| `Dim_Geographies` | Dimension | 1 row per city/state | PK: `geography_id` |
| `Dim_Date` | Dimension | 1 row per calendar day (FY24–FY26) | PK: `Date` |
| `Fact_Facilities` | Fact | 1 row per lending facility | PK: `facility_id`, FK: `borrower_id` |
| `Fact_Risk_Scores` | Fact | 1 row per borrower scoring snapshot | FK: `borrower_id`, `scoring_date` |
| `Fact_Alerts` | Fact | 1 row per EWS alert | PK: `alert_id`, FK: `borrower_id`, `rule_id` |

## 2. Five Report Pages

1. **Executive Credit Risk Overview:** KPI cards (Total Borrowers, Total Sanctioned/Outstanding ₹ Cr, Exposure at Risk, Open Alerts, Illustrative ECL), Risk Category Bar Chart, Industry Concentration.
2. **Borrower 360 and Financial Health:** Borrower slicer, Rating & Score cards, 12-quarter DSCR/Current Ratio/Debt-to-Equity trend lines, Facility table.
3. **Early Warning Signal Monitoring:** Alert Severity matrix, SLA Breach Rate gauge, Open Alerts aging table by Rule and Analyst.
4. **Industry and Portfolio Concentration:** Geographical map/donut by Region, Top 15 Borrowers table, Secured vs Unsecured split.
5. **Stress Testing and Scenario Analysis:** Baseline vs Stressed ECL comparison, Risk Category Migration matrix, Exposure at Risk delta.

## 3. Row-Level Security (RLS) Design

- **Relationship Manager Role:** `[relationship_manager_id] = USERPRINCIPALNAME()` on `Dim_Borrowers`.
- **Regional Credit Head Role:** `[region] = "West"` (or mapped region table).
- **Executive / Risk Admin Role:** Unrestricted portfolio read access.
