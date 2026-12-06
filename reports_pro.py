"""
reports_pro.py - upgraded Reports page.

* Plain-language Executive Summary (findings + recommended actions) generated from the data.
* Interactive, printable HTML report (KPI cards, charts, tables) - open it in any browser or "Print > Save as PDF".
* Existing Excel and PDF exports are kept.
"""
import html
from datetime import datetime

import pandas as pd
import streamlit as st

from bi_dashboard import (LIGHT, PALETTE, _css, _ctx, _fmt, _kpi, _kpis, _theme, auto_insights, b_churn_cat, b_churn_driver,
                          b_churn_pie, b_custtable, b_donut, b_group, b_pareto, b_top, b_topcust, b_trend,
                          render_module_overview)

SECTIONS = ["Executive summary", "Key metrics", "Revenue & trend", "Breakdown", "Customers", "Churn", "Data quality",
            "Data preview", "Analysis results"]
LEVEL = {"good": ("#16a34a", "#dcfce7"), "bad": ("#dc2626", "#fee2e2"), "info": ("#2563eb", "#dbeafe")}


# ------------------------------------------------------------------ narrative
def recommended_actions(df, features, session=None):
    session = session or {}
    c = _ctx(df, features)
    acts = []
    if c["delta"] is not None and c["delta"] < 0:
        acts.append("Investigate last month's decline: check stock-outs, pricing changes and campaign timing.")
    if c["cat"]:
        g = c["m"].groupby(df[c["cat"]].astype(str)).sum().sort_values(ascending=False)
        if len(g) > 1 and g.sum() and g.iloc[0] / g.sum() > .5:
            acts.append(f"Reduce dependence on '{g.index[0]}' ({g.iloc[0] / g.sum() * 100:.0f}% of {c['measure']}) by promoting other {c['cat']} values.")
    if c["flag"] is not None and c["flag"].mean() >= .15:
        extra = ""
        if c["cat"]:
            r = (c["flag"].groupby(df[c["cat"]].astype(str)).mean() * 100).sort_values(ascending=False)
            extra = f" Start with {c['cat']} '{r.index[0]}' ({r.iloc[0]:.0f}% churn)."
        acts.append(f"Churn is {c['flag'].mean() * 100:.0f}%: launch a retention offer for at-risk customers.{extra}")
    tb = c["cust_tbl"]
    if tb is not None and len(tb) >= 10 and tb["sum"].sum():
        k = max(1, int(len(tb) * .1))
        if tb["sum"].head(k).sum() / tb["sum"].sum() > .5:
            acts.append("A small group of customers drives most of the value: create a VIP loyalty programme to protect them.")
    if df.isna().mean().mean() > .05 or df.duplicated().sum():
        acts.append("Clean missing values and duplicates in Data Preprocessing before building models.")
    if c["flag"] is not None and session.get("churn_predictions") is None:
        acts.append("Run Churn Prediction to get customer-level risk scores.")
    if session.get("segmentation_result") is None:
        acts.append("Run Customer Segmentation to design targeted campaigns for each group.")
    return acts[:6] or ["Your data looks healthy. Keep monitoring the dashboard monthly."]


def summary_text(title, items, actions):
    lines = [title, ""] + [f"- {tx}" for _, tx, _ in items] + ["", "Recommended actions:"] + [f"{i}. {a}" for i, a in enumerate(actions, 1)]
    return "\n".join(lines)


# ------------------------------------------------------------------ HTML report
def _tbl(df, n=25):
    return df.head(n).to_html(classes="tbl", index=False, border=0, na_rep="", float_format=lambda v: f"{v:,.2f}")


