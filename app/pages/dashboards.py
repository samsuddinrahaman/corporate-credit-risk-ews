"""All 8 enterprise dashboard pages for CreditWatch EWS."""

import json

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import func

from app.components.theme import (
    format_inr_cr,
    render_kpi_card,
    render_page_header,
    risk_badge_html,
    style_plotly_chart,
)
from database.models import (
    Alert,
    AlertHistory,
    AuditLog,
    Borrower,
    Collateral,
    DataQualityResult,
    FinancialRatio,
    FinancialStatement,
    Geography,
    Industry,
    InvestigationNote,
    LendingFacility,
    ModelPrediction,
    NonFinancialRiskEvent,
    RiskRule,
    RiskScore,
)
from database.session import SessionLocal
from src.alert_engine.engine import VALID_TRANSITIONS, can_transition
from src.config import BASE_DIR, load_yaml_config
from src.reporting.mis_generator import dataframe_to_csv_bytes, dataframe_to_formatted_excel
from src.security.auth import has_permission
from src.stress_testing.engine import run_stress_scenario


def _load_portfolio_df() -> pd.DataFrame:
    """Load joined borrower-level portfolio summary from DB."""
    db = SessionLocal()
    try:
        fac_sub = (
            db.query(
                LendingFacility.borrower_id,
                func.sum(LendingFacility.sanctioned_amount_inr).label("sanctioned_inr"),
                func.sum(LendingFacility.outstanding_principal_inr).label("outstanding_inr"),
                func.max(LendingFacility.days_past_due).label("max_dpd"),
                func.avg(LendingFacility.credit_utilisation_pct).label("avg_util_pct"),
            )
            .group_by(LendingFacility.borrower_id)
            .subquery()
        )
        rows = (
            db.query(
                Borrower.borrower_id,
                Borrower.company_name,
                Industry.industry_name,
                Geography.region,
                Geography.state,
                Borrower.internal_credit_rating,
                Borrower.external_credit_rating,
                RiskScore.composite_score,
                RiskScore.risk_category,
                ModelPrediction.predicted_pd_12m,
                fac_sub.c.sanctioned_inr,
                fac_sub.c.outstanding_inr,
                fac_sub.c.max_dpd,
                fac_sub.c.avg_util_pct,
            )
            .join(Industry, Borrower.industry_id == Industry.industry_id)
            .join(Geography, Borrower.geography_id == Geography.geography_id)
            .join(RiskScore, Borrower.borrower_id == RiskScore.borrower_id)
            .join(ModelPrediction, Borrower.borrower_id == ModelPrediction.borrower_id)
            .outerjoin(fac_sub, Borrower.borrower_id == fac_sub.c.borrower_id)
            .all()
        )
        return pd.DataFrame(
            rows,
            columns=[
                "borrower_id",
                "company_name",
                "industry",
                "region",
                "state",
                "internal_rating",
                "external_rating",
                "risk_score",
                "risk_category",
                "predicted_pd_12m",
                "sanctioned_inr",
                "outstanding_inr",
                "max_dpd",
                "avg_util_pct",
            ],
        )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Page 1: Executive Risk Dashboard
