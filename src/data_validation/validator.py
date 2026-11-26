"""Data quality validation suite for synthetic and ingested banking datasets."""

import uuid
from datetime import datetime

import pandas as pd


def run_data_quality_checks(datasets: dict[str, pd.DataFrame]) -> list[dict]:
    """Execute data quality checks across generated or loaded dataframes."""
    run_id = str(uuid.uuid4())
    now = datetime.utcnow()
    results: list[dict] = []

    def _add(check_name: str, table_name: str, total: int, failures: int, details: str) -> None:
        status = "PASS" if failures == 0 else "FAIL"
        results.append(
            {
                "run_id": run_id,
                "check_name": check_name,
                "table_name": table_name,
                "status": status,
                "records_checked": int(total),
                "failures_found": int(failures),
                "details": details,
                "checked_at": now,
            }
        )

    b = datasets["borrowers"]
    f = datasets["lending_facilities"]
    s = datasets["financial_statements"]
    r = datasets["repayments"]

    # 1. Unique primary keys
    _add(
        "Unique Borrower Primary Keys",
        "borrowers",
        len(b),
        int(b["borrower_id"].duplicated().sum()),
        "Checks borrower_id uniqueness.",
    )
    _add(
        "Unique Facility Primary Keys",
        "lending_facilities",
        len(f),
        int(f["facility_id"].duplicated().sum()),
        "Checks facility_id uniqueness.",
    )

    # 2. Referential integrity
    orphan_fac = int((~f["borrower_id"].isin(b["borrower_id"])).sum())
    _add(
        "Facility -> Borrower Referential Integrity",
        "lending_facilities",
        len(f),
        orphan_fac,
        "Ensures all facilities map to valid borrowers.",
    )
    orphan_stmt = int((~s["borrower_id"].isin(b["borrower_id"])).sum())
    _add(
        "Statement -> Borrower Referential Integrity",
        "financial_statements",
        len(s),
        orphan_stmt,
        "Ensures all financial statements map to valid borrowers.",
    )

    # 3. Non-negative monetary amounts & valid dates
    neg_amt = int(((f["sanctioned_amount_inr"] <= 0) | (f["outstanding_principal_inr"] < 0)).sum())
    _add(
        "Valid Facility Monetary Amounts",
        "lending_facilities",
        len(f),
        neg_amt,
        "Sanctioned > 0 and Outstanding >= 0.",
    )
    bad_dates = int((pd.to_datetime(f["maturity_date"]) <= pd.to_datetime(f["sanction_date"])).sum())
    _add(
        "Chronological Facility Dates",
        "lending_facilities",
        len(f),
        bad_dates,
        "Maturity date must be after sanction date.",
    )

    # 4. Logical accounting identity check: Total Assets ~= Total Liabilities + Equity
    diff = (s["total_assets_inr"] - (s["total_liabilities_inr"] + s["shareholder_equity_inr"])).abs()
    bad_bs = int((diff > 1.0).sum())
    _add(
        "Balance Sheet Accounting Identity",
        "financial_statements",
        len(s),
        bad_bs,
        "Total Assets must equal Total Liabilities + Shareholder Equity within rounding.",
    )

    # 5. Repayment DPD non-negative
    bad_dpd = int((r["days_past_due"] < 0).sum())
    _add(
        "Repayment DPD Non-Negative",
        "repayments",
        len(r),
        bad_dpd,
        "Days Past Due must be >= 0.",
    )

    return results