def build_html_report(title, org, author, df, features, sections, extra_tables=None, offline=False, session=None):
    c = _ctx(df, features)
    t = LIGHT
    first = [True]

    def fig_html(fig):
        if fig is None:
            return ""
        fig.update_layout(height=340)
        inc = (True if offline else "cdn") if first[0] else False
        first[0] = False
        return f"<div class='chart'>{fig.to_html(full_html=False, include_plotlyjs=inc, config={'displaylogo': False})}</div>"

    def grid(*figs):
        parts = [fig_html(f) for f in figs if f is not None]
        return f"<div class='grid2'>{''.join(parts)}</div>" if parts else ""

    items = auto_insights(df, features, limit=10)
    acts = recommended_actions(df, features, session)
    body = []
    if "Executive summary" in sections:
        li = "".join(f"<li class='{lv}'><span>{ic}</span><div>{html.escape(tx)}</div></li>" for ic, tx, lv in items)
        ac = "".join(f"<li>{html.escape(a)}</li>" for a in acts)
        body.append(f"<h2>Executive summary</h2><ul class='ins'>{li}</ul><h3>Recommended actions</h3><ol class='act'>{ac}</ol>")
    if "Key metrics" in sections:
        body.append(f"<h2>Key metrics</h2><div class='bi-kpis'>{''.join(_kpis(c, 'exec'))}</div>")
    if "Revenue & trend" in sections and c["monthly"] is not None:
        body.append("<h2>Revenue &amp; trend</h2>" + grid(b_trend(c, t)))
    if "Breakdown" in sections:
        body.append("<h2>Breakdown</h2>" + grid(b_donut(c, t), b_group(c, t)) + grid(b_top(c, t)))
    if "Customers" in sections and c["cust_tbl"] is not None:
        out = grid(b_pareto(c, t), b_topcust(c, t))
        tb = b_custtable(c, t)
        body.append("<h2>Customers</h2>" + out + (_tbl(tb, 10) if tb is not None else ""))
    if "Churn" in sections and c["flag"] is not None:
        body.append("<h2>Customer churn</h2>" + grid(b_churn_driver(c, t), b_churn_pie(c, t)) + grid(b_churn_cat(c, t)))
    if "Data quality" in sections:
        q = pd.DataFrame({"Column": df.columns.astype(str), "Type": [str(x) for x in df.dtypes],
                          "Missing %": (df.isna().mean() * 100).round(1).values, "Unique values": df.nunique().values})
        body.append(f"<h2>Data quality</h2><p>{len(df):,} rows, {len(df.columns)} columns, {int(df.duplicated().sum()):,} duplicate rows.</p>{_tbl(q, 60)}")
    if "Data preview" in sections:
        body.append(f"<h2>Data preview</h2>{_tbl(df, 15)}")
    if "Analysis results" in sections and extra_tables:
        for name, d in extra_tables.items():
            if d is not None and len(d):
                body.append(f"<h2>{html.escape(name)}</h2>{_tbl(d, 40)}")

    css = _css(t) + """
<style>
body{font-family:'Segoe UI',Inter,system-ui,sans-serif;background:#f3f6fb;color:#14243b;margin:0}
.wrap{max-width:1100px;margin:0 auto;padding:24px}
.cover{background:linear-gradient(135deg,#0a1530,#1d4ed8 60%,#0ea5e9);color:#fff;border-radius:18px;padding:34px 36px;margin-bottom:22px}
.cover h1{margin:0 0 6px;font-size:2rem}.cover p{margin:2px 0;opacity:.85}
h2{margin:30px 0 10px;font-size:1.25rem;border-left:5px solid #2563eb;padding-left:10px}h3{margin:18px 0 6px}
.ins{list-style:none;padding:0;margin:0;display:grid;gap:8px}
.ins li{display:flex;gap:12px;align-items:flex-start;padding:12px 14px;border-radius:12px;background:#fff;border:1px solid #e3eaf3;border-left:5px solid #2563eb}
.ins li.good{border-left-color:#16a34a}.ins li.bad{border-left-color:#dc2626}
.act li{margin:6px 0}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px;margin:10px 0}
.chart{background:#fff;border:1px solid #e3eaf3;border-radius:14px;padding:8px}
.tbl{border-collapse:collapse;width:100%;background:#fff;font-size:.85rem;margin:8px 0}
.tbl th,.tbl td{padding:7px 10px;border-bottom:1px solid #e3eaf3;text-align:left}.tbl th{background:#eef3fb}
.foot{margin-top:34px;color:#667;font-size:.8rem;text-align:center}
.btn{background:#2563eb;color:#fff;border:0;border-radius:10px;padding:9px 16px;font-weight:700;cursor:pointer}
@media print{.noprint{display:none}h2,.chart,.ins li{break-inside:avoid}body{background:#fff}}
</style>"""
    stamp = datetime.now().strftime("%d %b %Y, %H:%M")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title>{css}</head><body><div class='wrap'>"
            f"<div class='cover'><h1>{html.escape(title)}</h1><p>{html.escape(org)}</p><p>Prepared by {html.escape(author)} · {stamp}</p>"
            f"<p>{len(df):,} records · {len(df.columns)} fields</p></div>"
            f"<p class='noprint'><button class='btn' onclick='window.print()'>Print / Save as PDF</button></p>"
            f"{''.join(body)}<div class='foot'>Generated by Retail Intelligence Studio</div></div></body></html>")