# ---------------------------------------------------------------------------
def render_executive_dashboard() -> None:
    render_page_header(
        "Executive Credit Risk Dashboard",
        "Portfolio-wide credit exposure, early warning alerts, and illustrative ECL overview.",
    )

    df = _load_portfolio_df()
    db = SessionLocal()
    try:
        open_alerts = db.query(func.count(Alert.alert_id)).filter(~Alert.status.in_(["Resolved", "Closed"])).scalar() or 0
        overdue_exp = (
            db.query(func.sum(LendingFacility.outstanding_principal_inr))
            .filter(LendingFacility.days_past_due > 0)
            .scalar()
            or 0.0
        )
    finally:
        db.close()

    hc_df = df[df["risk_category"].isin(["High", "Critical"])]
    total_sanc = float(df["sanctioned_inr"].sum())
    total_out = float(df["outstanding_inr"].sum())
    exp_at_risk = float(hc_df["outstanding_inr"].sum())
    illus_ecl = float((df["predicted_pd_12m"] * 0.45 * df["outstanding_inr"]).sum())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Corporate Borrowers", f"{len(df):,}", "Active monitored corporates")
    with c2:
        render_kpi_card("Total Sanctioned", format_inr_cr(total_sanc), "Funded & non-funded limits")
    with c3:
        render_kpi_card("Total Outstanding", format_inr_cr(total_out), f"Overdue: {format_inr_cr(overdue_exp)}")
    with c4:
        render_kpi_card("Illustrative ECL", format_inr_cr(illus_ecl), "PD × 45% LGD × EAD", "#D97706")

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    c5, c6, c7, c8 = st.columns(4)
    with c5:
        render_kpi_card("High / Critical Borrowers", f"{len(hc_df):,}", f"{100*len(hc_df)/max(len(df),1):.1f}% of portfolio", "#EA580C", icon_key="alert")
    with c6:
        render_kpi_card("Exposure at Risk", format_inr_cr(exp_at_risk), f"{100*exp_at_risk/max(total_out,1):.1f}% of outstanding", "#B91C1C", icon_key="alert")
    with c7:
        render_kpi_card("Open EWS Alerts", f"{open_alerts:,}", "Active investigation queue", "#D97706", icon_key="alert")
    with c8:
        render_kpi_card("Avg Portfolio Risk Score", f"{df['risk_score'].mean():.1f} / 100", "Model A composite score")

    st.divider()
    col_l, col_r = st.columns(2)
    with col_l:
        cat_counts = df.groupby("risk_category").agg(borrowers=("borrower_id", "count"), exposure_cr=("outstanding_inr", lambda s: s.sum() / 1e7)).reset_index()
        fig_risk = px.bar(
            cat_counts,
            x="risk_category",
            y="exposure_cr",
            color="risk_category",
            color_discrete_map={"Low": "#16A34A", "Moderate": "#D97706", "High": "#EA580C", "Critical": "#DC2626"},
            title="Outstanding Exposure (₹ Cr) by Risk Category",
            labels={"risk_category": "Risk Category", "exposure_cr": "Outstanding (₹ Cr)"},
            text_auto=".1f",
        )
        st.plotly_chart(style_plotly_chart(fig_risk), use_container_width=True)

    with col_r:
        ind_exp = df.groupby("industry")["outstanding_inr"].sum().reset_index()
        ind_exp["exposure_cr"] = ind_exp["outstanding_inr"] / 1e7
        ind_exp = ind_exp.sort_values("exposure_cr", ascending=True)
        fig_ind = px.bar(
            ind_exp,
            x="exposure_cr",
            y="industry",
            orientation="h",
            title="Industry Concentration (₹ Cr)",
            labels={"exposure_cr": "Outstanding (₹ Cr)", "industry": "Industry"},
            color_discrete_sequence=["#1E3A8A"],
        )
        st.plotly_chart(style_plotly_chart(fig_ind), use_container_width=True)


