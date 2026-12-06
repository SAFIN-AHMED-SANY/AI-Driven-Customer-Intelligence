"""
customer_pro.py - customer-focused analytics for non-technical users.

* RFM segments (Champions, Loyal, At Risk, Lost ...) with a ready "what to do" playbook
* Cohort retention heat-map ("how many customers come back?")
* Customer 360: everything about one customer on one screen + next best action
* Monthly target tracking with a gauge
"""
import html

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from bi_dashboard import PALETTE, _css, _ctx, _fmt, _kpi, _pick, _style, _theme, df_fingerprint
from i18n import L, lang

SEG_ORDER = ["Champions", "Loyal Customers", "Potential Loyalists", "New Customers", "Needs Attention", "Can't Lose Them", "At Risk", "Hibernating", "Lost"]
SEG_COLOR = {"Champions": "#16a34a", "Loyal Customers": "#2563eb", "Potential Loyalists": "#14b8a6", "New Customers": "#06b6d4", "Needs Attention": "#f59e0b",
             "Can't Lose Them": "#dc2626", "At Risk": "#f97316", "Hibernating": "#8b5cf6", "Lost": "#64748b"}
PLAYBOOK = {
    "Champions": ("🏆", "Reward them: VIP offers, early access to new products, ask for reviews and referrals.",
                  "পুরস্কৃত করুন: ভিআইপি অফার, নতুন পণ্যে আগাম সুযোগ, রিভিউ ও রেফারেল চান।"),
    "Loyal Customers": ("💙", "Upsell higher-value products and invite them to a loyalty programme.", "দামি পণ্য কেনার প্রস্তাব দিন এবং লয়্যালটি প্রোগ্রামে যুক্ত করুন।"),
    "Potential Loyalists": ("🌱", "Offer a membership or a second-purchase discount to build the habit.", "নিয়মিত কেনার অভ্যাস গড়তে মেম্বারশিপ বা পরের কেনায় ছাড় দিন।"),
    "New Customers": ("🆕", "Send a warm welcome and guide them to a second purchase.", "আন্তরিক স্বাগত জানান এবং দ্বিতীয়বার কেনার দিকে এগিয়ে দিন।"),
    "Needs Attention": ("🔔", "Send reminders and limited-time offers based on what they bought before.", "আগে যা কিনেছেন তার ভিত্তিতে রিমাইন্ডার ও সীমিত সময়ের অফার পাঠান।"),
    "Can't Lose Them": ("🚨", "Win them back now: personal message or call, a special offer, ask what went wrong.", "এখনই ফিরিয়ে আনুন: ব্যক্তিগত বার্তা/ফোন, বিশেষ অফার, কী সমস্যা হয়েছিল জিজ্ঞাসা করুন।"),
    "At Risk": ("⚠️", "Run a reactivation campaign with a discount on their favourite category.", "তাদের প্রিয় ক্যাটাগরিতে ছাড় দিয়ে আবার সক্রিয় করার ক্যাম্পেইন চালান।"),
    "Hibernating": ("😴", "Low-cost re-engagement (e-mail/SMS) with new arrivals; do not over-spend.", "কম খরচে ইমেইল/এসএমএসে নতুন পণ্যের খবর দিন; বেশি খরচ করবেন না।"),
    "Lost": ("🪦", "One last win-back offer or survey; after that stop spending marketing money on them.", "শেষবারের মতো ফেরানোর অফার বা সার্ভে দিন; এরপর বিজ্ঞাপন খরচ বন্ধ করুন।"),
}
SEG_BN = {"Champions": "সেরা গ্রাহক", "Loyal Customers": "অনুগত গ্রাহক", "Potential Loyalists": "সম্ভাব্য অনুগত", "New Customers": "নতুন গ্রাহক",
          "Needs Attention": "মনোযোগ দরকার", "Can't Lose Them": "হারানো যাবে না", "At Risk": "ঝুঁকিতে", "Hibernating": "নিষ্ক্রিয়", "Lost": "হারিয়ে গেছে"}


def seg_name(seg):
    return SEG_BN.get(seg, seg) if lang() == "bn" else seg


def action_text(seg):
    p = PLAYBOOK.get(seg)
    return "" if not p else (p[2] if lang() == "bn" else p[1])


