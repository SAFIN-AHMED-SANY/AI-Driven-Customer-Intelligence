# ============================================================
# AI-Driven Customer Intelligence and Predictive Retail
# Analytics Platform
# Universal Dataset Version
# ============================================================

import io
import html
import json
import os
import re
import warnings
from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st

# Optional readers for document formats
try:
    import pdfplumber
except Exception:
    pdfplumber = None
try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None
try:
    from docx import Document
except Exception:
    Document = None
try:
    from pptx import Presentation
except Exception:
    Presentation = None
try:
    import pytesseract
except Exception:
    pytesseract = None
try:
    from PIL import Image
except Exception:
    Image = None
import plotly.express as px
import plotly.graph_objects as go

from bi_dashboard import render_bi_dashboard, render_module_overview, render_premium_theme, bi_demo_prompt, render_checklist, render_sidebar_extras, render_sidebar_credit, render_footer
from image_dataset import render_image_dataset_studio
from assistant_pro import render_assistant_page
from reports_pro import render_reports_page
from insights_pro import render_alerts, render_whatif, render_churn_drivers
from customer_pro import render_rfm, render_cohort, render_customer360, render_targets
from connectors import render_connectors
import accounts
from i18n import L, install as _i18n_install, language_switch
from friendly import (install_error_handler, maybe_show_welcome, render_undo, render_feedback_button, render_welcome_link)

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics.pairwise import cosine_similarity

warnings.filterwarnings("ignore")


# ============================================================
# OPTIONAL LIBRARIES
# ============================================================

try:
    from xgboost import XGBClassifier

    XGBOOST_AVAILABLE = True
except Exception:
    XGBOOST_AVAILABLE = False


try:
    import shap

    SHAP_AVAILABLE = True
except Exception:
    SHAP_AVAILABLE = False


try:
    from prophet import Prophet

    PROPHET_AVAILABLE = True
except Exception:
    PROPHET_AVAILABLE = False


try:
    import joblib

    JOBLIB_AVAILABLE = True
except Exception:
    JOBLIB_AVAILABLE = False


try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
    )

    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Retail Intelligence Studio | AI Customer Intelligence",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

_i18n_install()            # Bangla / English labels
install_error_handler()    # plain-language error messages
accounts.start()           # sign-in + saved datasets


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
<style>
/* =========================================================
   RETAIL INTELLIGENCE STUDIO — ZOHO-INSPIRED DESIGN SYSTEM
   ========================================================= */
:root {
    --ri-blue: #2563eb;
    --ri-blue-dark: #1d4ed8;
    --ri-ink: #172033;
    --ri-muted: #64748b;
    --ri-line: #e5eaf2;
    --ri-surface: #ffffff;
    --ri-canvas: #f5f7fb;
}

.stApp { background: var(--ri-canvas); }
[data-testid="stAppViewContainer"] { background: var(--ri-canvas); }
[data-testid="stHeader"] { background: rgba(245,247,251,.88); }
.main .block-container {
    max-width: 1500px;
    padding-top: 1.55rem;
    padding-bottom: 3.25rem;
}

h1, h2, h3, h4 { color: var(--ri-ink); letter-spacing: -.025em; }
h1 { font-weight: 760 !important; letter-spacing: -.045em !important; }
h2 { font-weight: 720 !important; }
h3 { font-weight: 680 !important; }
p, [data-testid="stCaptionContainer"] { color: var(--ri-muted); }