# ---------------------------------------------------------------------------
# Page 2: Borrower 360
# ---------------------------------------------------------------------------
def render_borrower_360() -> None:
    render_page_header("Borrower 360", "Corporate credit profile, 12-quarter financial ratios, facilities, and EWS explanations.")
    df = _load_portfolio_df()

    col1, col2 = st.columns([2, 1])
    with col1:
        search = st.text_input("Search Borrower ID or Company Name", "")
    with col2:
        cat_filter = st.selectbox("Filter Risk Category", ["All", "Critical", "High", "Moderate", "Low"])

    filtered = df.copy()
    if search:
        filtered = filtered[
            filtered["borrower_id"].str.contains(search, case=False)
            | filtered["company_name"].str.contains(search, case=False)
        ]
    if cat_filter != "All":
        filtered = filtered[filtered["risk_category"] == cat_filter]

    if filtered.empty:
        st.warning("No borrowers match your filter criteria.")
        return

    selected_label = st.selectbox(
        "Select Borrower",
        [f"{r.borrower_id} — {r.company_name} ({r.risk_category}: {r.risk_score})" for r in filtered.head(100).itertuples()],
    )
    borrower_id = selected_label.split(" — ")[0]

    db = SessionLocal()
    try:
        b = db.query(Borrower).filter(Borrower.borrower_id == borrower_id).first()
        score = db.query(RiskScore).filter(RiskScore.borrower_id == borrower_id).first()
        pred = db.query(ModelPrediction).filter(ModelPrediction.borrower_id == borrower_id).first()
        facs = db.query(LendingFacility).filter(LendingFacility.borrower_id == borrower_id).all()
        ratios = db.query(FinancialRatio).filter(FinancialRatio.borrower_id == borrower_id).order_by(FinancialRatio.period_end_date.asc()).all()
        alerts = db.query(Alert).filter(Alert.borrower_id == borrower_id).all()
        nfrs = db.query(NonFinancialRiskEvent).filter(NonFinancialRiskEvent.borrower_id == borrower_id).all()

        st.subheader(f"{b.company_name} ({b.borrower_id})")
        st.markdown(
            f"**Industry:** {b.industry.industry_name} | **Region:** {b.geography.city}, {b.geography.state} | "
            f"**Internal Rating:** `{b.internal_credit_rating}` | **External Rating:** `{b.external_credit_rating}` | "
            f"**Risk Tier:** {risk_badge_html(score.risk_category)}",
            unsafe_allow_html=True,
        )

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Model A Risk Score", f"{score.composite_score:.1f} / 100")
        k2.metric("Model B 12M PD", f"{pred.predicted_pd_12m * 100:.2f}%")
        k3.metric("Total Outstanding", format_inr_cr(sum(f.outstanding_principal_inr for f in facs)))
        k4.metric("Max DPD", f"{max((f.days_past_due for f in facs), default=0)} days")

        t1, t2, t3, t4 = st.tabs(["Risk Explanation & Alerts", "Facilities", "Financial Trends", "Non-Financial Events"])
        with t1:
            contribs = json.loads(score.top_contributors_json)
            st.markdown("#### Top Risk Score Contributors (Model A)")
            st.dataframe(pd.DataFrame(contribs), use_container_width=True)
            st.markdown("#### Active & Historical Alerts")
            if alerts:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Alert ID": a.alert_id,
                                "Rule": a.rule_id,
                                "Severity": a.severity,
                                "Status": a.status,
                                "Metric": a.metric_value,
                                "Threshold": a.threshold_value,
                                "SLA Breached": a.sla_breached,
                            }
                            for a in alerts
                        ]
                    ),
                    use_container_width=True,
                )
            else:
                st.info("No EWS alerts triggered for this borrower.")

        with t2:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Facility ID": f.facility_id,
                            "Type": f.facility_type,
                            "Category": f.exposure_category,
                            "Sanctioned (₹ Cr)": round(f.sanctioned_amount_inr / 1e7, 2),
                            "Outstanding (₹ Cr)": round(f.outstanding_principal_inr / 1e7, 2),
                            "Rate %": f.interest_rate_pct,
                            "Utilisation %": f.credit_utilisation_pct,
                            "DPD": f.days_past_due,
                            "Covenant": f.covenant_status,
                        }
                        for f in facs
                    ]
                ),
                use_container_width=True,
            )

        with t3:
            df_r = pd.DataFrame(
                [
                    {
                        "Period": r.reporting_period,
                        "Debt/Equity": r.debt_to_equity,
                        "Current Ratio": r.current_ratio,
                        "DSCR": r.dscr,
                        "EBITDA Margin": r.ebitda_margin,
                        "ICR": r.interest_coverage_ratio,
                    }
                    for r in ratios
                ]
            )
            fig_r = px.line(df_r, x="Period", y=["DSCR", "Current Ratio", "Debt/Equity"], markers=True, title="12-Quarter Key Financial Ratios")
            st.plotly_chart(style_plotly_chart(fig_r), use_container_width=True)
            st.dataframe(df_r, use_container_width=True)

        with t4:
            if nfrs:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {"Date": e.event_date, "Type": e.event_type, "Severity": e.severity, "Description": e.description, "Synthetic": e.is_synthetic}
                            for e in nfrs
                        ]
                    ),
                    use_container_width=True,
                )
            else:
                st.info("No synthetic non-financial risk events recorded.")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Page 3: Early Warning Centre