def _dates(df, features=None):
    col = _pick(df, (features or {}).get("date_first"), ["date", "time", "month", "day"])
    if not col:
        return None
    d = pd.to_datetime(df[col], errors="coerce")
    return d if d.notna().sum() >= max(3, len(df) * 0.3) else None


# ------------------------------------------------------------------ RFM
def _segment(r, fm):
    if r >= 4 and fm >= 4:
        return "Champions"
    if r >= 3 and fm >= 4:
        return "Loyal Customers"
    if r >= 4 and fm >= 2:
        return "Potential Loyalists"
    if r >= 4:
        return "New Customers"
    if r == 3 and fm >= 2:
        return "Needs Attention"
    if r <= 2 and fm >= 4:
        return "Can't Lose Them"
    if r <= 2 and fm == 3:
        return "At Risk"
    if r == 1:
        return "Lost"
    return "Hibernating"


def _score(series):
    return np.ceil(series.rank(method="average", pct=True) * 5).clip(1, 5).astype(int)


def rfm_table(df, features=None):
    """One row per customer: Recency_Days, Frequency, Monetary, R/F/M scores (1-5) and Segment. None if data is missing."""
    c = _ctx(df, features)
    d = _dates(df, features)
    if not c["cust"] or d is None:
        return None
    work = pd.DataFrame({"cust": df[c["cust"]].astype(str).values, "d": d.values, "m": c["m"].values}).dropna(subset=["d"])
    if work["cust"].nunique() < 5:
        return None
    now = work["d"].max() + pd.Timedelta(days=1)
    g = work.groupby("cust").agg(Last_Purchase=("d", "max"), Frequency=("d", "size"), Monetary=("m", "sum"))
    g["Recency_Days"] = (now - g["Last_Purchase"]).dt.days
    g["R"], g["F"], g["M"] = _score(-g["Recency_Days"]), _score(g["Frequency"]), _score(g["Monetary"])
    fm = np.floor((g["F"] + g["M"]) / 2 + 0.5).astype(int)
    g["Segment"] = [_segment(r, f) for r, f in zip(g["R"], fm)]
    g.index.name = c["cust"]
    return g.reset_index()


def rfm_summary(rfm):
    tot_c, tot_m = len(rfm), rfm["Monetary"].sum()
    rows = []
    for seg in SEG_ORDER:
        s = rfm[rfm["Segment"] == seg]
        if s.empty:
            continue
        rows.append(dict(Segment=seg, Customers=len(s), **{"Customers %": len(s) / tot_c * 100}, Revenue=s["Monetary"].sum(),
                         **{"Revenue %": (s["Monetary"].sum() / tot_m * 100) if tot_m else 0.0}, Avg_Orders=s["Frequency"].mean(), Avg_Days_Since_Purchase=s["Recency_Days"].mean()))
    return pd.DataFrame(rows)


def _cached(key, fn):
    cache = st.session_state.setdefault("_bi_cache", {})
    if key not in cache:
        if len(cache) > 30:
            cache.pop(next(iter(cache)))
        cache[key] = fn()
    return cache[key]


