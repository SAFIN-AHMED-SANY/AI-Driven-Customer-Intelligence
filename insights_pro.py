"""
insights_pro.py - smart extras for the dashboards.

* anomaly_alerts / render_alerts      : plain-language warnings when something changes unusually
* whatif / render_whatif              : "what if I change the price by X%?" simulator
* churn_drivers / render_churn_drivers: explains WHY customers churn (top drivers, in plain words)
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from bi_dashboard import PALETTE, _css, _ctx, _fmt, _kpi, _num, _numeric_features, _style, _theme, df_fingerprint
from i18n import L


# ------------------------------------------------------------------ anomaly alerts
def anomaly_alerts(df, features=None):
    """Return [(icon, text, level)] - level is good / bad / info. Empty list = nothing unusual."""
    out = []
    try:
        c = _ctx(df, features)
        me, mo = c["measure"], c["monthly"]
        if mo is not None and len(mo) >= 6:
            ch = mo.pct_change().dropna() * 100
            hist, last = ch.iloc[:-1], ch.iloc[-1]
            sd = float(hist.std()) or 1e-9
            z = (last - float(hist.mean())) / sd
            if z <= -2:
                out.append(("🚨", f"{me} in {mo.index[-1]:%b %Y} changed {last:+.1f}% vs the previous month - an unusually large drop (normal swing is about ±{sd:.0f}%).", "bad"))
            elif z >= 2:
                out.append(("🚀", f"{me} in {mo.index[-1]:%b %Y} jumped {last:+.1f}% vs the previous month - much higher than usual. Find out what worked.", "good"))
            avg3 = mo.iloc[-4:-1].mean()
            if avg3 and mo.iloc[-1] < avg3 * 0.8:
                out.append(("📉", f"The latest month is {(1 - mo.iloc[-1] / avg3) * 100:.0f}% below the average of the 3 months before it.", "bad"))
        if c["cat"] and dates_ok(c):
            d = pd.to_datetime(df[_date_col(df, features)], errors="coerce").dt.to_period("M")
            frame = pd.DataFrame({"p": d, "g": df[c["cat"]].astype(str), "m": c["m"]}).dropna(subset=["p"])
            if frame["p"].nunique() >= 3:
                last_p = frame["p"].max()
                piv = frame[frame["p"].isin([last_p, last_p - 1])].pivot_table(index="g", columns="p", values="m", aggfunc="sum").fillna(0)
                if piv.shape[1] == 2:
                    prev, cur = piv.iloc[:, 0], piv.iloc[:, 1]
                    big = prev > prev.sum() * 0.05
                    drop = ((cur - prev) / prev.replace(0, np.nan))[big].dropna()
                    if len(drop) and drop.min() <= -0.3:
                        g = drop.idxmin()
                        out.append(("⚠️", f"{c['cat']} '{g}' fell {abs(drop.min()) * 100:.0f}% compared with the previous month.", "bad"))
        if c["sales"]:
            s = c["m"][c["m"] > 0]
            if len(s) > 20:
                q1, q3 = s.quantile([.25, .75])
                hi = q3 + 3 * (q3 - q1)
                n = int((s > hi).sum())
                if n:
                    out.append(("🔎", f"{n:,} transactions are extremely large (above {_fmt(hi)}). Check them for entry errors or bulk orders.", "info"))
    except Exception:
        pass
    return out


def _date_col(df, features):
    from bi_dashboard import _pick
    return _pick(df, (features or {}).get("date_first"), ["date", "time", "month", "day"])


def dates_ok(c):
    return c["monthly"] is not None


def _alert_css(t):
    return f"""<style>