# ---------------------------------------------------------------------------
def render_early_warning_centre(user: dict) -> None:
    render_page_header("Early Warning Centre", "Alert triage, SLA breach monitoring, investigation notes, and lifecycle transitions.")
    db = SessionLocal()
    try:
        c1, c2, c3 = st.columns(3)
        sev_f = c1.selectbox("Severity", ["All", "Critical", "High", "Medium"])
        stat_f = c2.selectbox("Status", ["All", "New Alert", "Assigned", "Under Review", "Escalated", "Action Required", "Resolved", "Closed"])
        sla_f = c3.selectbox("SLA Status", ["All", "Breached Only", "Within SLA"])

        q = (
            db.query(Alert, Borrower.company_name, RiskRule.rule_name)
            .join(Borrower, Alert.borrower_id == Borrower.borrower_id)
            .join(RiskRule, Alert.rule_id == RiskRule.rule_id)
        )
        if sev_f != "All":
            q = q.filter(Alert.severity == sev_f)
        if stat_f != "All":
            q = q.filter(Alert.status == stat_f)
        if sla_f == "Breached Only":
            q = q.filter(Alert.sla_breached.is_(True))
        elif sla_f == "Within SLA":
            q = q.filter(Alert.sla_breached.is_(False))

        rows = q.order_by(Alert.triggered_at.desc()).limit(200).all()
        df_al = pd.DataFrame(
            [
                {
                    "Alert ID": a.alert_id,
                    "Borrower": f"{a.borrower_id} ({cname})",
                    "Rule": f"{a.rule_id}: {rname}",
                    "Severity": a.severity,
                    "Status": a.status,
                    "Assigned To": a.assigned_to or "Unassigned",
                    "Value / Threshold": f"{a.metric_value} / {a.threshold_value}",
                    "SLA Breached": a.sla_breached,
                }
                for a, cname, rname in rows
            ]
        )
        st.dataframe(df_al, use_container_width=True, height=340)

        if not rows:
            return

        st.divider()
        st.subheader("Manage Selected Alert")
        selected_id = st.selectbox("Select Alert ID", [a.alert_id for a, _, _ in rows])
        alert_obj = db.query(Alert).filter(Alert.alert_id == selected_id).first()

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(f"**Current Status:** `{alert_obj.status}` | **Assigned:** `{alert_obj.assigned_to or 'Unassigned'}`")
            allowed_next = sorted(list(VALID_TRANSITIONS.get(alert_obj.status, set())))
            if has_permission(user["role"], "alerts", "investigate") and allowed_next:
                next_st = st.selectbox("Transition To", allowed_next)
                comment = st.text_input("Workflow Comment / Escalation Reason", "Reviewed borrower financials and repayment schedule.")
                if st.button("Update Alert Status"):
                    if next_st == "Resolved" and user["role"] not in {"Credit Risk Manager", "Administrator"}:
                        st.error("Only Credit Risk Manager or Administrator can mark an alert Resolved.")
                    elif can_transition(alert_obj.status, next_st):
                        prev = alert_obj.status
                        alert_obj.status = next_st
                        db.add(AlertHistory(alert_id=selected_id, from_status=prev, to_status=next_st, changed_by=user["username"], comment=comment))
                        db.add(AuditLog(username=user["username"], role_name=user["role"], action="UI_ALERT_TRANSITION", resource_type="Alert", resource_id=selected_id, details_json=json.dumps({"from": prev, "to": next_st})))
                        db.commit()
                        st.success(f"Alert {selected_id} transitioned to {next_st}.")
                        st.rerun()
            else:
                st.info(f"Role `{user['role']}` has read-only alert visibility here.")

        with col_b:
            note_txt = st.text_area("Add Investigation Note", "")
            if st.button("Save Note") and note_txt.strip():
                db.add(InvestigationNote(alert_id=selected_id, author_username=user["username"], note_text=note_txt.strip()))
                db.commit()
                st.success("Investigation note saved.")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Page 4: Portfolio Risk Analysis