def render_rfm(df, features=None, dark=False):
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    st.markdown(f"<div class='bi-sec'>{L('Customer segments (RFM) - who to target and how')}</div>", unsafe_allow_html=True)
    rfm = _cached(("rfm", df_fingerprint(df), str(features)[:200]), lambda: rfm_table(df, features))
    if rfm is None:
        st.info(L("RFM segments need a customer ID column, a date column and at least 5 customers."))
        return
    summ = rfm_summary(rfm)
    top = float(summ.loc[summ["Segment"].isin(["Champions", "Loyal Customers"]), "Customers %"].sum())
    risk_rev = float(summ.loc[summ["Segment"].isin(["Can't Lose Them", "At Risk"]), "Revenue %"].sum())
    lost = float(summ.loc[summ["Segment"] == "Lost", "Customers %"].sum())
    st.markdown("<div class='bi-kpis'>" + "".join([
        _kpi("Customers", f"{len(rfm):,}", accent=PALETTE[0]), _kpi("Champions + Loyal", f"{top:.0f}%", accent=PALETTE[2], note="of customers"),
        _kpi("Revenue at risk", f"{risk_rev:.0f}%", accent=PALETTE[3], note="from At Risk + Can't Lose Them"), _kpi("Lost customers", f"{lost:.0f}%", accent=PALETTE[4]),
    ]) + "</div>", unsafe_allow_html=True)
    a, b = st.columns([3, 2])
    with a:
        with st.container(border=True):
            s = summ[::-1]
            fig = go.Figure(go.Bar(x=s["Customers"], y=[seg_name(x) for x in s["Segment"]], orientation="h",
                                   marker=dict(color=[SEG_COLOR[x] for x in s["Segment"]], cornerradius=6)))
            st.plotly_chart(_style(fig, t, "Customers by segment", 360), key="rfm_bar", config={"displayModeBar": False})
    with b:
        with st.container(border=True):
            fig = go.Figure(go.Pie(labels=[seg_name(x) for x in summ["Segment"]], values=summ["Revenue"], hole=0.6, textinfo="percent",
                                   marker=dict(colors=[SEG_COLOR[x] for x in summ["Segment"]], line=dict(color=t["card"], width=2))))
            fig.update_layout(showlegend=False)
            st.plotly_chart(_style(fig, t, "Revenue share by segment", 360), key="rfm_pie", config={"displayModeBar": False})
    st.markdown(f"<div class='bi-sec'>{L('What to do with each segment')}</div>", unsafe_allow_html=True)
    for _, r in summ.iterrows():
        ic = PLAYBOOK[r["Segment"]][0]
        st.markdown(
            f"<div class='bi-kpi' style='--a:{SEG_COLOR[r['Segment']]};margin-bottom:8px'><div class='l'>{ic} {html.escape(seg_name(r['Segment']))} · {int(r['Customers']):,} "
            f"({r['Customers %']:.0f}%) · {L('Revenue')} {r['Revenue %']:.0f}%</div><div class='d nt' style='font-size:.9rem;color:{t['ink']}'>{html.escape(action_text(r['Segment']))}</div></div>",
            unsafe_allow_html=True)
    with st.expander("📋 " + L("See the customers in a segment")):
        pick = st.selectbox(L("Segment"), list(summ["Segment"]), format_func=seg_name, key="rfm_pick")
        sub = rfm[rfm["Segment"] == pick].sort_values("Monetary", ascending=False)
        st.dataframe(sub.drop(columns=["Last_Purchase"]).head(200), hide_index=True)
        st.download_button("⬇️ " + L("Download this segment (CSV)"), sub.to_csv(index=False).encode("utf-8-sig"), f"segment_{pick.replace(' ', '_')}.csv", "text/csv", key="rfm_dl_seg")
        st.download_button("⬇️ " + L("Download all customers with segments (CSV)"), rfm.to_csv(index=False).encode("utf-8-sig"), "customers_rfm_segments.csv", "text/csv", key="rfm_dl_all")


# ------------------------------------------------------------------ cohort retention
def cohort_retention(df, features=None, max_cohorts=12, max_months=12):
    """Return (retention % DataFrame [cohort x month offset], cohort sizes) or None."""
    c = _ctx(df, features)
    d = _dates(df, features)
    if not c["cust"] or d is None:
        return None
    w = pd.DataFrame({"cust": df[c["cust"]].astype(str).values, "pm": (d.dt.year * 12 + d.dt.month).values}).dropna()
    if w.empty:
        return None
    w["pm"] = w["pm"].astype(int)
    w["first"] = w.groupby("cust")["pm"].transform("min")
    w["idx"] = w["pm"] - w["first"]
    counts = w.drop_duplicates(["cust", "idx"]).groupby(["first", "idx"]).size().unstack(fill_value=0)
    if 0 not in counts.columns or len(counts) < 3 or counts.shape[1] < 2:
        return None
    sizes = counts[0]
    ret = counts.div(sizes, axis=0) * 100
    last = w["pm"].max()
    for f in ret.index:
        ret.loc[f, [i for i in ret.columns if f + i > last]] = np.nan
    ret = ret.loc[ret.index[-max_cohorts:], [i for i in ret.columns if i <= max_months]]
    sizes = sizes.loc[ret.index]
    ret.index = [f"{(f - 1) // 12}-{(f - 1) % 12 + 1:02d}" for f in ret.index]
    sizes.index = ret.index
    return ret, sizes