/* Sidebar */
[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid var(--ri-line);
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.15rem; }
[data-testid="stSidebar"] h1 { font-size: 1.18rem; letter-spacing: -.035em; }
[data-testid="stSidebar"] [data-testid="stRadio"] label {
    border-radius: 10px;
    padding: .35rem .45rem;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #f1f5f9;
}
.sidebar-brand {
    display: flex; align-items: center; gap: 10px;
    padding: 8px 2px 14px 2px;
}
.sidebar-brand-mark {
    width: 38px; height: 38px; border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    color: #fff; font-size: 19px; font-weight: 800;
    background: linear-gradient(135deg,#2563eb,#06b6d4);
    box-shadow: 0 7px 18px rgba(37,99,235,.22);
}
.sidebar-brand-title { color: #172033; font-weight: 800; font-size: 1rem; line-height: 1.15; }
.sidebar-brand-sub { color: #718096; font-size: .72rem; margin-top: 3px; }
.sidebar-dataset {
    border: 1px solid #dbeafe; background: #eff6ff;
    border-radius: 12px; padding: 12px; margin-top: 8px;
}

/* Main hero and cards */
.hero-panel {
    position: relative; overflow: hidden;
    padding: 34px 36px; border-radius: 22px;
    color: #fff;
    background: linear-gradient(118deg,#102b5c 0%,#1d4ed8 52%,#0891b2 100%);
    box-shadow: 0 16px 38px rgba(30,64,175,.16);
    margin: 2px 0 22px 0;
}
.hero-panel:after {
    content: ""; position: absolute; width: 310px; height: 310px;
    right: -92px; top: -155px; border-radius: 50%;
    border: 1px solid rgba(255,255,255,.16);
    box-shadow: 0 0 0 34px rgba(255,255,255,.045), 0 0 0 70px rgba(255,255,255,.035);
}
.hero-panel h1, .hero-panel h2, .hero-panel p { color: #fff !important; position: relative; z-index: 1; }
.hero-panel h1 { font-size: clamp(2rem,3.2vw,3.05rem); line-height: 1.08; margin: 9px 0 12px 0; }
.hero-panel p { max-width: 780px; font-size: 1.02rem; line-height: 1.65; opacity: .88; margin-bottom: 0; }
.hero-kicker {
    display: inline-flex; align-items: center; gap: 7px;
    border: 1px solid rgba(255,255,255,.25); background: rgba(255,255,255,.12);
    border-radius: 99px; padding: 6px 11px; color: #eaf3ff;
    font-size: .72rem; font-weight: 750; letter-spacing: .11em; text-transform: uppercase;
}
.hero-footnote { color: rgba(255,255,255,.76); font-size: .82rem; margin-top: 17px; position: relative; z-index: 1; }
.section-kicker { color: #2563eb; font-weight: 800; font-size: .72rem; text-transform: uppercase; letter-spacing: .13em; }
.feature-card, .metric-card, .workspace-card {
    background: #fff; border: 1px solid var(--ri-line); border-radius: 16px;
    padding: 17px 18px; min-height: 126px;
    box-shadow: 0 3px 12px rgba(15,23,42,.035);
    transition: transform .16s ease, box-shadow .16s ease, border-color .16s ease;
}
.feature-card:hover, .workspace-card:hover {
    transform: translateY(-2px); border-color: #bfdbfe;
    box-shadow: 0 10px 24px rgba(15,23,42,.07);
}
.feature-card h4, .workspace-card h4 { margin: 0 0 8px 0; color: #172033; font-size: 1rem; }
.feature-card p, .workspace-card p { color: #64748b; font-size: .84rem; line-height: 1.55; margin: 0; }
.metric-card { min-height: 100px; }
.metric-card h3 { font-size: 1.05rem; margin: 0 0 8px 0; }
.metric-card p { margin: 0; font-size: .82rem; line-height: 1.5; }

/* Streamlit metrics and containers */
[data-testid="stMetric"] {
    background: #fff; border: 1px solid var(--ri-line);
    border-radius: 15px; padding: 15px 17px;
    box-shadow: 0 3px 12px rgba(15,23,42,.035);
}
[data-testid="stMetricLabel"] { color: #64748b !important; font-weight: 650; }
[data-testid="stMetricValue"] { color: #172033 !important; font-weight: 780; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px; border-color: var(--ri-line); }
[data-testid="stExpander"] { border: 1px solid var(--ri-line); border-radius: 13px; background: #fff; }
[data-testid="stTabs"] button { font-weight: 650; }
[data-testid="stDataFrame"] { border: 1px solid var(--ri-line); border-radius: 12px; overflow: hidden; }

/* Inputs and buttons */
.stButton > button, .stDownloadButton > button {
    border-radius: 10px; font-weight: 680; min-height: 2.55rem;
    border: 1px solid #dbe3ef; transition: all .16s ease;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(110deg,#2563eb,#0e7490); border: 0; color: #fff;
    box-shadow: 0 6px 14px rgba(37,99,235,.18);
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: #93c5fd; transform: translateY(-1px);
}
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] > div, [data-testid="stMultiSelect"] > div {
    border-radius: 10px;
}
hr { border-color: #e5eaf2; }
.small-muted { color: #718096; font-size: .84rem; }
.success-box { padding: 15px; border-radius: 12px; background: #ecfdf5; border: 1px solid #bbf7d0; }
.warning-box { padding: 15px; border-radius: 12px; background: #fffbeb; border: 1px solid #fde68a; }
.info-box { padding: 15px; border-radius: 12px; background: #eff6ff; border: 1px solid #bfdbfe; }

@media (max-width: 900px) {
    .main .block-container { padding-left: 1rem; padding-right: 1rem; }
    .hero-panel { padding: 25px 22px; border-radius: 17px; }
}

/* PREMIUM HIGH-CONTRAST OVERRIDES */
:root { --ri-blue:#2563eb; --ri-blue-dark:#1e40af; --ri-ink:#101828; --ri-muted:#475569; --ri-line:#d8e1ee; --ri-surface:#fff; --ri-canvas:#f7f9fd; }
.stApp, [data-testid="stAppViewContainer"] { background:radial-gradient(circle at 88% 2%,rgba(37,99,235,.075),transparent 25rem),#f7f9fd !important; }
.main .block-container { max-width:1540px; padding-top:1.15rem; }
h1,h2,h3,h4,h5,h6,[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li,[data-testid="stCaptionContainer"] { color:#17243a; }
[data-testid="stCaptionContainer"] { color:#52627a !important; font-size:.84rem; }
[data-testid="stMarkdownContainer"] p { color:#43536b; line-height:1.62; }
[data-testid="stMarkdownContainer"] strong { color:#17243a; }
/* Premium deep-navy navigation */
[data-testid="stSidebar"] { background:linear-gradient(180deg,#101d38 0%,#142747 58%,#10233f 100%) !important; border-right:1px solid #20395e !important; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,[data-testid="stSidebar"] [data-testid="stCaptionContainer"],[data-testid="stSidebar"] label,[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#dbe7f8 !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#a9bdd8 !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { background:transparent; border:1px solid transparent; border-radius:11px; padding:.43rem .55rem; transition:background .15s ease,border-color .15s ease; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:rgba(255,255,255,.09) !important; border-color:rgba(148,183,231,.2); }
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) { background:linear-gradient(100deg,rgba(59,130,246,.28),rgba(6,182,212,.16)) !important; border-color:rgba(125,180,255,.35); }
.sidebar-brand { border-bottom:1px solid rgba(203,220,245,.2); padding-bottom:19px; }
.sidebar-brand-title { color:#fff !important; }
.sidebar-brand-sub { color:#a9bdd8 !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] label { color:#c5d5eb !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div { background:#f8fbff !important; border-color:#d7e3f2 !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] * { color:#17243a !important; }
.sidebar-dataset { background:linear-gradient(135deg,#eaf3ff,#f0f9ff) !important; border:1px solid #a9c9f5 !important; box-shadow:0 8px 20px rgba(3,12,28,.12); }
.sidebar-dataset b { color:#12356b !important; }
/* Hero and cards */
.hero-panel { background:linear-gradient(112deg,#10254b 0%,#1749b5 48%,#087e9a 100%) !important; border:1px solid rgba(255,255,255,.15); box-shadow:0 20px 46px rgba(20,58,130,.20); padding:38px 40px; }
.hero-panel h1 { color:#fff !important; text-shadow:0 2px 12px rgba(0,0,0,.10); }
.hero-panel p { color:#f0f6ff !important; opacity:1 !important; }
.hero-kicker { color:#fff !important; background:rgba(255,255,255,.15) !important; }
.hero-footnote { color:#dcecff !important; }
.section-kicker { color:#1749b5 !important; letter-spacing:.15em; }
.feature-card,.metric-card,.workspace-card,[data-testid="stMetric"] { border:1px solid #dbe4f0 !important; box-shadow:0 5px 18px rgba(16,36,68,.055) !important; background:#fff !important; }
.feature-card { border-top:3px solid #3b82f6 !important; }
.workspace-card { border-top:3px solid #0ea5a4 !important; }
.feature-card h4,.workspace-card h4 { color:#15243b !important; }
.feature-card p,.workspace-card p { color:#52627a !important; }
[data-testid="stMetricLabel"] { color:#52627a !important; }
[data-testid="stMetricValue"] { color:#142b50 !important; }
[data-testid="stMetricDelta"] { font-weight:650; }
/* Buttons: enforce accessible contrast */
.stButton > button,.stDownloadButton > button { color:#1c3559 !important; background:#fff; border:1px solid #cbd8e8 !important; box-shadow:0 3px 10px rgba(20,45,80,.045); }
.stButton > button[kind="primary"],.stButton > button[data-testid="baseButton-primary"],button[kind="primary"] { color:#fff !important; background:linear-gradient(105deg,#2563eb 0%,#1476c8 58%,#0e8b9b 100%) !important; border:0 !important; box-shadow:0 8px 18px rgba(37,99,235,.24) !important; }
.stButton > button[kind="primary"] *,.stButton > button[data-testid="baseButton-primary"] * { color:#fff !important; }
.stButton > button:hover,.stDownloadButton > button:hover { border-color:#79a9ee !important; box-shadow:0 7px 18px rgba(37,99,235,.12) !important; }
.stButton > button:focus,.stDownloadButton > button:focus { outline:3px solid rgba(59,130,246,.24) !important; outline-offset:2px; }
/* Inputs and data */
[data-baseweb="select"] > div,[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stTextArea"] textarea { background:#fff !important; color:#17243a !important; border-color:#cbd8e8 !important; }
[data-testid="stDataFrame"] { border:1px solid #d7e1ee !important; border-radius:13px; }
[data-testid="stTabs"] button { color:#42536c !important; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#1749b5 !important; border-bottom-color:#2563eb !important; }
hr { border-color:#d8e1ee !important; }
.stAlert { border-radius:13px !important; }


/* =========================================================
   GLOBAL ENTERPRISE UI — APPLIES TO EVERY MODULE / PAGE
   ========================================================= */
:root {
  --ri-primary: #2457d6;
  --ri-primary-deep: #173b91;
  --ri-teal: #0b8f91;
  --ri-ink: #15243b;
  --ri-muted: #53657d;
  --ri-line: #dce5f0;
  --ri-canvas: #f4f7fc;
  --ri-card: #ffffff;
}
.stApp, [data-testid="stAppViewContainer"] {
  background: radial-gradient(circle at 92% 0%, rgba(37,99,235,.07), transparent 27rem), var(--ri-canvas) !important;
}
.main .block-container { max-width: 1580px; padding: 1.2rem 2rem 3rem; }
[data-testid="stHeader"] { background: rgba(244,247,252,.88) !important; }
[data-testid="stMainBlockContainer"] { gap: 1.15rem; }
[data-testid="stMarkdownContainer"] p { color: var(--ri-muted); line-height: 1.62; }
[data-testid="stMarkdownContainer"] strong { color: var(--ri-ink); }
[data-testid="stCaptionContainer"] { color: #64748b !important; font-size: .84rem; }

/* All page headings share the same hierarchy. */
h1, [data-testid="stHeading"] h1 { color: var(--ri-ink) !important; font-size: clamp(1.65rem,2.3vw,2.25rem) !important; font-weight: 780 !important; letter-spacing: -.04em !important; }
h2, [data-testid="stHeading"] h2 { color: #1c3150 !important; font-weight: 740 !important; letter-spacing: -.025em !important; }
h3, [data-testid="stHeading"] h3 { color: #203957 !important; font-weight: 700 !important; }
[data-testid="stSubheader"] { margin-top: .35rem; }
.page-header {
  padding: 20px 24px 18px; margin: 0 0 16px; border-radius: 17px;
  border: 1px solid #d9e5f4; border-left: 5px solid #2563eb;
  background: linear-gradient(105deg,#ffffff 0%,#f1f6ff 70%,#ecfbfc 100%);
  box-shadow: 0 7px 22px rgba(25,55,100,.055);
}
.page-header .page-eyebrow { color:#2457d6; font-size:.68rem; font-weight:800; letter-spacing:.15em; text-transform:uppercase; margin-bottom:6px; }
.page-header h1 { margin:0 !important; padding:0 !important; font-size:1.85rem !important; line-height:1.2; }
.page-header p { margin:7px 0 0 !important; max-width:950px; color:#53657d !important; font-size:.94rem; }

/* Sidebar: consistent brand and clear active navigation. */
[data-testid="stSidebar"] { background:linear-gradient(180deg,#101d38 0%,#142747 60%,#10233f 100%) !important; border-right:1px solid #20395e !important; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#dbe7f8 !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#a9bdd8 !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { border:1px solid transparent; border-radius:11px; padding:.43rem .55rem; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:rgba(255,255,255,.09) !important; border-color:rgba(148,183,231,.2); }
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) { background:linear-gradient(100deg,rgba(59,130,246,.30),rgba(6,182,212,.17)) !important; border-color:rgba(125,180,255,.38); }
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="select"] > div { background:#f8fbff !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] * { color:#17243a !important; }

/* KPI cards, panels, expanders, tabs, tables and alerts. */
[data-testid="stMetric"] {
  background:linear-gradient(180deg,#fff 0%,#fbfdff 100%) !important;
  border:1px solid #dce5f0 !important; border-radius:15px !important;
  padding:15px 17px !important; box-shadow:0 5px 16px rgba(18,43,80,.055) !important;
}
[data-testid="stMetricLabel"] { color:#596b83 !important; font-weight:650 !important; }
[data-testid="stMetricValue"] { color:#17365f !important; font-weight:800 !important; }
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stExpander"] {
  border:1px solid #dce5f0 !important; border-radius:15px !important;
  background:#fff !important; box-shadow:0 4px 15px rgba(18,43,80,.035);
}
[data-testid="stTabs"] [role="tablist"] { gap:5px; border-bottom:1px solid #dce5f0; }
[data-testid="stTabs"] button { color:#52657e !important; font-weight:680 !important; padding:.65rem .9rem !important; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#1d4ed8 !important; border-bottom:3px solid #2563eb !important; }
[data-testid="stDataFrame"], [data-testid="stTable"] { border:1px solid #dce5f0 !important; border-radius:12px !important; overflow:hidden; }
[data-testid="stAlert"] { border-radius:13px !important; }
hr { border-color:#dce5f0 !important; }

/* Inputs and actions are consistent on upload, cleaning and analytics pages. */
[data-baseweb="select"] > div, [data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input, [data-testid="stTextArea"] textarea {
  border-color:#cbd8e8 !important; border-radius:10px !important; background:#fff !important; color:#17243a !important;
}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] button {
  border-radius:10px !important; min-height:2.55rem; font-weight:680 !important;
  border:1px solid #cbd8e8 !important; color:#1c3559 !important; background:#fff !important;
  transition:all .16s ease; box-shadow:0 3px 10px rgba(20,45,80,.045);
}
.stButton > button[kind="primary"], .stButton > button[data-testid="baseButton-primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"] {
  color:#fff !important; background:linear-gradient(105deg,#2563eb 0%,#1476c8 58%,#0e8b9b 100%) !important;
  border:0 !important; box-shadow:0 8px 18px rgba(37,99,235,.2) !important;
}
.stButton > button[kind="primary"] *, .stButton > button[data-testid="baseButton-primary"] * { color:#fff !important; }
.stButton > button:hover, .stDownloadButton > button:hover { transform:translateY(-1px); border-color:#79a9ee !important; }

/* Responsive layout for laptop, tablet and mobile. */
@media (max-width: 1100px) { .main .block-container { padding-left:1.2rem; padding-right:1.2rem; } }
@media (max-width: 700px) {
  .main .block-container { padding:.8rem .8rem 2rem; }
  .hero-panel { padding:23px 20px !important; border-radius:15px !important; }
  .page-header { padding:16px 17px; }
  .page-header h1 { font-size:1.45rem !important; }
}

</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# GLOBAL PLOTLY PRESENTATION — ALL CHARTS IN ALL MODULES
# ============================================================

def _style_plotly_figure(fig):
    """Premium, high-contrast chart styling shared by every module."""
    dark = st.session_state.get("theme_mode", "Light") == "Dark"
    paper = "#111c2e" if dark else "#ffffff"
    plot = "#111c2e" if dark else "#ffffff"
    text_color = "#eaf1fb" if dark else "#233650"
    muted = "#b3c2d6" if dark else "#586b84"
    grid = "#2b3e58" if dark else "#e7edf5"
    fig.update_layout(
        template="plotly_dark" if dark else "plotly_white",
        paper_bgcolor=paper,
        plot_bgcolor=plot,
        colorway=["#3B82F6", "#0F9D91", "#F59E0B", "#8B5CF6", "#E879A8", "#0891B2", "#64748B"],
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color=text_color),
        title=dict(font=dict(size=18, color=text_color, family="Inter, Segoe UI, sans-serif"),
                   x=0.02, xanchor="left", y=0.98),
        margin=dict(l=28, r=24, t=68, b=46),
        hovermode="closest",
        hoverlabel=dict(bgcolor="#172b49", bordercolor="#3b5578",
                        font=dict(color="#ffffff", size=12, family="Inter, Segoe UI, sans-serif"),
                        namelength=-1),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=muted, size=12),
                    orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1),
        uniformtext_minsize=10,
        uniformtext_mode="hide",
    )
    fig.update_xaxes(
        showgrid=False, zeroline=False, linecolor=grid,
        tickfont=dict(color=muted, size=11),
        title_font=dict(color=text_color, size=12),
        automargin=True,
    )
    fig.update_yaxes(
        showgrid=True, gridcolor=grid, gridwidth=1,
        zeroline=False, linecolor=grid,
        tickfont=dict(color=muted, size=11),
        title_font=dict(color=text_color, size=12),
        automargin=True,
    )
    return fig

_ri_apply_chart_style = _style_plotly_figure

_ri_original_plotly_chart = st.plotly_chart

def _ri_universal_plotly_chart(figure_or_data, *args, **kwargs):
    """Ensure charts created by every existing module use the shared design system."""
    try:
        if hasattr(figure_or_data, "update_layout"):
            figure_or_data = _style_plotly_figure(figure_or_data)
    except Exception:
        pass
    return _ri_original_plotly_chart(figure_or_data, *args, **kwargs)

st.plotly_chart = _ri_universal_plotly_chart


# ============================================================
# SESSION STATE
# ============================================================

DEFAULT_STATE = {
    "uploaded_df": None,
    "filename": None,
    "dataset_profile": None,
    "feature_info": None,
    "model_results": None,
    "best_model": None,
    "best_model_name": None,
    "churn_predictions": None,
    "segmentation_result": None,
    "shap_result": None,
    "chat_history": [],
    "report_data": None,
    "raw_df": None,
    "cleaned_df": None,
    "preprocessing_report": None,
    "preprocessing_applied": False,
    "file_source_info": None,
    # Persistent dataset workspace
    "dataset_library": {},
    "dataset_order": [],
    "active_dataset_name": None,
    "processed_upload_signature": None,
    "combined_dataset_name": None,
    "upload_log": [],
    "navigation_request": None,
    "custom_charts": [],
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value
st.session_state.setdefault("lang", "en")



# ============================================================
# UNIVERSAL DATA INGESTION / PREPROCESSING HELPERS
# ============================================================

def reset_dataset_state():
    """Reset only analysis outputs; never delete the user's uploaded datasets."""
    st.session_state.cleaned_df = None
    st.session_state.preprocessing_report = None
    st.session_state.preprocessing_applied = False
    st.session_state.model_results = None
    st.session_state.best_model = None
    st.session_state.best_model_name = None
    st.session_state.churn_predictions = None
    st.session_state.segmentation_result = None
    st.session_state.shap_result = None
    st.session_state.report_data = None

def reset_analysis_outputs():
    reset_dataset_state()

def activate_dataset(name, use_cleaned=False):
    """Activate a stored dataset without destroying other datasets."""
    library = st.session_state.get("dataset_library", {})
    if name not in library:
        return False
    item = library[name]
    df = item.get("cleaned_df") if use_cleaned and item.get("cleaned_df") is not None else item.get("raw_df")
    if df is None:
        return False
    st.session_state.active_dataset_name = name
    st.session_state.uploaded_df = df.copy()
    st.session_state.raw_df = item.get("raw_df", df).copy()
    st.session_state.cleaned_df = item.get("cleaned_df")
    st.session_state.preprocessing_report = item.get("preprocessing_report")
    st.session_state.preprocessing_applied = item.get("cleaned_df") is not None
    st.session_state.filename = item.get("filename", name)
    st.session_state.file_source_info = item.get("source_info", "Stored dataset")
    st.session_state.dataset_profile = dataset_profile(st.session_state.uploaded_df)
    st.session_state.feature_info = detect_features(st.session_state.uploaded_df)
    reset_analysis_outputs()
    # Restore preprocessing artifacts after clearing model outputs.
    st.session_state.cleaned_df = item.get("cleaned_df")
    st.session_state.preprocessing_report = item.get("preprocessing_report")
    st.session_state.preprocessing_applied = item.get("cleaned_df") is not None
    return True

def store_dataset(name, df, filename=None, source_info="Uploaded dataset"):
    """Store a dataset persistently in the current Streamlit session."""
    library = st.session_state.setdefault("dataset_library", {})
    order = st.session_state.setdefault("dataset_order", [])
    if name not in library:
        order.append(name)
    library[name] = {
        "raw_df": df.copy(),
        "cleaned_df": None,
        "preprocessing_report": None,
        "filename": filename or name,
        "source_info": source_info,
    }
    activate_dataset(name)
    return name

def store_cleaned_dataset(name, cleaned_df, report):
    library = st.session_state.get("dataset_library", {})
    if name in library:
        library[name]["cleaned_df"] = cleaned_df.copy()
        library[name]["preprocessing_report"] = report


def remove_dataset(name):
    """Remove one dataset from the current session workspace."""
    library = st.session_state.get("dataset_library", {})
    order = st.session_state.get("dataset_order", [])
    if name not in library:
        return False
    del library[name]
    st.session_state.dataset_order = [x for x in order if x != name]
    if st.session_state.get("active_dataset_name") == name:
        remaining = st.session_state.dataset_order
        if remaining:
            activate_dataset(remaining[0])
        else:
            st.session_state.active_dataset_name = None
            st.session_state.uploaded_df = None
            st.session_state.raw_df = None
            st.session_state.cleaned_df = None
            st.session_state.preprocessing_report = None
            st.session_state.preprocessing_applied = False
            reset_analysis_outputs()
    return True


def dataset_module_requirements(df):
    """Return user-facing compatibility explanations for each AI module."""
    if df is None:
        return {}
    f = detect_features(df)
    numeric = numeric_columns_safe(df)
    return {
        "Customer Segmentation": (
            len(numeric) >= 2,
            "Needs at least 2 suitable numeric customer/behavior features.",
        ),
        "Churn Prediction": (
            f.get("churn_first") is not None and len(numeric) >= 2,
            "Needs a churn target plus suitable predictive features.",
        ),
        "Customer Value": (
            f.get("customer_id_first") is not None and f.get("sales_first") is not None,
            "Needs a customer identifier and a sales/value field.",
        ),
        "Sales Analytics": (
            f.get("sales_first") is not None,
            "Needs a sales, revenue, amount or value field.",
        ),
        "Demand Forecast": (
            f.get("date_first") is not None and f.get("sales_first") is not None,
            "Needs a date/time field and a numeric sales/value field.",
        ),
        "Recommendations": (
            f.get("customer_id_first") is not None and f.get("product_first") is not None,
            "Needs both customer and product/item identifiers.",
        ),
    }


def _safe_column_name(value):
    """Convert a column label into a stable, readable snake_case name."""
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text or "column"


def _unique_column_names(columns):
    """Make normalized column names unique without silently overwriting data."""
    used = {}
    result = []
    for col in columns:
        base = _safe_column_name(col)
        count = used.get(base, 0) + 1
        used[base] = count
        result.append(base if count == 1 else f"{base}_{count}")
    return result


def _normalize_missing_tokens(df):
    """Normalize common textual missing-value markers without touching valid values."""
    missing_tokens = {
        "", " ", "na", "n/a", "n.a.", "null", "none", "nil",
        "nan", "missing", "not available", "not_applicable", "n.a",
        "-", "--", "?", "unknown"
    }
    out = df.copy()
    for col in out.select_dtypes(include=["object", "string"]).columns:
        s = out[col].astype("string").str.strip()
        mask = s.str.lower().isin(missing_tokens)
        out.loc[mask.fillna(False), col] = pd.NA
    return out


def _infer_numeric_columns(df):
    """Safely convert object columns that are overwhelmingly numeric."""
    out = df.copy()
    converted = []
    for col in list(out.columns):
        if pd.api.types.is_numeric_dtype(out[col]) or pd.api.types.is_datetime64_any_dtype(out[col]):
            continue
        series = out[col]
        if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
            continue
        cleaned = (
            series.astype("string")
            .str.replace(",", "", regex=False)
            .str.replace(r"[$€£¥%]", "", regex=True)
            .str.strip()
        )
        numeric = pd.to_numeric(cleaned, errors="coerce")
        non_missing = series.notna().sum()
        if non_missing >= 3 and non_missing > 0 and numeric.notna().sum() / non_missing >= 0.85:
            out[col] = numeric
            converted.append(col)
    return out, converted


def _infer_date_columns(df):
    """Convert object columns to datetime only when parsing confidence is high."""
    out = df.copy()
    converted = []
    date_hints = ("date", "time", "timestamp", "created", "updated", "dob", "birth")
    for col in list(out.columns):
        if pd.api.types.is_datetime64_any_dtype(out[col]):
            converted.append(col)
            continue
        if not (pd.api.types.is_object_dtype(out[col]) or pd.api.types.is_string_dtype(out[col])):
            continue
        non_missing = out[col].notna().sum()
        if non_missing < 3:
            continue
        sample = out[col].dropna().astype(str).head(3000)
        try:
            parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
        except Exception:
            parsed = pd.to_datetime(sample, errors="coerce")
        ratio = parsed.notna().mean() if len(parsed) else 0
        if ratio >= (0.70 if any(h in str(col).lower() for h in date_hints) else 0.90):
            try:
                full = pd.to_datetime(out[col], errors="coerce", format="mixed")
            except Exception:
                full = pd.to_datetime(out[col], errors="coerce")
            out[col] = full
            converted.append(col)
    return out, converted


def _cap_iqr_outliers(df):
    """Cap extreme numeric values while avoiding obvious identifiers/geospatial fields."""
    out = df.copy()
    changes = []
    excluded_hints = ("id", "zip", "postal", "phone", "latitude", "longitude", "lat", "lon", "index")
    for col in out.select_dtypes(include=np.number).columns:
        name = str(col).lower()
        if any(h == name or h in name for h in excluded_hints):
            continue
        s = pd.to_numeric(out[col], errors="coerce")
        valid = s.dropna()
        if len(valid) < 8 or valid.nunique() < 4:
            continue
        q1, q3 = valid.quantile([0.25, 0.75])
        iqr = q3 - q1
        if not np.isfinite(iqr) or iqr <= 0:
            continue
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = (s < lo) | (s > hi)
        count = int(mask.sum())
        if count:
            out[col] = s.clip(lo, hi)
            changes.append({"column": col, "outliers_capped": count, "lower": float(lo), "upper": float(hi)})
    return out, changes


def assess_data_quality(df):
    """Deep, explainable data-quality assessment with actionable suggestions."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return {"score": 0.0, "label": "Invalid", "issues": [], "suggestions": []}

    issues, suggestions = [], []
    rows, cols = len(df), len(df.columns)
    total_cells = max(rows * max(cols, 1), 1)
    missing = int(df.isna().sum().sum())
    dup = int(df.duplicated().sum())
    missing_pct = missing / total_cells * 100

    if missing:
        issues.append({"severity": "Medium", "issue": f"{missing:,} missing cells ({missing_pct:.1f}%)"})
        suggestions.append("Fill numeric missing values with robust median values and categorical missing values with mode/Unknown.")
    if dup:
        issues.append({"severity": "Medium", "issue": f"{dup:,} exact duplicate rows"})
        suggestions.append("Remove exact duplicate rows while preserving the first occurrence.")

    constant = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]
    if constant:
        issues.append({"severity": "Low", "issue": f"{len(constant)} constant/no-information column(s)"})
        suggestions.append("Remove constant columns because they add no predictive information.")

    high_missing = [c for c in df.columns if df[c].isna().mean() > 0.95]
    if high_missing:
        issues.append({"severity": "High", "issue": f"{len(high_missing)} column(s) have >95% missing values"})
        suggestions.append("Review and remove extremely sparse columns unless they are business-critical.")

    numeric_like = []
    for c in df.select_dtypes(include=["object", "string"]).columns:
        sample = df[c].dropna().astype(str).str.replace(",", "", regex=False).str.replace("%", "", regex=False).str.strip()
        if len(sample) >= 5:
            ratio = pd.to_numeric(sample, errors="coerce").notna().mean()
            if ratio >= .85:
                numeric_like.append(c)
    if numeric_like:
        issues.append({"severity": "Low", "issue": f"{len(numeric_like)} numeric-looking text column(s)"})
        suggestions.append("Convert high-confidence numeric text columns into numeric dtype.")

    outlier_count = 0
    for c in df.select_dtypes(include=np.number).columns:
        name = str(c).lower()
        if any(h in name for h in ("id", "zip", "postal", "phone", "latitude", "longitude", "index")):
            continue
        v = pd.to_numeric(df[c], errors="coerce").dropna()
        if len(v) >= 8 and v.nunique() >= 4:
            q1, q3 = v.quantile([.25, .75]); iqr = q3 - q1
            if iqr > 0:
                outlier_count += int(((v < q1-1.5*iqr) | (v > q3+1.5*iqr)).sum())
    if outlier_count:
        issues.append({"severity": "Review", "issue": f"Approximately {outlier_count:,} IQR outlier observations"})
        suggestions.append("Review extreme numeric values; optional IQR capping is available, but legitimate business extremes should not be blindly removed.")

    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    whitespace_cols = []
    for c in text_cols:
        if df[c].dropna().astype(str).str.strip().ne(df[c].dropna().astype(str)).any():
            whitespace_cols.append(c)
    if whitespace_cols:
        issues.append({"severity": "Low", "issue": f"Whitespace inconsistencies detected in {len(whitespace_cols)} text column(s)"})
        suggestions.append("Trim leading/trailing whitespace in text fields.")

    # High-cardinality / identifier-like fields are useful for auditing but can
    # hurt ML models if blindly treated as predictive features.
    high_cardinality = []
    identifier_like = []
    for c in df.columns:
        nunique = df[c].nunique(dropna=True)
        ratio = nunique / max(rows, 1)
        name = str(c).lower().replace("_", " ")
        if ratio >= 0.95 and nunique >= 20:
            high_cardinality.append(c)
        if any(token in name for token in ["customer id", "customerid", "user id", "transaction id", "order id", "invoice id", "account id", "phone", "postal", "zip code"]):
            identifier_like.append(c)
    if high_cardinality:
        issues.append({"severity": "Review", "issue": f"{len(high_cardinality)} high-cardinality column(s) detected"})
        suggestions.append("Review near-unique columns before ML training; identifiers should normally be excluded from predictive features.")

    # Detect obvious binary-class imbalance candidates without assuming a target.
    binary_imbalanced = []
    for c in df.columns:
        if df[c].nunique(dropna=True) == 2:
            counts = df[c].value_counts(dropna=True, normalize=True)
            if not counts.empty and float(counts.min()) < 0.10:
                binary_imbalanced.append(c)
    if binary_imbalanced:
        issues.append({"severity": "Review", "issue": f"{len(binary_imbalanced)} binary column(s) show possible class imbalance"})
        suggestions.append("If one of these fields is an ML target, use stratified splitting and imbalance-aware evaluation such as precision, recall, F1 and ROC-AUC.")

    completeness = max(0, 100 - missing_pct)
    uniqueness = max(0, 100 - dup / max(rows, 1) * 100)
    structure = 100 - min(35, len(high_missing)*5 + len(constant)*2)
    score = round(.55*completeness + .30*uniqueness + .15*structure, 1)
    label = "Excellent" if score >= 95 else "Good" if score >= 85 else "Moderate" if score >= 70 else "Needs attention"
    return {
        "score": score,
        "label": label,
        "issues": issues,
        "suggestions": suggestions,
        "outlier_count": outlier_count,
        "numeric_like": numeric_like,
        "high_cardinality": high_cardinality,
        "identifier_like": identifier_like,
        "binary_imbalanced": binary_imbalanced,
    }


def professional_preprocess(df, normalize_names=True, handle_outliers=False, trim_text=True):
    """Dataset-aware, auditable preprocessing pipeline for common tabular data."""
    if df is None or not isinstance(df, pd.DataFrame):
        raise ValueError("A valid tabular dataset is required.")
    if df.empty:
        raise ValueError("The dataset is empty.")

    out = df.copy()
    before = {
        "rows": len(out),
        "columns": len(out.columns),
        "missing": int(out.isna().sum().sum()),
        "duplicates": int(out.duplicated().sum()),
    }
    audit = []
    mapping = []

    if normalize_names:
        old = list(out.columns)
        new = _unique_column_names(old)
        out.columns = new
        mapping = [{"original": str(a), "cleaned": str(b)} for a, b in zip(old, new)]
        if old != new:
            audit.append({"step": "Column names", "action": "Normalized to unique snake_case names", "affected": sum(a != b for a,b in zip(old,new))})
    else:
        mapping = [{"original": str(c), "cleaned": str(c)} for c in out.columns]

    r0, c0 = len(out), len(out.columns)
    out = out.dropna(axis=0, how="all").dropna(axis=1, how="all")
    if (len(out), len(out.columns)) != (r0, c0):
        audit.append({"step": "Empty records", "action": "Removed fully empty rows/columns", "affected": (r0-len(out)) + (c0-len(out.columns))})

    dup = int(out.duplicated().sum())
    if dup:
        out = out.drop_duplicates().reset_index(drop=True)
        audit.append({"step": "Duplicates", "action": "Removed exact duplicate rows", "affected": dup})

    if trim_text:
        text_cols = out.select_dtypes(include=["object", "string", "category"]).columns.tolist()
        trimmed = 0
        for col in text_cols:
            before_text = out[col].astype("string")
            after_text = before_text.str.strip()
            changed = int((before_text.fillna("") != after_text.fillna("")).sum())
            if changed:
                out[col] = after_text
                trimmed += changed
        if trimmed:
            audit.append({"step": "Text formatting", "action": "Trimmed leading/trailing whitespace from text values", "affected": trimmed})

    out = _normalize_missing_tokens(out)
    out = out.replace([np.inf, -np.inf], np.nan)
    audit.append({"step": "Missing values", "action": "Standardized common missing tokens and infinite values", "affected": "automatic"})

    out, numeric_converted = _infer_numeric_columns(out)
    if numeric_converted:
        audit.append({"step": "Type inference", "action": "Converted high-confidence numeric text columns", "affected": len(numeric_converted)})

    out, date_converted = _infer_date_columns(out)
    if date_converted:
        audit.append({"step": "Date inference", "action": "Converted high-confidence date/time columns", "affected": len(date_converted)})

    high_missing = [c for c in out.columns if out[c].isna().mean() > 0.95]
    if high_missing:
        out = out.drop(columns=high_missing)
        audit.append({"step": "High-missing columns", "action": "Removed columns with >95% missing values", "affected": len(high_missing)})

    constant = [c for c in out.columns if out[c].nunique(dropna=False) <= 1]
    if constant:
        out = out.drop(columns=constant)
        audit.append({"step": "Constant columns", "action": "Removed columns with no information", "affected": len(constant)})

    # Imputation is conservative: numeric -> median; categorical -> mode/Unknown.
    num_cols = out.select_dtypes(include=np.number).columns.tolist()
    cat_cols = out.select_dtypes(include=["object", "string", "category", "bool"]).columns.tolist()
    date_cols = out.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()

    imputed_numeric = 0
    for col in num_cols:
        if out[col].isna().any():
            med = out[col].median()
            out[col] = out[col].fillna(0 if pd.isna(med) else med)
            imputed_numeric += 1

    imputed_cat = 0
    for col in cat_cols:
        if out[col].isna().any():
            mode = out[col].mode(dropna=True)
            fill = mode.iloc[0] if len(mode) else "Unknown"
            out[col] = out[col].fillna(fill)
            imputed_cat += 1

    if imputed_numeric or imputed_cat:
        audit.append({"step": "Imputation", "action": "Filled numeric missing values with median and categorical values with mode/Unknown", "affected": imputed_numeric + imputed_cat})

    outlier_changes = []
    if handle_outliers:
        out, outlier_changes = _cap_iqr_outliers(out)
        if outlier_changes:
            audit.append({"step": "Outliers", "action": "Applied IQR capping to eligible numeric columns", "affected": sum(x["outliers_capped"] for x in outlier_changes)})

    out = out.replace([np.inf, -np.inf], np.nan)
    out = out.dropna(axis=0, how="all").reset_index(drop=True)

    after = {
        "rows": len(out),
        "columns": len(out.columns),
        "missing": int(out.isna().sum().sum()),
        "duplicates": int(out.duplicated().sum()),
    }
    completeness = 100 * (1 - after["missing"] / max(after["rows"] * max(after["columns"], 1), 1))
    uniqueness = 100 * (1 - after["duplicates"] / max(after["rows"], 1))
    readiness = 100 if after["columns"] and after["rows"] else 0
    quality_score = round(0.60 * completeness + 0.25 * uniqueness + 0.15 * readiness, 1)

    quality_assessment = assess_data_quality(df)
    report = {
        "before": before,
        "after": after,
        "audit": audit,
        "audit_log": audit,
        "column_mapping": mapping,
        "numeric_columns": out.select_dtypes(include=np.number).columns.tolist(),
        "categorical_columns": out.select_dtypes(include=["object", "string", "category", "bool"]).columns.tolist(),
        "date_columns": out.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist(),
        "numeric_inferred": numeric_converted,
        "date_inferred": date_converted,
        "outlier_details": outlier_changes,
        "quality_score": quality_score,
        "quality_score_note": "Data quality/readiness score, not prediction accuracy.",
        "quality_assessment": quality_assessment,
    }
    return out, report

# ============================================================
# CONSTANTS
# ============================================================

PAGE_OPTIONS = [
    "🏠 Home",
    "📂 Data Center",
    "📊 AI Intelligence",
    "📈 Visual Analytics",
    "🤖 AI Assistant",
    "📑 Reports",
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def clean_dataframe(df):
    """Basic dataset cleaning."""
    if df is None:
        return None

    df = df.copy()

    # Remove completely empty rows/columns
    df = df.dropna(axis=0, how="all")
    df = df.dropna(axis=1, how="all")

    # Clean column names
    new_columns = []

    for col in df.columns:
        col = str(col).strip()
        col = re.sub(r"\s+", " ", col)
        new_columns.append(col)

    df.columns = new_columns

    # Remove duplicate columns
    df = df.loc[:, ~df.columns.duplicated()]

    return df


def find_columns(df, keywords):
    """Find columns based on keywords."""
    matches = []

    if df is None:
        return matches

    for col in df.columns:
        col_lower = str(col).lower().replace("_", " ").replace("-", " ")

        for keyword in keywords:
            keyword_lower = keyword.lower().replace("_", " ")

            if keyword_lower in col_lower:
                matches.append(col)
                break

    return list(dict.fromkeys(matches))


def find_first_column(df, keywords):
    matches = find_columns(df, keywords)
    return matches[0] if matches else None


def convert_numeric(series):
    """Safely convert a series to numeric."""
    return pd.to_numeric(
        series.astype(str).str.replace(",", "", regex=False),
        errors="coerce",
    )


def detect_date_columns(df):
    """Detect likely date columns."""
    date_columns = []

    for col in df.columns:

        if pd.api.types.is_datetime64_any_dtype(df[col]):
            date_columns.append(col)
            continue

        if df[col].dtype == "object":

            sample = df[col].dropna()

            if len(sample) == 0:
                continue

            try:
                converted = pd.to_datetime(
                    sample,
                    errors="coerce",
                )

                valid_ratio = converted.notna().mean()

                name_hint = any(
                    word in str(col).lower()
                    for word in [
                        "date",
                        "time",
                        "month",
                        "year",
                        "day",
                    ]
                )

                if valid_ratio >= 0.80 or (
                    valid_ratio >= 0.50 and name_hint
                ):
                    date_columns.append(col)

            except Exception:
                pass

    return date_columns


def detect_features(df):
    """Automatically detect useful business features."""

    if df is None:
        return {}

    date_columns = detect_date_columns(df)

    info = {
        "customer_id": find_columns(
            df,
            [
                "customer id",
                "customer_id",
                "customerid",
                "customer",
                "client id",
                "client",
                "user id",
                "user",
            ],
        ),
        "product": find_columns(
            df,
            [
                "product id",
                "product_id",
                "productid",
                "product",
                "item",
                "sku",
                "item id",
            ],
        ),
        "sales": find_columns(
            df,
            [
                "sales",
                "revenue",
                "amount",
                "sales amount",
                "sales_amount",
                "total",
                "total sales",
                "price",
                "value",
                "gmv",
                "income",
            ],
        ),
        "quantity": find_columns(
            df,
            [
                "quantity",
                "qty",
                "units",
                "order quantity",
            ],
        ),
        "churn": find_columns(
            df,
            [
                "churn label",
                "churn_value",
                "churn value",
                "churned",
                "churn",
            ],
        ),
        "date": date_columns,
        "category": find_columns(
            df,
            [
                "category",
                "product category",
                "product_category",
                "segment",
                "type",
                "department",
            ],
        ),
        "order": find_columns(
            df,
            [
                "order id",
                "order_id",
                "orderid",
                "transaction id",
                "transaction_id",
                "invoice",
                "invoice id",
            ],
        ),
    }

    # First preferred columns
    info["customer_id_first"] = (
        info["customer_id"][0]
        if info["customer_id"]
        else None
    )

    info["product_first"] = (
        info["product"][0]
        if info["product"]
        else None
    )

    info["sales_first"] = (
        info["sales"][0]
        if info["sales"]
        else None
    )

    info["quantity_first"] = (
        info["quantity"][0]
        if info["quantity"]
        else None
    )

    info["churn_first"] = (
        info["churn"][0]
        if info["churn"]
        else None
    )

    info["date_first"] = (
        info["date"][0]
        if info["date"]
        else None
    )

    info["category_first"] = (
        info["category"][0]
        if info["category"]
        else None
    )

    return info


def detect_dataset_type(df):
    """Determine general dataset type."""

    if df is None:
        return "No Dataset"

    features = detect_features(df)

    if features["churn"]:
        return "Customer Churn Dataset"

    if features["customer_id"] and features["sales"]:
        return "Customer / Sales Dataset"

    if features["product"] and features["sales"]:
        return "Product / Sales Dataset"

    if features["sales"]:
        return "Sales Dataset"

    if features["customer_id"]:
        return "Customer Dataset"

    if features["product"]:
        return "Product Dataset"

    return "General Dataset"


def numeric_columns_safe(df):
    """Return numeric columns excluding obvious IDs."""
    numeric = df.select_dtypes(include=np.number).columns.tolist()

    safe = []

    for col in numeric:

        name = str(col).lower()

        if any(
            token in name
            for token in [
                "id",
                "zip",
                "postal",
                "latitude",
                "longitude",
                "index",
            ]
        ):
            continue

        safe.append(col)

    return safe


def dataset_profile(df):
    """Create dataset profiling information."""

    rows = len(df)
    columns = len(df.columns)

    missing_total = int(df.isna().sum().sum())
    duplicate_total = int(df.duplicated().sum())

    total_cells = max(rows * columns, 1)

    missing_percentage = (
        missing_total / total_cells
    ) * 100

    duplicate_percentage = (
        duplicate_total / max(rows, 1)
    ) * 100

    score = 100

    score -= min(missing_percentage * 0.8, 35)
    score -= min(duplicate_percentage * 0.5, 20)

    if rows < 50:
        score -= 15

    if columns < 3:
        score -= 10

    score = max(0, min(100, round(score, 2)))

    if score >= 85:
        quality_label = "Excellent"
    elif score >= 70:
        quality_label = "Good"
    elif score >= 50:
        quality_label = "Moderate"
    else:
        quality_label = "Needs Improvement"

    numeric = df.select_dtypes(include=np.number).columns.tolist()

    categorical = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns.tolist()

    missing_df = (
        df.isna()
        .sum()
        .reset_index()
    )

    missing_df.columns = [
        "Column",
        "Missing Values",
    ]

    missing_df["Missing %"] = (
        missing_df["Missing Values"]
        / max(rows, 1)
        * 100
    ).round(2)

    missing_df = missing_df.sort_values(
        "Missing Values",
        ascending=False,
    )

    return {
        "rows": rows,
        "columns": columns,
        "missing_total": missing_total,
        "missing_percentage": round(
            missing_percentage,
            2,
        ),
        "duplicates": duplicate_total,
        "duplicate_percentage": round(
            duplicate_percentage,
            2,
        ),
        "quality_score": score,
        "quality_label": quality_label,
        "numeric_columns": numeric,
        "categorical_columns": categorical,
        "missing_df": missing_df,
    }


def validate_dataset(df):
    """Dataset compatibility checker."""

    if df is None:
        return {
            "valid": False,
            "issues": ["No dataset uploaded."],
            "warnings": [],
        }

    issues = []
    warnings_list = []

    if len(df) < 10:
        issues.append(
            "Dataset contains fewer than 10 rows."
        )

    if len(df.columns) < 2:
        issues.append(
            "Dataset must contain at least 2 columns."
        )

    if df.duplicated().sum() > 0:
        warnings_list.append(
            f"{df.duplicated().sum()} duplicate rows detected."
        )

    if df.isna().sum().sum() > 0:
        warnings_list.append(
            "Missing values are present."
        )

    if len(numeric_columns_safe(df)) == 0:
        warnings_list.append(
            "No suitable numeric columns detected for ML."
        )

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "warnings": warnings_list,
    }


def module_availability(df):
    """Determine which modules can reasonably operate."""

    if df is None:
        return {}

    features = detect_features(df)

    numeric = numeric_columns_safe(df)

    availability = {
        "Customer Segmentation": len(numeric) >= 2,
        "Churn Prediction": features["churn_first"] is not None
        and len(numeric) >= 2,
        "Customer Value": (
            features["customer_id_first"] is not None
            and features["sales_first"] is not None
        ),
        "Sales Analytics": (
            features["sales_first"] is not None
        ),
        "Demand Forecast": (
            features["date_first"] is not None
            and features["sales_first"] is not None
        ),
        "Recommendations": (
            features["customer_id_first"] is not None
            and features["product_first"] is not None
        ),
    }

    return availability


# ============================================================
# CHURN TARGET PREPARATION
# ============================================================

def prepare_churn_target(df, target_column):
    """Convert churn target into binary 0/1."""

    if target_column is None:
        return None

    series = df[target_column].copy()

    # Numeric binary target
    numeric = pd.to_numeric(
        series,
        errors="coerce",
    )

    unique_numeric = sorted(
        numeric.dropna().unique().tolist()
    )

    if len(unique_numeric) == 2:
        mapping = {
            unique_numeric[0]: 0,
            unique_numeric[1]: 1,
        }

        return numeric.map(mapping)

    # String target
    normalized = (
        series.astype(str)
        .str.strip()
        .str.lower()
    )

    positive_values = {
        "yes",
        "y",
        "true",
        "1",
        "churn",
        "churned",
        "left",
        "lost",
        "cancelled",
        "canceled",
    }

    negative_values = {
        "no",
        "n",
        "false",
        "0",
        "active",
        "retained",
        "stay",
        "stayed",
    }

    result = pd.Series(
        np.nan,
        index=series.index,
    )

    result[
        normalized.isin(positive_values)
    ] = 1

    result[
        normalized.isin(negative_values)
    ] = 0

    if result.notna().sum() >= 10:
        return result

    # Generic two-category fallback
    unique_values = normalized.dropna().unique()

    if len(unique_values) == 2:
        positive_candidates = [
            value
            for value in unique_values
            if any(
                word in value
                for word in [
                    "churn",
                    "yes",
                    "true",
                    "left",
                    "lost",
                    "cancel",
                ]
            )
        ]

        if positive_candidates:
            positive = positive_candidates[0]
            return normalized.apply(
                lambda x: (
                    1
                    if x == positive
                    else (
                        0
                        if x in unique_values
                        else np.nan
                    )
                )
            )

        # Generic binary mapping
        mapping = {
            unique_values[0]: 0,
            unique_values[1]: 1,
        }

        return normalized.map(mapping)

    return None


# ============================================================
# ML DATA PREPARATION
# ============================================================

def prepare_ml_data(df, target_column):
    """Prepare numeric features for churn modeling."""

    target = prepare_churn_target(
        df,
        target_column,
    )

    if target is None:
        raise ValueError(
            "Could not create a valid binary churn target."
        )

    numeric_cols = numeric_columns_safe(df)

    # Remove target
    numeric_cols = [
        col
        for col in numeric_cols
        if col != target_column
    ]

    # Remove obvious leakage columns
    leakage_tokens = [
        "churn score",
        "churn_score",
        "churn value",
        "churn_value",
        "churn reason",
        "churn_reason",
        "churn probability",
        "churn_probability",
    ]

    usable_cols = []

    for col in numeric_cols:

        name = str(col).lower()

        if any(
            token in name
            for token in leakage_tokens
        ):
            continue

        usable_cols.append(col)

    if len(usable_cols) < 1:
        raise ValueError(
            "No suitable numeric predictors found."
        )

    X = df[usable_cols].copy()

    for col in X.columns:
        X[col] = pd.to_numeric(
            X[col],
            errors="coerce",
        )

    valid_target = target.notna()

    X = X.loc[valid_target]
    y = target.loc[valid_target].astype(int)

    # Remove constant columns
    constant_cols = [
        col
        for col in X.columns
        if X[col].nunique(dropna=True) <= 1
    ]

    if constant_cols:
        X = X.drop(
            columns=constant_cols
        )

    if X.shape[1] == 0:
        raise ValueError(
            "No usable predictor remains after validation."
        )

    if y.nunique() != 2:
        raise ValueError(
            "Churn target must contain exactly two classes."
        )

    return X, y


# ============================================================
# MODEL TRAINING
# ============================================================

def train_models(df, target_column):
    """Compare multiple classification models."""

    X, y = prepare_ml_data(
        df,
        target_column,
    )

    if len(X) < 30:
        raise ValueError(
            "At least 30 valid rows are recommended for model training."
        )

    class_counts = y.value_counts()

    if class_counts.min() < 2:
        raise ValueError(
            "Both target classes need at least 2 observations."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    imputer = SimpleImputer(
        strategy="median"
    )

    scaler = StandardScaler()

    X_train_imputed = imputer.fit_transform(
        X_train
    )

    X_test_imputed = imputer.transform(
        X_test
    )

    X_train_scaled = scaler.fit_transform(
        X_train_imputed
    )

    X_test_scaled = scaler.transform(
        X_test_imputed
    )

    models = {
        "Logistic Regression": LogisticRegression(
            max_iter=1500,
            random_state=42,
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=8,
            min_samples_leaf=3,
            random_state=42,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
            class_weight="balanced",
        ),
    }

    if XGBOOST_AVAILABLE:
        models["XGBoost"] = XGBClassifier(
            n_estimators=250,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            eval_metric="logloss",
            random_state=42,
        )

    results = []
    trained_models = {}

    for name, model in models.items():

        try:

            if name == "Logistic Regression":
                model.fit(
                    X_train_scaled,
                    y_train,
                )

                predictions = model.predict(
                    X_test_scaled
                )

                probabilities = model.predict_proba(
                    X_test_scaled
                )[:, 1]

                model_input = X_test_scaled

            else:
                model.fit(
                    X_train_imputed,
                    y_train,
                )

                predictions = model.predict(
                    X_test_imputed
                )

                probabilities = model.predict_proba(
                    X_test_imputed
                )[:, 1]

                model_input = X_test_imputed

            accuracy = accuracy_score(
                y_test,
                predictions,
            )

            precision = precision_score(
                y_test,
                predictions,
                zero_division=0,
            )

            recall = recall_score(
                y_test,
                predictions,
                zero_division=0,
            )

            f1 = f1_score(
                y_test,
                predictions,
                zero_division=0,
            )

            try:
                roc_auc = roc_auc_score(
                    y_test,
                    probabilities,
                )
            except Exception:
                roc_auc = np.nan

            results.append(
                {
                    "Model": name,
                    "Accuracy": round(
                        accuracy,
                        4,
                    ),
                    "Precision": round(
                        precision,
                        4,
                    ),
                    "Recall": round(
                        recall,
                        4,
                    ),
                    "F1 Score": round(
                        f1,
                        4,
                    ),
                    "ROC-AUC": round(
                        roc_auc,
                        4,
                    )
                    if not np.isnan(roc_auc)
                    else np.nan,
                }
            )

            trained_models[name] = {
                "model": model,
                "imputer": imputer,
                "scaler": scaler,
                "features": list(X.columns),
                "test_predictions": predictions,
                "test_probabilities": probabilities,
                "y_test": y_test,
                "X_test_raw": X_test,
                "model_input": model_input,
            }

        except Exception as error:
            results.append(
                {
                    "Model": name,
                    "Accuracy": np.nan,
                    "Precision": np.nan,
                    "Recall": np.nan,
                    "F1 Score": np.nan,
                    "ROC-AUC": np.nan,
                    "Error": str(error),
                }
            )

    results_df = pd.DataFrame(results)

    valid_results = results_df.dropna(
        subset=["F1 Score"]
    )

    if valid_results.empty:
        raise ValueError(
            "No classification model could be trained successfully."
        )

    # Best model: F1 first, ROC-AUC second
    valid_results = valid_results.sort_values(
        by=[
            "F1 Score",
            "ROC-AUC",
            "Accuracy",
        ],
        ascending=False,
    )

    best_model_name = valid_results.iloc[0][
        "Model"
    ]

    best_model_info = trained_models[
        best_model_name
    ]

    return {
        "results_df": results_df,
        "best_model_name": best_model_name,
        "best_model_info": best_model_info,
        "trained_models": trained_models,
        "feature_names": list(X.columns),
        "target_column": target_column,
    }


# ============================================================
# CHURN PREDICTION
# ============================================================

def generate_churn_predictions(
    df,
    model_info,
):
    """Generate risk probability for complete dataset."""

    features = model_info["features"]

    X = df[features].copy()

    for col in X.columns:
        X[col] = pd.to_numeric(
            X[col],
            errors="coerce",
        )

    X_imputed = model_info[
        "imputer"
    ].transform(X)

    model = model_info["model"]

    model_name = st.session_state.get(
        "best_model_name",
        "",
    )

    if model_name == "Logistic Regression":
        X_final = model_info[
            "scaler"
        ].transform(X_imputed)
    else:
        X_final = X_imputed

    probability = model.predict_proba(
        X_final
    )[:, 1]

    result = df.copy()

    result["Churn Probability"] = (
        probability
    )

    result["Churn Risk"] = pd.cut(
        result["Churn Probability"],
        bins=[
            -0.01,
            0.30,
            0.60,
            1.01,
        ],
        labels=[
            "Low",
            "Medium",
            "High",
        ],
    )

    return result


# ============================================================
# SEGMENTATION
# ============================================================

def run_segmentation(
    df,
    n_clusters=4,
):
    """Perform customer segmentation."""

    features = detect_features(df)

    customer_col = features[
        "customer_id_first"
    ]

    numeric_cols = numeric_columns_safe(
        df
    )

    # Exclude churn-related variables
    safe_cols = []

    for col in numeric_cols:

        name = str(col).lower()

        if any(
            token in name
            for token in [
                "churn",
                "score",
                "zip",
                "latitude",
                "longitude",
            ]
        ):
            continue

        safe_cols.append(col)

    if customer_col:
        # Customer-level aggregation
        grouped = (
            df.groupby(customer_col)[
                safe_cols
            ]
            .mean(numeric_only=True)
        )

        if len(grouped) < n_clusters:
            raise ValueError(
                "Number of unique customers is smaller than selected clusters."
            )

        working = grouped.copy()

    else:

        if len(df) < n_clusters:
            raise ValueError(
                "Dataset has fewer rows than selected clusters."
            )

        working = df[safe_cols].copy()

    if working.shape[1] < 2:
        raise ValueError(
            "At least 2 suitable numeric features are required."
        )

    # Remove columns with too many missing values
    working = working.dropna(
        axis=1,
        thresh=max(
            2,
            int(len(working) * 0.50),
        ),
    )

    if working.shape[1] < 2:
        raise ValueError(
            "Not enough valid numeric features."
        )

    imputer = SimpleImputer(
        strategy="median"
    )

    X = imputer.fit_transform(
        working
    )

    scaler = StandardScaler()

    X_scaled = scaler.fit_transform(
        X
    )

    model = KMeans(
        n_clusters=n_clusters,
        random_state=42,
        n_init=10,
    )

    labels = model.fit_predict(
        X_scaled
    )

    result = working.copy()

    result["Segment"] = labels

    return result, model, scaler


# ============================================================
# CUSTOMER VALUE
# ============================================================

def customer_value_analysis(df):
    """Calculate customer-level value indicators."""

    features = detect_features(df)

    customer_col = features[
        "customer_id_first"
    ]

    sales_col = features[
        "sales_first"
    ]

    if not customer_col:
        raise ValueError(
            "Customer ID column was not detected."
        )

    if not sales_col:
        raise ValueError(
            "Sales / revenue / amount column was not detected."
        )

    work = df.copy()

    work["_sales_value"] = convert_numeric(
        work[sales_col]
    )

    customer = (
        work.groupby(customer_col)
        .agg(
            Total_Value=(
                "_sales_value",
                "sum",
            ),
            Average_Value=(
                "_sales_value",
                "mean",
            ),
            Transactions=(
                "_sales_value",
                "count",
            ),
        )
        .reset_index()
    )

    customer = customer[
        customer["Total_Value"].notna()
    ]

    if customer.empty:
        raise ValueError(
            "No usable customer value data found."
        )

    # Relative value score
    customer["Value_Score"] = (
        customer["Total_Value"]
        / max(
            customer["Total_Value"].max(),
            1,
        )
        * 100
    ).round(2)

    customer["Value_Segment"] = pd.cut(
        customer["Value_Score"],
        bins=[
            -0.01,
            33,
            66,
            101,
        ],
        labels=[
            "Low Value",
            "Medium Value",
            "High Value",
        ],
    )

    return customer


# ============================================================
# SALES ANALYTICS
# ============================================================

def sales_analysis(df):
    """Sales analysis."""

    features = detect_features(df)

    sales_col = features[
        "sales_first"
    ]

    date_col = features[
        "date_first"
    ]

    if not sales_col:
        raise ValueError(
            "Sales/revenue/amount column not detected."
        )

    work = df.copy()

    work["_sales"] = convert_numeric(
        work[sales_col]
    )

    total_sales = work["_sales"].sum()
    average_sales = work["_sales"].mean()

    if date_col:

        work["_date"] = pd.to_datetime(
            work[date_col],
            errors="coerce",
        )

        monthly = (
            work.dropna(
                subset=["_date"]
            )
            .set_index("_date")["_sales"]
            .resample("ME")
            .sum()
            .reset_index()
        )

        monthly.columns = [
            "Date",
            "Sales",
        ]

    else:
        monthly = pd.DataFrame()

    return {
        "work": work,
        "total_sales": total_sales,
        "average_sales": average_sales,
        "monthly": monthly,
        "sales_column": sales_col,
        "date_column": date_col,
    }


# ============================================================
# DEMAND FORECAST
# ============================================================

def demand_forecast(df, periods=6):
    """Demand forecasting using Prophet when possible."""

    features = detect_features(df)

    date_col = features[
        "date_first"
    ]

    sales_col = features[
        "sales_first"
    ]

    if not date_col:
        raise ValueError(
            "Date column was not detected."
        )

    if not sales_col:
        raise ValueError(
            "Sales/revenue column was not detected."
        )

    work = df.copy()

    work["ds"] = pd.to_datetime(
        work[date_col],
        errors="coerce",
    )

    work["y"] = convert_numeric(
        work[sales_col]
    )

    work = work.dropna(
        subset=["ds", "y"]
    )

    if len(work) < 10:
        raise ValueError(
            "At least 10 valid date/sales observations are recommended."
        )

    monthly = (
        work.set_index("ds")["y"]
        .resample("ME")
        .sum()
        .reset_index()
    )

    monthly.columns = [
        "ds",
        "y",
    ]

    if len(monthly) < 4:
        raise ValueError(
            "At least 4 time periods are recommended for forecasting."
        )

    if PROPHET_AVAILABLE and len(monthly) >= 6:

        model = Prophet(
            yearly_seasonality=(
                len(monthly) >= 12
            ),
            weekly_seasonality=False,
            daily_seasonality=False,
        )

        model.fit(monthly)

        future = model.make_future_dataframe(
            periods=periods,
            freq="ME",
        )

        forecast = model.predict(
            future
        )

        forecast_view = forecast[
            [
                "ds",
                "yhat",
                "yhat_lower",
                "yhat_upper",
            ]
        ].copy()

        forecast_view = forecast_view.merge(
            monthly,
            on="ds",
            how="left",
        )

        return {
            "historical": monthly,
            "forecast": forecast_view,
            "method": "Prophet",
            "model": model,
        }

    # Fallback: linear trend
    monthly = monthly.copy()

    monthly["t"] = np.arange(
        len(monthly)
    )

    coefficients = np.polyfit(
        monthly["t"],
        monthly["y"],
        1,
    )

    future_t = np.arange(
        len(monthly),
        len(monthly) + periods,
    )

    predicted = np.polyval(
        coefficients,
        future_t,
    )

    future_dates = pd.date_range(
        start=monthly["ds"].max()
        + pd.offsets.MonthEnd(1),
        periods=periods,
        freq="ME",
    )

    future_df = pd.DataFrame(
        {
            "ds": future_dates,
            "yhat": np.maximum(
                predicted,
                0,
            ),
        }
    )

    future_df["yhat_lower"] = (
        future_df["yhat"] * 0.85
    )

    future_df["yhat_upper"] = (
        future_df["yhat"] * 1.15
    )

    future_df["y"] = np.nan

    forecast = pd.concat(
        [
            monthly[
                [
                    "ds",
                    "y",
                ]
            ],
            future_df[
                [
                    "ds",
                    "yhat",
                    "yhat_lower",
                    "yhat_upper",
                    "y",
                ]
            ],
        ],
        ignore_index=True,
    )

    return {
        "historical": monthly[
            [
                "ds",
                "y",
            ]
        ],
        "forecast": forecast,
        "method": "Linear Trend Baseline",
        "model": None,
    }


# ============================================================
# RECOMMENDATION ENGINE
# ============================================================

def product_recommendation(
    df,
    customer_id,
    top_n=5,
):
    """Customer-product collaborative recommendation."""

    features = detect_features(df)

    customer_col = features[
        "customer_id_first"
    ]

    product_col = features[
        "product_first"
    ]

    if not customer_col or not product_col:
        raise ValueError(
            "Customer ID and Product columns are required."
        )

    work = df[
        [
            customer_col,
            product_col,
        ]
    ].dropna()

    if work.empty:
        raise ValueError(
            "No usable customer-product data found."
        )

    matrix = pd.crosstab(
        work[customer_col],
        work[product_col],
    )

    if customer_id not in matrix.index:
        popular = (
            work[product_col]
            .value_counts()
            .head(top_n)
            .reset_index()
        )

        popular.columns = [
            "Product",
            "Score",
        ]

        return popular, "Popular Product Fallback"

    target_vector = matrix.loc[
        customer_id
    ].values.reshape(1, -1)

    similarities = cosine_similarity(
        target_vector,
        matrix.values,
    )[0]

    similarity_series = pd.Series(
        similarities,
        index=matrix.index,
    )

    similarity_series = (
        similarity_series.drop(
            index=customer_id,
            errors="ignore",
        )
        .sort_values(
            ascending=False
        )
        .head(10)
    )

    purchased = set(
        matrix.loc[
            customer_id
        ][
            matrix.loc[
                customer_id
            ]
            > 0
        ].index
    )

    scores = {}

    for similar_customer, similarity in (
        similarity_series.items()
    ):

        products = matrix.loc[
            similar_customer
        ]

        for product, value in products.items():

            if product in purchased:
                continue

            if value > 0:
                scores[product] = (
                    scores.get(product, 0)
                    + similarity * value
                )

    if not scores:

        popular = (
            work[
                ~work[product_col].isin(
                    purchased
                )
            ][product_col]
            .value_counts()
            .head(top_n)
            .reset_index()
        )

        popular.columns = [
            "Product",
            "Score",
        ]

        return popular, "Popular Product Fallback"

    recommendation = (
        pd.DataFrame(
            list(scores.items()),
            columns=[
                "Product",
                "Score",
            ],
        )
        .sort_values(
            "Score",
            ascending=False,
        )
        .head(top_n)
        .reset_index(drop=True)
    )

    return recommendation, "Collaborative Filtering"


# ============================================================
# RETENTION / PRESCRIPTIVE ANALYTICS
# ============================================================

def retention_action(probability):
    """Convert churn probability into business action."""

    if probability >= 0.80:
        return (
            "Critical Risk",
            "Immediate retention campaign, personalized offer, "
            "direct customer contact and service recovery."
        )

    if probability >= 0.60:
        return (
            "High Risk",
            "Send targeted discount/loyalty offer and monitor "
            "customer engagement closely."
        )

    if probability >= 0.30:
        return (
            "Medium Risk",
            "Use personalized communication and engagement campaign."
        )

    return (
        "Low Risk",
        "Maintain regular engagement and loyalty activities."
    )


def add_retention_actions(df):
    result = df.copy()

    actions = result[
        "Churn Probability"
    ].apply(retention_action)

    result[
        "Risk Category"
    ] = actions.apply(
        lambda x: x[0]
    )

    result[
        "Recommended Action"
    ] = actions.apply(
        lambda x: x[1]
    )

    return result


# ============================================================
# SHAP EXPLAINABILITY
# ============================================================

def run_shap_analysis(
    model_info,
    max_rows=250,
):
    """Run robust SHAP analysis."""

    if not SHAP_AVAILABLE:
        raise RuntimeError(
            "SHAP is not installed."
        )

    model = model_info[
        "model"
    ]

    X_raw = model_info[
        "X_test_raw"
    ].copy()

    X_raw = X_raw.head(
        max_rows
    )

    X_imputed = model_info[
        "imputer"
    ].transform(X_raw)

    model_name = st.session_state.get(
        "best_model_name",
        "",
    )

    if model_name == "Logistic Regression":
        X_model = model_info[
            "scaler"
        ].transform(X_imputed)
    else:
        X_model = X_imputed

    feature_names = model_info[
        "features"
    ]

    # Tree-based model
    if model_name in [
        "Decision Tree",
        "Random Forest",
        "XGBoost",
    ]:

        explainer = shap.TreeExplainer(
            model
        )

        explanation = explainer(
            X_model
        )

    else:

        explainer = shap.Explainer(
            model,
            X_model,
        )

        explanation = explainer(
            X_model
        )

    values = explanation.values

    # Binary classification sometimes produces
    # (rows, features, classes)
    if values.ndim == 3:
        values = values[:, :, 1]

    mean_abs = np.abs(
        values
    ).mean(axis=0)

    shap_df = pd.DataFrame(
        {
            "Feature": feature_names,
            "Mean |SHAP|": mean_abs,
        }
    ).sort_values(
        "Mean |SHAP|",
        ascending=False,
    )

    return {
        "explanation": explanation,
        "shap_values": values,
        "feature_names": feature_names,
        "importance": shap_df,
        "X": X_model,
    }


# ============================================================
# REPORT GENERATION
# ============================================================

def create_excel_report():
    """Create a polished multi-sheet Excel business report."""
    output = io.BytesIO()
    df = _get_active_df() if "_get_active_df" in globals() else st.session_state.get("uploaded_df")
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        if df is not None:
            profile = dataset_profile(df)
            overview = pd.DataFrame([
                ["Active Dataset", st.session_state.get("active_dataset_name", st.session_state.get("filename", "Dataset"))],
                ["Rows", profile["rows"]], ["Columns", profile["columns"]],
                ["Missing Cells", profile["missing_total"]], ["Duplicates", profile["duplicates"]],
                ["Quality Score", profile["quality_score"]], ["Dataset Type", detect_dataset_type(df)],
            ], columns=["Metric", "Value"])
            overview.to_excel(writer, sheet_name="Executive Summary", index=False)
            df.head(5000).to_excel(writer, sheet_name="Dataset Sample", index=False)
            pd.DataFrame({"Column": df.columns, "Data Type": [str(x) for x in df.dtypes]}).to_excel(writer, sheet_name="Data Dictionary", index=False)
            miss = df.isna().sum().reset_index(); miss.columns=["Column","Missing Values"]; miss["Missing %"]=(miss["Missing Values"]/max(len(df),1)*100).round(2)
            miss.sort_values("Missing Values", ascending=False).to_excel(writer, sheet_name="Missing Values", index=False)

        if st.session_state.get("preprocessing_report"):
            prep = st.session_state["preprocessing_report"]
            pd.DataFrame(prep.get("audit_log", prep.get("audit", []))).to_excel(writer, sheet_name="Preprocessing Audit", index=False)
            pd.DataFrame(prep.get("column_mapping", [])).to_excel(writer, sheet_name="Column Mapping", index=False)
            qa = prep.get("quality_assessment", {})
            issues = qa.get("issues", [])
            suggestions = qa.get("suggestions", [])
            qa_rows = [{"Issue": issue, "Suggestion": suggestions[i] if i < len(suggestions) else ""} for i, issue in enumerate(issues)]
            pd.DataFrame(qa_rows).to_excel(writer, sheet_name="Quality Assessment", index=False)

        if st.session_state.get("model_results"):
            st.session_state["model_results"]["results_df"].to_excel(writer, sheet_name="Model Comparison", index=False)
        if st.session_state.get("churn_predictions") is not None:
            st.session_state["churn_predictions"].head(5000).to_excel(writer, sheet_name="Churn Results", index=False)
        if st.session_state.get("segmentation_result") is not None:
            st.session_state["segmentation_result"].head(5000).to_excel(writer, sheet_name="Segmentation", index=False)
        if st.session_state.get("customer_value_result") is not None:
            st.session_state["customer_value_result"].head(5000).to_excel(writer, sheet_name="Customer Value", index=False)
        if st.session_state.get("forecast_result"):
            st.session_state["forecast_result"]["forecast"].to_excel(writer, sheet_name="Demand Forecast", index=False)
        if st.session_state.get("recommendation_result") is not None:
            st.session_state["recommendation_result"].to_excel(writer, sheet_name="Recommendations", index=False)

        # Basic formatting
        try:
            wb = writer.book
            for ws in wb.worksheets:
                ws.freeze_panes = "A2"
                ws.auto_filter.ref = ws.dimensions
                for cell in ws[1]:
                    cell.font = cell.font.copy(bold=True)
                for col_cells in ws.columns:
                    max_len = min(max(len(str(c.value or "")) for c in col_cells) + 2, 40)
                    ws.column_dimensions[col_cells[0].column_letter].width = max_len
        except Exception:
            pass
    output.seek(0)
    return output


def create_pdf_report():
    """Create a concise business-ready PDF report."""
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError("reportlab is not installed.")
    output = io.BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=35, leftMargin=35, topMargin=35, bottomMargin=35)
    styles = getSampleStyleSheet()
    story = [Paragraph("AI-Driven Customer Intelligence & Predictive Retail Analytics", styles["Title"]), Spacer(1, 10)]
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["Normal"]))
    story.append(Spacer(1, 12))

    df = _get_active_df() if "_get_active_df" in globals() else st.session_state.get("uploaded_df")
    if df is not None:
        profile = dataset_profile(df)
        story.append(Paragraph("1. Executive Summary", styles["Heading2"]))
        data = [["Metric", "Value"], ["Rows", f"{profile['rows']:,}"], ["Columns", str(profile['columns'])], ["Missing Cells", f"{profile['missing_total']:,}"], ["Duplicates", f"{profile['duplicates']:,}"], ["Quality Score", f"{profile['quality_score']}/100"], ["Dataset Type", detect_dataset_type(df)]]
        table = Table(data, colWidths=[190, 260])
        table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.grey), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ("PADDING", (0,0), (-1,-1), 6)]))
        story.append(table); story.append(Spacer(1, 12))

        features = detect_features(df)
        story.append(Paragraph("2. Detected Capabilities", styles["Heading2"]))
        for name, ready in module_availability(df).items():
            story.append(Paragraph(f"{'Ready' if ready else 'Unavailable'} — {name}", styles["Normal"]))
        story.append(Spacer(1, 10))

    if st.session_state.get("model_results"):
        story.append(Paragraph("3. Churn Model Comparison", styles["Heading2"]))
        res = st.session_state["model_results"]["results_df"].head(10)
        rows = [list(res.columns)] + [[str(v)[:30] for v in row] for row in res.itertuples(index=False, name=None)]
        table = Table(rows, repeatRows=1)
        table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.grey), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.4, colors.grey), ("FONTSIZE", (0,0), (-1,-1), 7), ("PADDING", (0,0), (-1,-1), 4)]))
        story.append(table); story.append(Spacer(1, 10))

    if st.session_state.get("churn_predictions") is not None:
        pred = st.session_state["churn_predictions"]
        high = int((pred["Churn Risk"].astype(str) == "High").sum())
        story.append(Paragraph("4. Churn Risk Snapshot", styles["Heading2"]))
        story.append(Paragraph(f"High-risk records: {high:,}. Average predicted churn probability: {pred['Churn Probability'].mean()*100:.1f}%.", styles["Normal"]))
        story.append(Spacer(1, 8))

    if st.session_state.get("segmentation_result") is not None:
        seg = st.session_state["segmentation_result"]
        counts = seg["Segment"].value_counts().sort_index()
        story.append(Paragraph("5. Customer Segmentation", styles["Heading2"]))
        story.append(Paragraph(", ".join(f"Segment {k}: {v:,} customers" for k,v in counts.items()), styles["Normal"]))
        story.append(Spacer(1, 8))

    if st.session_state.get("customer_value_result") is not None:
        val = st.session_state["customer_value_result"]
        story.append(Paragraph("6. Customer Value", styles["Heading2"]))
        story.append(Paragraph(f"Total customer value: {val['Total_Value'].sum():,.2f}. Average customer value: {val['Total_Value'].mean():,.2f}.", styles["Normal"]))
        story.append(Spacer(1, 8))

    if st.session_state.get("forecast_result"):
        fc = st.session_state["forecast_result"]["forecast"]
        future = fc.tail(6)
        story.append(Paragraph("7. Demand Forecast", styles["Heading2"]))
        story.append(Paragraph(f"Method: {st.session_state['forecast_result']['method']}. Next six available forecast periods: {future['yhat'].sum():,.2f} predicted units/value in total.", styles["Normal"]))
        story.append(Spacer(1, 8))

    if st.session_state.get("recommendation_result") is not None:
        rec = st.session_state["recommendation_result"]
        story.append(Paragraph("8. Product Recommendations", styles["Heading2"]))
        story.append(Paragraph(f"Latest recommendation run generated {len(rec):,} item(s) for the selected customer.", styles["Normal"]))
        story.append(Spacer(1, 8))

    story.append(Paragraph("This report is generated from the current Streamlit session. Model metrics describe the current evaluation data and should not be interpreted as guaranteed future performance.", styles["Normal"]))
    document.build(story)
    output.seek(0)
    return output


# ============================================================
# BUSINESS ASSISTANT
# ============================================================

def business_assistant(question):
    """Dataset-aware rule-based assistant with transparent business calculations."""
    df = _apply_global_filters(_raw_active_df()) if "_apply_global_filters" in globals() else st.session_state.get("uploaded_df")
    if df is None or df.empty:
        return "Please upload and activate a dataset first."

    profile = dataset_profile(df)
    features = detect_features(df)
    dataset_type = detect_dataset_type(df)
    q = str(question).strip().lower()

    if any(x in q for x in ["missing", "null", "quality", "duplicate", "data health"]):
        qa = st.session_state.get("preprocessing_report", {}).get("quality_assessment", {})
        extra = ""
        if qa.get("suggestions"):
            extra = "\n\n**Suggested next steps:**\n" + "\n".join(f"- {x}" for x in dict.fromkeys(qa["suggestions"][:4]))
        return f"The selected data contains **{profile['missing_total']:,} missing cells** and **{profile['duplicates']:,} duplicate rows**. Data quality score: **{profile['quality_score']}/100 ({profile['quality_label']})**.{extra}"

    if any(x in q for x in ["row", "column", "dimension", "how big", "dataset type"]):
        return f"The active dataset contains **{profile['rows']:,} rows** and **{profile['columns']} columns**. Detected type: **{dataset_type}**. Numeric fields: **{len(profile['numeric_columns'])}**; categorical fields: **{len(profile['categorical_columns'])}**."

    if any(x in q for x in ["total sales", "total revenue", "revenue", "sales"]):
        if features.get("sales_first"):
            series = convert_numeric(df[features["sales_first"]]).dropna()
            return f"The detected sales/revenue field is **{features['sales_first']}**. Total recorded value is **{series.sum():,.2f}** across **{len(series):,}** usable records, with an average of **{series.mean():,.2f}**."
        return "I could not detect a usable sales/revenue/amount field in this dataset."

    if any(x in q for x in ["high risk", "at risk", "churn risk", "churn"]):
        pred = st.session_state.get("churn_predictions")
        if pred is not None and "Churn Risk" in pred.columns:
            high = int((pred["Churn Risk"].astype(str) == "High").sum())
            medium = int((pred["Churn Risk"].astype(str) == "Medium").sum())
            avg = float(pred["Churn Probability"].mean() * 100) if "Churn Probability" in pred else np.nan
            return f"Current churn predictions show **{high:,} high-risk** and **{medium:,} medium-risk** records. Average predicted churn probability is **{avg:.1f}%**. Review high-risk customers for targeted retention actions."
        if features.get("churn_first"):
            target = prepare_churn_target(df, features["churn_first"])
            if target is not None and target.notna().sum():
                return f"The observed churn rate in the selected data is approximately **{target.mean()*100:.1f}%**. For individual risk probabilities, run the Churn Prediction module."
        return "Churn analysis has not been generated yet, or no valid churn target was detected."

    if any(x in q for x in ["model", "accuracy", "f1", "roc auc", "best model"]):
        result = st.session_state.get("model_results")
        if result:
            table = result["results_df"].dropna(subset=["F1 Score"]).copy()
            best = result["best_model_name"]
            if not table.empty:
                row = table[table["Model"] == best].iloc[0]
                return f"The current model-selection result is **{best}**. Its test-set F1 Score is **{row['F1 Score']:.3f}** and ROC-AUC is **{row['ROC-AUC']:.3f}**. These are evaluation measurements on the current train/test split, not a guarantee of future performance."
        return "No churn model has been trained in this session yet."

    if any(x in q for x in ["segment", "segmentation", "customer group", "largest group"]):
        result = st.session_state.get("segmentation_result")
        if result is not None and "Segment" in result.columns:
            counts = result["Segment"].value_counts().sort_values(ascending=False)
            if not counts.empty:
                parts = ", ".join(f"Segment {idx}: {count:,}" for idx, count in counts.items())
                return f"The current segmentation contains {len(counts)} groups. Distribution: **{parts}**."
        return "Customer segmentation has not been run yet."

    if any(x in q for x in ["top product", "best product", "product sales"]):
        sales_col = features.get("sales_first")
        product_col = features.get("product_first") or features.get("category_first")
        if sales_col and product_col:
            temp = df[[product_col, sales_col]].copy()
            temp[sales_col] = convert_numeric(temp[sales_col])
            top = temp.groupby(product_col, dropna=False)[sales_col].sum().sort_values(ascending=False).head(5)
            if not top.empty:
                return "Top items by recorded sales are:\n" + "\n".join(f"- **{idx}**: {val:,.2f}" for idx, val in top.items())
        return "I could not identify both a product/category field and a sales field."

    if any(x in q for x in ["forecast", "future", "next month"]):
        result = st.session_state.get("forecast_result")
        if result:
            fc = result["forecast"].copy()
            future = fc.tail(6)
            return f"A forecast is available using **{result['method']}**. The next available forecast rows have a combined predicted demand of approximately **{future['yhat'].sum():,.2f}**."
        return "Demand forecasting requires a usable date and sales field. Open the Demand Forecast module to generate it."

    if any(x in q for x in ["recommend", "recommendation"]):
        rec = st.session_state.get("recommendation_result")
        if rec is not None and not rec.empty:
            return f"The latest recommendation run contains **{len(rec):,} recommended item(s)** for customer **{st.session_state.get('recommendation_customer', 'selected customer')}**."
        return "No recommendation result is available yet. Open Recommendations and select a customer."

    if any(x in q for x in ["retention", "what should i do", "action"]):
        pred = st.session_state.get("churn_predictions")
        if pred is not None:
            high = int((pred["Churn Risk"].astype(str) == "High").sum())
            return f"For the current analysis, prioritize the **{high:,} high-risk record(s)** for retention review. Use the customer-level risk explorer to inspect the available fields before taking action."
        return "Run Churn Prediction first to obtain customer-level risk information."

    if any(x in q for x in ["help", "what can you do"]):
        return "I can answer questions about **data quality, dataset size, sales/revenue, churn, model performance, segmentation, top products, forecasts, recommendations and retention actions**."

    return "I can help with dataset quality, sales, churn, segmentation, models, forecasting, recommendations and retention. Try: **What is my total revenue?**, **How many high-risk customers are there?**, or **Which segment is largest?**"


# ============================================================

# ============================================================
# NAVIGATION HELPERS
# ============================================================

def request_navigation(destination):
    """Navigate reliably from Home cards to a top-level or nested module."""
    data_pages = ["📁 Upload Dataset", "🧹 Data Preprocessing", "🔍 Dataset Explorer"]
    intelligence_pages = [
        "📊 Executive Dashboard", "👥 Customer Segmentation", "⚠️ Churn Prediction",
        "💎 Customer Value", "📈 Sales Analytics", "🔮 Demand Forecast",
        "🛒 Recommendations", "📈 Visual Analytics",
    ]
    if destination in data_pages:
        st.session_state["data_view"] = destination
        st.session_state["navigation_request"] = "📂 Data Center"
    elif destination in intelligence_pages:
        st.session_state["intelligence_view"] = destination
        st.session_state["navigation_request"] = "📊 AI Intelligence"
    else:
        st.session_state["navigation_request"] = destination


# Apply button-driven navigation before the radio widget is instantiated.
_pending_navigation = st.session_state.get("navigation_request")
if _pending_navigation in PAGE_OPTIONS:
    st.session_state["main_navigation"] = _pending_navigation
    st.session_state["navigation_request"] = None


# ============================================================
# SIDEBAR — SIMPLIFIED NAVIGATION
# ============================================================

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
          <div class="sidebar-brand-mark">R</div>
          <div>
            <div class="sidebar-brand-title">Retail Intelligence</div>
            <div class="sidebar-brand-sub">CUSTOMER & BUSINESS ANALYTICS</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    language_switch()
    accounts.restore_datasets(store_dataset, st.session_state.setdefault("dataset_library", {}))
    accounts.render_account_sidebar(store_dataset, activate_dataset, remove_dataset)
    st.divider()
    st.caption("WORKSPACE NAVIGATION")

    main_section = st.radio(
        "Navigation",
        PAGE_OPTIONS,
        key="main_navigation",
        format_func=L,
    )

    page = main_section

    if main_section == "📂 Data Center":
        data_view = st.selectbox(
            "Data Center",
            [
                "📁 Upload Dataset",
                "🧹 Data Preprocessing",
                "🔍 Dataset Explorer",
            ],
            key="data_view",
            format_func=L,
        )
        page = {
            "📁 Upload Dataset": "📁 Upload Dataset",
            "🧹 Data Preprocessing": "🧹 Data Preprocessing",
            "🔍 Dataset Explorer": "🔍 Analyze Dataset",
        }[data_view]

    elif main_section == "📊 AI Intelligence":
        intelligence_view = st.selectbox(
            "Intelligence Modules",
            [
                "📊 Executive Dashboard",
                "👥 Customer Segmentation",
                "⚠️ Churn Prediction",
                "💎 Customer Value",
                "📈 Sales Analytics",
                "🔮 Demand Forecast",
                "🛒 Recommendations",
                "📈 Visual Analytics",
            ],
            key="intelligence_view",
            format_func=L,
        )
        page = intelligence_view

    st.divider()

    library = st.session_state.get("dataset_library", {})
    if library:
        st.markdown(
            f"<div class='sidebar-dataset'><b>● Workspace connected</b><br><span style='color:#475569;font-size:.82rem'>{len(library)} dataset(s) available</span></div>",
            unsafe_allow_html=True,
        )
        names = st.session_state.get("dataset_order", list(library.keys()))
        current = st.session_state.get("active_dataset_name")
        if current not in names:
            current = names[0]
        selected_active = st.selectbox(
            "Active Dataset",
            names,
            index=names.index(current),
            key="active_dataset_selector",
        )
        if selected_active != st.session_state.get("active_dataset_name"):
            activate_dataset(selected_active)
            st.rerun()
        active = st.session_state.get("uploaded_df")
        if active is not None:
            display_filename = str(st.session_state.filename or selected_active).strip()
            if display_filename.lower().startswith(("false ", "true ")):
                display_filename = display_filename.split(" ", 1)[1].strip()
            st.caption(f"**{display_filename}**")
            st.caption(f"{len(active):,} rows · {len(active.columns)} columns")
            st.caption(f"Data type: {detect_dataset_type(active)}")
            if st.session_state.preprocessing_applied:
                st.caption("✓ Cleaned version active")
    else:
        st.markdown(
            "<div class='sidebar-dataset'><b>○ No active dataset</b><br><span style='color:#64748b;font-size:.82rem'>Upload a file to unlock data insights and analytics.</span></div>",
            unsafe_allow_html=True,
        )
    render_sidebar_extras(bool(st.session_state.get("dataset_library")), request_navigation, store_dataset)
    render_undo(activate_dataset)
    st.divider()
    st.caption("APPEARANCE")
    st.selectbox("Theme", ["Light", "Dark"], key="theme_mode", label_visibility="collapsed", help="Switch the interface between light and dark appearance.")
    render_welcome_link()
    render_feedback_button(page)
    render_sidebar_credit()


maybe_show_welcome(store_dataset, request_navigation)
if os.environ.get("RI_BANNER"):
    st.info(os.environ["RI_BANNER"])   # e.g. "Demo site - data may be reset"

# Apply selected theme after sidebar controls have been created.
if st.session_state.get("theme_mode", "Light") == "Dark":
    st.markdown("""
    <style>
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] { background:#0b1220 !important; }
    .main .block-container { color:#e5edf8 !important; }
    h1,h2,h3,h4,h5,h6,[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li,
    [data-testid="stCaptionContainer"], [data-testid="stText"] { color:#dce7f6 !important; }
    [data-testid="stCaptionContainer"] { color:#9fb1c9 !important; }
    [data-testid="stSidebar"] { background:linear-gradient(180deg,#070e1b,#111f36) !important; }
    [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stExpander"], [data-testid="stMetric"],
    .feature-card,.metric-card,.workspace-card { background:#131f33 !important; border-color:#293a55 !important; color:#e5edf8 !important; }
    .feature-card h4,.workspace-card h4,[data-testid="stMetricValue"] { color:#f2f6fc !important; }
    .feature-card p,.workspace-card p,[data-testid="stMetricLabel"] { color:#a9bad0 !important; }
    [data-baseweb="select"] > div,[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,
    [data-testid="stTextArea"] textarea { background:#17263d !important; color:#f1f5f9 !important; border-color:#3a4d69 !important; }
    [data-testid="stDataFrame"] { border-color:#2b3b54 !important; }
    [data-testid="stTabs"] button { color:#bac9dc !important; }
    [data-testid="stTabs"] button[aria-selected="true"] { color:#93c5fd !important; }
    hr { border-color:#293a55 !important; }
    .stButton > button,.stDownloadButton > button { background:#17263d !important; color:#e5edf8 !important; border-color:#3a4d69 !important; }
    .stButton > button[kind="primary"],.stButton > button[data-testid="baseButton-primary"] { background:linear-gradient(105deg,#2563eb,#0e8b9b) !important; color:#fff !important; border:0 !important; }
    .hero-panel { box-shadow:0 18px 45px rgba(0,0,0,.28) !important; }
    </style>
    """, unsafe_allow_html=True)


# ============================================================
# FINAL ACCESSIBLE PREMIUM UI OVERRIDES
# These rules intentionally load after all legacy styles and
# after the Light/Dark switch, so every page has readable text.
# ============================================================

_RI_DARK = st.session_state.get("theme_mode", "Light") == "Dark"

if _RI_DARK:
    _RI_FINAL_CSS = r"""
    <style>
    :root {
      color-scheme: dark;
      --ri-bg:#0b1220; --ri-panel:#111c2e; --ri-panel-alt:#15243a;
      --ri-text:#f1f5fb; --ri-body:#d6e1ef; --ri-muted:#afbed2;
      --ri-line:#2c405d; --ri-blue:#8bb8ff; --ri-shadow:0 8px 26px rgba(0,0,0,.22);
    }
    .stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"],
    [data-testid="stMainBlockContainer"],[data-testid="stHeader"] {
      background:var(--ri-bg) !important; color:var(--ri-body) !important;
    }
    .main .block-container { max-width:1580px !important; padding:1.35rem 2rem 3rem !important; color:var(--ri-body) !important; }
    h1,h2,h3,h4,h5,h6,[data-testid="stHeading"] * { color:var(--ri-text) !important; }
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] blockquote,
    [data-testid="stText"], [data-testid="stCaptionContainer"],
    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *,
    [data-testid="stMarkdownContainer"] span:not(.hero-kicker),
    label, legend { color:var(--ri-body) !important; }
    [data-testid="stCaptionContainer"],.small-muted { color:var(--ri-muted) !important; }
    [data-testid="stMarkdownContainer"] strong { color:var(--ri-text) !important; }
    [data-testid="stMetric"],[data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stExpander"],[data-testid="stForm"],[data-testid="stPopover"],
    [data-testid="stContainer"],.feature-card,.metric-card,.workspace-card {
      background:var(--ri-panel) !important; border-color:var(--ri-line) !important;
      color:var(--ri-body) !important; box-shadow:var(--ri-shadow) !important;
    }
    [data-testid="stMetricLabel"] { color:var(--ri-muted) !important; }
    [data-testid="stMetricValue"] { color:var(--ri-text) !important; }
    [data-testid="stMetricDelta"] { color:#62dfb5 !important; }
    .feature-card h4,.workspace-card h4 { color:var(--ri-text) !important; }
    .feature-card p,.workspace-card p { color:var(--ri-muted) !important; }
    .page-header { background:linear-gradient(110deg,#14243a,#172f50) !important; border-color:#365274 !important; }
    .page-header h1,.page-header p { color:var(--ri-text) !important; }
    .page-header .page-eyebrow,.section-kicker { color:#9bc2ff !important; }
    [data-baseweb="select"] > div,
    [data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,
    [data-testid="stTextArea"] textarea,[data-testid="stDateInput"] input,
    [data-testid="stTimeInput"] input,[data-testid="stFileUploader"] section {
      background:var(--ri-panel-alt) !important; color:var(--ri-text) !important;
      border-color:#405775 !important; -webkit-text-fill-color:var(--ri-text) !important;
    }
    [data-baseweb="select"] *,[data-baseweb="popover"] *,
    [role="listbox"],[role="option"],[data-baseweb="menu"] * {
      color:#17243a !important;
    }
    [data-baseweb="popover"],[role="listbox"],[data-baseweb="menu"] {
      background:#f8fbff !important; border:1px solid #cbd8e8 !important;
    }
    input::placeholder,textarea::placeholder { color:#9aacc4 !important; opacity:1 !important; }
    [data-testid="stTabs"] [role="tablist"] { border-bottom:1px solid var(--ri-line) !important; }
    [data-testid="stTabs"] button { color:#c0cde0 !important; }
    [data-testid="stTabs"] button[aria-selected="true"] {
      color:#a9caff !important; border-bottom:3px solid #60a5fa !important;
    }
    [data-testid="stRadio"] label,[data-testid="stCheckbox"] label,
    [data-testid="stToggle"] label { color:var(--ri-body) !important; }
    [data-testid="stDataFrame"],[data-testid="stTable"] {
      background:var(--ri-panel) !important; border:1px solid var(--ri-line) !important;
      border-radius:13px !important;
    }
    .stButton > button,.stDownloadButton > button,
    [data-testid="stFormSubmitButton"] button {
      background:#1a2c45 !important; color:#f1f5fb !important;
      border:1px solid #405775 !important; border-radius:10px !important;
    }
    .stButton > button *, .stDownloadButton > button * { color:inherit !important; }
    .stButton > button[kind="primary"],
    .stButton > button[data-testid="baseButton-primary"],
    [data-testid="stFormSubmitButton"] button[kind="primary"] {
      background:linear-gradient(105deg,#2563eb,#087f98) !important;
      color:#fff !important; border:0 !important;
    }
    .stButton > button[kind="primary"] * { color:#fff !important; }
    [data-testid="stAlert"] { color:var(--ri-body) !important; }
    [data-testid="stAlert"] p { color:inherit !important; }
    hr { border-color:var(--ri-line) !important; }
    [data-testid="stSidebar"] {
      background:linear-gradient(180deg,#080f1d 0%,#111f35 100%) !important;
      border-right:1px solid #293d58 !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {
      color:#dce7f5 !important;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#aebfd4 !important; }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
      background:#f8fbff !important; color:#17243a !important;
    }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] * {
      color:#17243a !important;
    }
    .sidebar-dataset { background:#172d49 !important; border-color:#3c5b80 !important; }
    .sidebar-dataset b,.sidebar-dataset span { color:#eaf2ff !important; }
    .hero-panel { box-shadow:0 20px 48px rgba(0,0,0,.34) !important; }
    .hero-panel h1,.hero-panel h2,.hero-panel p,.hero-kicker,.hero-footnote { color:#fff !important; }
    .info-box { background:#142b49 !important; border-color:#355b89 !important; color:#e6f0ff !important; }
    .success-box { background:#12372f !important; border-color:#27695b !important; color:#d7fff2 !important; }
    .warning-box { background:#3b2c16 !important; border-color:#80602a !important; color:#fff2cf !important; }
    </style>
    """
else:
    _RI_FINAL_CSS = r"""
    <style>
    :root {
      color-scheme:light;
      --ri-bg:#f4f7fc; --ri-panel:#ffffff; --ri-panel-alt:#f8fbff;
      --ri-text:#14243b; --ri-body:#34465f; --ri-muted:#5b6d84;
      --ri-line:#dce5f0; --ri-blue:#2457d6; --ri-shadow:0 7px 22px rgba(22,45,78,.055);
    }
    .stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"],
    [data-testid="stMainBlockContainer"] {
      background:radial-gradient(circle at 92% 0%,rgba(37,99,235,.055),transparent 27rem),var(--ri-bg) !important;
      color:var(--ri-body) !important;
    }
    [data-testid="stHeader"] { background:rgba(244,247,252,.92) !important; }
    .main .block-container { max-width:1580px !important; padding:1.35rem 2rem 3rem !important; color:var(--ri-body) !important; }
    h1,h2,h3,h4,h5,h6,[data-testid="stHeading"] * { color:var(--ri-text) !important; }
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] blockquote,
    [data-testid="stText"],[data-testid="stCaptionContainer"],
    [data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] *,
    label,legend { color:var(--ri-body) !important; }
    [data-testid="stCaptionContainer"],.small-muted { color:var(--ri-muted) !important; }
    [data-testid="stMarkdownContainer"] strong { color:var(--ri-text) !important; }
    [data-testid="stMetric"],[data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stExpander"],[data-testid="stForm"],[data-testid="stPopover"],
    .feature-card,.metric-card,.workspace-card {
      background:var(--ri-panel) !important; border-color:var(--ri-line) !important;
      color:var(--ri-body) !important; box-shadow:var(--ri-shadow) !important;
    }
    [data-testid="stMetricLabel"] { color:#52647c !important; }
    [data-testid="stMetricValue"] { color:#142f54 !important; }
    [data-testid="stMetricDelta"] { color:#087f66 !important; }
    .feature-card h4,.workspace-card h4 { color:var(--ri-text) !important; }
    .feature-card p,.workspace-card p { color:var(--ri-muted) !important; }
    .page-header {
      background:linear-gradient(105deg,#ffffff 0%,#f0f6ff 72%,#ecfbfc 100%) !important;
      border-color:#d9e5f4 !important;
    }
    .page-header h1 { color:#14243b !important; }
    .page-header p { color:#53657d !important; }
    .page-header .page-eyebrow,.section-kicker { color:#1749b5 !important; }
    [data-baseweb="select"] > div,
    [data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,
    [data-testid="stTextArea"] textarea,[data-testid="stDateInput"] input,
    [data-testid="stTimeInput"] input {
      background:#ffffff !important; color:#17243a !important;
      border-color:#cbd8e8 !important; -webkit-text-fill-color:#17243a !important;
    }
    [data-baseweb="select"] *,[data-baseweb="popover"] *,
    [role="listbox"],[role="option"],[data-baseweb="menu"] * { color:#17243a !important; }
    [data-baseweb="popover"],[role="listbox"],[data-baseweb="menu"] {
      background:#ffffff !important; border:1px solid #cbd8e8 !important;
    }
    input::placeholder,textarea::placeholder { color:#718198 !important; opacity:1 !important; }
    [data-testid="stTabs"] [role="tablist"] { border-bottom:1px solid var(--ri-line) !important; }
    [data-testid="stTabs"] button { color:#52647c !important; }
    [data-testid="stTabs"] button[aria-selected="true"] {
      color:#1749b5 !important; border-bottom:3px solid #2563eb !important;
    }
    [data-testid="stRadio"] label,[data-testid="stCheckbox"] label,
    [data-testid="stToggle"] label { color:var(--ri-body) !important; }
    [data-testid="stDataFrame"],[data-testid="stTable"] {
      background:#ffffff !important; border:1px solid var(--ri-line) !important;
      border-radius:13px !important;
    }
    .stButton > button,.stDownloadButton > button,
    [data-testid="stFormSubmitButton"] button {
      background:#ffffff !important; color:#1c3559 !important;
      border:1px solid #cbd8e8 !important; border-radius:10px !important;
    }
    .stButton > button *, .stDownloadButton > button * { color:inherit !important; }
    .stButton > button[kind="primary"],
    .stButton > button[data-testid="baseButton-primary"],
    [data-testid="stFormSubmitButton"] button[kind="primary"] {
      background:linear-gradient(105deg,#2563eb,#087f98) !important;
      color:#ffffff !important; border:0 !important;
    }
    .stButton > button[kind="primary"] * { color:#ffffff !important; }
    [data-testid="stAlert"] { color:var(--ri-body) !important; }
    [data-testid="stAlert"] p { color:inherit !important; }
    hr { border-color:var(--ri-line) !important; }
    [data-testid="stSidebar"] {
      background:linear-gradient(180deg,#101d38 0%,#142747 60%,#10233f 100%) !important;
      border-right:1px solid #20395e !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] * { color:#dbe7f8 !important; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#a9bdd8 !important; }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
      background:#f8fbff !important; color:#17243a !important;
    }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] * { color:#17243a !important; }
    .sidebar-dataset { background:linear-gradient(135deg,#eaf3ff,#f0f9ff) !important; border-color:#a9c9f5 !important; }
    .sidebar-dataset b,.sidebar-dataset span { color:#12356b !important; }
    .hero-panel { box-shadow:0 20px 46px rgba(20,58,130,.18) !important; }
    .hero-panel h1,.hero-panel h2,.hero-panel p,.hero-kicker,.hero-footnote { color:#ffffff !important; }
    .info-box { background:#eff6ff !important; border-color:#bfdbfe !important; color:#173b70 !important; }
    .success-box { background:#ecfdf5 !important; border-color:#bbf7d0 !important; color:#14533f !important; }
    .warning-box { background:#fffbeb !important; border-color:#fde68a !important; color:#704b0b !important; }
    </style>
    """

st.markdown(_RI_FINAL_CSS, unsafe_allow_html=True)

# ============================================================
# HOME
# ============================================================

if page == "🏠 Home":
    active = st.session_state.get("active_dataset_name")
    library = st.session_state.get("dataset_library", {})
    df_home = st.session_state.get("uploaded_df")

    st.markdown(
        """
        <div class="hero-panel">
          <div class="hero-kicker">✦ AI-powered analytics workspace</div>
          <h1>Make smarter decisions<br>with your business data.</h1>
          <p>Bring customer, sales and product data into one workspace. Prepare your data, discover patterns, predict outcomes and create clear business reports — without navigating complicated tools.</p>
          <div class="hero-footnote">CUSTOMER INTELLIGENCE&nbsp;&nbsp;·&nbsp;&nbsp;PREDICTIVE ANALYTICS&nbsp;&nbsp;·&nbsp;&nbsp;BUSINESS INSIGHTS</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Clear primary actions immediately below the hero.
    action_a, action_b, action_c = st.columns([1.15, 1, 1])
    with action_a:
        if st.button("＋  Upload your data", type="primary", width="stretch", key="home_upload_primary"):
            request_navigation("📁 Upload Dataset")
            st.rerun()
    with action_b:
        if st.button("▦  Open analytics", width="stretch", key="home_analytics_primary"):
            request_navigation("📊 Executive Dashboard")
            st.rerun()
    with action_c:
        if st.button("✧  Ask AI assistant", width="stretch", key="home_assistant_primary"):
            request_navigation("🤖 AI Assistant")
            st.rerun()

    if df_home is None:
        bi_demo_prompt(store_dataset, "home")

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">YOUR WORKSPACE AT A GLANCE</div>', unsafe_allow_html=True)

    if df_home is not None and not df_home.empty:
        profile = dataset_profile(df_home)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Active datasets", f"{len(library):,}")
        k2.metric("Records", f"{len(df_home):,}")
        k3.metric("Data fields", f"{len(df_home.columns):,}")
        k4.metric("Data quality", f"{profile['quality_score']}/100")
        st.caption(f"Active dataset: **{active or st.session_state.get('filename') or 'Current dataset'}** · {detect_dataset_type(df_home)}")
        render_module_overview(df_home, "home", detect_features(df_home), _RI_DARK)
    else:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Data sources", "0", help="Upload files to create your workspace.")
        k2.metric("Analytics modules", "7+")
        k3.metric("Visual tools", "7 chart types")
        k4.metric("Reports", "PDF · Excel")
        st.info("Your workspace is ready. Upload a dataset to see its records, quality score and available analytics here.")

    st.session_state.setdefault("report_opened", False)
    render_checklist(st.session_state, _RI_DARK)

    st.divider()
    st.markdown('<div class="section-kicker">A SIMPLE ANALYTICS JOURNEY</div>', unsafe_allow_html=True)
    st.subheader("From raw files to confident decisions")
    journey = [
        ("01", "Connect data", "Upload CSV, Excel, JSON and other supported files."),
        ("02", "Prepare & validate", "Review quality issues and apply controlled cleaning."),
        ("03", "Explore & predict", "Build charts and run compatible AI/ML modules."),
        ("04", "Share insights", "Export reports and communicate business findings."),
    ]
    journey_cols = st.columns(4)
    for col, (num, title, desc) in zip(journey_cols, journey):
        with col:
            st.markdown(
                f"<div class='workspace-card'><div style='color:#2563eb;font-weight:850;font-size:.75rem;letter-spacing:.12em'>{num}</div><h4 style='margin-top:9px'>{title}</h4><p>{desc}</p></div>",
                unsafe_allow_html=True,
            )

    st.divider()
    st.markdown('<div class="section-kicker">EXPLORE THE PLATFORM</div>', unsafe_allow_html=True)
    st.subheader("Everything you need, in one workspace")
    modules = [
        ("📂", "Data Center", "Upload, organize, combine and switch between datasets.", "📁 Upload Dataset"),
        ("🧹", "Data Preparation", "Profile data quality, clean fields and review changes.", "🧹 Data Preprocessing"),
        ("📊", "Executive Dashboard", "See key metrics and a high-level view of your data.", "📊 Executive Dashboard"),
        ("📈", "Visual Analytics", "Build interactive charts and arrange your own dashboard.", "📈 Visual Analytics"),
        ("🧠", "AI Intelligence", "Explore segmentation, churn, customer value and forecasts.", "👥 Customer Segmentation"),
        ("🤖", "AI Assistant", "Ask questions about your active dataset and results.", "🤖 AI Assistant"),
    ]
    module_cols = st.columns(3)
    for i, (emoji, title, desc, destination) in enumerate(modules):
        with module_cols[i % 3]:
            st.markdown(
                f"<div class='feature-card'><div style='font-size:1.35rem;margin-bottom:8px'>{emoji}</div><h4>{title}</h4><p>{desc}</p></div>",
                unsafe_allow_html=True,
            )
            if st.button(f"Open {title} →", key=f"home_open_module_{i}", width="stretch"):
                request_navigation(destination)
                st.rerun()

    if library:
        st.divider()
        st.markdown('<div class="section-kicker">RECENT WORKSPACE DATA</div>', unsafe_allow_html=True)
        st.subheader("Your datasets")
        recent_names = list(st.session_state.get("dataset_order", list(library.keys())))[:5]
        for name in recent_names:
            item = library.get(name, {})
            dataset_obj = item.get("raw_df") if isinstance(item, dict) else None
            if dataset_obj is not None:
                row_count, col_count = dataset_obj.shape
                meta_cols = st.columns([3, 1, 1, 1])
                meta_cols[0].markdown(f"**{name}**")
                meta_cols[1].caption(f"{row_count:,} rows")
                meta_cols[2].caption(f"{col_count:,} fields")
                if meta_cols[3].button("Activate", key=f"home_activate_{name}"):
                    activate_dataset(name)
                    st.rerun()

    st.divider()
    st.caption("Compatibility note: analytics and machine-learning modules are shown based on the fields and data types detected in your active dataset. Not every dataset is suitable for every model.")


# ============================================================
# DATA CENTER — UPLOAD
# ============================================================

elif page == "📁 Upload Dataset":
    accounts.require_edit()   # viewers cannot change data
    st.title("📁 Data Center — Universal Dataset Workspace")
    st.write(
        "Upload one or multiple datasets. Keep them separately, activate any dataset, "
        "combine compatible datasets when needed, preprocess them, and download the results."
    )

    _ov_df = st.session_state.get("uploaded_df")
    if _ov_df is not None:
        render_module_overview(_ov_df, "data", None, _RI_DARK)

    if st.session_state.pop("welcome_hint", None) == "picture":
        st.info("👇 Use the **Pictures to dataset** panel below to turn a photo into a dataset.")
    render_image_dataset_studio(store_dataset, _RI_DARK)
    render_connectors(store_dataset)

    uploaded_files = st.file_uploader(
        "Drag & drop one or more files",
        type=["csv", "tsv", "xlsx", "xls", "xlsm", "json", "parquet", "pdf", "txt", "docx", "pptx", "png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        key="universal_file_uploader",
        help="Supported: CSV, TSV, Excel, JSON, Parquet, PDF, TXT, DOCX, PPTX and images. Multiple files can stay as separate datasets or be combined later.",
    )

    def _decode_text(raw_bytes):
        for enc in ["utf-8-sig", "utf-8", "cp1252", "latin1"]:
            try:
                return raw_bytes.decode(enc), enc
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not decode the text file.")

    def _load_delimited(raw_bytes, sep=None):
        errors = []
        for enc in ["utf-8-sig", "utf-8", "cp1252", "latin1"]:
            try:
                kwargs = {"encoding": enc}
                if sep is not None:
                    return pd.read_csv(io.BytesIO(raw_bytes), sep=sep, **kwargs), enc
                try:
                    return pd.read_csv(io.BytesIO(raw_bytes), **kwargs), enc
                except Exception:
                    # Python engine: NEVER pass low_memory.
                    return pd.read_csv(io.BytesIO(raw_bytes), engine="python", sep=None, **kwargs), enc
            except Exception as exc:
                errors.append(f"{enc}: {exc}")
        raise ValueError("Unable to read delimited file. " + " | ".join(errors[:2]))

    def _load_pdf(raw_bytes):
        tables, texts = [], []
        if pdfplumber is not None:
            with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
                for page_no, page_obj in enumerate(pdf.pages, 1):
                    text = page_obj.extract_text() or ""
                    if text.strip():
                        texts.append({"page": page_no, "text": text.strip()})
                    try:
                        for table in (page_obj.extract_tables() or []):
                            if table and len(table) >= 2:
                                rows = [["" if x is None else str(x).strip() for x in r] for r in table]
                                header = _unique_column_names(rows[0])
                                if any(header):
                                    tdf = pd.DataFrame(rows[1:], columns=header)
                                    tdf["_source_page"] = page_no
                                    tables.append(tdf)
                    except Exception:
                        pass
        elif PdfReader is not None:
            reader = PdfReader(io.BytesIO(raw_bytes))
            for page_no, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                if text.strip():
                    texts.append({"page": page_no, "text": text.strip()})
        else:
            raise ValueError("PDF support is not installed. Install pdfplumber and pypdf.")

        if tables:
            return pd.concat(tables, ignore_index=True, sort=False), "PDF tables"
        if texts:
            return pd.DataFrame(texts), "PDF text"

        if pytesseract is not None and Image is not None and pdfplumber is not None:
            ocr_rows = []
            try:
                with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
                    for page_no, page_obj in enumerate(pdf.pages, 1):
                        try:
                            image = page_obj.to_image(resolution=150).original
                            text = pytesseract.image_to_string(image).strip()
                            if text:
                                ocr_rows.append({"page": page_no, "text": text})
                        except Exception:
                            continue
            except Exception:
                pass
            if ocr_rows:
                return pd.DataFrame(ocr_rows), "PDF OCR text"
        raise ValueError("No readable PDF content found. A scanned PDF may require the Tesseract OCR application.")

    def _load_image(raw_bytes):
        if pytesseract is None or Image is None:
            raise ValueError("Image OCR unavailable. Install pytesseract and Pillow, plus Tesseract OCR on Windows.")
        image = Image.open(io.BytesIO(raw_bytes))
        text = pytesseract.image_to_string(image).strip()
        if not text:
            raise ValueError("No readable text was detected in the image.")
        return pd.DataFrame({"text": [x.strip() for x in text.splitlines() if x.strip()]}), "Image OCR text"

    def _load_any_file(upload, excel_sheet=None):
        name = upload.name
        ext = os.path.splitext(name)[1].lower().lstrip(".")
        raw_bytes = upload.getvalue()
        if not raw_bytes:
            raise ValueError("The uploaded file is empty.")

        if ext == "csv":
            df, meta = _load_delimited(raw_bytes)
            return df, f"CSV ({meta})"
        if ext == "tsv":
            df, meta = _load_delimited(raw_bytes, "\t")
            return df, f"TSV ({meta})"
        if ext in {"xlsx", "xls", "xlsm"}:
            sheets = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=None)
            usable = {str(k): v for k, v in sheets.items() if isinstance(v, pd.DataFrame) and not v.empty}
            if not usable:
                raise ValueError("No usable worksheet was found in the Excel file.")
            chosen = excel_sheet if excel_sheet in usable else next(iter(usable))
            return usable[chosen].copy(), f"Excel • {chosen} • {len(usable)} sheet(s)"
        if ext == "json":
            text, _ = _decode_text(raw_bytes)
            obj = __import__("json").loads(text)
            if isinstance(obj, list):
                return pd.json_normalize(obj), "JSON"
            if isinstance(obj, dict):
                # Prefer record-like nested lists when present.
                for value in obj.values():
                    if isinstance(value, list) and value and isinstance(value[0], dict):
                        return pd.json_normalize(value), "JSON records"
                return pd.json_normalize([obj]), "JSON"
            return pd.DataFrame({"value": [obj]}), "JSON"
        if ext == "parquet":
            return pd.read_parquet(io.BytesIO(raw_bytes)), "Parquet"
        if ext == "pdf":
            return _load_pdf(raw_bytes)
        if ext == "txt":
            text, enc = _decode_text(raw_bytes)
            return pd.DataFrame({"text": [x.strip() for x in text.splitlines() if x.strip()]}), f"TXT ({enc})"
        if ext == "docx":
            if Document is None:
                raise ValueError("Install python-docx to process DOCX files.")
            doc = Document(io.BytesIO(raw_bytes))
            rows = [{"type": "paragraph", "text": p.text.strip()} for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    vals = [cell.text.strip() for cell in row.cells]
                    if any(vals):
                        rows.append({"type": "table", "text": " | ".join(vals)})
            if not rows:
                raise ValueError("No readable content found in DOCX.")
            return pd.DataFrame(rows), "DOCX"
        if ext == "pptx":
            if Presentation is None:
                raise ValueError("Install python-pptx to process PPTX files.")
            prs = Presentation(io.BytesIO(raw_bytes))
            rows = []
            for slide_no, slide in enumerate(prs.slides, 1):
                text = "\n".join(shape.text.strip() for shape in slide.shapes if hasattr(shape, "text") and shape.text.strip())
                if text:
                    rows.append({"slide": slide_no, "text": text})
            if not rows:
                raise ValueError("No readable text found in PPTX.")
            return pd.DataFrame(rows), "PPTX"
        if ext in {"png", "jpg", "jpeg", "webp"}:
            return _load_image(raw_bytes)
        raise ValueError(f"Unsupported file format: .{ext}")

    # Excel sheet selector only when one workbook is uploaded.
    excel_files = [f for f in uploaded_files if os.path.splitext(f.name)[1].lower() in {".xlsx", ".xls", ".xlsm"}] if uploaded_files else []
    selected_sheet = None
    if len(uploaded_files) == 1 and excel_files:
        try:
            workbook = pd.read_excel(io.BytesIO(uploaded_files[0].getvalue()), sheet_name=None)
            sheet_names = [str(k) for k, v in workbook.items() if isinstance(v, pd.DataFrame) and not v.empty]
            if sheet_names:
                selected_sheet = st.selectbox("📑 Select Excel worksheet", sheet_names, key="excel_sheet_selector")
        except Exception as exc:
            st.warning(f"Could not inspect Excel worksheets: {exc}")

    if uploaded_files:
        signature_parts = [f"{f.name}:{len(f.getvalue())}" for f in uploaded_files]
        signature = "||".join(signature_parts) + f"|sheet={selected_sheet}"
        if signature != st.session_state.get("processed_upload_signature"):
            loaded_frames, file_log = [], []
            for upload in uploaded_files:
                try:
                    df_loaded, source_info = _load_any_file(upload, selected_sheet if len(uploaded_files) == 1 else None)
                    if df_loaded is None or df_loaded.empty:
                        raise ValueError("The file contains no usable records.")
                    df_loaded = df_loaded.copy()
                    # Store provenance instead of silently losing file identity.
                    df_loaded["_source_file"] = upload.name
                    loaded_frames.append((upload.name, df_loaded, source_info))
                    file_log.append({"file": upload.name, "status": "Loaded", "format": source_info, "rows": len(df_loaded), "columns": len(df_loaded.columns)})
                except Exception as exc:
                    file_log.append({"file": upload.name, "status": f"Failed: {exc}", "format": "-", "rows": 0, "columns": 0})

            for name, frame, source_info in loaded_frames:
                base = os.path.splitext(name)[0].strip() or "dataset"
                safe_name = base
                n = 2
                while safe_name in st.session_state.dataset_library:
                    safe_name = f"{base}_{n}"
                    n += 1
                store_dataset(safe_name, frame, filename=name, source_info=source_info)

            st.session_state.processed_upload_signature = signature
            if loaded_frames:
                st.success(f"Loaded {len(loaded_frames)} of {len(uploaded_files)} file(s). Each file is stored separately.")
            st.session_state.upload_log = file_log

    # Persistent workspace controls. These remain available even after leaving Data Center.
    library = st.session_state.get("dataset_library", {})
    if library:
        st.divider()
        st.subheader("🗂️ Dataset Workspace")
        st.caption("Uploaded datasets are stored separately in this session. Leaving Data Center will not delete them.")

        summary_rows = []
        for name in st.session_state.get("dataset_order", list(library.keys())):
            item = library.get(name, {})
            df = item.get("raw_df")
            summary_rows.append({
                "Dataset": name,
                "File": item.get("filename", name),
                "Rows": len(df) if df is not None else 0,
                "Columns": len(df.columns) if df is not None else 0,
                "Cleaned": "Yes" if item.get("cleaned_df") is not None else "No",
            })
        st.dataframe(pd.DataFrame(summary_rows), width="stretch")

        action = st.radio(
            "What do you want to do?",
            ["Use a dataset", "Combine selected datasets", "Download a dataset"],
            horizontal=True,
            key="dataset_workspace_action",
        )

        if action == "Use a dataset":
            selected = st.selectbox("Select active dataset", st.session_state.dataset_order, key="workspace_active_dataset")
            if st.button("▶ Activate Dataset", width="stretch"):
                activate_dataset(selected)
                st.success(f"{selected} is now the active dataset for all AI Intelligence modules.")
                st.rerun()
            st.divider()
            st.warning("Removing a dataset deletes it from this session workspace. It does not delete the original file from your computer.")
            remove_confirm = st.checkbox("I understand this removes the selected dataset from the workspace", key="remove_dataset_confirm")
            if st.button("🗑️ Remove Selected Dataset", disabled=not remove_confirm, width="stretch"):
                remove_dataset(selected)
                st.success(f"Removed: {selected}")
                st.rerun()

        elif action == "Combine selected datasets":
            selected_names = st.multiselect(
                "Select 2 or more datasets",
                st.session_state.dataset_order,
                default=st.session_state.dataset_order if len(st.session_state.dataset_order) <= 3 else [],
                key="combine_dataset_selection",
            )
            combine_method = st.radio(
                "Combine method",
                ["Append rows (union)", "Merge on common columns"],
                horizontal=True,
                key="combine_method",
            )
            if combine_method == "Merge on common columns":
                common_preview = sorted(set(library[selected_names[0]]["raw_df"].columns).intersection(*[set(library[n]["raw_df"].columns) for n in selected_names[1:]])) if len(selected_names) >= 2 else []
                if common_preview:
                    st.info(f"Common columns detected: {', '.join(map(str, common_preview[:12]))}{' …' if len(common_preview) > 12 else ''}")
                    st.caption("The current merge uses all common columns as the join key. Review the common-column list before combining, because unrelated shared fields can create unexpected matches.")
                else:
                    st.warning("No common columns are currently detected. Merge will not be possible.")
            else:
                if len(selected_names) >= 2:
                    schema_sets = [set(library[n]["raw_df"].columns) for n in selected_names]
                    common_cols = sorted(set.intersection(*schema_sets))
                    union_cols = sorted(set.union(*schema_sets))
                    st.caption(f"Schema preview: {len(common_cols)} shared field(s), {len(union_cols)} total field(s). Missing fields will remain blank when rows are appended.")
            if st.button("🔗 Create Combined Dataset", type="primary", width="stretch"):
                if len(selected_names) < 2:
                    st.warning("Select at least 2 datasets.")
                else:
                    frames = [library[n]["cleaned_df"] if library[n].get("cleaned_df") is not None else library[n]["raw_df"] for n in selected_names]
                    try:
                        if combine_method == "Append rows (union)":
                            combined = pd.concat(frames, ignore_index=True, sort=False)
                        else:
                            common = sorted(set(frames[0].columns).intersection(*[set(x.columns) for x in frames[1:]]))
                            if not common:
                                raise ValueError("No common columns were found for merging.")
                            combined = frames[0].copy()
                            for other in frames[1:]:
                                combined = combined.merge(other, on=common, how="outer", suffixes=("", "_dup"))
                        combined_name = "Combined_Dataset"
                        n = 2
                        while combined_name in library:
                            combined_name = f"Combined_Dataset_{n}"
                            n += 1
                        store_dataset(combined_name, combined, filename=f"{combined_name}.csv", source_info=f"Combined from: {', '.join(selected_names)}")
                        st.session_state.combined_dataset_name = combined_name
                        st.success(f"Created {combined_name}: {len(combined):,} rows × {len(combined.columns)} columns")
                        st.dataframe(combined.head(20), width="stretch")
                        st.download_button(
                            "⬇️ Download Combined CSV",
                            combined.to_csv(index=False).encode("utf-8-sig"),
                            file_name=f"{combined_name}.csv",
                            mime="text/csv",
                            width="stretch",
                        )
                        excel_buffer = io.BytesIO()
                        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                            combined.to_excel(writer, index=False, sheet_name="CombinedData")
                        st.download_button(
                            "⬇️ Download Combined Excel",
                            excel_buffer.getvalue(),
                            file_name=f"{combined_name}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            width="stretch",
                        )
                    except Exception as exc:
                        st.error(f"Could not combine datasets: {exc}")

        else:
            selected = st.selectbox("Select dataset to download", st.session_state.dataset_order, key="download_dataset_select")
            item = library[selected]
            download_df = item.get("cleaned_df") if item.get("cleaned_df") is not None else item.get("raw_df")
            st.info("The cleaned version is downloaded when preprocessing has been completed; otherwise the original uploaded version is used.")
            st.download_button(
                "⬇️ Download Selected Dataset (CSV)",
                download_df.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"{selected}.csv",
                mime="text/csv",
                width="stretch",
            )

        if st.session_state.get("upload_log"):
            st.subheader("📋 Upload Log")
            st.dataframe(pd.DataFrame(st.session_state.upload_log), width="stretch")

        active = st.session_state.get("uploaded_df")
        if active is not None:
            st.subheader("🧠 AI Module Readiness")
            readiness = dataset_module_requirements(active)
            ready_count = sum(1 for ok, _ in readiness.values() if ok)
            st.caption(f"{ready_count} of {len(readiness)} AI modules currently meet their basic input requirements.")
            readiness_cols = st.columns(3)
            for i, (module_name, (ok, reason)) in enumerate(readiness.items()):
                with readiness_cols[i % 3]:
                    if ok:
                        st.success(f"🟢 {module_name}")
                    else:
                        st.info(f"⚪ {module_name}")
                    st.caption("Ready" if ok else reason)

            st.subheader("👀 Active Dataset Preview")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Rows", f"{len(active):,}")
            c2.metric("Columns", len(active.columns))
            c3.metric("Missing", f"{int(active.isna().sum().sum()):,}")
            c4.metric("Duplicates", f"{int(active.duplicated().sum()):,}")
            st.dataframe(active.head(20), width="stretch")
    else:
        st.info("No dataset uploaded yet. Choose one or multiple files above to start the workspace.")

# ============================================================
# DATA CENTER — PROFESSIONAL PREPROCESSING
# ============================================================

elif page == "🧹 Data Preprocessing":
    accounts.require_edit()
    st.title("🧹 Professional Data Preprocessing Engine")

    st.markdown(
        """
The preprocessing engine automatically detects and fixes common
data-quality problems while keeping an **audit trail** of every
transformation.

> **Important:** preprocessing can improve data quality and model
> readiness, but no preprocessing algorithm can honestly guarantee
> 98% model accuracy for every possible dataset.
        """
    )

    _ov_df = st.session_state.get("uploaded_df")
    if _ov_df is not None:
        render_module_overview(_ov_df, "data", None, _RI_DARK)

    raw = st.session_state.raw_df

    if raw is None:
        raw = st.session_state.uploaded_df

    if raw is None:
        st.warning(
            "Please upload a supported dataset from **📂 Data Center → 📁 Upload Dataset**."
        )
    else:
        raw_profile = dataset_profile(raw)

        st.subheader("1️⃣ Input Data Health")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric("Rows", f"{len(raw):,}")
        with c2:
            st.metric("Columns", len(raw.columns))
        with c3:
            st.metric(
                "Missing Values",
                f"{int(raw.isna().sum().sum()):,}",
            )
        with c4:
            st.metric(
                "Duplicates",
                f"{int(raw.duplicated().sum()):,}",
            )

        st.divider()

        st.subheader("2️⃣ Preprocessing Configuration")

        c1, c2 = st.columns(2)

        with c1:
            normalize_names = st.checkbox(
                "Normalize column names",
                value=True,
                help="Converts names to unique snake_case identifiers.",
            )

        with c2:
            handle_outliers = st.checkbox(
                "Apply robust IQR outlier treatment",
                value=False,
                help="Caps extreme numeric values. Disabled by default because legitimate business extremes should not be removed blindly.",
            )

        trim_text = st.checkbox(
            "Clean text formatting",
            value=True,
            help="Trims leading/trailing spaces and standardizes blank text values without changing meaningful text content.",
        )

        st.caption(
            "Safe cleaning is automatic. Text cleanup, missing-value handling, type inference and structural checks are designed to be conservative. Outlier treatment remains optional because legitimate business extremes should not be blindly removed."
        )

        if st.button(
            "🚀 Run Professional Preprocessing",
            type="primary",
            width="stretch",
        ):
            with st.spinner(
                "Running automated data-quality and preprocessing pipeline..."
            ):
                try:
                    cleaned, report = professional_preprocess(
                        raw,
                        normalize_names=normalize_names,
                        handle_outliers=handle_outliers,
                        trim_text=trim_text,
                    )

                    if cleaned.empty or cleaned.shape[1] == 0:
                        raise ValueError(
                            "Preprocessing produced an empty dataset. "
                            "The original data has been preserved."
                        )

                    st.session_state.cleaned_df = cleaned
                    st.session_state.uploaded_df = cleaned
                    st.session_state.preprocessing_report = report
                    st.session_state.preprocessing_applied = True
                    active_name = st.session_state.get("active_dataset_name")
                    if active_name:
                        store_cleaned_dataset(active_name, cleaned, report)

                    st.session_state.dataset_profile = dataset_profile(
                        cleaned
                    )
                    st.session_state.feature_info = detect_features(
                        cleaned
                    )

                    # Any new data version invalidates model outputs.
                    st.session_state.model_results = None
                    st.session_state.best_model = None
                    st.session_state.best_model_name = None
                    st.session_state.churn_predictions = None
                    st.session_state.segmentation_result = None
                    st.session_state.shap_result = None

                    st.success(
                        "Preprocessing completed. The cleaned dataset is now active."
                    )

                except Exception as error:
                    st.error(
                        f"Preprocessing failed safely: {error}"
                    )
                    st.info(
                        "Your original uploaded dataset has not been overwritten."
                    )

        report = st.session_state.preprocessing_report
        cleaned = st.session_state.cleaned_df

        if report is not None and cleaned is not None:
            st.divider()
            st.subheader("3️⃣ Preprocessing Results")

            before = report["before"]
            after = report["after"]

            c1, c2, c3, c4 = st.columns(4)

            with c1:
                st.metric(
                    "Rows",
                    f"{before['rows']:,} → {after['rows']:,}",
                    delta=after["rows"] - before["rows"],
                )

            with c2:
                st.metric(
                    "Columns",
                    f"{before['columns']} → {after['columns']}",
                    delta=after["columns"] - before["columns"],
                )

            with c3:
                st.metric(
                    "Missing Values",
                    f"{before['missing']:,} → {after['missing']:,}",
                    delta=after["missing"] - before["missing"],
                )

            with c4:
                st.metric(
                    "Duplicates",
                    f"{before['duplicates']:,} → {after['duplicates']:,}",
                    delta=after["duplicates"] - before["duplicates"],
                )

            st.subheader("📈 Data Quality Score")

            quality = report["quality_score"]
            st.progress(
                min(max(quality / 100, 0.0), 1.0)
            )

            if quality >= 95:
                st.success(
                    f"Excellent preprocessing result — Data Quality Score: {quality}/100"
                )
            elif quality >= 85:
                st.success(
                    f"Good preprocessing result — Data Quality Score: {quality}/100"
                )
            elif quality >= 70:
                st.warning(
                    f"Moderate result — Data Quality Score: {quality}/100"
                )
            else:
                st.warning(
                    f"Further data review is recommended — Data Quality Score: {quality}/100"
                )

            st.caption(
                "This score measures completeness, uniqueness and structural readiness. "
                "It is not ML prediction accuracy."
            )

            assessment = report.get("quality_assessment", {})
            st.subheader("🩺 Automated Data Health Check")
            issues = assessment.get("issues", [])
            suggestions = assessment.get("suggestions", [])
            if not issues:
                st.success("No major data-quality issues were detected.")
            else:
                st.warning(f"{len(issues)} data-quality issue category(s) detected. The pipeline has applied safe automatic fixes where appropriate.")
                if issues:
                    st.dataframe(pd.DataFrame(issues), width="stretch", hide_index=True)
                if suggestions:
                    st.markdown("**💡 Recommendations before using the dataset:**")
                    for item in dict.fromkeys(suggestions):
                        st.markdown(f"- {item}")

            st.subheader("🧠 ML Readiness Checks")
            high_card = assessment.get("high_cardinality", [])
            id_like = assessment.get("identifier_like", [])
            imbalance = assessment.get("binary_imbalanced", [])
            r1, r2, r3 = st.columns(3)
            with r1:
                st.metric("High-cardinality fields", len(high_card))
            with r2:
                st.metric("Identifier-like fields", len(id_like))
            with r3:
                st.metric("Imbalance candidates", len(imbalance))
            if id_like:
                st.info("🔑 Identifier-like fields detected: " + ", ".join(map(str, id_like[:8])) + (" …" if len(id_like) > 8 else ""))
            if high_card:
                st.warning("⚠️ Near-unique fields should usually not be used directly as ML predictors unless there is a clear business reason.")
            if imbalance:
                st.info("⚖️ Binary imbalance was detected in: " + ", ".join(map(str, imbalance[:8])) + (" …" if len(imbalance) > 8 else ""))

            st.subheader("🧾 Transformation Audit Trail")
            st.dataframe(
                report.get("audit_log", report.get("audit", [])),
                width="stretch",
                hide_index=True,
            )

            st.subheader("🔄 Column Mapping")
            st.dataframe(
                report["column_mapping"],
                width="stretch",
                hide_index=True,
            )

            st.subheader("🧠 Detected Processed Data Types")

            d1, d2, d3 = st.columns(3)
            with d1:
                st.metric(
                    "Numeric Features",
                    len(report["numeric_columns"]),
                )
            with d2:
                st.metric(
                    "Categorical Features",
                    len(report["categorical_columns"]),
                )
            with d3:
                st.metric(
                    "Date Features",
                    len(report["date_columns"]),
                )

            st.subheader("👀 Clean Dataset Preview")
            st.dataframe(
                cleaned.head(100),
                width="stretch",
                hide_index=True,
            )

            csv_data = cleaned.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Download Cleaned Dataset",
                data=csv_data,
                file_name="preprocessed_dataset.csv",
                mime="text/csv",
                width="stretch",
            )

            st.download_button(
                "⬇️ Download Preprocessing Report (CSV)",
                data=pd.DataFrame(report.get("audit_log", [])).to_csv(index=False).encode("utf-8"),
                file_name="preprocessing_audit.csv",
                mime="text/csv",
            )

            st.info("The cleaned dataset is now the active dataset. You can download it, review the recommendations, and upload the cleaned file again later if needed.")
# ============================================================
# AI INTELLIGENCE — UNIVERSAL DATASET MODULES
# ============================================================

def _raw_active_df():
    df = st.session_state.get("uploaded_df")
    return None if df is None else df.copy()


def _candidate_filter_column(df, keywords):
    if df is None:
        return None
    cols = find_columns(df, keywords)
    return cols[0] if cols else None


def _apply_global_filters(df):
    """Apply optional global category/date filters without changing stored source data."""
    if df is None or df.empty:
        return df
    filters = st.session_state.get("global_filters", {})
    out = df.copy()
    for col, value in filters.items():
        if col.startswith("__date_range__:"):
            date_col = col.split(":", 1)[1]
            if date_col in out.columns and isinstance(value, (tuple, list)) and len(value) == 2:
                dates = pd.to_datetime(out[date_col], errors="coerce")
                start_date, end_date = value
                if start_date is not None:
                    out = out[dates.dt.date >= start_date]
                    dates = pd.to_datetime(out[date_col], errors="coerce")
                if end_date is not None:
                    out = out[dates.dt.date <= end_date]
        elif col in out.columns and value not in (None, "All", ""):
            out = out[out[col].astype(str) == str(value)]
    return out


def _get_active_df():
    return _apply_global_filters(_raw_active_df())


def _require_active_df():
    df = _get_active_df()
    if df is None or df.empty:
        if _raw_active_df() is not None:
            st.warning("⚠️ Your current filters returned no records. Clear or change the filters in the sidebar.")
        else:
            st.warning("📂 Please upload and activate a dataset from Data Center first.")
        return None
    return df


def _df_or_demo(key):
    """Active dataset, or a one-click demo-data prompt when nothing is loaded."""
    if _raw_active_df() is None:
        bi_demo_prompt(store_dataset, key)
        return None
    return _require_active_df()


def _render_page_header(title, subtitle=None):
    safe_title = html.escape(str(title))
    safe_subtitle = html.escape(str(subtitle or ""))
    st.markdown(
        f"<div class='page-header'><div class='page-eyebrow'>RETAIL INTELLIGENCE WORKSPACE</div>"
        f"<h1>{safe_title}</h1><p>{safe_subtitle}</p></div>",
        unsafe_allow_html=True,
    )
    active = st.session_state.get("active_dataset_name")
    if active:
        st.caption(f"📌 Active dataset: **{active}**")


def _format_number(value):
    try:
        value = float(value)
        if abs(value) >= 1_000_000:
            return f"{value/1_000_000:.2f}M"
        if abs(value) >= 1_000:
            return f"{value/1_000:.1f}K"
        return f"{value:,.0f}"
    except Exception:
        return str(value)


def _business_filter_columns(df):
    return {
        "Region": _candidate_filter_column(df, ["region", "state", "city", "country", "territory", "area"]),
        "Category": _candidate_filter_column(df, ["category", "department", "type"]),
        "Product": _candidate_filter_column(df, ["product", "sku", "item"]),
        "Customer": _candidate_filter_column(df, ["customer id", "customer_id", "customerid", "client id", "user id"]),
    }


def _render_global_filters(df):
    """Render an easy-to-understand global filter bar above analytics pages."""
    if df is None or df.empty:
        return
    cols = _business_filter_columns(df)
    available = [(label, col) for label, col in cols.items() if col]
    date_candidates = []
    try:
        date_candidates = detect_date_columns(df)
    except Exception:
        date_candidates = []
    date_candidates = [c for c in date_candidates if c in df.columns]
    if not available and not date_candidates:
        return

    with st.container(border=True):
        st.markdown("<div class='section-kicker'>EXPLORE YOUR DATA</div>", unsafe_allow_html=True)
        st.markdown("#### Global filters")
        st.caption("Choose a region, category, product or date range. Compatible dashboard and analytics views use these selections.")
        control_count = min(4, len(available)) + (1 if date_candidates else 0)
        controls = st.columns(max(1, control_count))
        filters = {}
        idx = 0
        for label, col in available[:4]:
            values = df[col].dropna().astype(str).value_counts().head(100).index.tolist()
            if not values:
                continue
            selected = controls[idx].selectbox(
                label, ["All"] + values, key=f"global_filter_{label}_{col}",
                help=f"Limit the current analysis to one {label.lower()} value."
            )
            idx += 1
            if selected != "All":
                filters[col] = selected
        if date_candidates and idx < len(controls):
            date_col = st.selectbox("Date field", date_candidates, key="global_filter_date_field")
            parsed = pd.to_datetime(df[date_col], errors="coerce").dropna()
            if not parsed.empty:
                min_date, max_date = parsed.min().date(), parsed.max().date()
                date_range = st.date_input(
                    "Date range", value=(min_date, max_date), min_value=min_date,
                    max_value=max_date, key=f"global_date_range_{date_col}",
                    help="Choose the time period to include in the analysis."
                )
                if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
                    if date_range != (min_date, max_date):
                        filters[f"__date_range__:{date_col}"] = tuple(date_range)
        st.session_state.global_filters = filters
        status_col, clear_col = st.columns([4, 1])
        with status_col:
            if filters:
                st.caption(f"✓ {len(filters)} filter condition(s) active")
            else:
                st.caption("Showing all available records")
        with clear_col:
            if st.button("Reset filters", key="reset_global_filters", width="stretch"):
                for key in list(st.session_state.keys()):
                    if key.startswith("global_filter_") or key.startswith("global_date_range_"):
                        del st.session_state[key]
                st.session_state.global_filters = {}
                st.rerun()


def _render_data_status(df):
    profile = dataset_profile(df)
    validation = validate_dataset(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Records", f"{len(df):,}")
    c2.metric("Fields", len(df.columns))
    c3.metric("Data Quality", f"{profile['quality_score']}/100")
    c4.metric("Missing Cells", f"{profile['missing_total']:,}")
    if validation["issues"]:
        for issue in validation["issues"]:
            st.error(f"⚠️ {issue}")


def _render_capability_cards(df):
    availability = module_availability(df)
    st.subheader("🧠 Available AI Modules")
    cards = st.columns(3)
    for i, (name, available) in enumerate(availability.items()):
        with cards[i % 3]:
            if available:
                st.success(f"🟢 {name}\n\nReady to use")
            else:
                st.info(f"⚪ {name}\n\nRequired fields not detected")
    st.caption("The platform automatically enables modules only when compatible fields are available.")


def _render_insight_alerts(df):
    """Generate transparent, dataset-derived business alerts."""
    alerts = []
    features = detect_features(df)
    profile = dataset_profile(df)

    if profile["missing_percentage"] > 10:
        alerts.append(("warning", f"Data quality: {profile['missing_percentage']:.1f}% of cells are missing."))
    if profile["duplicates"] > 0:
        alerts.append(("info", f"{profile['duplicates']:,} duplicate row(s) are present."))

    if features.get("sales_first"):
        sales = convert_numeric(df[features["sales_first"]]).dropna()
        if len(sales):
            alerts.append(("success", f"Detected sales field **{features['sales_first']}** with total recorded value **{sales.sum():,.2f}**."))

    if features.get("churn_first"):
        target = prepare_churn_target(df, features["churn_first"])
        if target is not None and target.notna().sum():
            churn_rate = target.mean() * 100
            alerts.append(("warning" if churn_rate >= 20 else "info", f"Observed churn rate in the selected data is approximately **{churn_rate:.1f}%**."))

    predictions = st.session_state.get("churn_predictions")
    if predictions is not None and "Churn Risk" in predictions.columns:
        high = int((predictions["Churn Risk"].astype(str) == "High").sum())
        if high:
            alerts.append(("warning", f"AI churn analysis currently identifies **{high:,} high-risk record(s)**."))

    if not alerts:
        alerts.append(("success", "No major automated alerts were detected from the currently selected data."))

    st.subheader("🔔 Important Findings")
    for kind, text in alerts[:8]:
        if kind == "success":
            st.success(text)
        elif kind == "warning":
            st.warning(text)
        else:
            st.info(text)


def _render_kpi_dashboard(df):
    features = detect_features(df)
    sales_col = features.get("sales_first")
    customer_col = features.get("customer_id_first")
    product_col = features.get("product_first")

    revenue = convert_numeric(df[sales_col]).sum() if sales_col else None
    customers = df[customer_col].nunique() if customer_col else len(df)
    products = df[product_col].nunique() if product_col else None

    churn_rate = None
    if features.get("churn_first"):
        target = prepare_churn_target(df, features["churn_first"])
        if target is not None and target.notna().sum():
            churn_rate = target.mean() * 100

    cols = st.columns(5)
    cols[0].metric("👥 Customers / Records", f"{customers:,}")
    cols[1].metric("💰 Revenue / Sales", f"{revenue:,.2f}" if revenue is not None else "N/A")
    cols[2].metric("📦 Products", f"{products:,}" if products is not None else "N/A")
    cols[3].metric("⚠️ Churn Rate", f"{churn_rate:.1f}%" if churn_rate is not None else "N/A")
    cols[4].metric("🧹 Quality", f"{dataset_profile(df)['quality_score']}/100")


def _render_customer_value_risk(df):
    value = st.session_state.get("customer_value_result")
    predictions = st.session_state.get("churn_predictions")
    if value is None or predictions is None:
        return
    customer_col = detect_features(df).get("customer_id_first")
    if not customer_col or customer_col not in value.columns or customer_col not in predictions.columns:
        return
    try:
        left = value[[customer_col, "Total_Value"]].copy()
        right = predictions[[customer_col, "Churn Probability", "Churn Risk"]].copy()
        merged = left.merge(right, on=customer_col, how="inner")
        merged = merged[(merged["Churn Risk"].astype(str) == "High")].sort_values("Total_Value", ascending=False)
        if not merged.empty:
            st.subheader("🎯 High-Value Customers at Risk")
            st.caption("This view combines customer value and the current churn prediction results.")
            st.dataframe(merged.head(100), width="stretch", hide_index=True)
    except Exception:
        pass


def _style_plotly_figure(fig):
    """Backward-compatible alias for the global chart design system."""
    return _ri_apply_chart_style(fig)


def _render_chart_if_possible(df, x, y, chart_type="bar", title=None):
    if x not in df.columns or y not in df.columns or df.empty:
        return
    try:
        if chart_type == "line":
            fig = px.line(df, x=x, y=y, title=title)
        else:
            fig = px.bar(df, x=x, y=y, title=title)
        st.plotly_chart(_style_plotly_figure(fig), width="stretch")
    except Exception:
        st.dataframe(df, width="stretch", hide_index=True)


# Render the shared filter bar on all analysis, reporting and visualization pages.
if page not in ["🏠 Home", "📁 Upload Dataset", "🧹 Data Preprocessing", "🔍 Analyze Dataset"]:
    _render_global_filters(_raw_active_df())



# ============================================================
# DATASET-DRIVEN INSIGHT DASHBOARDS
# ============================================================

_RI_CHART_COLORS = ["#2563EB", "#0D9488", "#F59E0B", "#8B5CF6", "#E879A8", "#64748B", "#06B6D4"]


def _ri_kpi(label, value, help_text=None):
    st.metric(label, value, help=help_text)


def _ri_categorical_chart(df, category_col, target_col=None, title=None, top_n=10):
    """Render a readable category chart; when target_col is given, show churn rate."""
    if not category_col or category_col not in df.columns or df.empty:
        return
    try:
        temp = df[[category_col] + ([target_col] if target_col and target_col in df.columns else [])].copy()
        temp[category_col] = temp[category_col].astype("string").fillna("Unknown")
        if target_col and target_col in temp.columns:
            temp["_target"] = prepare_churn_target(df, target_col).reindex(temp.index)
            grouped = temp.groupby(category_col, dropna=False)["_target"].agg(
                customers="count", churned="sum", churn_rate="mean"
            ).reset_index()
            grouped["churn_rate"] = grouped["churn_rate"] * 100
            grouped = grouped.sort_values("customers", ascending=False).head(top_n)
            fig = px.bar(
                grouped, x="churn_rate", y=category_col, orientation="h",
                color="churn_rate", color_continuous_scale=["#14B8A6", "#F59E0B", "#DC5265"],
                hover_data={"customers": True, "churned": True, "churn_rate": ":.1f"},
                title=title or f"Churn rate by {category_col}",
                labels={"churn_rate": "Churn rate (%)", category_col: category_col},
            )
            fig.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
        else:
            grouped = temp[category_col].value_counts(dropna=False).head(top_n).reset_index()
            grouped.columns = [category_col, "Customers / Records"]
            fig = px.bar(
                grouped, x="Customers / Records", y=category_col, orientation="h",
                color="Customers / Records", color_continuous_scale=["#93C5FD", "#2563EB"],
                title=title or f"Records by {category_col}",
            )
            fig.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(_style_plotly_figure(fig), width="stretch")
    except Exception as exc:
        st.caption(f"Chart unavailable for {category_col}: {exc}")


def _ri_donut_chart(df, category_col, title, top_n=8):
    if not category_col or category_col not in df.columns or df.empty:
        return
    try:
        counts = df[category_col].astype("string").fillna("Unknown").value_counts().head(top_n).reset_index()
        counts.columns = [category_col, "Records"]
        fig = px.pie(
            counts, names=category_col, values="Records", hole=.62,
            title=title, color_discrete_sequence=_RI_CHART_COLORS,
        )
        fig.update_traces(textposition="inside", textinfo="percent", hovertemplate="%{label}<br>%{value:,} records<br>%{percent}<extra></extra>")
        st.plotly_chart(_style_plotly_figure(fig), width="stretch")
    except Exception:
        pass


def _ri_monthly_sales_chart(df, date_col, sales_col, title="Monthly sales trend"):
    if not date_col or not sales_col or date_col not in df.columns or sales_col not in df.columns:
        return False
    try:
        temp = pd.DataFrame({
            "Date": pd.to_datetime(df[date_col], errors="coerce"),
            "Sales": convert_numeric(df[sales_col]),
        }).dropna()
        if temp.empty:
            return False
        monthly = temp.set_index("Date").resample("MS")["Sales"].sum().reset_index()
        fig = px.area(
            monthly, x="Date", y="Sales", markers=True, title=title,
            color_discrete_sequence=["#2563EB"],
        )
        fig.update_traces(line_width=3, fillcolor="rgba(37,99,235,.14)")
        st.plotly_chart(_style_plotly_figure(fig), width="stretch")
        return True
    except Exception:
        return False


def _render_insight_dashboards(df):
    """Build separate, truthful dashboards from fields actually found in the active dataset."""
    features = detect_features(df)
    churn_col = features.get("churn_first")
    sales_col = features.get("sales_first")
    customer_col = features.get("customer_id_first")
    product_col = features.get("product_first")
    date_col = features.get("date_first")
    category_col = features.get("category_first")

    tabs = st.tabs(["Overview", "Customer Churn", "Customer Insights", "Sales & Products", "Forecast"])
    with tabs[0]:
        st.subheader("Business overview")
        _render_kpi_dashboard(df)
        left, right = st.columns(2)
        with left:
            if date_col and sales_col:
                _ri_monthly_sales_chart(df, date_col, sales_col, "Revenue over time")
            elif churn_col:
                target = prepare_churn_target(df, churn_col)
                if target is not None and target.notna().any():
                    counts = target.map({0: "Retained", 1: "Churned"}).value_counts().reset_index()
                    counts.columns = ["Customer status", "Customers"]
                    fig = px.pie(counts, names="Customer status", values="Customers", hole=.62,
                                 title="Customer retention mix", color="Customer status",
                                 color_discrete_map={"Retained": "#0D9488", "Churned": "#E879A8"})
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                else:
                    st.info("A usable churn field was not found.")
            else:
                st.info("Add a date and sales field to see revenue trends.")
        with right:
            if category_col:
                _ri_donut_chart(df, category_col, f"Distribution by {category_col}")
            elif product_col:
                _ri_donut_chart(df, product_col, "Product distribution")
            else:
                numeric = numeric_columns_safe(df)
                if numeric:
                    fig = px.histogram(df, x=numeric[0], nbins=25, title=f"Distribution of {numeric[0]}",
                                       color_discrete_sequence=["#0D9488"])
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                else:
                    st.info("No suitable category or numeric field is available for a distribution chart.")

    with tabs[1]:
        st.subheader("Customer churn analysis")
        if not churn_col:
            st.info("This dataset does not contain a recognized churn field. Upload a dataset with a churn / churn label column to enable this dashboard.")
        else:
            target = prepare_churn_target(df, churn_col)
            valid = target.dropna() if target is not None else pd.Series(dtype=float)
            if valid.empty:
                st.warning("The detected churn field could not be converted into a clear Yes/No or 0/1 target.")
            else:
                total = int(valid.shape[0])
                churned = int((valid == 1).sum())
                retained = int((valid == 0).sum())
                rate = (churned / total * 100) if total else 0
                k = st.columns(4)
                k[0].metric("Total customers", f"{total:,}")
                k[1].metric("Churned", f"{churned:,}")
                k[2].metric("Retained", f"{retained:,}")
                k[3].metric("Churn rate", f"{rate:.1f}%")
                status_df = pd.DataFrame({"Customer status": ["Retained", "Churned"], "Customers": [retained, churned]})
                c1, c2 = st.columns(2)
                with c1:
                    fig = px.pie(status_df, names="Customer status", values="Customers", hole=.64,
                                 title="Customer retention overview",
                                 color="Customer status",
                                 color_discrete_map={"Retained": "#0D9488", "Churned": "#D65A83"})
                    fig.update_traces(textinfo="percent+label")
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                with c2:
                    churn_counts = pd.DataFrame({"Status": ["Retained", "Churned"], "Customers": [retained, churned]})
                    fig = px.bar(churn_counts, x="Status", y="Customers", color="Status",
                                 title="Retained vs churned customers",
                                 color_discrete_map={"Retained": "#0D9488", "Churned": "#D65A83"})
                    fig.update_layout(showlegend=False)
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")

                # Demographic and account attributes: chart only fields actually present.
                candidate_groups = [
                    ("Gender", ["gender", "sex"]),
                    ("Contract", ["contract", "contract type"]),
                    ("Payment method", ["payment method", "paymentmethod"]),
                    ("Partner", ["partner"]),
                    ("Dependents", ["dependents"]),
                    ("Internet service", ["internet service", "internetservice"]),
                    ("Senior citizen", ["senior citizen", "seniorcitizen"]),
                    ("Paperless billing", ["paperless billing", "paperlessbilling"]),
                    ("Tenure group", ["tenure group", "tenuregroup"]),
                ]
                found = []
                for label, aliases in candidate_groups:
                    col = next((c for c in df.columns if any(a in str(c).lower().replace("_", " ") for a in aliases)), None)
                    if col and col != churn_col and col not in [x[1] for x in found]:
                        found.append((label, col))
                st.markdown("#### Which customer groups are more likely to churn?")
                if found:
                    for start in range(0, len(found), 2):
                        pair = found[start:start + 2]
                        cols = st.columns(len(pair))
                        for col_box, (label, field) in zip(cols, pair):
                            with col_box:
                                _ri_categorical_chart(df, field, churn_col, f"Churn rate by {label}")
                else:
                    st.info("No common demographic or account fields were detected. The overall churn distribution is still available above.")

                tenure_col = next((c for c in df.columns if "tenure" in str(c).lower()), None)
                if tenure_col:
                    tenure = convert_numeric(df[tenure_col])
                    tenure_df = pd.DataFrame({"Tenure": tenure, "Churn": target}).dropna()
                    if not tenure_df.empty:
                        tenure_df["Tenure band"] = pd.cut(tenure_df["Tenure"], bins=[-1, 12, 24, 48, 72, float("inf")],
                                                          labels=["0–12", "13–24", "25–48", "49–72", "73+"])
                        band = tenure_df.groupby("Tenure band", observed=False)["Churn"].mean().mul(100).reset_index(name="Churn rate")
                        fig = px.bar(band, x="Tenure band", y="Churn rate", title="Churn rate by tenure",
                                     color="Churn rate", color_continuous_scale=["#0D9488", "#F59E0B", "#D65A83"])
                        fig.update_layout(coloraxis_showscale=False)
                        st.plotly_chart(_style_plotly_figure(fig), width="stretch")

    with tabs[2]:
        st.subheader("Customer insights")
        if customer_col:
            unique_customers = int(df[customer_col].nunique())
            st.metric("Unique customers", f"{unique_customers:,}")
            c1, c2 = st.columns(2)
            with c1:
                if category_col:
                    _ri_donut_chart(df, category_col, f"Customer records by {category_col}")
                else:
                    st.info("No customer category field was detected.")
            with c2:
                value_result = st.session_state.get("customer_value_result")
                if value_result is not None and "Value_Segment" in value_result.columns:
                    seg = value_result["Value_Segment"].astype(str).value_counts().reset_index()
                    seg.columns = ["Value segment", "Customers"]
                    fig = px.bar(seg, x="Value segment", y="Customers", color="Value segment",
                                 title="Customer value segments", color_discrete_sequence=_RI_CHART_COLORS)
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                else:
                    st.info("Run Customer Value or Customer Segmentation to see model-generated customer groups here.")
            if churn_col:
                _ri_categorical_chart(df, customer_col, churn_col, "Churn rate by customer (top groups)", top_n=8)
        else:
            st.info("A customer identifier was not detected. Upload a customer ID / client ID field for customer-level insights.")

    with tabs[3]:
        st.subheader("Sales and product performance")
        if sales_col:
            sales_values = convert_numeric(df[sales_col]).dropna()
            metrics = st.columns(3)
            metrics[0].metric("Total sales", f"{sales_values.sum():,.2f}")
            metrics[1].metric("Average sale", f"{sales_values.mean():,.2f}" if len(sales_values) else "N/A")
            metrics[2].metric("Transactions / rows", f"{len(sales_values):,}")
            c1, c2 = st.columns(2)
            with c1:
                if date_col:
                    if not _ri_monthly_sales_chart(df, date_col, sales_col):
                        st.info("The detected date field could not be used to create a monthly trend.")
                else:
                    st.info("No date field was detected for a time trend.")
            with c2:
                group_col = product_col or category_col
                if group_col:
                    temp = pd.DataFrame({"Item": df[group_col].astype("string").fillna("Unknown"),
                                         "Sales": convert_numeric(df[sales_col])}).dropna()
                    top = temp.groupby("Item")["Sales"].sum().nlargest(10).reset_index()
                    fig = px.bar(top, x="Sales", y="Item", orientation="h", title="Top 10 products / categories",
                                 color="Sales", color_continuous_scale=["#93C5FD", "#2563EB"])
                    fig.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                else:
                    st.info("No product or category field was detected.")
        else:
            st.info("No sales / revenue / amount field was detected. Sales visualizations are disabled for this dataset.")

    with tabs[4]:
        st.subheader("Demand and forecast insights")
        result = st.session_state.get("forecast_result")
        if result and isinstance(result, dict) and result.get("forecast") is not None:
            forecast = result["forecast"].copy()
            if {"ds", "y", "yhat"}.issubset(forecast.columns):
                forecast["ds"] = pd.to_datetime(forecast["ds"], errors="coerce")
                plot_df = forecast[["ds", "y", "yhat"]].rename(columns={"y": "Historical", "yhat": "Forecast"})
                fig = px.line(plot_df, x="ds", y=["Historical", "Forecast"], markers=True,
                              title="Historical demand vs forecast", color_discrete_sequence=["#2563EB", "#0D9488"])
                st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                future = forecast[forecast["Historical"].isna()] if "Historical" in forecast.columns else forecast.tail(6)
                st.metric("Forecasted future total", f"{pd.to_numeric(future['Forecast'], errors='coerce').sum():,.2f}")
            else:
                st.info("The stored forecast does not contain the expected date and value fields.")
        elif date_col and sales_col:
            st.info("Date and sales fields are available. Open Demand Forecast and generate a forecast to visualize it here.")
        else:
            st.info("Forecasting requires a usable date/time field and a sales/revenue/amount field.")


# ============================================================
# EXECUTIVE DASHBOARD
# ============================================================

if page == "📊 Executive Dashboard":
    _render_page_header("📊 Executive AI Intelligence Dashboard", "A business-friendly overview of the active dataset and available AI insights.")
    if _raw_active_df() is None:
        bi_demo_prompt(store_dataset, "exec")
        df = None
    else:
        df = _require_active_df()
    if df is not None:
        render_alerts(df, detect_features(df), _RI_DARK)
        render_targets(df, detect_features(df), _RI_DARK)
        render_bi_dashboard(df, features=detect_features(df), dark=_RI_DARK, prefix="exec")
        st.divider()
        _render_insight_alerts(df)
        st.divider()
        _render_capability_cards(df)

        st.divider()
        st.subheader("🔍 Dataset & Feature Detection")
        features = detect_features(df)
        details = {
            "Customer field": features.get("customer_id_first") or "Not detected",
            "Sales / Revenue field": features.get("sales_first") or "Not detected",
            "Product field": features.get("product_first") or "Not detected",
            "Churn field": features.get("churn_first") or "Not detected",
            "Date field": features.get("date_first") or "Not detected",
            "Category field": features.get("category_first") or "Not detected",
        }
        dcols = st.columns(3)
        for i, (label, value) in enumerate(details.items()):
            with dcols[i % 3]:
                st.metric(label, str(value))

        if st.session_state.get("model_results"):
            st.divider()
            st.subheader("🏆 Churn Model Performance")
            results_df = st.session_state["model_results"]["results_df"].copy()
            st.dataframe(results_df, width="stretch", hide_index=True)
            valid = results_df.dropna(subset=["F1 Score"]) if "F1 Score" in results_df else pd.DataFrame()
            if not valid.empty:
                fig = px.bar(valid, x="Model", y="F1 Score", title="F1 Score Comparison")
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                st.plotly_chart(_style_plotly_figure(fig), width="stretch")

        _render_customer_value_risk(df)

        st.divider()
        with st.expander("📚 What can I do next?", expanded=True):
            st.markdown(
                "1. **Preprocess** the data if quality issues exist.\n"
                "2. Open any **green AI module** above.\n"
                "3. Generate predictions/segmentation/forecast where compatible.\n"
                "4. Ask the **AI Assistant** questions about the current data.\n"
                "5. Export a business-ready **PDF or Excel report**."
            )


# ============================================================
# CUSTOMER SEGMENTATION
# ============================================================

if page == "👥 Customer Segmentation":
    _render_page_header("👥 AI Customer Segmentation", "Group customers using available numeric behavior features.")
    df = _df_or_demo("seg")
    if df is not None:
        render_module_overview(df, "seg", detect_features(df), _RI_DARK)
        render_rfm(df, detect_features(df), _RI_DARK)
        if not module_availability(df).get("Customer Segmentation", False):
            st.warning("⚠️ Segmentation needs at least two suitable numeric features. Try preprocessing the dataset or upload a compatible customer dataset.")
            st.info("Required: at least two meaningful numeric features. IDs, ZIP codes and latitude/longitude are excluded where possible.")
        else:
            numeric = numeric_columns_safe(df)
            st.info(f"Detected {len(numeric)} usable numeric features: {', '.join(map(str, numeric[:12]))}{'...' if len(numeric) > 12 else ''}")
            k = st.slider("Number of customer segments", 2, min(8, max(2, len(df))), 4, help="Choose how many behavioral groups to create.")
            if st.button("🚀 Run Customer Segmentation", type="primary", width="stretch"):
                try:
                    with st.spinner("Analyzing customer behavior and creating segments..."):
                        result, model, scaler = run_segmentation(df, n_clusters=k)
                    st.session_state.segmentation_result = result
                    st.session_state.segmentation_model = model
                    st.session_state.segmentation_scaler = scaler
                    st.success(f"✅ Segmentation completed with {k} clusters.")
                except Exception as exc:
                    st.error(f"❌ Segmentation could not be completed: {exc}")
                    st.caption("Try fewer clusters, remove unusable columns, or preprocess the dataset first.")

            result = st.session_state.get("segmentation_result")
            if result is not None:
                counts = result["Segment"].value_counts().sort_index().reset_index()
                counts.columns = ["Segment", "Customers"]
                c1, c2 = st.columns([1, 2])
                with c1:
                    st.subheader("Segment Distribution")
                    st.dataframe(counts, width="stretch", hide_index=True)
                with c2:
                    fig = px.bar(counts, x="Segment", y="Customers", title="Customers by Segment")
                    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")

                selected_segment = st.selectbox("Inspect a segment", ["All"] + sorted(result["Segment"].astype(str).unique().tolist()))
                display = result.reset_index()
                if selected_segment != "All":
                    display = display[display["Segment"].astype(str) == selected_segment]
                st.subheader("Segmented Customer Data")
                st.dataframe(display.head(500), width="stretch", hide_index=True)
                st.download_button("⬇️ Download Segmentation Results", result.reset_index().to_csv(index=False).encode("utf-8-sig"), "customer_segmentation.csv", "text/csv", width="stretch")


# ============================================================
# CHURN PREDICTION
# ============================================================

if page == "⚠️ Churn Prediction":
    _render_page_header("⚠️ AI Churn Prediction & Retention", "Estimate churn risk and translate model output into understandable retention actions.")
    df = _df_or_demo("churn")
    if df is not None:
        render_module_overview(df, "churn", detect_features(df), _RI_DARK)
        render_churn_drivers(df, detect_features(df), _RI_DARK)
        features = detect_features(df)
        churn_candidates = features.get("churn", [])
        if not churn_candidates:
            st.warning("⚠️ No churn target was detected.")
            st.info("This module expects a target such as Churn, Churn Label, Churn Value, Churned, Yes/No, or another binary churn field.")
        else:
            default_target = features.get("churn_first")
            target = st.selectbox("🎯 Churn target", churn_candidates, index=churn_candidates.index(default_target) if default_target in churn_candidates else 0)
            st.caption("Leakage-prone churn fields such as churn score/value/reason are excluded where applicable.")

            if st.button("🧠 Train & Compare Churn Models", type="primary", width="stretch"):
                try:
                    with st.spinner("Training and comparing classification models..."):
                        result = train_models(df, target)
                    st.session_state.model_results = result
                    st.session_state.best_model = result["best_model_info"]
                    st.session_state.best_model_name = result["best_model_name"]
                    st.session_state.churn_predictions = None
                    st.success("✅ Model training completed successfully.")
                except Exception as exc:
                    st.error(f"❌ Model training failed: {exc}")
                    st.info("Check that the target is binary and that enough usable numeric predictors are available.")

            model_results = st.session_state.get("model_results")
            if model_results:
                results_df = model_results["results_df"]
                st.subheader("🏆 Model Comparison")
                st.dataframe(results_df, width="stretch", hide_index=True)
                valid = results_df.dropna(subset=["F1 Score"]) if "F1 Score" in results_df else pd.DataFrame()
                if not valid.empty:
                    fig = px.bar(valid, x="Model", y="F1 Score", title="Model F1 Score Comparison")
                    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                st.info(f"ℹ️ The application selects **{model_results['best_model_name']}** using F1 Score first, then ROC-AUC and Accuracy. This is a model-selection rule, not a guarantee of future performance.")

                if st.button("🔮 Generate Churn Probabilities", width="stretch"):
                    try:
                        with st.spinner("Calculating customer-level churn probabilities..."):
                            predictions = generate_churn_predictions(df, model_results["best_model_info"])
                            predictions = add_retention_actions(predictions)
                        st.session_state.churn_predictions = predictions
                        st.success("✅ Churn probabilities and retention actions generated.")
                    except Exception as exc:
                        st.error(f"❌ Prediction failed: {exc}")

                predictions = st.session_state.get("churn_predictions")
                if predictions is not None:
                    high = int((predictions["Churn Risk"].astype(str) == "High").sum())
                    medium = int((predictions["Churn Risk"].astype(str) == "Medium").sum())
                    low = int((predictions["Churn Risk"].astype(str) == "Low").sum())
                    avg_prob = float(predictions["Churn Probability"].mean() * 100)
                    st.subheader("🚦 Risk Overview")
                    r1, r2, r3, r4 = st.columns(4)
                    r1.metric("🔴 High Risk", f"{high:,}")
                    r2.metric("🟡 Medium Risk", f"{medium:,}")
                    r3.metric("🟢 Low Risk", f"{low:,}")
                    r4.metric("Average Probability", f"{avg_prob:.1f}%")

                    risk_counts = pd.DataFrame({"Risk": ["Low", "Medium", "High"], "Customers": [low, medium, high]})
                    fig = px.bar(risk_counts, x="Risk", y="Customers", title="Churn Risk Distribution")
                    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")

                    st.subheader("🎯 Customer Risk Explorer")
                    customer_col = features.get("customer_id_first")
                    if customer_col and customer_col in predictions.columns:
                        choices = predictions[customer_col].dropna().astype(str).head(5000).tolist()
                        if choices:
                            selected_customer = st.selectbox("Select a customer to inspect", choices)
                            row = predictions[predictions[customer_col].astype(str) == selected_customer].head(1)
                            if not row.empty:
                                record = row.iloc[0]
                                a, b, c = st.columns(3)
                                a.metric("Churn Probability", f"{float(record['Churn Probability'])*100:.1f}%")
                                b.metric("Risk Level", str(record["Churn Risk"]))
                                c.metric("Retention Action", str(record.get("Retention Action", "Review customer")))
                                with st.expander("🔎 Why should this customer be reviewed?", expanded=True):
                                    base_cols = [c for c in predictions.columns if c not in ["Churn Probability", "Churn Risk", "Retention Action"]]
                                    shown = []
                                    for col in base_cols[:20]:
                                        shown.append({"Feature": col, "Value": record[col]})
                                    st.dataframe(pd.DataFrame(shown), width="stretch", hide_index=True)

                    st.subheader("Customer Risk Results")
                    st.dataframe(predictions.head(500), width="stretch", hide_index=True)
                    st.download_button("⬇️ Download Churn Results", predictions.to_csv(index=False).encode("utf-8-sig"), "churn_predictions.csv", "text/csv", width="stretch")


# ============================================================
# CUSTOMER VALUE
# ============================================================

if page == "💎 Customer Value":
    _render_page_header("💎 Customer Value Analysis", "Understand customer contribution and identify valuable groups.")
    df = _df_or_demo("value")
    if df is not None:
        render_module_overview(df, "value", detect_features(df), _RI_DARK)
        render_customer360(df, detect_features(df), _RI_DARK)
        render_cohort(df, detect_features(df), _RI_DARK)
        if not module_availability(df).get("Customer Value", False):
            st.warning("⚠️ Customer Value requires a customer identifier and a sales/revenue/amount field.")
        else:
            try:
                value = customer_value_analysis(df)
                st.session_state["customer_value_result"] = value
                total = float(value["Total_Value"].sum())
                avg = float(value["Total_Value"].mean())
                high_count = int((value["Value_Segment"].astype(str).str.lower().str.contains("high")).sum())
                c1, c2, c3 = st.columns(3)
                c1.metric("Customers", f"{len(value):,}")
                c2.metric("Total Customer Value", f"{total:,.2f}")
                c3.metric("Average Customer Value", f"{avg:,.2f}")
                counts = value["Value_Segment"].astype(str).value_counts().reset_index()
                counts.columns = ["Segment", "Customers"]
                st.subheader("Value Segment Distribution")
                fig = px.bar(counts, x="Segment", y="Customers", title="Customers by Value Segment")
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                st.dataframe(value.head(500), width="stretch", hide_index=True)
                st.download_button("⬇️ Download Customer Value", value.to_csv(index=False).encode("utf-8-sig"), "customer_value.csv", "text/csv", width="stretch")
                if high_count:
                    st.info(f"💡 {high_count:,} customer(s) fall into the detected high-value group. Combine this result with Churn Prediction to identify retention priorities.")
            except Exception as exc:
                st.error(f"❌ Customer Value is not available for this dataset: {exc}")


# ============================================================
# SALES ANALYTICS
# ============================================================

if page == "📈 Sales Analytics":
    _render_page_header("📈 Sales Analytics", "Track revenue, transaction value and time-based sales patterns.")
    df = _df_or_demo("sales")
    if df is not None:
        render_module_overview(df, "sales", detect_features(df), _RI_DARK)
        render_whatif(df, detect_features(df), _RI_DARK)
        if not module_availability(df).get("Sales Analytics", False):
            st.warning("⚠️ No sales/revenue/amount field was detected.")
        else:
            try:
                sales = sales_analysis(df)
                sales_series = convert_numeric(df[sales["sales_column"]]).dropna()
                transaction_count = len(sales_series)
                c1, c2, c3 = st.columns(3)
                c1.metric("Total Sales / Revenue", f"{sales['total_sales']:,.2f}")
                c2.metric("Average Transaction", f"{sales['average_sales']:,.2f}")
                c3.metric("Transactions", f"{transaction_count:,}")
                if not sales["monthly"].empty:
                    st.subheader("📈 Monthly Sales Trend")
                    monthly = sales["monthly"].copy()
                    monthly["Date"] = pd.to_datetime(monthly["Date"])
                    fig = px.line(monthly, x="Date", y="Sales", markers=True, title="Monthly Sales Trend")
                    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                    st.dataframe(monthly, width="stretch", hide_index=True)
                else:
                    st.info("ℹ️ No usable date field was detected, so the page is showing aggregate sales metrics only.")

                # Top category/product breakdown when available.
                features = detect_features(df)
                group_col = features.get("product_first") or features.get("category_first")
                if group_col:
                    temp = df[[group_col, sales["sales_column"]]].copy()
                    temp[sales["sales_column"]] = convert_numeric(temp[sales["sales_column"]])
                    top = temp.groupby(group_col, dropna=False)[sales["sales_column"]].sum().reset_index().sort_values(sales["sales_column"], ascending=False).head(10)
                    top.columns = ["Item", "Sales"]
                    st.subheader("🏆 Top Products / Categories")
                    fig = px.bar(top, x="Item", y="Sales", title="Top 10 by Sales")
                    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                    st.dataframe(top, width="stretch", hide_index=True)
                st.download_button("⬇️ Download Sales Summary", sales["monthly"].to_csv(index=False).encode("utf-8-sig"), "sales_summary.csv", "text/csv", width="stretch")
            except Exception as exc:
                st.error(f"❌ Sales Analytics is not available for this dataset: {exc}")


# ============================================================
# DEMAND FORECAST
# ============================================================

if page == "🔮 Demand Forecast":
    _render_page_header("🔮 Demand Forecasting", "Estimate future demand when both a usable date and sales field are available.")
    df = _df_or_demo("forecast")
    if df is not None:
        render_module_overview(df, "forecast", detect_features(df), _RI_DARK)
        if not module_availability(df).get("Demand Forecast", False):
            st.warning("⚠️ Demand Forecast requires both a date/time field and a sales/revenue/amount field.")
            features = detect_features(df)
            st.write(f"Date field detected: **{features.get('date_first') or 'No'}**")
            st.write(f"Sales field detected: **{features.get('sales_first') or 'No'}**")
        else:
            periods = st.slider("Forecast horizon (months)", 1, 24, 6, help="Number of future monthly periods to estimate.")
            if st.button("🔮 Generate Forecast", type="primary", width="stretch"):
                try:
                    with st.spinner("Generating forecast..."):
                        forecast_result = demand_forecast(df, periods=periods)
                    st.session_state["forecast_result"] = forecast_result
                    st.success(f"✅ Forecast generated using {forecast_result['method']}.")
                except Exception as exc:
                    st.error(f"❌ Forecast failed: {exc}")
                    st.info("Try preprocessing the dataset and ensure the date and sales fields contain enough observations.")
            result = st.session_state.get("forecast_result")
            if result:
                st.info(f"Forecasting method: **{result['method']}**")
                forecast = result["forecast"].copy()
                forecast["ds"] = pd.to_datetime(forecast["ds"])
                chart_df = forecast[["ds", "y", "yhat"]].copy().rename(columns={"y": "Historical", "yhat": "Forecast"})
                fig = px.line(chart_df, x="ds", y=["Historical", "Forecast"], markers=True, title="Historical vs Forecast")
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                st.plotly_chart(_style_plotly_figure(fig), width="stretch")
                future = forecast.tail(periods)
                st.subheader("📌 Forecast Summary")
                c1, c2 = st.columns(2)
                c1.metric("Forecast Periods", periods)
                c2.metric("Expected Future Demand", f"{future['yhat'].sum():,.2f}")
                st.dataframe(forecast.tail(periods + 12), width="stretch", hide_index=True)
                st.download_button("⬇️ Download Forecast", forecast.to_csv(index=False).encode("utf-8-sig"), "sales_forecast.csv", "text/csv", width="stretch")


# ============================================================
# PRODUCT RECOMMENDATIONS
# ============================================================

if page == "🛒 Recommendations":
    _render_page_header("🛒 Product Recommendations", "Generate product suggestions from customer-product interaction data.")
    df = _df_or_demo("recs")
    if df is not None:
        render_module_overview(df, "recs", detect_features(df), _RI_DARK)
        features = detect_features(df)
        if not module_availability(df).get("Recommendations", False):
            st.warning("⚠️ Recommendations requires customer ID and product/item/SKU fields.")
        else:
            customer_col = features["customer_id_first"]
            customers = df[customer_col].dropna().astype(str).unique().tolist()
            selected_customer = st.selectbox("👤 Select customer", customers[:5000])
            top_n = st.slider("Number of recommendations", 3, 15, 5)
            if st.button("✨ Generate Recommendations", type="primary", width="stretch"):
                try:
                    with st.spinner("Finding relevant products..."):
                        recs, method = product_recommendation(df, selected_customer, top_n=top_n)
                    st.session_state["recommendation_result"] = recs
                    st.session_state["recommendation_method"] = method
                    st.session_state["recommendation_customer"] = selected_customer
                except Exception as exc:
                    st.error(f"❌ Recommendation failed: {exc}")
                    st.info("Make sure the dataset contains enough customer-product interactions.")
            recs = st.session_state.get("recommendation_result")
            if recs is not None:
                st.success(f"✅ Recommendation method: {st.session_state.get('recommendation_method', 'Available method')}")
                st.subheader(f"Recommended products for {st.session_state.get('recommendation_customer', selected_customer)}")
                st.dataframe(recs, width="stretch", hide_index=True)
                st.caption("Recommendations are generated from the interaction patterns available in the selected dataset.")
                st.download_button("⬇️ Download Recommendations", recs.to_csv(index=False).encode("utf-8-sig"), "product_recommendations.csv", "text/csv", width="stretch")



# ============================================================
# INSIGHT DASHBOARDS — DYNAMIC, DATASET-AWARE
# ============================================================

if page == "🎨 Insight Dashboards":
    _render_page_header(
        "🎨 Insight Dashboards",
        "Explore polished, interactive dashboards generated from the fields available in your active dataset."
    )
    df = _require_active_df()
    if df is not None:
        detected = detect_features(df)
        st.caption(
            f"Dataset type: {detect_dataset_type(df)}  ·  "
            f"{len(df):,} records  ·  {len(df.columns):,} fields"
        )
        _render_insight_dashboards(df)
        with st.expander("How these dashboards are generated"):
            st.write(
                "Charts are created from columns detected in your active dataset. "
                "A chart or module is shown only when the required fields are available. "
                "Missing fields are not replaced with invented values. "
                "Use the global filters above to narrow the current analysis."
            )


# ============================================================
# VISUAL ANALYTICS — SELF-SERVICE CHART & DASHBOARD BUILDER
# ============================================================

if page == "📈 Visual Analytics":
    _render_page_header(
        "📈 Visual Analytics Studio",
        "Build charts, arrange a dashboard, and export your visual analysis."
    )
    df = _get_active_df()
    if df is None or df.empty:
        st.info("Upload and activate a dataset in Data Center to start building visualizations.")
    else:
        st.caption(
            f"Active dataset: {st.session_state.get('active_dataset_name', 'Dataset')} · "
            f"{len(df):,} rows · {len(df.columns)} fields"
        )
        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
        categorical_cols = [
            c for c in df.columns
            if c not in numeric_cols and not pd.api.types.is_datetime64_any_dtype(df[c])
        ]
        date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
        try:
            for c in detect_date_columns(df):
                if c not in date_cols:
                    date_cols.append(c)
        except Exception:
            pass

        agg_map = {
            "Sum": "sum", "Average": "mean", "Count": "count",
            "Median": "median", "Minimum": "min", "Maximum": "max"
        }

        def _va_make_figure(source_df, cfg):
            """Rebuild a chart from a saved configuration and the active dataset."""
            chart_kind = cfg.get("type", "Bar")
            x = cfg.get("x")
            y = cfg.get("y")
            color = cfg.get("color")
            color = color if color in source_df.columns and color != "None" else None
            work = source_df.copy()
            fcol = cfg.get("filter_col")
            fvals = cfg.get("filter_values") or []
            if fcol in work.columns and fvals:
                work = work[work[fcol].astype(str).isin([str(v) for v in fvals])]
            if work.empty:
                raise ValueError("No rows remain after applying this chart's filter.")

            if chart_kind == "Histogram":
                if x not in work.columns:
                    raise ValueError("The histogram field is not present in the active dataset.")
                fig = px.histogram(work, x=x, color=color, title=f"Distribution of {x}")
                chart_data = work[[x] + ([color] if color else [])].copy()
            elif chart_kind == "Scatter":
                if x not in work.columns or y not in work.columns:
                    raise ValueError("The selected X or Y field is not present in the active dataset.")
                fig = px.scatter(work, x=x, y=y, color=color, title=f"{y} vs {x}", opacity=.78)
                chart_data = work[[x, y] + ([color] if color and color not in [x, y] else [])].copy()
            elif chart_kind == "Box":
                if y not in work.columns:
                    raise ValueError("The selected measure is not present in the active dataset.")
                fig = px.box(work, x=x if x in work.columns and x != y else None, y=y, color=color, title=f"Distribution of {y}")
                chart_data = work[[c for c in [x, y, color] if c and c in work.columns]].copy()
            else:
                if x not in work.columns or y not in work.columns:
                    raise ValueError("The selected category or measure is not present in the active dataset.")
                func = agg_map.get(cfg.get("aggregation", "Sum"), "sum")
                group_fields = [x] + ([color] if color and color != x and chart_kind != "Pie" else [])
                grouped = work.groupby(group_fields, dropna=False)[y].agg(func).reset_index()
                grouped = grouped.sort_values(y, ascending=False if chart_kind == "Pie" else True).head(500)
                if chart_kind == "Pie":
                    grouped = grouped.head(30)
                    fig = px.pie(grouped, names=x, values=y, title=f"{cfg.get('aggregation', 'Sum')} of {y} by {x}", hole=.38)
                elif chart_kind == "Line":
                    fig = px.line(grouped, x=x, y=y, color=color if color in grouped.columns else None, markers=True, title=f"{y} by {x}")
                elif chart_kind == "Area":
                    fig = px.area(grouped, x=x, y=y, color=color if color in grouped.columns else None, title=f"{y} by {x}")
                else:
                    fig = px.bar(grouped, x=x, y=y, color=color if color in grouped.columns else None, title=f"{cfg.get('aggregation', 'Sum')} of {y} by {x}")
                chart_data = grouped
            fig.update_layout(
                template="plotly_white", margin=dict(l=18, r=18, t=58, b=18),
                legend_title_text="", hovermode="closest"
            )
            return fig, chart_data

        st.subheader("🛠️ 1. Chart Builder")
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            chart_type = c1.selectbox(
                "Chart type", ["Bar", "Line", "Area", "Pie", "Scatter", "Histogram", "Box"],
                key="va_chart_type"
            )
            x_options = list(dict.fromkeys(categorical_cols + date_cols + numeric_cols))
            x_col = c2.selectbox("X-axis / Category", x_options, key="va_x") if x_options else None
            y_col = c3.selectbox("Y-axis / Measure", numeric_cols, key="va_y") if numeric_cols and chart_type not in ["Histogram"] else (numeric_cols[0] if numeric_cols else None)

            f1, f2, f3 = st.columns(3)
            filter_col = f1.selectbox("Optional chart filter", ["No filter"] + list(df.columns), key="va_filter_col")
            aggregation = f2.selectbox("Aggregation", list(agg_map.keys()), key="va_agg")
            color_col = f3.selectbox("Color / Series", ["None"] + categorical_cols, key="va_color")
            filter_values = []
            if filter_col != "No filter":
                available_values = sorted(df[filter_col].dropna().astype(str).unique().tolist())[:500]
                filter_values = st.multiselect(
                    f"Values to include from {filter_col}", available_values,
                    default=available_values[:min(10, len(available_values))], key="va_filter_values"
                )

            current_cfg = {
                "type": chart_type,
                "x": y_col if chart_type == "Histogram" else x_col,
                "y": y_col,
                "aggregation": aggregation,
                "color": color_col,
                "filter_col": None if filter_col == "No filter" else filter_col,
                "filter_values": filter_values,
                "title": ""
            }
            if chart_type == "Histogram":
                current_cfg["y"] = None
            if chart_type in ["Pie", "Bar", "Line", "Area", "Scatter", "Box"] and not x_col:
                st.warning("Select an X-axis/category field.")
            elif chart_type != "Histogram" and not y_col:
                st.warning("This chart type needs at least one numeric column. Check your dataset field types.")
            else:
                try:
                    fig, chart_data = _va_make_figure(df, current_cfg)
                    st.plotly_chart(_style_plotly_figure(fig), width="stretch", key="va_preview_chart")
                    with st.expander("Preview chart data", expanded=False):
                        st.dataframe(chart_data.head(200), width="stretch", hide_index=True)
                    c_dl1, c_dl2 = st.columns(2)
                    c_dl1.download_button(
                        "⬇️ Download chart data (CSV)",
                        chart_data.to_csv(index=False).encode("utf-8-sig"),
                        "visual_analytics_data.csv", "text/csv", width="stretch"
                    )
                    c_dl2.download_button(
                        "⬇️ Download chart (HTML)",
                        fig.to_html(include_plotlyjs="cdn", full_html=True).encode("utf-8"),
                        "visual_analytics_chart.html", "text/html", width="stretch"
                    )
                except Exception as exc:
                    st.error(f"Chart could not be generated: {exc}")

            if st.button("➕ Add chart to My Dashboard", type="primary", key="va_save_chart"):
                try:
                    _fig_check, _data_check = _va_make_figure(df, current_cfg)
                    st.session_state.setdefault("custom_charts", []).append(current_cfg.copy())
                    st.success("Chart added to My Dashboard.")
                except Exception as exc:
                    st.error(f"Cannot save this chart yet: {exc}")

        st.divider()
        st.subheader("🧩 2. My Dashboard")
        saved_charts = st.session_state.setdefault("custom_charts", [])
        d1, d2, d3 = st.columns([1, 1, 2])
        dashboard_columns = d1.selectbox("Dashboard layout", [1, 2, 3], index=2, key="va_dashboard_columns")
        if d2.button("🗑️ Clear dashboard", key="va_clear_saved", width="stretch"):
            st.session_state["custom_charts"] = []
            st.rerun()
        accounts.render_dashboard_tools()
        if saved_charts:
            with st.expander("↕️ Arrange dashboard charts", expanded=False):
                chart_labels = [f"{i + 1}. {cfg.get('title') or cfg.get('type', 'Chart')} — {cfg.get('x', 'Distribution')}" for i, cfg in enumerate(saved_charts)]
                selected_chart_label = st.selectbox("Choose a chart", chart_labels, key="va_reorder_chart")
                selected_chart_index = chart_labels.index(selected_chart_label)
                move_left, move_right, remove_selected = st.columns(3)
                if move_left.button("← Move earlier", disabled=selected_chart_index == 0, key="va_move_left", width="stretch"):
                    saved_charts[selected_chart_index - 1], saved_charts[selected_chart_index] = saved_charts[selected_chart_index], saved_charts[selected_chart_index - 1]
                    st.rerun()
                if move_right.button("Move later →", disabled=selected_chart_index == len(saved_charts) - 1, key="va_move_right", width="stretch"):
                    saved_charts[selected_chart_index + 1], saved_charts[selected_chart_index] = saved_charts[selected_chart_index], saved_charts[selected_chart_index + 1]
                    st.rerun()
                if remove_selected.button("Remove selected", key="va_remove_selected", width="stretch"):
                    saved_charts.pop(selected_chart_index)
                    st.rerun()
            dashboard_payload = {
                "format": "retail_intelligence_dashboard_v1",
                "charts": saved_charts
            }
            d3.download_button(
                "⬇️ Export dashboard layout (JSON)",
                json.dumps(dashboard_payload, ensure_ascii=False, indent=2).encode("utf-8"),
                "dashboard_layout.json", "application/json", width="stretch"
            )
            imported = st.file_uploader("Import a saved dashboard layout (JSON)", type=["json"], key="va_import_dashboard")
            if imported is not None:
                if st.button("Import dashboard layout", key="va_import_dashboard_btn"):
                    try:
                        payload = json.load(imported)
                        configs = payload.get("charts", []) if isinstance(payload, dict) else []
                        if not isinstance(configs, list):
                            raise ValueError("JSON must contain a charts list.")
                        valid = [c for c in configs if isinstance(c, dict) and c.get("type") in ["Bar", "Line", "Area", "Pie", "Scatter", "Histogram", "Box"]]
                        st.session_state["custom_charts"] = valid
                        st.success(f"Imported {len(valid)} chart configuration(s).")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Dashboard import failed: {exc}")

            for idx in range(0, len(saved_charts), dashboard_columns):
                cols = st.columns(dashboard_columns)
                for offset, col in enumerate(cols):
                    chart_index = idx + offset
                    if chart_index >= len(saved_charts):
                        continue
                    cfg = saved_charts[chart_index]
                    with col:
                        with st.container(border=True):
                            st.caption(f"Chart {chart_index + 1} · {cfg.get('type', 'Chart')}")
                            try:
                                fig, chart_data = _va_make_figure(df, cfg)
                                st.plotly_chart(_style_plotly_figure(fig), width="stretch", key=f"saved_chart_{chart_index}")
                                st.download_button(
                                    "CSV", chart_data.to_csv(index=False).encode("utf-8-sig"),
                                    f"dashboard_chart_{chart_index + 1}.csv", "text/csv",
                                    key=f"saved_csv_{chart_index}", width="stretch"
                                )
                            except Exception as exc:
                                st.warning(f"This chart needs attention: {exc}")
                            if st.button("Remove chart", key=f"remove_chart_{chart_index}", width="stretch"):
                                st.session_state["custom_charts"].pop(chart_index)
                                st.rerun()
            st.caption("Dashboard layouts stay in the current session (no permanent workspace storage is enabled). Export the JSON layout to keep a copy and import it in a later session.")
        else:
            st.info("Your dashboard is empty. Build a chart above and choose 'Add chart to My Dashboard'.")

        st.divider()
        st.subheader("📤 3. Export full active dataset")
        e1, e2 = st.columns(2)
        e1.download_button(
            "Download active dataset (CSV)", df.to_csv(index=False).encode("utf-8-sig"),
            "active_dataset.csv", "text/csv", width="stretch"
        )
        try:
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name="Active Dataset")
            e2.download_button(
                "Download active dataset (Excel)", excel_buffer.getvalue(),
                "active_dataset.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch"
            )
        except Exception:
            e2.info("Excel export needs openpyxl. Install it from requirements.txt.")


# ============================================================
# AI ASSISTANT
# ============================================================

if page == "🤖 AI Assistant":
    _render_page_header("🤖 AI Business Assistant", "Ask questions about the active dataset and analyses available in the current session.")
    df = _get_active_df()
    if df is None:
        st.info("📂 Upload and activate a dataset from Data Center to start the AI Assistant.")
    else:
        render_assistant_page(
            df, detect_features(df), business_assistant, _RI_DARK,
            st.session_state.get("active_dataset_name", "active dataset"),
            {k: "available" for k in ("model_results", "churn_predictions", "segmentation_result", "forecast_result") if st.session_state.get(k) is not None},
        )


# ============================================================
# REPORTS
# ============================================================

if page == "📑 Reports":
    _render_page_header("📑 Business Reports", "Generate a shareable summary of the current dataset and completed analyses.")
    df = _get_active_df()
    if df is None:
        st.info("📂 Upload and activate a dataset from Data Center before generating reports.")
    else:
        st.session_state["report_opened"] = True
        _sess = {k: st.session_state.get(k) for k in ("model_results", "churn_predictions", "segmentation_result",
                                                      "customer_value_result", "forecast_result", "recommendation_result")}
        _tables = {}
        if st.session_state.get("model_results"):
            _tables["Churn model comparison"] = st.session_state["model_results"]["results_df"]
        if st.session_state.get("churn_predictions") is not None:
            _tables["Churn risk (first 50 records)"] = st.session_state["churn_predictions"].head(50)
        if st.session_state.get("segmentation_result") is not None:
            _tables["Customer segmentation (first 50 records)"] = st.session_state["segmentation_result"].head(50)
        render_reports_page(df, detect_features(df), _RI_DARK, dataset_profile(df), detect_dataset_type(df),
                            st.session_state.get("active_dataset_name", "dataset"), create_excel_report, create_pdf_report, _tables, _sess)
        st.divider()
        _render_insight_alerts(df)

        if st.session_state.get("model_results"):
            st.subheader("🏆 Current Churn Model")
            st.dataframe(st.session_state["model_results"]["results_df"], width="stretch", hide_index=True)
        if st.session_state.get("churn_predictions") is not None:
            st.subheader("🚦 Churn Risk Snapshot")
            preds = st.session_state["churn_predictions"]
            st.dataframe(preds.head(100), width="stretch", hide_index=True)
        if st.session_state.get("segmentation_result") is not None:
            st.subheader("👥 Segmentation Snapshot")
            st.dataframe(st.session_state["segmentation_result"].head(100), width="stretch", hide_index=True)

# ---- persist for signed-in users (saved datasets, language, theme)
accounts.autosave(st.session_state.get("dataset_library", {}))
_u = st.session_state.get("user")
if _u and (_u.get("lang") != st.session_state.get("lang") or _u.get("theme") != st.session_state.get("theme_mode", "Light")):
    accounts.save_settings(_u["id"], st.session_state.get("lang", "en"), st.session_state.get("theme_mode", "Light"))
    _u["lang"], _u["theme"] = st.session_state.get("lang", "en"), st.session_state.get("theme_mode", "Light")
render_footer(_RI_DARK)

# ---- final premium theme layer (must stay last so it wins the CSS cascade)
render_premium_theme(_RI_DARK)