.bi-al{{display:flex;gap:12px;align-items:flex-start;padding:11px 16px;border-radius:12px;background:{t['card']};border:1px solid {t['line']};
border-left:5px solid #2563eb;margin-bottom:8px;color:{t['ink']}}}
.bi-al.good{{border-left-color:#16a34a}}.bi-al.bad{{border-left-color:#dc2626}}</style>"""


def render_alerts(df, features=None, dark=False):
    t = _theme(dark)
    alerts = anomaly_alerts(df, features)
    st.markdown(_css(t) + _alert_css(t), unsafe_allow_html=True)
    st.markdown(f"<div class='bi-sec'>{L('Alerts')}</div>", unsafe_allow_html=True)
    if not alerts:
        st.markdown(f"<div class='bi-al good'><span>✅</span><div>{L('No unusual changes detected. Everything looks normal.')}</div></div>", unsafe_allow_html=True)
        return
    import html
    for ic, tx, lv in alerts:
        st.markdown(f"<div class='bi-al {lv}'><span>{ic}</span><div>{html.escape(L(tx))}</div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ what-if
def whatif(base_revenue, margin_pct, price_change_pct, elasticity):
    """Simple price simulator. elasticity < 0: raising price lowers volume. Returns dict of results."""
    dp = price_change_pct / 100.0
    vol = max(0.0, 1 + elasticity * dp)
    rev = base_revenue * (1 + dp) * vol
    cost0 = base_revenue * (1 - margin_pct / 100.0)
    cost = cost0 * vol
    return dict(volume_change=(vol - 1) * 100, revenue=rev, revenue_change=(rev / base_revenue - 1) * 100 if base_revenue else 0.0,
                profit0=base_revenue - cost0, profit=rev - cost, profit_change=((rev - cost) / (base_revenue - cost0) - 1) * 100 if base_revenue != cost0 else 0.0)


def render_whatif(df, features=None, dark=False):
    c = _ctx(df, features)
    if not c["sales"]:
        return
    t = _theme(dark)
    with st.expander("🧮 " + L("What-if simulator: change the price"), expanded=False):
        st.caption(L("Estimate what happens to revenue and profit if prices change. It is a simple estimate, not a guarantee."))
        base = float(c["m"].sum())
        a, b, d = st.columns(3)
        dp = a.slider(L("Price change (%)"), -30, 30, 5, key="wi_dp")
        el = b.slider(L("Customer reaction (elasticity)"), -3.0, 0.0, -1.2, 0.1, key="wi_el",
                      help="-1.2 means: a 10% price rise makes customers buy 12% less. Closer to 0 = customers do not mind price changes.")
        mg = d.slider(L("Profit margin (%)"), 5, 80, 35, key="wi_mg")
        r = whatif(base, mg, dp, el)
        st.markdown("<div class='bi-kpis'>" + "".join([
            _kpi("Current revenue", _fmt(base), accent=PALETTE[0]),
            _kpi("Projected revenue", _fmt(r["revenue"]), accent=PALETTE[1], note=f"{r['revenue_change']:+.1f}%"),
            _kpi("Sales volume", f"{r['volume_change']:+.1f}%", accent=PALETTE[2]),
            _kpi("Projected profit", _fmt(r["profit"]), accent=PALETTE[4], note=f"{r['profit_change']:+.1f}% vs now"),
        ]) + "</div>", unsafe_allow_html=True)
        xs = np.arange(-30, 31)
        ys = [whatif(base, mg, x, el)["profit"] for x in xs]
        best = int(xs[int(np.argmax(ys))])
        fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=PALETTE[0], width=3), name="Profit"))
        fig.add_trace(go.Scatter(x=[dp], y=[r["profit"]], mode="markers", marker=dict(size=12, color=PALETTE[3]), name="Your choice"))
        fig.update_xaxes(title="Price change (%)", ticksuffix="%")
        st.plotly_chart(_style(fig, t, "Projected profit by price change", 300), key="wi_chart", config={"displayModeBar": False})
        st.info(L(f"With these assumptions, the most profitable price change is about {best:+d}%."))


# ------------------------------------------------------------------ churn drivers
def _customer_table(df, c):
    """One row per customer (avoids the same customer appearing in train and test)."""
    flag = c["flag"]
    work = df.copy()
    work["__flag"] = flag.values
    if c["cust"]:
        g = work.groupby(c["cust"])
        base = g.first()
        base["Orders"] = g.size()
        if c["sales"]:
            base[f"Total {c['measure']}"] = _num(work[c["sales"]]).groupby(work[c["cust"]]).sum()
        work = base
        work["__flag"] = (g["__flag"].mean() >= 0.5).astype(float)
    return work


def churn_drivers(df, features=None, max_rows=30000):
    """Return dict(importance=DataFrame, auc=float, notes=[str]) or None when churn cannot be modelled."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import train_test_split

    c = _ctx(df, features)
    if c["flag"] is None:
        return None
    work = _customer_table(df, c)
    if len(work) > max_rows:
        work = work.sample(max_rows, random_state=1)
    y = work["__flag"].astype(int)
    if y.sum() < 15 or (len(y) - y.sum()) < 15:
        return None
    banned = ("churn", "risk", "attrition", "exited", "id", "date", "name", "email", "phone")
    cols = []
    for col in work.columns:
        n = str(col).lower()
        if col == "__flag" or col == c["churn_col"] or any(b in n for b in banned if b != "id") or n.endswith("id") or n.startswith("id"):
            continue
        s = work[col]
        if pd.api.types.is_numeric_dtype(s) and s.nunique() > 1:
            cols.append(col)
        elif not pd.api.types.is_numeric_dtype(s) and 1 < s.nunique() <= 15:
            cols.append(col)
    if not cols:
        return None
    X = work[cols].copy()
    for col in cols:
        if pd.api.types.is_numeric_dtype(X[col]):
            X[col] = X[col].fillna(X[col].median())
        else:
            X[col] = X[col].astype(str)
    Xd = pd.get_dummies(X, drop_first=False)
    Xtr, Xte, ytr, yte = train_test_split(Xd, y, test_size=0.3, random_state=1, stratify=y)
    model = RandomForestClassifier(n_estimators=150, max_depth=6, min_samples_leaf=5, class_weight="balanced", random_state=1, n_jobs=-1).fit(Xtr, ytr)
    auc = float(roc_auc_score(yte, model.predict_proba(Xte)[:, 1]))
    imp = pd.Series(model.feature_importances_, index=Xd.columns)
    owner = {}
    for col in cols:
        for dcol in Xd.columns:
            if dcol == col or (not pd.api.types.is_numeric_dtype(X[col]) and dcol.startswith(f"{col}_")):
                owner[dcol] = col
    grp = imp.groupby(imp.index.map(owner)).sum().sort_values(ascending=False)
    grp = grp / grp.sum() * 100
    notes = []
    for col in grp.index[:3]:
        s = work[col]
        if pd.api.types.is_numeric_dtype(s):
            a, b = s[y == 1].mean(), s[y == 0].mean()
            word = "lower" if a < b else "higher"
            notes.append(f"Customers who churn have {word} **{col}** (average {a:,.1f} vs {b:,.1f} for customers who stay).")
        else:
            r = (y.groupby(s.astype(str)).mean() * 100).sort_values(ascending=False)
            notes.append(f"**{col}** matters: '{r.index[0]}' has the highest churn ({r.iloc[0]:.0f}%) and '{r.index[-1]}' the lowest ({r.iloc[-1]:.0f}%).")
    return dict(importance=grp.reset_index().rename(columns={"index": "Driver", 0: "Importance %"}).set_axis(["Driver", "Importance %"], axis=1),
                auc=auc, notes=notes, customers=len(work))


def render_churn_drivers(df, features=None, dark=False):
    c = _ctx(df, features)
    if c["flag"] is None:
        return
    t = _theme(dark)
    cache = st.session_state.setdefault("_bi_cache", {})
    key = ("drivers", df_fingerprint(df), str(features)[:200])
    if key not in cache:
        with st.spinner(L("Finding the reasons behind churn...")):
            try:
                cache[key] = churn_drivers(df, features)
            except Exception:
                cache[key] = None
    res = cache[key]
    st.markdown(_css(t), unsafe_allow_html=True)
    st.markdown(f"<div class='bi-sec'>{L('Why do customers churn?')}</div>", unsafe_allow_html=True)
    if res is None:
        st.info(L("Not enough churned and retained customers (or usable columns) to explain churn reliably."))
        return
    with st.container(border=True):
        imp = res["importance"].head(8)[::-1]
        fig = go.Figure(go.Bar(x=imp["Importance %"], y=imp["Driver"], orientation="h", marker=dict(color=PALETTE[3], cornerradius=6)))
        fig.update_xaxes(ticksuffix="%")
        st.plotly_chart(_style(fig, t, "Top churn drivers", 320), key="churn_drivers_chart", config={"displayModeBar": False})
    for n in res["notes"]:
        st.markdown("- " + L(n))
    if res["auc"] < 0.58:
        st.caption(L("The pattern is weak (model accuracy is close to a coin flip), so treat these drivers as hints only."))
    else:
        st.caption(L(f"Based on {res['customers']:,} customers. Explanation model quality (AUC): {res['auc']:.2f}."))
