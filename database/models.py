"""Normalized relational ORM models for CreditWatch EWS (PostgreSQL & SQLite compatible)."""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.session import Base


class Industry(Base):
    __tablename__ = "industries"

    industry_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    industry_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    industry_subcategory: Mapped[str] = mapped_column(String(120), nullable=False)
    sector_cyclicality: Mapped[str] = mapped_column(String(30), nullable=False)
    industry_stress_score: Mapped[float] = mapped_column(Float, nullable=False, default=40.0)


class Geography(Base):
    __tablename__ = "geographies"

    geography_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    state: Mapped[str] = mapped_column(String(80), nullable=False)
    region: Mapped[str] = mapped_column(String(40), nullable=False)

    __table_args__ = (UniqueConstraint("city", "state", name="uq_geography_city_state"),)


class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)


class Permission(Base):
    __tablename__ = "permissions"

    permission_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.role_id", ondelete="CASCADE"), nullable=False)
    resource: Mapped[str] = mapped_column(String(60), nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)

    __table_args__ = (UniqueConstraint("role_id", "resource", "action", name="uq_role_resource_action"),)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.role_id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    role: Mapped["Role"] = relationship("Role")


class Borrower(Base):
    __tablename__ = "borrowers"

    borrower_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    company_name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    industry_id: Mapped[int] = mapped_column(ForeignKey("industries.industry_id"), nullable=False)
    geography_id: Mapped[int] = mapped_column(ForeignKey("geographies.geography_id"), nullable=False)
    business_constitution: Mapped[str] = mapped_column(String(60), nullable=False)
    incorporation_year: Mapped[int] = mapped_column(Integer, nullable=False)
    annual_turnover_inr: Mapped[float] = mapped_column(Float, nullable=False)
    employee_count: Mapped[int] = mapped_column(Integer, nullable=False)
    internal_credit_rating: Mapped[str] = mapped_column(String(12), nullable=False)
    external_credit_rating: Mapped[str] = mapped_column(String(12), nullable=False)
    relationship_manager_id: Mapped[str] = mapped_column(String(20), nullable=False)
    relationship_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    borrower_status: Mapped[str] = mapped_column(String(30), nullable=False, default="Active")
    simulated_default_12m: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    industry: Mapped["Industry"] = relationship("Industry")
    geography: Mapped["Geography"] = relationship("Geography")
    facilities: Mapped[list["LendingFacility"]] = relationship("LendingFacility", back_populates="borrower")

    __table_args__ = (
        CheckConstraint("annual_turnover_inr >= 0", name="ck_borrower_turnover_nonneg"),
        CheckConstraint("employee_count >= 1", name="ck_borrower_employees_pos"),
        Index("ix_borrowers_industry_geo", "industry_id", "geography_id"),
    )