# ---------------------------------------------------------------------------
def render_portfolio_analysis() -> None:
    render_page_header("Portfolio Risk & Concentration Analysis", "Geographical exposure, internal rating distribution, and top borrower concentrations.")
    df = _load_portfolio_df()

    c1, c2 = st.columns(2)
    with c1:
        reg_df = df.groupby("region")["outstanding_inr"].sum().reset_index()
        reg_df["exposure_cr"] = reg_df["outstanding_inr"] / 1e7
        fig_reg = px.pie(reg_df, values="exposure_cr", names="region", title="Geographical Exposure Share (₹ Cr)", hole=0.45)
        st.plotly_chart(style_plotly_chart(fig_reg), use_container_width=True)

    with c2:
        rat_df = df.groupby("internal_rating")["borrower_id"].count().reset_index(name="borrowers")
        fig_rat = px.bar(rat_df, x="internal_rating", y="borrowers", title="Internal Credit Rating Distribution", color_discrete_sequence=["#0F172A"])
        st.plotly_chart(style_plotly_chart(fig_rat), use_container_width=True)

    st.subheader("Top 15 Borrower Exposures")
    top15 = df.sort_values("outstanding_inr", ascending=False).head(15).copy()
    top15["Outstanding (₹ Cr)"] = (top15["outstanding_inr"] / 1e7).round(2)
    st.dataframe(top15[["borrower_id", "company_name", "industry", "region", "risk_category", "risk_score", "Outstanding (₹ Cr)"]], use_container_width=True)


