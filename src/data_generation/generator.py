"""Deterministic synthetic Indian corporate banking dataset generator.

Generates borrowers, facilities, collateral, 12 quarters of financial statements,
36 months of repayment monitoring history, credit ratings, and synthetic non-financial
risk events. Exports raw/processed CSV & Parquet and compact sample datasets.
"""

import random
from datetime import date, timedelta

import numpy as np
import pandas as pd
from faker import Faker

from src.config import BASE_DIR, load_yaml_config
from src.financial_ratios.calculator import compute_borrower_ratios

INDUSTRIES = [
    ("Infrastructure & Construction", "EPC & Highways", "High", 68.0),
    ("Steel & Metals", "Integrated Steel", "High", 64.0),
    ("Textiles & Apparel", "Spinning & Weaving", "Medium", 58.0),
    ("Pharmaceuticals", "Formulations & API", "Low", 30.0),
    ("IT & Software Services", "Enterprise IT", "Low", 25.0),
    ("Automotive & Components", "OEM & Ancillaries", "Medium", 48.0),
    ("Chemicals & Petrochemicals", "Specialty Chemicals", "Medium", 52.0),
    ("Power & Renewable Energy", "Solar & Thermal", "Medium", 55.0),
    ("FMCG & Retail", "Consumer Staples", "Low", 32.0),
    ("Real Estate & Commercial", "Commercial Leasing", "High", 76.0),
    ("Logistics & Warehousing", "Supply Chain", "Medium", 46.0),
    ("Telecom & Media", "Digital Infrastructure", "Medium", 44.0),
]

GEOGRAPHIES = [
    ("Mumbai", "Maharashtra", "West"),
    ("Pune", "Maharashtra", "West"),
    ("Ahmedabad", "Gujarat", "West"),
    ("Surat", "Gujarat", "West"),
    ("New Delhi", "Delhi NCR", "North"),
    ("Gurugram", "Haryana", "North"),
    ("Noida", "Uttar Pradesh", "North"),
    ("Bengaluru", "Karnataka", "South"),
    ("Chennai", "Tamil Nadu", "South"),
    ("Hyderabad", "Telangana", "South"),
    ("Kolkata", "West Bengal", "East"),
    ("Bhubaneswar", "Odisha", "East"),
    ("Indore", "Madhya Pradesh", "Central"),
    ("Jaipur", "Rajasthan", "North"),
]

CONSTITUTIONS = [
    "Private Limited",
    "Public Limited",
    "Listed Corporate",
    "Limited Liability Partnership",
]

FACILITY_TYPES = [
    ("Term Loan", "Funded", 0.35),
    ("Cash Credit", "Funded", 0.22),
    ("Working Capital Loan", "Funded", 0.18),
    ("Overdraft", "Funded", 0.10),
    ("Bank Guarantee", "Non-Funded", 0.09),
    ("Letter of Credit", "Non-Funded", 0.06),
]

COLLATERAL_TYPES = [
    ("Immovable Property", 20.0),
    ("Plant & Machinery", 30.0),
    ("Current Assets / Receivables", 35.0),
    ("Financial Collateral / FD", 10.0),
]

RATINGS = ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-", "BB+", "BB", "B"]

NFR_EVENTS = [
    ("Management Change", "Medium", "Synthetic event: CFO resignation announced during quarter."),
    ("Industry Deterioration", "Medium", "Synthetic event: Sector margin compression reported."),
    ("Adverse News", "High", "Synthetic event: Media report on delayed vendor payments."),
    ("Legal Dispute", "High", "Synthetic event: Commercial arbitration initiated by supplier."),
    ("Auditor Qualification", "Critical", "Synthetic event: Statutory auditor raised going-concern note."),
    ("Operational Disruption", "Medium", "Synthetic event: Temporary plant shutdown for maintenance."),
    ("Collateral Deterioration", "High", "Synthetic event: Revaluation showed decline in pledged asset."),
]

QUARTERS = [
    ("FY24Q1", date(2023, 6, 30)),
    ("FY24Q2", date(2023, 9, 30)),
    ("FY24Q3", date(2023, 12, 31)),
    ("FY24Q4", date(2024, 3, 31)),
    ("FY25Q1", date(2024, 6, 30)),
    ("FY25Q2", date(2024, 9, 30)),
    ("FY25Q3", date(2024, 12, 31)),
    ("FY25Q4", date(2025, 3, 31)),
    ("FY26Q1", date(2025, 6, 30)),
    ("FY26Q2", date(2025, 9, 30)),
    ("FY26Q3", date(2025, 12, 31)),
    ("FY26Q4", date(2026, 3, 31)),
]