# ------------------------------------------------------------------ page
def render_reports_page(df, features, dark, profile, dataset_type, dataset_name, excel_fn, pdf_fn, extra_tables=None, session=None):
    t = _theme(dark)
    st.markdown(_css(t) + f"""<style>
.bi-ins{{display:flex;gap:12px;align-items:flex-start;padding:12px 16px;border-radius:12px;background:{t['card']};border:1px solid {t['line']};
border-left:5px solid #2563eb;margin-bottom:8px;color:{t['ink']}}}
.bi-ins.good{{border-left-color:#16a34a}}.bi-ins.bad{{border-left-color:#dc2626}}.bi-ins .i{{font-size:1.2rem}}
</style>""", unsafe_allow_html=True)
    items = auto_insights(df, features, limit=10)
    acts = recommended_actions(df, features, session)

    st.markdown("<div class='bi-kpis'>" + "".join([
        _kpi("Dataset", str(dataset_name)[:22], accent=PALETTE[0], note=str(dataset_type)),
        _kpi("Records", f"{profile['rows']:,}", accent=PALETTE[1], note=f"{profile['columns']} columns"),
        _kpi("Data quality", f"{profile['quality_score']}/100", accent=PALETTE[2], note="higher is better"),
        _kpi("Findings", f"{len(items)}", accent=PALETTE[4], note=f"{len(acts)} recommended actions"),
    ]) + "</div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📝 Executive summary", "📊 Visual report", "📤 Export & share"])
    with tab1:
        st.markdown("<div class='bi-sec'>Key findings</div>", unsafe_allow_html=True)
        for ic, tx, lv in items:
            st.markdown(f"<div class='bi-ins {lv}'><span class='i'>{ic}</span><div>{html.escape(tx)}</div></div>", unsafe_allow_html=True)
        st.markdown("<div class='bi-sec'>Recommended actions</div>", unsafe_allow_html=True)
        for i, a in enumerate(acts, 1):
            st.markdown(f"<div class='bi-ins'><span class='i'>{i}</span><div>{html.escape(a)}</div></div>", unsafe_allow_html=True)
        with st.expander("Copy-ready summary (paste into email or chat)"):
            st.code(summary_text(f"Business summary - {dataset_name}", items, acts), language=None)
    with tab2:
        render_module_overview(df, "exec", features, dark)
    with tab3:
        c1, c2 = st.columns(2)
        title = c1.text_input("Report title", value=f"Business Intelligence Report - {dataset_name}", key="rep_title")
        org = c2.text_input("Organisation", value="", key="rep_org", placeholder="Your company name")
        author = c1.text_input("Prepared by", value="", key="rep_author", placeholder="Your name")
        chosen = c2.multiselect("Sections to include", SECTIONS, default=SECTIONS[:-1] + (["Analysis results"] if extra_tables else []), key="rep_sections")
        offline = st.checkbox("Make the HTML report work offline (larger file)", value=False, key="rep_offline")
        st.markdown("<div class='bi-sec'>Download</div>", unsafe_allow_html=True)
        d1, d2, d3 = st.columns(3)
        with d1:
            try:
                page = build_html_report(title, org or "-", author or "-", df, features, chosen, extra_tables, offline, session)
                st.download_button("🌐 Interactive HTML report", page, "Business_Report.html", "text/html", type="primary", width="stretch")
                st.caption("Open in any browser. Use Print > Save as PDF for a polished PDF.")
            except Exception as exc:
                st.error(f"HTML report failed: {exc}")
        with d2:
            try:
                st.download_button("📗 Excel workbook", excel_fn().getvalue(), "AI_Customer_Intelligence_Report.xlsx",
                                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
                st.caption("Data and analysis tables in separate sheets.")
            except Exception as exc:
                st.error(f"Excel report failed: {exc}")
        with d3:
            try:
                st.download_button("📕 PDF summary", pdf_fn().getvalue(), "AI_Customer_Intelligence_Report.pdf", "application/pdf", width="stretch")
                st.caption("Compact PDF with key numbers.")
            except Exception as exc:
                st.error(f"PDF report failed: {exc}")
        st.markdown("<div class='bi-sec'>Analyses included automatically when available</div>", unsafe_allow_html=True)
        ready = [("Churn model", "model_results"), ("Churn predictions", "churn_predictions"), ("Segmentation", "segmentation_result"),
                 ("Customer value", "customer_value_result"), ("Forecast", "forecast_result"), ("Recommendations", "recommendation_result")]
        cols = st.columns(3)
        for i, (nm, k) in enumerate(ready):
            with cols[i % 3]:
                (st.success if (session or {}).get(k) is not None else st.info)(("✓ " if (session or {}).get(k) is not None else "○ ") + nm)
