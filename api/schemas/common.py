"""Pydantic request and response models for CreditWatch EWS API."""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    full_name: str
    role: str


class AlertAssignRequest(BaseModel):
    assigned_to: str = Field(..., min_length=2, max_length=60)


class AlertTransitionRequest(BaseModel):
    next_status: str
    comment: str = Field(..., min_length=3, max_length=1000)


class InvestigationNoteRequest(BaseModel):
    note_text: str = Field(..., min_length=3, max_length=2000)
    evidence_ref: str | None = None


class ScenarioRunRequest(BaseModel):
    scenario_name: str = Field(..., min_length=2, max_length=80)
    revenue_shock_pct: float = Field(0.0, ge=-0.80, le=0.50)
    interest_rate_shock_bps: float = Field(0.0, ge=-500, le=1000)
    opex_shock_pct: float = Field(0.0, ge=-0.50, le=0.80)
    collateral_shock_pct: float = Field(0.0, ge=-0.80, le=0.50)
    cashflow_shock_pct: float = Field(0.0, ge=-0.80, le=0.50)
    industry_risk_addon: float = Field(0.0, ge=-20.0, le=50.0)
    dpd_shift_days: int = Field(0, ge=0, le=90)


class RuleThresholdUpdateRequest(BaseModel):
    new_threshold: float
    change_reason: str = Field(..., min_length=5, max_length=500)
    approved_by: str | None = Field(None, description="Checker username for maker-checker control")