def generate_synthetic_dataset(profile: str = "dev", export_files: bool = True) -> dict[str, pd.DataFrame]:
    """Generate a reproducible synthetic corporate banking dataset."""
    cfg = load_yaml_config("data_profiles.yaml")["profiles"][profile]
    seed = int(cfg["random_seed"])
    num_borrowers = int(cfg["num_borrowers"])
    history_months = int(cfg["history_months"])

    rng = np.random.default_rng(seed)
    random.seed(seed)
    fake = Faker("en_IN")
    Faker.seed(seed)

    # 1. Industries & Geographies
    df_industries = pd.DataFrame(
        [
            {
                "industry_id": idx + 1,
                "industry_name": row[0],
                "industry_subcategory": row[1],
                "sector_cyclicality": row[2],
                "industry_stress_score": row[3],
            }
            for idx, row in enumerate(INDUSTRIES)
        ]
    )

    df_geographies = pd.DataFrame(
        [
            {"geography_id": idx + 1, "city": row[0], "state": row[1], "region": row[2]}
            for idx, row in enumerate(GEOGRAPHIES)
        ]
    )

    # 2. Borrowers
    borrower_rows = []
    latent_distress = {}
    for i in range(1, num_borrowers + 1):
        b_id = f"BRW-{i:05d}"
        ind_id = int(rng.integers(1, len(INDUSTRIES) + 1))
        geo_id = int(rng.integers(1, len(GEOGRAPHIES) + 1))
        ind_stress = INDUSTRIES[ind_id - 1][3]

        # Latent financial health score (higher = healthier, lower = distressed)
        base_health = rng.normal(0.65 - (ind_stress - 45) * 0.003, 0.22)
        base_health = float(np.clip(base_health, 0.05, 0.98))
        is_distressed = base_health < 0.34
        # Simulated 12m default probability increases sharply for distressed profiles
        default_prob = 0.38 if base_health < 0.25 else (0.14 if is_distressed else 0.012)
        sim_default = bool(rng.random() < default_prob)
        latent_distress[b_id] = (base_health, is_distressed, sim_default)

        rating_idx = int(np.clip(round((1.0 - base_health) * (len(RATINGS) - 1)), 0, len(RATINGS) - 1))
        ext_idx = int(np.clip(rating_idx + int(rng.integers(-1, 2)), 0, len(RATINGS) - 1))
        turnover_cr = float(np.round(rng.lognormal(mean=5.2, sigma=0.9), 2))
        turnover_inr = round(turnover_cr * 1e7, 2)

        company_suffix = rng.choice(["Industries Ltd", "Infra Pvt Ltd", "Enterprises Ltd", "Solutions Pvt Ltd", "Corp Ltd"])
        borrower_rows.append(
            {
                "borrower_id": b_id,
                "company_name": f"{fake.company().split(',')[0]} {company_suffix}",
                "industry_id": ind_id,
                "geography_id": geo_id,
                "business_constitution": str(rng.choice(CONSTITUTIONS)),
                "incorporation_year": int(rng.integers(1975, 2020)),
                "annual_turnover_inr": turnover_inr,
                "employee_count": int(np.clip(turnover_cr * rng.uniform(1.2, 4.5), 25, 25000)),
                "internal_credit_rating": RATINGS[rating_idx],
                "external_credit_rating": RATINGS[ext_idx],
                "relationship_manager_id": f"RM-{int(rng.integers(101, 145)):03d}",
                "relationship_start_date": date(int(rng.integers(2008, 2023)), int(rng.integers(1, 13)), int(rng.integers(1, 28))),
                "borrower_status": "Watchlist" if is_distressed else "Active",
                "simulated_default_12m": sim_default,
            }
        )
    df_borrowers = pd.DataFrame(borrower_rows)

    # 3. Facilities & Collateral
    fac_rows = []
    col_rows = []
    fac_counter = 1
    col_counter = 1
    f_names = [x[0] for x in FACILITY_TYPES]
    f_cats = {x[0]: x[1] for x in FACILITY_TYPES}
    f_probs = [x[2] for x in FACILITY_TYPES]

    for b_row in borrower_rows:
        b_id = b_row["borrower_id"]
        base_health, is_distressed, _ = latent_distress[b_id]
        n_fac = int(rng.integers(cfg["min_facilities_per_borrower"], cfg["max_facilities_per_borrower"] + 1))

        for _ in range(n_fac):
            f_id = f"FAC-{fac_counter:06d}"
            fac_counter += 1
            f_type = str(rng.choice(f_names, p=f_probs))
            exp_cat = f_cats[f_type]

            sanctioned = round(float(b_row["annual_turnover_inr"] * rng.uniform(0.08, 0.35)), 2)
            sanctioned = max(sanctioned, 5_000_000.0)
            util = float(np.clip(rng.normal(0.88 if is_distressed else 0.62, 0.14), 0.15, 1.0))
            disbursed = round(sanctioned * min(1.0, util + rng.uniform(0.0, 0.1)), 2)
            outstanding = round(sanctioned * util, 2)

            dpd = 0
            if is_distressed and rng.random() < 0.65:
                dpd = int(rng.choice([8, 16, 24, 35, 48, 65], p=[0.20, 0.25, 0.20, 0.15, 0.12, 0.08]))
            elif rng.random() < 0.06:
                dpd = int(rng.integers(1, 12))

            secured = "Unsecured" if (f_type in {"Overdraft", "Bank Guarantee"} and rng.random() < 0.45) else "Secured"
            sanction_dt = date(int(rng.integers(2020, 2024)), int(rng.integers(1, 13)), int(rng.integers(1, 28)))
            maturity_dt = sanction_dt + timedelta(days=int(rng.integers(365 * 2, 365 * 7)))

            fac_rows.append(
                {
                    "facility_id": f_id,
                    "borrower_id": b_id,
                    "facility_type": f_type,
                    "exposure_category": exp_cat,
                    "sanctioned_amount_inr": sanctioned,
                    "disbursed_amount_inr": disbursed,
                    "outstanding_principal_inr": outstanding,
                    "interest_rate_pct": round(float(np.clip(8.5 + (1.0 - base_health) * 4.5 + rng.normal(0, 0.4), 7.5, 15.5)), 2),
                    "sanction_date": sanction_dt,
                    "maturity_date": maturity_dt,
                    "repayment_frequency": "Monthly" if exp_cat == "Funded" else "Quarterly",
                    "secured_status": secured,
                    "credit_utilisation_pct": round(util * 100.0, 2),
                    "days_past_due": dpd,
                    "restructuring_status": "Restructured" if (is_distressed and dpd > 30 and rng.random() < 0.3) else "None",
                    "covenant_status": "Breached" if (is_distressed and rng.random() < 0.45) else "Compliant",
                }
            )

            if secured == "Secured":
                c_type, haircut = COLLATERAL_TYPES[int(rng.integers(0, len(COLLATERAL_TYPES)))]
                cov_mult = rng.uniform(0.85, 1.15) if is_distressed else rng.uniform(1.15, 1.75)
                col_rows.append(
                    {
                        "collateral_id": f"COL-{col_counter:06d}",
                        "facility_id": f_id,
                        "collateral_type": c_type,
                        "collateral_value_inr": round(outstanding * cov_mult, 2),
                        "valuation_date": date(2025, int(rng.integers(1, 13)), int(rng.integers(1, 28))),
                        "haircut_pct": haircut,
                    }
                )
                col_counter += 1

    df_facilities = pd.DataFrame(fac_rows)
    df_collateral = pd.DataFrame(col_rows)

    # Aggregate borrower exposure & collateral for ratio calculations
    fac_agg = df_facilities.groupby("borrower_id").agg(
        total_sanctioned=("sanctioned_amount_inr", "sum"),
        total_outstanding=("outstanding_principal_inr", "sum"),
    )
    col_merged = df_collateral.merge(df_facilities[["facility_id", "borrower_id"]], on="facility_id")
    col_agg = col_merged.groupby("borrower_id")["collateral_value_inr"].sum()
    total_port_out = float(df_facilities["outstanding_principal_inr"].sum())

    # 4. Financial Statements (12 quarters) & Ratios
    stmt_rows = []
    ratio_rows = []
    for b_row in borrower_rows:
        b_id = b_row["borrower_id"]
        base_health, is_distressed, _ = latent_distress[b_id]
        base_q_rev = b_row["annual_turnover_inr"] / 4.0
        b_out = float(fac_agg.loc[b_id, "total_outstanding"])
        b_sanc = float(fac_agg.loc[b_id, "total_sanctioned"])
        b_col = float(col_agg.get(b_id, 0.0))

        q_revs = []
        for q_idx, (q_label, q_dt) in enumerate(QUARTERS):
            # Distress trajectory worsens in recent 4 quarters
            trend = -0.025 * max(0, q_idx - 5) if is_distressed else 0.012 * q_idx
            rev = round(max(1_000_000.0, base_q_rev * (1.0 + trend + rng.normal(0, 0.04))), 2)
            q_revs.append(rev)

            ebitda_m = np.clip((0.05 if is_distressed else 0.17) + rng.normal(0, 0.03), -0.05, 0.35)
            ebitda = round(rev * ebitda_m, 2)
            ebit = round(ebitda - rev * 0.025, 2)
            total_debt = round(max(b_out * rng.uniform(1.0, 1.35), 1_000_000.0), 2)
            interest = round(total_debt * (0.115 if is_distressed else 0.092) / 4.0, 2)
            net_profit = round((ebit - interest) * 0.75, 2)

            equity = round(total_debt / np.clip(rng.normal(2.9 if is_distressed else 1.1, 0.35), 0.3, 6.0), 2)
            total_liab = round(total_debt * 1.35, 2)
            total_assets = round(total_liab + equity, 2)
            curr_liab = round(total_liab * 0.42, 2)
            curr_ratio_target = np.clip(rng.normal(0.95 if is_distressed else 1.55, 0.2), 0.5, 3.0)
            curr_assets = round(curr_liab * curr_ratio_target, 2)
            ocf = round(ebitda * rng.uniform(0.45, 0.95) - (rev * 0.08 if is_distressed else 0.0), 2)
            capex = round(rev * rng.uniform(0.02, 0.06), 2)
            dso = round(interest + total_debt * 0.045, 2)
            delayed_flag = bool(is_distressed and q_idx >= 9 and rng.random() < 0.35)

            stmt_rows.append(
                {
                    "borrower_id": b_id,
                    "reporting_period": q_label,
                    "period_end_date": q_dt,
                    "revenue_inr": rev,
                    "ebitda_inr": ebitda,
                    "ebit_inr": ebit,
                    "net_profit_inr": net_profit,
                    "total_assets_inr": total_assets,
                    "total_liabilities_inr": total_liab,
                    "shareholder_equity_inr": equity,
                    "current_assets_inr": curr_assets,
                    "current_liabilities_inr": curr_liab,
                    "total_debt_inr": total_debt,
                    "interest_expense_inr": interest,
                    "operating_cash_flow_inr": ocf,
                    "capex_inr": capex,
                    "debt_service_obligation_inr": dso,
                    "delayed_reporting_flag": delayed_flag,
                }
            )

            prior_rev = q_revs[q_idx - 4] if q_idx >= 4 else None
            ratios = compute_borrower_ratios(
                revenue_inr=rev,
                ebitda_inr=ebitda,
                ebit_inr=ebit,
                net_profit_inr=net_profit,
                shareholder_equity_inr=equity,
                current_assets_inr=curr_assets,
                current_liabilities_inr=curr_liab,
                total_debt_inr=total_debt,
                interest_expense_inr=interest,
                operating_cash_flow_inr=ocf,
                debt_service_obligation_inr=dso,
                prior_year_revenue_inr=prior_rev,
                outstanding_principal_inr=b_out,
                collateral_value_inr=b_col if b_col > 0 else None,
                sanctioned_amount_inr=b_sanc,
                total_portfolio_outstanding_inr=total_port_out,
            )
            ratios.update(
                {
                    "borrower_id": b_id,
                    "reporting_period": q_label,
                    "period_end_date": q_dt,
                }
            )
            ratio_rows.append(ratios)

    df_statements = pd.DataFrame(stmt_rows)
    df_ratios = pd.DataFrame(ratio_rows)

    # 5. Repayment & Monitoring History (36 months per facility)
    # Vectorized construction for high performance even on 10,000 borrowers (500k+ rows)
    start_month = date(2023, 4, 1)
    months = [(start_month + pd.DateOffset(months=m)).date() for m in range(history_months)]
    n_facs = len(df_facilities)
    fac_ids = df_facilities["facility_id"].values
    fac_brws = df_facilities["borrower_id"].values
    fac_sanc = df_facilities["sanctioned_amount_inr"].values
    fac_dpd_latest = df_facilities["days_past_due"].values
    fac_cov = (df_facilities["covenant_status"] == "Breached").values

    rep_frames = []
    for m_idx, m_dt in enumerate(months):
        m_str = m_dt.strftime("%Y-%m")
        sched_dt = date(m_dt.year, m_dt.month, 5)
        sched_amt = np.round(fac_sanc * 0.025, 2)
        is_recent = m_idx >= (history_months - 3)
        # Recent months reflect current facility DPD; earlier months have lower random delays
        dpd_arr = np.where(
            is_recent,
            np.maximum(0, fac_dpd_latest - (history_months - 1 - m_idx) * 3),
            np.where(rng.random(n_facs) < 0.04, rng.integers(1, 15, size=n_facs), 0),
        )
        shortfall = np.where(dpd_arr > 15, rng.uniform(0.65, 0.92, size=n_facs), 1.0)
        act_amt = np.round(sched_amt * shortfall, 2)
        overdue = np.round(np.maximum(0.0, sched_amt - act_amt), 2)
        delinq = np.where(
            dpd_arr == 0,
            "Current",
            np.where(dpd_arr <= 30, "SMA-0/Early", np.where(dpd_arr <= 60, "SMA-1/Watch", "SMA-2/Severe")),
        )
        act_dates = [sched_dt + timedelta(days=int(d)) for d in dpd_arr]
        rep_frames.append(
            pd.DataFrame(
                {
                    "facility_id": fac_ids,
                    "borrower_id": fac_brws,
                    "monitoring_month": m_str,
                    "scheduled_date": sched_dt,
                    "actual_date": act_dates,
                    "scheduled_amount_inr": sched_amt,
                    "actual_amount_inr": act_amt,
                    "overdue_amount_inr": overdue,
                    "days_past_due": dpd_arr.astype(int),
                    "missed_repayment_count": (dpd_arr > 0).astype(int),
                    "delinquency_category": delinq,
                    "covenant_breach_status": np.where(is_recent, fac_cov, False),
                }
            )
        )
    df_repayments = pd.concat(rep_frames, ignore_index=True)

    # 6. Credit Ratings & Synthetic Non-Financial Risk Events
    rating_rows = []
    nfr_rows = []
    for b_row in borrower_rows:
        b_id = b_row["borrower_id"]
        _, is_distressed, _ = latent_distress[b_id]
        notch_chg = -int(rng.integers(1, 3)) if (is_distressed and rng.random() < 0.45) else 0
        rating_rows.append(
            {
                "borrower_id": b_id,
                "rating_date": date(2026, 2, 15),
                "rating_agency": str(rng.choice(["CRISIL", "ICRA", "CARE", "India Ratings"])),
                "internal_rating": b_row["internal_credit_rating"],
                "external_rating": b_row["external_credit_rating"],
                "notch_change": notch_chg,
            }
        )
        if is_distressed and rng.random() < 0.55:
            ev_type, ev_sev, ev_desc = NFR_EVENTS[int(rng.integers(0, len(NFR_EVENTS)))]
            nfr_rows.append(
                {
                    "borrower_id": b_id,
                    "event_date": date(2026, int(rng.integers(1, 4)), int(rng.integers(1, 28))),
                    "event_type": ev_type,
                    "severity": ev_sev,
                    "description": ev_desc,
                    "is_synthetic": True,
                }
            )

    df_ratings = pd.DataFrame(rating_rows)
    df_nfr = pd.DataFrame(nfr_rows)

    datasets = {
        "industries": df_industries,
        "geographies": df_geographies,
        "borrowers": df_borrowers,
        "lending_facilities": df_facilities,
        "collateral": df_collateral,
        "financial_statements": df_statements,
        "financial_ratios": df_ratios,
        "repayments": df_repayments,
        "credit_ratings": df_ratings,
        "non_financial_risk_events": df_nfr,
    }

    if export_files:
        _export_datasets(datasets, profile=profile)

    return datasets


def _export_datasets(datasets: dict[str, pd.DataFrame], profile: str) -> None:
    """Export raw, processed, and compact sample datasets to CSV and Parquet."""
    raw_dir = BASE_DIR / "data" / "raw"
    proc_dir = BASE_DIR / "data" / "processed"
    sample_dir = BASE_DIR / "data" / "sample"
    for d in (raw_dir, proc_dir, sample_dir):
        d.mkdir(parents=True, exist_ok=True)

    raw_tables = {"industries", "geographies", "borrowers", "lending_facilities", "collateral", "financial_statements", "repayments", "credit_ratings", "non_financial_risk_events"}
    for name, df in datasets.items():
        target = raw_dir if name in raw_tables else proc_dir
        df.to_csv(target / f"{name}_{profile}.csv", index=False)
        df.to_parquet(target / f"{name}_{profile}.parquet", index=False)
        # Save compact sample (first 200 rows) for Git repository
        df.head(200).to_csv(sample_dir / f"{name}_sample.csv", index=False)
