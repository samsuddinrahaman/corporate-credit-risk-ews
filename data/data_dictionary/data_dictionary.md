# CreditWatch EWS — Data Dictionary

**Version:** 1.0.0 | **Currency:** INR (₹) | **Financial Year:** April to March

## 1. `borrowers`
| Field | Type | Unit / Format | Nullable | Validation Rule / Assumption |
|---|---|---|---|---|
| `borrower_id` | VARCHAR(20) | `BRW-00001` | No (PK) | Unique identifier |
| `company_name` | VARCHAR(180) | Text | No | Synthetic Indian corporate name |
| `industry_id` | INTEGER | FK -> `industries` | No | Valid industry reference |
| `geography_id` | INTEGER | FK -> `geographies` | No | Valid geography reference |
| `annual_turnover_inr` | FLOAT | INR (₹) | No | `>= 0` |
| `internal_credit_rating` | VARCHAR(12) | AAA..B | No | Internal simulated rating scale |
| `external_credit_rating` | VARCHAR(12) | AAA..B | No | Simulated agency rating |
| `simulated_default_12m` | BOOLEAN | True/False | No | Explicitly simulated 12m default target |

## 2. `lending_facilities`
| Field | Type | Unit / Format | Nullable | Validation Rule / Assumption |
|---|---|---|---|---|
| `facility_id` | VARCHAR(24) | `FAC-000001` | No (PK) | Unique identifier |
| `borrower_id` | VARCHAR(20) | FK -> `borrowers` | No | Referential integrity enforced |
| `facility_type` | VARCHAR(40) | Term Loan, CC, OD, WCL, BG, LC | No | Funded vs Non-Funded |
| `sanctioned_amount_inr` | FLOAT | INR (₹) | No | `> 0` |
| `outstanding_principal_inr` | FLOAT | INR (₹) | No | `>= 0` |
| `days_past_due` | INTEGER | Days | No | `>= 0` |

## 3. `financial_ratios` (Derived Formulas & Zero-Denominator Treatment)
- **Debt-to-Equity:** `total_debt_inr / shareholder_equity_inr` (`NULL` if `shareholder_equity_inr <= 0`).
- **Current Ratio:** `current_assets_inr / current_liabilities_inr` (`NULL` if `current_liabilities_inr == 0`).
- **Quick Ratio:** `(current_assets_inr - inventory_inr) / current_liabilities_inr` (uses `0.70 * current_assets_inr` proxy when inventory is unavailable).
- **Interest Coverage Ratio (ICR):** `ebit_inr / interest_expense_inr` (`NULL` if `interest_expense_inr <= 0`).
- **DSCR:** `ebitda_inr / debt_service_obligation_inr` (`NULL` if `debt_service_obligation_inr <= 0`).
- **EBITDA Margin / Net Profit Margin:** Divided by `revenue_inr` (`NULL` if `revenue_inr <= 0`).
- **LTV Ratio:** `outstanding_principal_inr / collateral_value_inr` (`NULL` if unsecured / `collateral_value_inr <= 0`).