def render_cohort(df, features=None, dark=False):
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    st.markdown(f"<div class='bi-sec'>{L('Customer retention by first-purchase month (cohorts)')}</div>", unsafe_allow_html=True)
    res = _cached(("cohort", df_fingerprint(df), str(features)[:200]), lambda: cohort_retention(df, features))
    if res is None:
        st.info(L("Retention needs a customer ID, a date column and at least 3 months of history."))
        return
    ret, sizes = res
    with st.container(border=True):
        text = ret.map(lambda v: "" if pd.isna(v) else f"{v:.0f}%") if hasattr(ret, "map") else ret.applymap(lambda v: "" if pd.isna(v) else f"{v:.0f}%")
        fig = go.Figure(go.Heatmap(z=ret.values, x=[f"+{i}" for i in ret.columns], y=[f"{i} ({int(sizes[i])})" for i in ret.index], text=text.values, texttemplate="%{text}",
                                   colorscale="Blues", zmin=0, zmax=100, hoverongaps=False, colorbar=dict(ticksuffix="%")))
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(title=L("Months since first purchase"))
        st.plotly_chart(_style(fig, t, "Cohort retention", 420), key="cohort_heat", config={"displayModeBar": False})
    if 1 in ret.columns and ret[1].notna().any():
        st.caption(L(f"On average {ret[1].mean():.0f}% of customers buy again in the month after their first purchase. Numbers in brackets show cohort size."))


# ------------------------------------------------------------------ customer 360
def customer_profile(df, features, cust_id):
    c = _ctx(df, features)
    if not c["cust"]:
        return None
    sub = df[df[c["cust"]].astype(str) == str(cust_id)]
    if sub.empty:
        return None
    m = c["m"].loc[sub.index]
    d = _dates(df, features)
    prof = dict(orders=len(sub), total=float(m.sum()), avg=float(m.mean()), measure=c["measure"], first=None, last=None, recency=None, monthly=None)
    if d is not None:
        ds = d.loc[sub.index].dropna()
        if len(ds):
            prof.update(first=ds.min(), last=ds.max(), recency=int((d.max() - ds.max()).days))
            prof["monthly"] = pd.Series(m.loc[ds.index].values, index=ds.dt.to_period("M").dt.to_timestamp()).groupby(level=0).sum().sort_index()
    for key, col in (("products", c["prod"]), ("categories", c["cat"])):
        prof[key] = None if not col else m.groupby(sub[col].astype(str)).sum().sort_values(ascending=False)
    prof["churned"] = None if c["flag"] is None else bool(c["flag"].loc[sub.index].mean() >= 0.5)
    return prof


def render_customer360(df, features=None, dark=False):
    c = _ctx(df, features)
    if not c["cust"] or c["cust_tbl"] is None:
        return
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    st.markdown(f"<div class='bi-sec'>{L('Customer 360 - everything about one customer')}</div>", unsafe_allow_html=True)
    tb = c["cust_tbl"]
    a, b = st.columns([2, 1])
    typed = b.text_input(L("Or type a customer ID"), key="c360_typed")
    chosen = a.selectbox(L("Choose a customer (top 300 by value)"), list(tb.index[:300]), key="c360_pick")
    cid = typed.strip() if typed.strip() else chosen
    prof = customer_profile(df, features, cid)
    if prof is None:
        st.warning(L("Customer not found."))
        return
    rfm = _cached(("rfm", df_fingerprint(df), str(features)[:200]), lambda: rfm_table(df, features))
    seg = None
    if rfm is not None:
        row = rfm[rfm.iloc[:, 0].astype(str) == str(cid)]
        seg = None if row.empty else row["Segment"].iloc[0]
    cards = [_kpi(f"Total {prof['measure']}", _fmt(prof["total"]), accent=PALETTE[0]), _kpi("Orders", f"{prof['orders']:,}", accent=PALETTE[1], note=f"avg {_fmt(prof['avg'])}")]
    if prof["recency"] is not None:
        cards.append(_kpi("Last purchase", f"{prof['recency']} days ago", accent=PALETTE[2], note=f"{prof['last']:%d %b %Y}"))
    if seg:
        cards.append(_kpi("Segment", seg_name(seg), accent=SEG_COLOR[seg]))
    if prof["churned"] is not None:
        cards.append(_kpi("Churn status", "Churned" if prof["churned"] else "Active", accent=PALETTE[3]))
    pred = st.session_state.get("churn_predictions")
    try:
        if isinstance(pred, pd.DataFrame) and c["cust"] in pred.columns:
            pc = next((x for x in pred.columns if any(k in str(x).lower() for k in ("probab", "risk_score", "churn_risk"))), None)
            hit = pred[pred[c["cust"]].astype(str) == str(cid)]
            if pc and not hit.empty and pd.api.types.is_numeric_dtype(hit[pc]):
                v = float(hit[pc].iloc[0])
                cards.append(_kpi("Predicted churn risk", f"{v * 100:.0f}%" if v <= 1 else f"{v:.0f}", accent=PALETTE[3]))
    except Exception:
        pass
    st.markdown("<div class='bi-kpis'>" + "".join(cards) + "</div>", unsafe_allow_html=True)
    if seg:
        st.markdown(f"<div class='bi-kpi' style='--a:{SEG_COLOR[seg]}'><div class='l'>{PLAYBOOK[seg][0]} {L('Next best action')}</div>"
                    f"<div class='d nt' style='font-size:.95rem;color:{t['ink']}'>{html.escape(action_text(seg))}</div></div>", unsafe_allow_html=True)
    x, y = st.columns(2)
    with x:
        with st.container(border=True):
            if prof["monthly"] is not None and len(prof["monthly"]):
                fig = go.Figure(go.Bar(x=prof["monthly"].index, y=prof["monthly"].values, marker=dict(color=PALETTE[0], cornerradius=5)))
                st.plotly_chart(_style(fig, t, f"{prof['measure']} by month", 300), key="c360_month", config={"displayModeBar": False})
            else:
                st.info(L("No date column, so no timeline."))
    with y:
        with st.container(border=True):
            ser = prof["products"] if prof["products"] is not None else prof["categories"]
            if ser is not None and len(ser):
                s = ser.head(8)[::-1]
                fig = go.Figure(go.Bar(x=s.values, y=s.index, orientation="h", marker=dict(color=PALETTE[1], cornerradius=5)))
                st.plotly_chart(_style(fig, t, "What this customer buys", 300), key="c360_prod", config={"displayModeBar": False})