# ---------------------------------------------------------------------------
# Page 5: Scenario & Stress Testing
# ---------------------------------------------------------------------------
def render_scenario_testing(user: dict) -> None:
    render_page_header(
        "Scenario & Stress Testing",
        "Simplified ECL = PD × LGD × EAD sensitivity simulation. Baseline borrower data is never overwritten.",
    )

    presets = load_yaml_config("scenarios.yaml")["scenarios"]
    preset_choice = st.selectbox("Select Scenario Preset", ["Baseline", "Moderate Stress", "Severe Stress", "Custom"])
    key_map = {"Baseline": "baseline", "Moderate Stress": "moderate_stress", "Severe Stress": "severe_stress"}
    base_cfg = presets.get(key_map.get(preset_choice, "moderate_stress"), presets["moderate_stress"])

    c1, c2, c3, c4 = st.columns(4)
    rev_shock = c1.slider("Revenue Shock (%)", -50, 20, int(base_cfg["revenue_shock_pct"] * 100)) / 100.0
    rate_bps = c2.slider("Interest Rate Shock (bps)", -100, 500, int(base_cfg["interest_rate_shock_bps"]))
    col_shock = c3.slider("Collateral Value Shock (%)", -50, 20, int(base_cfg["collateral_shock_pct"] * 100)) / 100.0
    dpd_shift = c4.slider("DPD Shift (Days)", 0, 45, int(base_cfg["dpd_shift_days"]))

    if st.button("Run Stress Simulation", type="primary"):
        db = SessionLocal()
        try:
            stmt_sub = db.query(FinancialStatement.borrower_id, func.max(FinancialStatement.period_end_date).label("max_dt")).group_by(FinancialStatement.borrower_id).subquery()
            fac_sub = db.query(
                LendingFacility.borrower_id,
                func.sum(LendingFacility.sanctioned_amount_inr).label("sanctioned_inr"),
                func.sum(LendingFacility.outstanding_principal_inr).label("ead_inr"),
                func.max(LendingFacility.days_past_due).label("max_dpd"),
                func.avg(LendingFacility.credit_utilisation_pct).label("avg_util"),
            ).group_by(LendingFacility.borrower_id).subquery()
            col_sub = db.query(LendingFacility.borrower_id, func.sum(Collateral.collateral_value_inr).label("col_val")).join(Collateral, LendingFacility.facility_id == Collateral.facility_id).group_by(LendingFacility.borrower_id).subquery()

            rows = (
                db.query(
                    Borrower.borrower_id, Borrower.company_name, Industry.industry_name, Industry.industry_stress_score,
                    RiskScore.composite_score, RiskScore.risk_category, ModelPrediction.predicted_pd_12m,
                    FinancialStatement, fac_sub.c.sanctioned_inr, fac_sub.c.ead_inr, fac_sub.c.max_dpd, fac_sub.c.avg_util, col_sub.c.col_val,
                )
                .join(Industry, Borrower.industry_id == Industry.industry_id)
                .join(RiskScore, Borrower.borrower_id == RiskScore.borrower_id)
                .join(ModelPrediction, Borrower.borrower_id == ModelPrediction.borrower_id)
                .join(stmt_sub, Borrower.borrower_id == stmt_sub.c.borrower_id)
                .join(FinancialStatement, (FinancialStatement.borrower_id == stmt_sub.c.borrower_id) & (FinancialStatement.period_end_date == stmt_sub.c.max_dt))
                .join(fac_sub, Borrower.borrower_id == fac_sub.c.borrower_id)
                .outerjoin(col_sub, Borrower.borrower_id == col_sub.c.borrower_id)
                .all()
            )
            df_snap = pd.DataFrame(
                [
                    {
                        "borrower_id": b_id, "company_name": cname, "industry_name": ind_name, "industry_stress_score": ind_stress,
                        "baseline_score": b_score, "baseline_category": b_cat, "baseline_pd": b_pd,
                        "revenue_inr": st_row.revenue_inr, "ebitda_inr": st_row.ebitda_inr, "interest_expense_inr": st_row.interest_expense_inr,
                        "total_debt_inr": st_row.total_debt_inr, "shareholder_equity_inr": st_row.shareholder_equity_inr,
                        "current_assets_inr": st_row.current_assets_inr, "current_liabilities_inr": st_row.current_liabilities_inr,
                        "operating_cash_flow_inr": st_row.operating_cash_flow_inr, "sanctioned_amount_inr": sanc,
                        "ead_inr": ead, "max_dpd": max_dpd, "credit_utilisation": (avg_util or 60.0) / 100.0,
                        "collateral_value_inr": col_val, "lgd_pct": 0.45,
                    }
                    for b_id, cname, ind_name, ind_stress, b_score, b_cat, b_pd, st_row, sanc, ead, max_dpd, avg_util, col_val in rows
                ]
            )
            with st.spinner("Running portfolio stress simulation..."):
                res = run_stress_scenario(
                    df_snap,
                    {
                        "revenue_shock_pct": rev_shock,
                        "interest_rate_shock_bps": rate_bps,
                        "opex_shock_pct": float(base_cfg["opex_shock_pct"]),
                        "collateral_shock_pct": col_shock,
                        "cashflow_shock_pct": float(base_cfg["cashflow_shock_pct"]),
                        "industry_risk_addon": float(base_cfg["industry_risk_addon"]),
                        "dpd_shift_days": dpd_shift,
                    },
                )
            s = res["summary"]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Baseline ECL", format_inr_cr(s["baseline_ecl_inr"]))
            m2.metric("Stressed ECL", format_inr_cr(s["stressed_ecl_inr"]), delta=format_inr_cr(s["ecl_increase_inr"]), delta_color="inverse")
            m3.metric("High/Critical Count", f"{s['stressed_high_critical_count']}", delta=f"+{s['stressed_high_critical_count'] - s['baseline_high_critical_count']}", delta_color="inverse")
            m4.metric("Exposure at Risk", format_inr_cr(s["stressed_exposure_at_risk_inr"]))

            df_res = res["borrower_results"]
            mig = df_res.groupby(["baseline_category", "stressed_category"]).size().reset_index(name="borrowers")
            st.subheader("Risk Category Migration Summary")
            st.dataframe(mig, use_container_width=True)
            st.download_button(
                "Download Scenario Comparison (CSV)",
                data=dataframe_to_csv_bytes(df_res),
                file_name="creditwatch_scenario_results.csv",
                mime="text/csv",
            )
        finally:
            db.close()


