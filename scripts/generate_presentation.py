"""Generate 15-slide Executive PowerPoint Presentation for CreditWatch EWS."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pptx import Presentation
from pptx.util import Inches, Pt

from src.config import BASE_DIR


def build_presentation() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slides_content = [
        ("Corporate Credit Risk & Early Warning System (CreditWatch EWS)", "Independent Enterprise Business Analysis & Financial Analytics Case Study\nAuthor: Sheikh Samsuddin Rahaman | Simulated Banking Environment"),
        ("Executive Summary", "• Centralises corporate borrower monitoring across 1,000+ (dev) / 10,000 (full) borrowers.\n• Automates 12 financial ratios, Model A (0–100) scoring, Model B (12M PD), and 20 EWS rules.\n• Enforces RBAC, maker-checker controls, SLA tracking, and immutable audit trails."),
        ("Business Problem", "• Manual Excel-based quarterly reviews delay distress detection.\n• Fragmented financial, repayment, and non-financial risk data.\n• Lack of automated early warning triggers, SLA tracking, and auditability."),
        ("Current-State (AS-IS) Process", "• Relationship Managers collect statements via email.\n• Analysts manually compute ratios in spreadsheets.\n• Distress often identified only after 30+ DPD delinquency."),
        ("Root Cause & Gap Analysis", "• Five Whys: Late detection stems from siloed spreadsheets and absence of automated rules.\n• Key Gaps: No centralized DB, no deduplicated EWS alerts, no maker-checker audit trail."),
        ("Proposed Solution (CreditWatch EWS)", "• Normalized 25-table relational database (PostgreSQL / SQLite demo).\n• FastAPI REST backend with JWT & 6-role RBAC.\n• 8-page Streamlit enterprise dashboard + Power BI Star Schema."),
        ("Target Operating Model (TOM)", "• People: Risk Analysts, RMs, Credit Risk Managers, Auditors, Admins.\n• Process: Automated daily/monthly scoring -> SLA-governed alert lifecycle.\n• Governance: Credit Risk Committee oversight & immutable audit logs."),
        ("Solution Architecture", "• Data Layer: Synthetic generator + DQ validation + Alembic migrations.\n• Analytics Layer: Ratio engine, Model A, Model B (Scikit-Learn), Stress Testing.\n• Presentation Layer: Streamlit UI, FastAPI Swagger, Power BI."),
        ("Risk Assessment Methodology", "• Model A: Configurable YAML weights across 10 risk components (0–100).\n• Model B: Logistic Regression, Random Forest, Gradient Boosting (12M PD).\n• Strict separation between internal EWS tiers and RBI SMA/NPA rules."),
        ("Dashboard Demonstrations", "• Executive Risk Dashboard, Borrower 360, Early Warning Centre.\n• Portfolio Concentration, Scenario Stress Testing, Model Explainability, MIS & Admin."),
        ("Stress Testing & Scenario Analysis", "• Baseline, Moderate Stress, Severe Stress, and Custom Shocks.\n• Evaluates ratio shifts, risk category migration, and simplified ECL = PD × LGD × EAD.\n• Never mutates baseline portfolio data."),
        ("Risk & Governance Framework", "• Aligned with RBI IRAC/SMA, RBI EWS/RFA, and BCBS Model Risk principles.\n• Backend RBAC across 6 roles + Maker-Checker rule updates.\n• Not a certified regulatory compliance engine."),
        ("Testing & UAT", "• Automated Pytest unit & integration suite covering ratios, RBAC, alerts, and API.\n• 45 UAT scenarios (Positive, Negative, Boundary, Permission) + DQ validation."),
        ("Illustrative Business Case & Benefits", "• 3-Year illustrative model in Excel (CreditWatch_EWS_Business_Case.xlsx).\n• Captures implementation, infra, and training costs vs. analyst productivity & early loss avoidance."),
        ("Conclusion & Future Roadmap", "• Delivered end-to-end functional platform + enterprise BA/QA/BI package.\n• Future: Live CBS/MCA/bureau connectors, SHAP local explainers, full IFRS 9 / Ind AS 109."),
    ]

    for idx, (title, body) in enumerate(slides_content):
        layout = prs.slide_layouts[0] if idx == 0 else prs.slide_layouts[1]
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = title
        slide.placeholders[1].text = body

        # Embed actual ML evaluation chart on Slide 9 (Risk Methodology)
        if idx == 8:
            roc_img = BASE_DIR / "models" / "evaluation" / "roc_pr_curves.png"
            if roc_img.exists():
                slide.shapes.add_picture(str(roc_img), Inches(6.8), Inches(2.2), width=Inches(6.0))

    out_path = BASE_DIR / "presentation" / "CreditWatch_EWS_Executive_Presentation.pptx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_path)
    return out_path


if __name__ == "__main__":
    p = build_presentation()
    print(f"Generated presentation: {p}")