# ------------------------------------------------------------------ targets
def target_progress(monthly, target):
    """monthly: Series of revenue per month. Returns dict(latest, pct, hit, total, best_pct)."""
    if monthly is None or len(monthly) == 0 or target <= 0:
        return None
    pct = monthly / target * 100
    return dict(latest=float(monthly.iloc[-1]), pct=float(pct.iloc[-1]), hit=int((monthly >= target).sum()), total=len(monthly), best_pct=float(pct.max()))


def render_targets(df, features=None, dark=False):
    c = _ctx(df, features)
    mo = c["monthly"]
    if mo is None or not c["sales"]:
        return
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    st.markdown(f"<div class='bi-sec'>{L('Monthly target')}</div>", unsafe_allow_html=True)
    default = float(round(mo.mean() * 1.05))
    if "monthly_target" not in st.session_state or st.session_state.get("_target_for") != c["sales"]:
        st.session_state["monthly_target"], st.session_state["_target_for"] = default, c["sales"]
    left, right = st.columns([1, 3])
    target = float(left.number_input(L("Target per month"), min_value=1.0, step=max(1.0, float(round(default / 20))), key="monthly_target"))
    prog = target_progress(mo, target)
    with right:
        with st.container(border=True):
            g1, g2 = st.columns([1, 2])
            fig = go.Figure(go.Indicator(mode="gauge+number+delta", value=prog["latest"], delta={"reference": target, "relative": True, "valueformat": ".0%"},
                                         gauge={"axis": {"range": [0, max(target * 1.4, prog["latest"] * 1.1)]}, "bar": {"color": PALETTE[0]},
                                                "threshold": {"line": {"color": PALETTE[3], "width": 4}, "value": target}}))
            fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)", font=dict(color=t["mut"]))
            g1.plotly_chart(fig, key="target_gauge", config={"displayModeBar": False})
            colors = [PALETTE[2] if v >= target else PALETTE[3] for v in mo.values]
            bar = go.Figure(go.Bar(x=mo.index, y=mo.values, marker=dict(color=colors, cornerradius=4), name=c["measure"]))
            bar.add_trace(go.Scatter(x=mo.index, y=[target] * len(mo), mode="lines", line=dict(color=t["ink"], dash="dash"), name="Target"))
            g2.plotly_chart(_style(bar, t, f"{c['measure']} vs target", 250), key="target_bars", config={"displayModeBar": False})
    st.caption(L(f"Target reached in {prog['hit']} of {prog['total']} months. Latest month: {prog['pct']:.0f}% of the target (best month: {prog['best_pct']:.0f}%)."))