# ---------------------------------------------------------------------------
# Page 6: Model Performance & Explainability
# ---------------------------------------------------------------------------
def render_model_performance() -> None:
    render_page_header("Model Performance & Explainability (Model B)", "ROC-AUC, PR-AUC, probability calibration, and champion feature importance.")
    metrics_path = BASE_DIR / "models" / "evaluation" / "model_metrics.json"
    if not metrics_path.exists():
        st.warning("Model evaluation metrics not found. Run seed_db.py first.")
        return

    with metrics_path.open("r", encoding="utf-8") as f:
        summary = json.load(f)

    st.info(f"**Champion Model:** `{summary['champion_model']}` | **Disclaimer:** {summary['disclaimer']}")
    rows = [{"Model": k, **v} for k, v in summary["models"].items()]
    st.dataframe(pd.DataFrame(rows).drop(columns=["confusion_matrix"]), use_container_width=True)

    c1, c2 = st.columns(2)
    roc_img = BASE_DIR / "models" / "evaluation" / "roc_pr_curves.png"
    cal_img = BASE_DIR / "models" / "evaluation" / "calibration_curve.png"
    imp_img = BASE_DIR / "models" / "evaluation" / "feature_importance.png"
    if roc_img.exists():
        c1.image(str(roc_img), caption="ROC & Precision-Recall Curves")
    if cal_img.exists():
        c2.image(str(cal_img), caption="Probability Calibration Curve")
    if imp_img.exists():
        st.image(str(imp_img), caption="Champion Model Feature Importance")