class LendingFacility(Base):
    __tablename__ = "lending_facilities"

    facility_id: Mapped[str] = mapped_column(String(24), primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    facility_type: Mapped[str] = mapped_column(String(40), nullable=False)
    exposure_category: Mapped[str] = mapped_column(String(20), nullable=False)  # Funded / Non-Funded
    sanctioned_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    disbursed_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    outstanding_principal_inr: Mapped[float] = mapped_column(Float, nullable=False)
    interest_rate_pct: Mapped[float] = mapped_column(Float, nullable=False)
    sanction_date: Mapped[date] = mapped_column(Date, nullable=False)
    maturity_date: Mapped[date] = mapped_column(Date, nullable=False)
    repayment_frequency: Mapped[str] = mapped_column(String(24), nullable=False)
    secured_status: Mapped[str] = mapped_column(String(20), nullable=False)  # Secured / Unsecured
    credit_utilisation_pct: Mapped[float] = mapped_column(Float, nullable=False)
    days_past_due: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    restructuring_status: Mapped[str] = mapped_column(String(30), nullable=False, default="None")
    covenant_status: Mapped[str] = mapped_column(String(30), nullable=False, default="Compliant")

    borrower: Mapped["Borrower"] = relationship("Borrower", back_populates="facilities")

    __table_args__ = (
        CheckConstraint("sanctioned_amount_inr > 0", name="ck_facility_sanctioned_pos"),
        CheckConstraint("outstanding_principal_inr >= 0", name="ck_facility_outstanding_nonneg"),
        CheckConstraint("days_past_due >= 0", name="ck_facility_dpd_nonneg"),
    )


class Collateral(Base):
    __tablename__ = "collateral"

    collateral_id: Mapped[str] = mapped_column(String(24), primary_key=True)
    facility_id: Mapped[str] = mapped_column(ForeignKey("lending_facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    collateral_type: Mapped[str] = mapped_column(String(60), nullable=False)
    collateral_value_inr: Mapped[float] = mapped_column(Float, nullable=False)
    valuation_date: Mapped[date] = mapped_column(Date, nullable=False)
    haircut_pct: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)


class FinancialStatement(Base):
    __tablename__ = "financial_statements"

    statement_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    reporting_period: Mapped[str] = mapped_column(String(12), nullable=False)  # e.g., FY26Q1
    period_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    revenue_inr: Mapped[float] = mapped_column(Float, nullable=False)
    ebitda_inr: Mapped[float] = mapped_column(Float, nullable=False)
    ebit_inr: Mapped[float] = mapped_column(Float, nullable=False)
    net_profit_inr: Mapped[float] = mapped_column(Float, nullable=False)
    total_assets_inr: Mapped[float] = mapped_column(Float, nullable=False)
    total_liabilities_inr: Mapped[float] = mapped_column(Float, nullable=False)
    shareholder_equity_inr: Mapped[float] = mapped_column(Float, nullable=False)
    current_assets_inr: Mapped[float] = mapped_column(Float, nullable=False)
    current_liabilities_inr: Mapped[float] = mapped_column(Float, nullable=False)
    total_debt_inr: Mapped[float] = mapped_column(Float, nullable=False)
    interest_expense_inr: Mapped[float] = mapped_column(Float, nullable=False)
    operating_cash_flow_inr: Mapped[float] = mapped_column(Float, nullable=False)
    capex_inr: Mapped[float] = mapped_column(Float, nullable=False)
    debt_service_obligation_inr: Mapped[float] = mapped_column(Float, nullable=False)
    delayed_reporting_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (UniqueConstraint("borrower_id", "reporting_period", name="uq_stmt_borrower_period"),)


class FinancialRatio(Base):
    __tablename__ = "financial_ratios"

    ratio_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    reporting_period: Mapped[str] = mapped_column(String(12), nullable=False)
    period_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    debt_to_equity: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    quick_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    interest_coverage_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    dscr: Mapped[float | None] = mapped_column(Float, nullable=True)
    ebitda_margin: Mapped[float | None] = mapped_column(Float, nullable=True)
    net_profit_margin: Mapped[float | None] = mapped_column(Float, nullable=True)
    revenue_growth_yoy: Mapped[float | None] = mapped_column(Float, nullable=True)
    operating_cash_flow_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    ltv_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    credit_utilisation_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    exposure_concentration_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)

    __table_args__ = (UniqueConstraint("borrower_id", "reporting_period", name="uq_ratio_borrower_period"),)


class Repayment(Base):
    __tablename__ = "repayments"

    repayment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    facility_id: Mapped[str] = mapped_column(ForeignKey("lending_facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    monitoring_month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False)
    actual_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    scheduled_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    actual_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    overdue_amount_inr: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    days_past_due: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missed_repayment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    delinquency_category: Mapped[str] = mapped_column(String(30), nullable=False, default="Current")
    covenant_breach_status: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (Index("ix_repayments_borrower_month", "borrower_id", "monitoring_month"),)


class CreditRating(Base):
    __tablename__ = "credit_ratings"

    rating_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    rating_date: Mapped[date] = mapped_column(Date, nullable=False)
    rating_agency: Mapped[str] = mapped_column(String(40), nullable=False)
    internal_rating: Mapped[str] = mapped_column(String(12), nullable=False)
    external_rating: Mapped[str] = mapped_column(String(12), nullable=False)
    notch_change: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class NonFinancialRiskEvent(Base):
    __tablename__ = "non_financial_risk_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RiskRule(Base):
    __tablename__ = "risk_rules"

    rule_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    rule_name: Mapped[str] = mapped_column(String(120), nullable=False)
    business_description: Mapped[str] = mapped_column(Text, nullable=False)
    metric: Mapped[str] = mapped_column(String(60), nullable=False)
    operator: Mapped[str] = mapped_column(String(8), nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    risk_category: Mapped[str] = mapped_column(String(60), nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    rule_owner: Mapped[str] = mapped_column(String(80), nullable=False)
    version: Mapped[str] = mapped_column(String(16), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    sla_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=48)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RiskRuleVersion(Base):
    __tablename__ = "risk_rule_versions"

    version_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_id: Mapped[str] = mapped_column(ForeignKey("risk_rules.rule_id", ondelete="CASCADE"), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(16), nullable=False)
    previous_threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    new_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    changed_by: Mapped[str] = mapped_column(String(60), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(60), nullable=True)
    change_reason: Mapped[str] = mapped_column(Text, nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class RiskScore(Base):
    __tablename__ = "risk_scores"

    score_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    scoring_date: Mapped[date] = mapped_column(Date, nullable=False)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(20), nullable=False)
    top_contributors_json: Mapped[str] = mapped_column(Text, nullable=False)
    scoring_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0.0")

    __table_args__ = (
        CheckConstraint("composite_score >= 0 AND composite_score <= 100", name="ck_score_range"),
        Index("ix_risk_scores_borrower_date", "borrower_id", "scoring_date"),
    )


class ModelVersion(Base):
    __tablename__ = "model_versions"

    model_version_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    version_tag: Mapped[str] = mapped_column(String(30), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(60), nullable=False)
    roc_auc: Mapped[float] = mapped_column(Float, nullable=False)
    pr_auc: Mapped[float] = mapped_column(Float, nullable=False)
    brier_score: Mapped[float] = mapped_column(Float, nullable=False)
    recall_score: Mapped[float] = mapped_column(Float, nullable=False)
    precision_score: Mapped[float] = mapped_column(Float, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_champion: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ModelPrediction(Base):
    __tablename__ = "model_predictions"

    prediction_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.model_version_id"), nullable=False)
    prediction_date: Mapped[date] = mapped_column(Date, nullable=False)
    predicted_pd_12m: Mapped[float] = mapped_column(Float, nullable=False)
    explanation_json: Mapped[str] = mapped_column(Text, nullable=False)


class Alert(Base):
    __tablename__ = "alerts"

    alert_id: Mapped[str] = mapped_column(String(24), primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False, index=True)
    rule_id: Mapped[str] = mapped_column(ForeignKey("risk_rules.rule_id"), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="New Alert")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="P2")
    assigned_to: Mapped[str | None] = mapped_column(String(60), nullable=True)
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    triggered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    sla_due_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    sla_breached: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    escalation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    dedup_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)


class AlertHistory(Base):
    __tablename__ = "alert_history"

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id: Mapped[str] = mapped_column(ForeignKey("alerts.alert_id", ondelete="CASCADE"), nullable=False, index=True)
    from_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    to_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(60), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class InvestigationNote(Base):
    __tablename__ = "investigation_notes"

    note_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id: Mapped[str] = mapped_column(ForeignKey("alerts.alert_id", ondelete="CASCADE"), nullable=False, index=True)
    author_username: Mapped[str] = mapped_column(String(60), nullable=False)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class Scenario(Base):
    __tablename__ = "scenarios"

    scenario_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scenario_name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    parameters_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[str] = mapped_column(String(60), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ScenarioResult(Base):
    __tablename__ = "scenario_results"

    result_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.scenario_id", ondelete="CASCADE"), nullable=False, index=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.borrower_id", ondelete="CASCADE"), nullable=False)
    baseline_score: Mapped[float] = mapped_column(Float, nullable=False)
    stressed_score: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_category: Mapped[str] = mapped_column(String(20), nullable=False)
    stressed_category: Mapped[str] = mapped_column(String(20), nullable=False)
    baseline_pd: Mapped[float] = mapped_column(Float, nullable=False)
    stressed_pd: Mapped[float] = mapped_column(Float, nullable=False)
    ead_inr: Mapped[float] = mapped_column(Float, nullable=False)
    lgd_pct: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_ecl_inr: Mapped[float] = mapped_column(Float, nullable=False)
    stressed_ecl_inr: Mapped[float] = mapped_column(Float, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    audit_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    role_name: Mapped[str] = mapped_column(String(60), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(60), nullable=False)
    details_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class DataQualityResult(Base):
    __tablename__ = "data_quality_results"

    dq_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    check_name: Mapped[str] = mapped_column(String(120), nullable=False)
    table_name: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # PASS / FAIL / WARN
    records_checked: Mapped[int] = mapped_column(Integer, nullable=False)
    failures_found: Mapped[int] = mapped_column(Integer, nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
