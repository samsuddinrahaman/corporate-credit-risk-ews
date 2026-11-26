"""Enterprise banking UI theme (IBM Plex Sans, SVG icons, high-contrast light/navy palette)."""

import plotly.graph_objects as go
import streamlit as st

CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    }

    /* Main Content Area: Clean Light Neutral */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #F1F5F9 !important;
        color: #0F172A !important;
    }

    /* Main Content Headings & Labels */
    [data-testid="stAppViewContainer"] h1,
    [data-testid="stAppViewContainer"] h2,
    [data-testid="stAppViewContainer"] h3,
    [data-testid="stAppViewContainer"] h4,
    [data-testid="stAppViewContainer"] label,
    [data-testid="stAppViewContainer"] p {
        color: #0F172A;
    }

    /* Dark Navy Sidebar with High-Contrast Controls */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B1120 0%, #0F172A 100%) !important;
        border-right: 1px solid #1E293B;
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stMarkdown {
        color: #F1F5F9 !important;
    }
    /* Sidebar Radio Labels */
    section[data-testid="stSidebar"] div[role="radiogroup"] label p {
        color: #E2E8F0 !important;
        font-weight: 500;
    }
    /* Sidebar Inputs & Selectboxes: Crisp White Surface with Dark Text */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border-color: #CBD5E1 !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] span {
        color: #0F172A !important;
    }
    /* Sidebar Buttons */
    section[data-testid="stSidebar"] button {
        background-color: #1E3A8A !important;
        color: #FFFFFF !important;
        border: 1px solid #3B82F6 !important;
        font-weight: 600 !important;
        cursor: pointer;
        transition: background-color 0.2s ease, transform 0.15s ease;
    }
    section[data-testid="stSidebar"] button:hover {
        background-color: #1D4ED8 !important;
    }
    section[data-testid="stSidebar"] button p {
        color: #FFFFFF !important;
    }

    /* Enterprise Page Header */
    .page-header {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 18px 22px;
        margin-bottom: 18px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .page-header-title {
        font-size: 1.5rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0;
        letter-spacing: -0.01em;
    }
    .page-header-sub {
        font-size: 0.88rem;
        color: #475569;
        margin-top: 4px;
    }
    .trust-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #EFF6FF;
        color: #1E3A8A;
        border: 1px solid #BFDBFE;
        padding: 5px 12px;
        border-radius: 9999px;
        font-size: 0.76rem;
        font-weight: 600;
        white-space: nowrap;
    }

    /* Modern KPI Cards */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #1E3A8A;
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08);
    }
    .kpi-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .kpi-label {
        font-size: 0.74rem;
        font-weight: 600;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .kpi-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #0F172A;
        margin-top: 6px;
        font-variant-numeric: tabular-nums;
    }
    .kpi-sub {
        font-size: 0.76rem;
        color: #64748B;
        margin-top: 4px;
    }

    /* Native st.metric Cards */
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 14px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetric"] label {
        color: #475569 !important;
        font-weight: 600;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #0F172A !important;
        font-variant-numeric: tabular-nums;
    }

    /* Gateway Hero & Feature Cards */
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        color: #FFFFFF;
        border-radius: 12px;
        padding: 28px 32px;
        margin-bottom: 20px;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14);
    }
    .hero-banner h1 {
        color: #FFFFFF !important;
        font-size: 1.75rem;
        font-weight: 700;
        margin: 0 0 8px 0;
    }
    .hero-banner p {
        color: #E2E8F0 !important;
        font-size: 0.95rem;
        margin: 0;
    }
    .feature-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 18px;
        height: 100%;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .feature-card h4 {
        color: #0F172A !important;
        margin: 8px 0 6px 0;
        font-size: 1rem;
        font-weight: 600;
    }
    .feature-card p {
        color: #475569 !important;
        font-size: 0.85rem;
        margin: 0;
        line-height: 1.45;
    }

    /* Accessible Severity Badges (Text + Color) */
    .badge-low { background:#DCFCE7; color:#166534; padding:3px 10px; border-radius:9999px; font-weight:600; font-size:0.78rem; border:1px solid #BBF7D0; }
    .badge-moderate { background:#FEF3C7; color:#92400E; padding:3px 10px; border-radius:9999px; font-weight:600; font-size:0.78rem; border:1px solid #FDE68A; }
    .badge-high { background:#FFEDD5; color:#9A3412; padding:3px 10px; border-radius:9999px; font-weight:600; font-size:0.78rem; border:1px solid #FED7AA; }
    .badge-critical { background:#FEE2E2; color:#991B1B; padding:3px 10px; border-radius:9999px; font-weight:600; font-size:0.78rem; border:1px solid #FECACA; }

    @media (prefers-reduced-motion: reduce) {
        .kpi-card, section[data-testid="stSidebar"] button {
            transition: none !important;
            transform: none !important;
        }
    }
</style>
"""

SVG_ICONS = {
    "shield": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>',
    "bank": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#F59E0B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21h18"/><path d="M3 10h18"/><path d="M5 6l7-3 7 3"/><path d="M4 10v11"/><path d="M20 10v11"/><path d="M8 14v3"/><path d="M12 14v3"/><path d="M16 14v3"/></svg>',
    "chart": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1E3A8A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>',
    "alert": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#D97706" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>',
    "layers": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1E3A8A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
}


def inject_css() -> None:
    """Inject enterprise banking CSS."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def format_inr_cr(amount_inr: float | None) -> str:
    """Format INR amount into Indian Crores (₹ Cr)."""
    if amount_inr is None:
        return "₹0.00 Cr"
    cr = float(amount_inr) / 1e7
    return f"₹{cr:,.2f} Cr"


def render_page_header(title: str, subtitle: str, badge_text: str = "Simulated Banking Environment") -> None:
    """Render a clean enterprise page header with trust indicator."""
    st.markdown(
        f"""
        <div class="page-header">
            <div>
                <div class="page-header-title">{title}</div>
                <div class="page-header-sub">{subtitle}</div>
            </div>
            <div class="trust-pill">{SVG_ICONS['shield']} {badge_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    sub: str = "",
    border_color: str = "#1E3A8A",
    icon_key: str = "chart",
) -> None:
    """Render an accessible enterprise KPI card with SVG icon and tabular numerals."""
    icon_svg = SVG_ICONS.get(icon_key, SVG_ICONS["chart"])
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left-color: {border_color};">
            <div class="kpi-top">
                <span class="kpi-label">{label}</span>
                <span>{icon_svg}</span>
            </div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly_chart(fig: go.Figure) -> go.Figure:
    """Apply consistent IBM Plex Sans and high-contrast light styling to Plotly figures."""
    fig.update_layout(
        font=dict(family="IBM Plex Sans, sans-serif", color="#0F172A", size=12),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=20, r=20, t=48, b=20),
        title_font=dict(size=15, color="#0F172A"),
        legend=dict(font=dict(color="#0F172A")),
        xaxis=dict(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1", tickfont=dict(color="#334155"), title_font=dict(color="#0F172A")),
        yaxis=dict(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1", tickfont=dict(color="#334155"), title_font=dict(color="#0F172A")),
    )
    return fig


def risk_badge_html(category: str) -> str:
    """Return accessible HTML badge with text label + color."""
    cls = {
        "Low": "badge-low",
        "Moderate": "badge-moderate",
        "High": "badge-high",
        "Critical": "badge-critical",
    }.get(category, "badge-moderate")
    return f'<span class="{cls}">{category}</span>'
