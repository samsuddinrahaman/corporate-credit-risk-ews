"""Main Streamlit application entrypoint for CreditWatch EWS."""

import sys
from pathlib import Path

# Ensure repository root is on sys.path when launched via `streamlit run app/main.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from app.components.theme import SVG_ICONS, inject_css
from app.pages.dashboards import (
    render_admin_audit,
    render_borrower_360,
    render_early_warning_centre,
    render_executive_dashboard,
    render_mis_reports,
    render_model_performance,
    render_portfolio_analysis,
    render_scenario_testing,
)
from database.models import User
from database.session import SessionLocal
from src.security.auth import DEMO_ACCOUNTS, verify_password

st.set_page_config(
    page_title="CreditWatch EWS — Corporate Credit Risk",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()


def _authenticate(username: str, password: str) -> dict | None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
        if user and verify_password(password, user.password_hash):
            return {
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role.role_name,
            }
        return None
    finally:
        db.close()


if "auth_user" not in st.session_state:
    st.session_state.auth_user = None

with st.sidebar:
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:10px; padding:4px 0 8px 0;">
            {SVG_ICONS['bank']}
            <div>
                <div style="font-size:1.15rem; font-weight:700; color:#F8FAFC; line-height:1.2;">CreditWatch EWS</div>
                <div style="font-size:0.72rem; color:#94A3B8;">Corporate Credit Risk Platform</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    if st.session_state.auth_user is None:
        st.subheader("Sign In")
        demo_choice = st.selectbox(
            "Demo Account Preset",
            ["Custom"] + [f"{u} ({r})" for u, _, _, _, r in DEMO_ACCOUNTS],
        )
        default_u, default_p = "", ""
        if demo_choice != "Custom":
            idx = [f"{u} ({r})" for u, _, _, _, r in DEMO_ACCOUNTS].index(demo_choice)
            default_u = DEMO_ACCOUNTS[idx][0]
            default_p = DEMO_ACCOUNTS[idx][3]

        username = st.text_input("Username", value=default_u)
        password = st.text_input("Password", value=default_p, type="password")
        if st.button("Sign In", use_container_width=True, type="primary"):
            auth = _authenticate(username, password)
            if auth:
                st.session_state.auth_user = auth
                st.rerun()
            else:
                st.error("Invalid credentials")
    else:
        u = st.session_state.auth_user
        st.markdown(
            f"""
            <div style="background:rgba(30,58,138,0.35); border:1px solid rgba(148,163,184,0.25); border-radius:8px; padding:10px 12px; margin-bottom:10px;">
                <div style="font-size:0.85rem; font-weight:600; color:#F8FAFC;">{u['full_name']}</div>
                <div style="font-size:0.74rem; color:#FBBF24; margin-top:2px;">Role: {u['role']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        page = st.radio(
            "Navigation",
            [
                "Executive Risk Dashboard",
                "Borrower 360",
                "Early Warning Centre",
                "Portfolio Risk Analysis",
                "Scenario & Stress Testing",
                "Model Performance & Explainability",
                "Management Information System",
                "Administration & Audit",
            ],
        )
        st.divider()
        if st.button("Sign Out", use_container_width=True):
            st.session_state.auth_user = None
            st.rerun()

if st.session_state.auth_user is None:
    st.markdown(
        """
        <div class="hero-banner">
            <h1>Corporate Credit Risk &amp; Early Warning System</h1>
            <p>Centralised wholesale borrower monitoring, 20-rule Early Warning Signal engine, explainable risk scoring, and stress testing — Simulated Indian Banking Environment.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f"""
            <div class="feature-card">
                {SVG_ICONS['chart']}
                <h4>Dual Credit Risk Models</h4>
                <p>Combines an explainable 0–100 weighted Model A scorer with a calibrated 12-month ML Probability of Default (Model B).</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""
            <div class="feature-card">
                {SVG_ICONS['alert']}
                <h4>20-Rule EWS &amp; SLA Triage</h4>
                <p>Automated deduplicated alerts with structured investigation notes, SLA breach monitoring, and manager escalation workflows.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""
            <div class="feature-card">
                {SVG_ICONS['layers']}
                <h4>Stress Testing &amp; Governance</h4>
                <p>Simulate revenue, interest rate, and collateral shocks with simplified ECL, backed by 6-role RBAC and immutable audit logs.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    st.info(
        "Select a local demo account preset in the left sidebar (e.g., `analyst_demo`, `crm_demo`, `exec_demo`, `auditor_demo`, `admin_demo`) and click **Sign In**."
    )
    st.caption(
        "Independent Portfolio Project by Sheikh Samsuddin Rahaman • 100% Synthetic Data • Internal EWS tiers are distinct from RBI SMA/NPA classifications."
    )
else:
    user = st.session_state.auth_user
    if page == "Executive Risk Dashboard":
        render_executive_dashboard()
    elif page == "Borrower 360":
        render_borrower_360()
    elif page == "Early Warning Centre":
        render_early_warning_centre(user)
    elif page == "Portfolio Risk Analysis":
        render_portfolio_analysis()
    elif page == "Scenario & Stress Testing":
        render_scenario_testing(user)
    elif page == "Model Performance & Explainability":
        render_model_performance()
    elif page == "Management Information System":
        render_mis_reports()
    elif page == "Administration & Audit":
        render_admin_audit(user)