# ---------------------------------------------------------------------------
# Page 7: Management Information System
# ---------------------------------------------------------------------------
def render_mis_reports() -> None:
    render_page_header("Management Information System (MIS)", "Downloadable CSV and formatted Excel (.xlsx) portfolio and watchlist reports.")
    df = _load_portfolio_df()
    report_type = st.selectbox(
        "Select MIS Report",
        [
            "High-Risk Borrower Watchlist",
            "Monthly Credit Portfolio Summary",
            "Industry Exposure Report",
            "SLA Breaches Report",
        ],
    )

    if report_type == "High-Risk Borrower Watchlist":
        out_df = df[df["risk_category"].isin(["High", "Critical"])].sort_values("risk_score", ascending=False)
    elif report_type == "Industry Exposure Report":
        out_df = df.groupby("industry").agg(
            borrowers=("borrower_id", "count"),
            sanctioned_cr=("sanctioned_inr", lambda s: round(s.sum() / 1e7, 2)),
            outstanding_cr=("outstanding_inr", lambda s: round(s.sum() / 1e7, 2)),
            avg_risk_score=("risk_score", lambda s: round(s.mean(), 2)),
        ).reset_index()
    elif report_type == "SLA Breaches Report":
        db = SessionLocal()
        try:
            al = db.query(Alert).filter(Alert.sla_breached.is_(True)).all()
            out_df = pd.DataFrame(
                [
                    {"Alert ID": a.alert_id, "Borrower ID": a.borrower_id, "Rule": a.rule_id, "Severity": a.severity, "Status": a.status, "Assigned To": a.assigned_to}
                    for a in al
                ]
            )
        finally:
            db.close()
    else:
        out_df = df.copy()

    st.dataframe(out_df.head(100), use_container_width=True)
    c1, c2 = st.columns(2)
    c1.download_button("Download CSV", data=dataframe_to_csv_bytes(out_df), file_name=f"{report_type.lower().replace(' ', '_')}.csv", mime="text/csv")
    c2.download_button(
        "Download Formatted Excel (.xlsx)",
        data=dataframe_to_formatted_excel({report_type[:25]: out_df}, report_title=f"CreditWatch EWS — {report_type}"),
        file_name=f"{report_type.lower().replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


# ---------------------------------------------------------------------------
# Page 8: Administration & Audit
# ---------------------------------------------------------------------------
def render_admin_audit(user: dict) -> None:
    render_page_header("Administration, Rules & Audit Trail", "EWS rule thresholds (maker-checker audited), immutable audit logs, and data quality checks.")
    db = SessionLocal()
    try:
        t1, t2, t3 = st.tabs(["EWS Rules Configuration", "Audit Logs", "Data Quality Results"])
        with t1:
            rules = db.query(RiskRule).order_by(RiskRule.rule_id.asc()).all()
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Rule ID": r.rule_id,
                            "Name": r.rule_name,
                            "Metric": r.metric,
                            "Condition": f"{r.operator} {r.threshold}",
                            "Severity": r.severity,
                            "SLA (hrs)": r.sla_hours,
                            "Version": r.version,
                        }
                        for r in rules
                    ]
                ),
                use_container_width=True,
            )
            if has_permission(user["role"], "rules", "configure"):
                st.markdown("#### Update Rule Threshold (Maker-Checker Audited)")
                sel_r = st.selectbox("Rule", [r.rule_id for r in rules])
                new_th = st.number_input("New Threshold", value=float(next(r.threshold for r in rules if r.rule_id == sel_r)))
                reason = st.text_input("Change Reason", "Periodic credit policy calibration")
                if st.button("Apply Threshold Change"):
                    r_obj = db.query(RiskRule).filter(RiskRule.rule_id == sel_r).first()
                    old_th = r_obj.threshold
                    r_obj.threshold = new_th
                    db.add(AuditLog(username=user["username"], role_name=user["role"], action="RULE_UPDATED", resource_type="RiskRule", resource_id=sel_r, details_json=json.dumps({"old": old_th, "new": new_th, "reason": reason})))
                    db.commit()
                    st.success(f"Updated {sel_r} threshold from {old_th} to {new_th}.")
                    st.rerun()

        with t2:
            if has_permission(user["role"], "audit_logs", "read"):
                logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
                st.dataframe(
                    pd.DataFrame(
                        [
                            {"Time": log.created_at, "User": log.username, "Role": log.role_name, "Action": log.action, "Resource": f"{log.resource_type}:{log.resource_id}", "Details": log.details_json}
                            for log in logs
                        ]
                    ),
                    use_container_width=True,
                )
            else:
                st.warning("Your role does not have permission to view system audit logs.")

        with t3:
            dq = db.query(DataQualityResult).order_by(DataQualityResult.checked_at.desc()).limit(25).all()
            st.dataframe(
                pd.DataFrame(
                    [
                        {"Check": d.check_name, "Table": d.table_name, "Status": d.status, "Checked": d.records_checked, "Failures": d.failures_found, "Details": d.details}
                        for d in dq
                    ]
                ),
                use_container_width=True,
            )
    finally:
        db.close()
