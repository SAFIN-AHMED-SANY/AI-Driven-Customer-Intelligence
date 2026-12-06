"""
bi_dashboard.py — Zoho / Power BI style dashboard for the Retail Intelligence app.

Usage (inside app.py):
    from bi_dashboard import render_bi_dashboard, bi_demo_prompt
    render_bi_dashboard(df, features=detect_features(df), dark=_RI_DARK)

It auto-detects revenue, date, category, region, product, customer, age/tenure
and churn columns, and only draws the charts the dataset can support.
"""
import html
import re

import numpy as np
import pandas as pd
import streamlit as st

from i18n import L
import plotly.graph_objects as go

PALETTE = ["#2563eb", "#14b8a6", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4", "#84cc16", "#ec4899"]
LIGHT = dict(ink="#14243b", mut="#5b6d84", line="#e3eaf3", card="#ffffff", shadow="rgba(22,45,78,.07)")
DARK = dict(ink="#f1f5fb", mut="#aebfd4", line="#2c405d", card="#111c2e", shadow="rgba(0,0,0,.30)")


# ---------------------------------------------------------------- demo data
def demo_dataframe(n=2600, seed=11):
    rng = np.random.default_rng(seed)
    n_c = 420
    regions = ["Dhaka", "Chattogram", "Khulna", "Rajshahi", "Sylhet", "Barishal"]
    cust = pd.DataFrame({
        "CustomerID": [f"C{i:04d}" for i in range(1, n_c + 1)],
        "Age": rng.integers(18, 72, n_c),
        "Region": rng.choice(regions, n_c, p=[.34, .22, .14, .12, .10, .08]),
        "Tenure_Months": rng.integers(1, 60, n_c),
    })
    risk = 0.10 + (cust.Age < 30) * 0.14 + (cust.Tenure_Months < 12) * 0.20 + (cust.Age > 60) * 0.05
    cust["Churn"] = np.where(rng.random(n_c) < risk, "Yes", "No")

    cats = {
        "Fashion": (["T-Shirt", "Jeans", "Jacket", "Sneakers"], 1200),
        "Electronics": (["Headphones", "Smartwatch", "Phone Case", "Power Bank"], 3200),
        "Grocery": (["Rice 5kg", "Cooking Oil", "Tea Pack", "Snacks Box"], 650),
        "Home": (["Lamp", "Bedsheet", "Cookware", "Storage Box"], 1800),
        "Beauty": (["Face Wash", "Perfume", "Lipstick", "Sunscreen"], 900),
    }
    names = list(cats)
    idx = rng.integers(0, n_c, n)
    day = rng.integers(0, 730, n)
    cat = rng.choice(names, n, p=[.26, .20, .24, .16, .14])
    prod = [rng.choice(cats[c][0]) for c in cat]
    qty = rng.integers(1, 5, n)
    base = np.array([cats[c][1] for c in cat])
    dates = pd.Timestamp("2024-01-01") + pd.to_timedelta(day, unit="D")
    growth = 1 + day / 730 * 0.35
    season = np.where(np.isin(dates.month, [11, 12]), 1.25, 1.0)
    revenue = (base * qty * growth * season * rng.uniform(0.85, 1.15, n)).round(0)
    orders = pd.DataFrame({
        "OrderDate": dates.strftime("%Y-%m-%d"),
        "OrderID": [f"O{i:05d}" for i in range(1, n + 1)],
        "CustomerID": cust.CustomerID.values[idx],
        "Category": cat, "Product": prod, "Quantity": qty, "Revenue": revenue,
    })
    out = orders.merge(cust, on="CustomerID", how="left")
    return out.sort_values("OrderDate").reset_index(drop=True)


# ---------------------------------------------------------------- industry templates
def _customers(rng, n_c, regions, probs):
    c = pd.DataFrame({"CustomerID": [f"C{i:04d}" for i in range(1, n_c + 1)], "Age": rng.integers(18, 72, n_c),
                      "Tenure_Months": rng.integers(1, 60, n_c)})
    return c


def demo_restaurant(n=2200, seed=21):
    rng = np.random.default_rng(seed)
    n_c = 380
    branches = ["Gulshan", "Dhanmondi", "Uttara", "Chattogram Port", "Sylhet Zindabazar"]
    cust = _customers(rng, n_c, branches, None)
    cust["Branch"] = rng.choice(branches, n_c, p=[.30, .27, .20, .13, .10])
    menu = {"Starters": (["Chicken Soup", "Spring Roll", "Garlic Bread", "Fresh Salad"], 240),
            "Main Course": (["Beef Steak", "Chicken Biryani", "Grilled Fish", "Creamy Pasta", "Kebab Platter"], 650),
            "Desserts": (["Cheesecake", "Ice Cream", "Brownie"], 220), "Beverages": (["Mango Lassi", "Fresh Juice", "Coffee", "Cold Drink"], 120),
            "Combo": (["Family Combo", "Lunch Combo"], 1400)}
    names = list(menu)
    idx = rng.integers(0, n_c, n)
    day = rng.integers(0, 730, n)
    dates = pd.Timestamp("2024-01-01") + pd.to_timedelta(day, unit="D")
    cat = rng.choice(names, n, p=[.14, .34, .12, .22, .18])
    prod = [rng.choice(menu[c][0]) for c in cat]
    qty = rng.integers(1, 5, n)
    base = np.array([menu[c][1] for c in cat])
    weekend = np.where(np.isin(dates.dayofweek, [4, 5]), 1.2, 1.0)
    rating = np.clip(np.round(rng.normal(4.1, .9, n)), 1, 5).astype(int)
    orders = pd.DataFrame({"OrderDate": dates.strftime("%Y-%m-%d"), "OrderID": [f"R{i:05d}" for i in range(1, n + 1)],
                           "CustomerID": cust.CustomerID.values[idx], "Category": cat, "Product": prod,
                           "OrderType": rng.choice(["Dine-in", "Takeaway", "Delivery"], n, p=[.5, .2, .3]), "Quantity": qty,
                           "Revenue": (base * qty * weekend * rng.uniform(.9, 1.12, n)).round(0), "Rating": rating})
    low = orders.groupby("CustomerID")["Rating"].mean()
    risk = 0.10 + (low < 3.6).reindex(cust.CustomerID).fillna(False).values * 0.30 + (cust.Tenure_Months < 8) * 0.12
    cust["Churn"] = np.where(rng.random(n_c) < risk, "Yes", "No")
    return orders.merge(cust, on="CustomerID", how="left").sort_values("OrderDate").reset_index(drop=True)


def demo_ecommerce(n=3200, seed=33):
    rng = np.random.default_rng(seed)
    n_c = 600
    regions = ["Dhaka", "Chattogram", "Khulna", "Rajshahi", "Sylhet", "Barishal", "Rangpur"]
    cust = _customers(rng, n_c, regions, None)
    cust["Region"] = rng.choice(regions, n_c, p=[.36, .2, .1, .1, .09, .08, .07])
    cust["Channel"] = rng.choice(["Organic Search", "Paid Ads", "Email", "Social Media", "Direct"], n_c, p=[.28, .26, .14, .22, .10])
    cat = {"Electronics": (["Wireless Earbuds", "Smart Watch", "Power Bank", "Bluetooth Speaker"], 2800),
           "Fashion": (["Denim Jacket", "Running Shoes", "Backpack", "Sunglasses"], 1700), "Home & Living": (["Air Fryer", "Bedsheet Set", "LED Lamp"], 2200),
           "Beauty": (["Skin Care Kit", "Perfume", "Hair Dryer"], 1100), "Books": (["Novel Bundle", "Study Guide"], 450), "Sports": (["Yoga Mat", "Dumbbell Set"], 1300)}
    names = list(cat)
    idx = rng.integers(0, n_c, n)
    day = rng.integers(0, 730, n)
    dates = pd.Timestamp("2024-01-01") + pd.to_timedelta(day, unit="D")
    c = rng.choice(names, n, p=[.24, .22, .14, .14, .12, .14])
    qty = rng.integers(1, 4, n)
    disc = rng.choice([0, 5, 10, 15, 20, 30], n, p=[.3, .2, .2, .15, .1, .05])
    base = np.array([cat[x][1] for x in c])
    season = np.where(np.isin(dates.month, [11, 12]), 1.3, 1.0) * (1 + day / 730 * 0.5)
    orders = pd.DataFrame({"OrderDate": dates.strftime("%Y-%m-%d"), "OrderID": [f"E{i:05d}" for i in range(1, n + 1)],
                           "CustomerID": cust.CustomerID.values[idx], "Category": c, "Product": [rng.choice(cat[x][0]) for x in c],
                           "Device": rng.choice(["Mobile", "Desktop", "Tablet"], n, p=[.64, .28, .08]), "Quantity": qty, "Discount_Pct": disc,
                           "Revenue": (base * qty * season * (1 - disc / 100) * rng.uniform(.9, 1.1, n)).round(0),
                           "Returned": np.where(rng.random(n) < (0.05 + (disc >= 20) * 0.04 + (c == "Fashion") * 0.05), "Yes", "No")})
    risk = 0.12 + (cust.Tenure_Months < 10) * 0.2 + (cust.Channel == "Paid Ads") * 0.08
    cust["Churn"] = np.where(rng.random(n_c) < risk, "Yes", "No")
    return orders.merge(cust, on="CustomerID", how="left").sort_values("OrderDate").reset_index(drop=True)


TEMPLATES = {
    "retail": ("🛍️ Retail store", "🛍️ খুচরা দোকান", "Demo Retail Data", lambda: demo_dataframe()),
    "restaurant": ("🍽️ Restaurant", "🍽️ রেস্টুরেন্ট", "Demo Restaurant Data", lambda: demo_restaurant()),
    "ecommerce": ("🛒 E-commerce", "🛒 ই-কমার্স", "Demo E-commerce Data", lambda: demo_ecommerce()),
}


def template_label(k):
    en, bn, _, _ = TEMPLATES[k]
    return bn if st.session_state.get("lang", "en") == "bn" else en


def load_template(store_fn, kind):
    _, _, name, fn = TEMPLATES[kind]
    store_fn(name, fn(), name.lower().replace(" ", "_") + ".csv", "Built-in demo dataset")


def template_picker(key):
    return st.selectbox(L("Choose a sample business"), list(TEMPLATES), format_func=template_label, key=f"tpl_{key}")


# ---------------------------------------------------------------- helpers
def _num(s):
    return pd.to_numeric(s, errors="coerce")


def _pick(df, preferred, keywords, numeric=None):
    if preferred and preferred in df.columns:
        return preferred
    for c in df.columns:
        name = str(c).lower()
        if any(k in name for k in keywords):
            if numeric is None or pd.api.types.is_numeric_dtype(df[c]) == numeric:
                return c
    return None


def _churn_flag(s):
    if pd.api.types.is_bool_dtype(s):
        return s.astype(float)
    if pd.api.types.is_numeric_dtype(s):
        return (s.fillna(0) > 0).astype(float)
    t = s.astype(str).str.strip().str.lower()
    return t.isin({"yes", "y", "true", "1", "churn", "churned", "left", "exited", "attrited customer"}).astype(float)


def _fmt(v):
    v = float(v)
    for lim, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= lim:
            return f"{v / lim:.2f}{suf}"
    return f"{v:,.0f}"


def _theme(dark):
    return DARK if dark else LIGHT


def _css(t):
    return """
<style>
.bi-sec{font-weight:800;font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:#2563eb;margin:20px 0 8px}
.bi-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:6px 0 6px}
.bi-kpi{position:relative;overflow:hidden;background:%(card)s;border:1px solid %(line)s;border-radius:14px;
  padding:16px 18px 14px 22px;box-shadow:0 6px 18px %(shadow)s}
.bi-kpi:before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--a)}
.bi-kpi .l{font-size:.74rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:%(mut)s}
.bi-kpi .v{font-size:1.95rem;font-weight:800;color:%(ink)s;line-height:1.15;margin:5px 0 3px}
.bi-kpi .d{font-size:.8rem;font-weight:700}
.bi-kpi .up{color:#16a34a}.bi-kpi .dn{color:#ef4444}.bi-kpi .nt{color:%(mut)s}
.bi-note{background:%(card)s;border:1px dashed %(line)s;border-radius:14px;padding:22px;color:%(mut)s}
.bi-note b{color:%(ink)s;font-size:1.05rem}
</style>""" % t


def _kpi(label, value, delta=None, accent="#2563eb", good_up=True, note=None):
    label = L(label)
    note = L(note) if note else note
    if delta is not None:
        up = delta >= 0
        cls = "up" if up == good_up else "dn"
        d = f"<div class='d {cls}'>{'▲' if up else '▼'} {abs(delta):.1f}% {L('vs previous month')}</div>"
    elif note:
        d = f"<div class='d nt'>{html.escape(str(note))}</div>"
    else:
        d = "<div class='d nt'>&nbsp;</div>"
    return (f"<div class='bi-kpi' style='--a:{accent}'><div class='l'>{html.escape(label)}</div>"
            f"<div class='v'>{html.escape(str(value))}</div>{d}</div>")


def _style(fig, t, title, h=340):
    fig.update_layout(
        title=dict(text=L(title), x=0.01, font=dict(size=15, color=t["ink"])),
        height=h, margin=dict(l=12, r=12, t=52, b=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=t["mut"], size=12), colorway=PALETTE,
        legend=dict(orientation="h", y=-0.18, x=0),
        hoverlabel=dict(bgcolor=t["card"], font_color=t["ink"]),
    )
    fig.update_xaxes(showgrid=False, linecolor=t["line"], zeroline=False)
    fig.update_yaxes(gridcolor=t["line"], zeroline=False)
    return fig


def _show(fig, key):
    st.plotly_chart(fig, key=key, config={"displayModeBar": False})


# ---------------------------------------------------------------- context
def _numeric_features(df):
    bad = r"(^|[_\s])id($|[_\s])|id$|zip|postal|lat|lon|index|phone"
    return [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique() > 5
            and not re.search(bad, str(c).lower())]


def _ctx(df, features):
    features = features or {}
    c = dict(df=df)
    c["sales"] = _pick(df, features.get("sales_first"), ["revenue", "sales", "amount", "total", "profit", "price"], True)
    date = _pick(df, features.get("date_first"), ["date", "time", "month", "day"])
    c["cat"] = _pick(df, features.get("category_first"), ["category", "segment", "type", "department"], False)
    c["prod"] = _pick(df, features.get("product_first"), ["product", "item", "sku"], False)
    c["cust"] = _pick(df, features.get("customer_id_first"), ["customer", "client", "user"], False)
    c["region"] = _pick(df, None, ["region", "state", "city", "country", "zone", "area", "branch"], False)
    churn = _pick(df, features.get("churn_first"), ["churn", "attrition", "exited", "left"])
    c["driver"] = _pick(df, None, ["age", "tenure", "months", "recency"], True)
    c["measure"] = c["sales"] or "Records"
    c["m"] = _num(df[c["sales"]]).fillna(0) if c["sales"] else pd.Series(1.0, index=df.index)
    c["flag"] = _churn_flag(df[churn]) if churn else None
    c["churn_col"] = churn
    dates = None
    if date:
        d = pd.to_datetime(df[date], errors="coerce")
        if d.notna().sum() >= max(3, len(df) * 0.3):
            dates = d
    c["monthly"] = None
    if dates is not None:
        tmp = pd.DataFrame({"d": dates.dt.to_period("M").dt.to_timestamp(), "m": c["m"]}).dropna(subset=["d"])
        mo = tmp.groupby("d")["m"].sum().sort_index()
        if len(mo) >= 2:
            c["monthly"] = mo
    mo = c["monthly"]
    c["delta"] = None
    if mo is not None and mo.iloc[-2]:
        c["delta"] = (mo.iloc[-1] - mo.iloc[-2]) / abs(mo.iloc[-2]) * 100
    c["cust_tbl"] = None
    if c["cust"]:
        c["cust_tbl"] = c["m"].groupby(df[c["cust"]].astype(str)).agg(["size", "sum"]).sort_values("sum", ascending=False)
    return c


# ---------------------------------------------------------------- KPI sets
def _kpis(c, kind):
    df, mo, P = c["df"], c["monthly"], PALETTE
    total, me = c["m"].sum(), c["measure"]
    n_cust = df[c["cust"]].nunique() if c["cust"] else len(df)
    out = []
    if kind == "exec":
        out = [_kpi(f"Total {me}", _fmt(total), c["delta"], P[0]), _kpi("Orders / Records", f"{len(df):,}", accent=P[1]),
               _kpi("Customers", f"{n_cust:,}", accent=P[2]), _kpi("Avg. value per record", _fmt(total / max(1, len(df))), accent=P[4])]
        if c["flag"] is not None:
            out.append(_kpi("Churn rate", f"{c['flag'].mean() * 100:.1f}%", accent=P[3]))
        rc = _pick(df, None, ["rating"], True)
        if rc and _num(df[rc]).notna().any():
            out.append(_kpi("Avg. rating", f"{_num(df[rc]).mean():.2f} / 5", accent=P[2]))
        rt = _pick(df, None, ["return", "refund"], None)
        if rt:
            out.append(_kpi("Return rate", f"{_churn_flag(df[rt]).mean() * 100:.1f}%", accent=P[3]))
    elif kind == "sales":
        out = [_kpi(f"Total {me}", _fmt(total), c["delta"], P[0]), _kpi("Transactions", f"{len(df):,}", accent=P[1]),
               _kpi("Avg. transaction", _fmt(total / max(1, len(df))), accent=P[4])]
        if mo is not None:
            out.append(_kpi("Best month", mo.idxmax().strftime("%b %Y"), accent=P[2], note=f"{_fmt(mo.max())} {me}"))
    elif kind == "forecast" and mo is not None:
        g = mo.pct_change().dropna() * 100
        out = [_kpi("Latest month", _fmt(mo.iloc[-1]), c["delta"], P[0]), _kpi("Average month", _fmt(mo.mean()), accent=P[1]),
               _kpi("Avg. monthly growth", f"{g.mean():+.1f}%" if len(g) else "n/a", accent=P[2]),
               _kpi("Months of history", f"{len(mo)}", accent=P[4], note="more history = better forecast")]
    elif kind == "value" and c["cust_tbl"] is not None:
        t = c["cust_tbl"]["sum"]
        top = t.head(max(1, int(len(t) * 0.1))).sum() / t.sum() * 100 if t.sum() else 0
        out = [_kpi("Customers", f"{len(t):,}", accent=P[0]), _kpi(f"Total {me}", _fmt(t.sum()), accent=P[1]),
               _kpi("Avg. per customer", _fmt(t.mean()), accent=P[2]),
               _kpi("Top 10% share", f"{top:.0f}%", accent=P[3], note=f"of all {me}")]
    elif kind == "churn" and c["flag"] is not None:
        f = c["flag"]
        out = [_kpi("Churn rate", f"{f.mean() * 100:.1f}%", accent=P[3]), _kpi("Churned", f"{int(f.sum()):,}", accent=P[3]),
               _kpi("Retained", f"{int(len(f) - f.sum()):,}", accent=P[1]), _kpi("Records", f"{len(f):,}", accent=P[0])]
    elif kind == "recs" and c["prod"]:
        pc = df[c["prod"]].astype(str).value_counts()
        out = [_kpi("Products", f"{df[c['prod']].nunique():,}", accent=P[0]), _kpi("Customers", f"{n_cust:,}", accent=P[1]),
               _kpi("Top product", str(pc.index[0])[:18], accent=P[2], note=f"{int(pc.iloc[0]):,} records")]
        if c["cust"]:
            out.append(_kpi("Products / customer", f"{df.groupby(c['cust'])[c['prod']].nunique().mean():.1f}", accent=P[4]))
    elif kind == "data":
        miss = df.isna().mean().mean() * 100
        dup = int(df.duplicated().sum())
        score = max(0, round(100 - miss * 1.2 - dup / max(1, len(df)) * 100))
        out = [_kpi("Rows", f"{len(df):,}", accent=P[0]), _kpi("Columns", f"{len(df.columns):,}", accent=P[1]),
               _kpi("Missing cells", f"{miss:.1f}%", accent=P[2]), _kpi("Duplicate rows", f"{dup:,}", accent=P[3]),
               _kpi("Quality score", f"{score}/100", accent=P[4], note="higher is better")]
    elif kind == "seg":
        nf = _numeric_features(df)
        out = [_kpi("Records", f"{len(df):,}", accent=P[0]), _kpi("Usable features", f"{len(nf)}", accent=P[1]),
               _kpi("Missing cells", f"{df.isna().mean().mean() * 100:.1f}%", accent=P[2]),
               _kpi("Text columns", f"{len(df.columns) - len(df.select_dtypes('number').columns)}", accent=P[4])]
    return out


# ---------------------------------------------------------------- chart builders (return fig / DataFrame / None)
def b_trend(c, t):
    mo = c["monthly"]
    if mo is None:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=mo.index, y=mo.values, name=c["measure"], mode="lines",
                             line=dict(color=PALETTE[0], width=3, shape="spline"), fill="tozeroy", fillcolor="rgba(37,99,235,.14)"))
    if len(mo) >= 4:
        fig.add_trace(go.Scatter(x=mo.index, y=mo.rolling(3).mean(), name="3-month average", mode="lines",
                                 line=dict(color=PALETTE[2], width=2, dash="dash")))
    return _style(fig, t, f"{c['measure']} trend by month")


def b_mom(c, t):
    mo = c["monthly"]
    if mo is None:
        return None
    g = (mo.pct_change().dropna() * 100)
    fig = go.Figure(go.Bar(x=g.index, y=g.values, marker=dict(color=[PALETTE[1] if v >= 0 else PALETTE[3] for v in g.values], cornerradius=4)))
    fig.update_yaxes(ticksuffix="%")
    return _style(fig, t, "Month-over-month growth")


def b_donut(c, t):
    if not c["cat"]:
        return None
    g = c["m"].groupby(c["df"][c["cat"]].astype(str)).sum().sort_values(ascending=False)
    if len(g) > 6:
        g = pd.concat([g.head(6), pd.Series({"Other": g.iloc[6:].sum()})])
    fig = go.Figure(go.Pie(labels=g.index, values=g.values, hole=0.62, textinfo="percent",
                           marker=dict(colors=PALETTE, line=dict(color=t["card"], width=2))))
    fig.update_layout(legend=dict(orientation="v", y=0.5, x=1.0))
    return _style(fig, t, f"{c['measure']} by {c['cat']}")


def b_group(c, t):
    col = c["region"] or c["cat"]
    if not col:
        return None
    g = c["m"].groupby(c["df"][col].astype(str)).sum().sort_values(ascending=False).head(10)
    return _style(go.Figure(go.Bar(x=g.index, y=g.values, marker=dict(color=PALETTE[0], cornerradius=6))), t, f"{c['measure']} by {col}")


def b_top(c, t):
    col = c["prod"] or c["cat"]
    if not col:
        return None
    g = c["m"].groupby(c["df"][col].astype(str)).sum().sort_values(ascending=False).head(8)[::-1]
    return _style(go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker=dict(color=PALETTE[1], cornerradius=6))),
                  t, f"Top {col} by {c['measure']}")


def b_topcust(c, t):
    tb = c["cust_tbl"]
    if tb is None or not c["sales"]:
        return None
    g = tb["sum"].head(10)[::-1]
    return _style(go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker=dict(color=PALETTE[4], cornerradius=6))),
                  t, f"Top 10 customers by {c['measure']}")


def b_pareto(c, t):
    tb = c["cust_tbl"]
    if tb is None or len(tb) < 5:
        return None
    cum = tb["sum"].cumsum() / tb["sum"].sum() * 100
    x = np.arange(1, len(cum) + 1) / len(cum) * 100
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=cum.values, name="Cumulative share", mode="lines", fill="tozeroy",
                             line=dict(color=PALETTE[0], width=3), fillcolor="rgba(37,99,235,.14)"))
    fig.add_trace(go.Scatter(x=[0, 100], y=[0, 100], name="Equal share", mode="lines", line=dict(color=PALETTE[2], dash="dash")))
    fig.update_xaxes(ticksuffix="%", title="Customers (best first)")
    fig.update_yaxes(ticksuffix="%", title=f"Share of {c['measure']}")
    return _style(fig, t, "Revenue concentration (Pareto)")


def b_churn_driver(c, t):
    if c["flag"] is None or not c["driver"]:
        return None
    x = _num(c["df"][c["driver"]])
    ok = x.notna()
    if ok.sum() < 5:
        return None
    bins = pd.cut(x[ok], bins=min(8, max(2, x[ok].nunique())), duplicates="drop")
    agg = pd.DataFrame({"b": bins.astype(str), "n": 1.0, "c": c["flag"][ok].values}).groupby("b", sort=False).agg(n=("n", "sum"), c=("c", "mean"))
    agg = agg.loc[sorted(agg.index, key=lambda s: float(s.strip("([").split(",")[0]))]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=agg.index, y=agg["n"], name="Customers", marker=dict(color=PALETTE[0], cornerradius=5)))
    fig.add_trace(go.Scatter(x=agg.index, y=agg["c"] * 100, name="Churn rate %", yaxis="y2", mode="lines+markers",
                             line=dict(color=PALETTE[3], width=3)))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, ticksuffix="%"))
    return _style(fig, t, f"Churn rate by {c['driver']}")


def b_churn_pie(c, t):
    f = c["flag"]
    if f is None:
        return None
    left = float(f.sum())
    fig = go.Figure(go.Pie(labels=["Churned", "Retained"], values=[left, len(f) - left], hole=0.62, textinfo="percent",
                           marker=dict(colors=[PALETTE[3], PALETTE[1]], line=dict(color=t["card"], width=2))))
    return _style(fig, t, "Churned vs retained")


def b_churn_cat(c, t):
    if c["flag"] is None or not c["cat"]:
        return None
    g = (c["flag"].groupby(c["df"][c["cat"]].astype(str)).mean() * 100).sort_values()
    fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker=dict(color=PALETTE[3], cornerradius=6)))
    fig.update_xaxes(ticksuffix="%")
    return _style(fig, t, f"Churn rate by {c['cat']}")


def b_scatter(c, t):
    nf = _numeric_features(c["df"])
    if len(nf) < 2:
        return None
    d = c["df"].sample(min(1500, len(c["df"])), random_state=1)
    fig = go.Figure()
    if c["cat"] and d[c["cat"]].nunique() <= 6:
        for i, (k, g) in enumerate(d.groupby(d[c["cat"]].astype(str))):
            fig.add_trace(go.Scatter(x=_num(g[nf[0]]), y=_num(g[nf[1]]), mode="markers", name=str(k),
                                     marker=dict(size=7, opacity=.7, color=PALETTE[i % 8])))
    else:
        fig.add_trace(go.Scatter(x=_num(d[nf[0]]), y=_num(d[nf[1]]), mode="markers", name="Records",
                                 marker=dict(size=7, opacity=.7, color=PALETTE[0])))
    fig.update_xaxes(title=str(nf[0]), showgrid=True, gridcolor=t["line"])
    fig.update_yaxes(title=str(nf[1]))
    return _style(fig, t, f"{nf[1]} vs {nf[0]}")


def b_hist(c, t):
    nf = _numeric_features(c["df"])
    if not nf:
        return None
    fig = go.Figure(go.Histogram(x=_num(c["df"][nf[0]]).dropna(), nbinsx=24, marker=dict(color=PALETTE[1])))
    return _style(fig, t, f"Distribution of {nf[0]}")


def b_custtable(c, t):
    tb = c["cust_tbl"]
    if tb is None or not c["sales"]:
        return None
    out = tb.head(10).reset_index()
    out.columns = ["Customer", "Orders", c["measure"]]
    return out



def b_missing(c, t):
    df = c["df"]
    miss = df.isna().mean().sort_values(ascending=False) * 100
    miss = miss[miss > 0].head(10)[::-1]
    if len(miss):
        fig = go.Figure(go.Bar(x=miss.values, y=miss.index.astype(str), orientation="h", marker=dict(color=PALETTE[3], cornerradius=6)))
        fig.update_xaxes(ticksuffix="%")
        return _style(fig, t, "Missing values by column")
    uq = df.nunique().sort_values(ascending=False).head(10)[::-1]
    fig = go.Figure(go.Bar(x=uq.values, y=uq.index.astype(str), orientation="h", marker=dict(color=PALETTE[1], cornerradius=6)))
    return _style(fig, t, "No missing values - unique values per column")


def b_types(c, t):
    df = c["df"]
    kinds = pd.Series({
        "Numeric": len(df.select_dtypes("number").columns),
        "Date": len(df.select_dtypes("datetime").columns),
        "Text / category": len(df.columns) - len(df.select_dtypes(["number", "datetime"]).columns),
    })
    kinds = kinds[kinds > 0]
    fig = go.Figure(go.Pie(labels=kinds.index, values=kinds.values, hole=0.62, textinfo="label+value",
                           marker=dict(colors=PALETTE, line=dict(color=t["card"], width=2))))
    fig.update_layout(showlegend=False)
    return _style(fig, t, "Column types")

BD_PLACES = {"dhaka": (23.81, 90.41), "chattogram": (22.34, 91.83), "chittagong": (22.34, 91.83), "khulna": (22.82, 89.55), "rajshahi": (24.37, 88.60),
             "sylhet": (24.90, 91.87), "barishal": (22.70, 90.37), "barisal": (22.70, 90.37), "rangpur": (25.74, 89.25), "mymensingh": (24.75, 90.40),
             "cumilla": (23.46, 91.18), "comilla": (23.46, 91.18), "gazipur": (24.00, 90.42), "narayanganj": (23.62, 90.50), "bogura": (24.85, 89.37),
             "bogra": (24.85, 89.37), "jashore": (23.17, 89.21), "jessore": (23.17, 89.21), "cox's bazar": (21.43, 91.98), "coxs bazar": (21.43, 91.98)}


def b_map(c, t):
    """Bubble map of Bangladesh when the region column holds division / city names."""
    col = c["region"]
    if not col or not c["sales"]:
        return None
    key = c["df"][col].astype(str).str.strip().str.lower().str.replace(r"\s+(division|city)$", "", regex=True)
    g = c["m"].groupby(key).sum()
    pts = [(k, BD_PLACES[k][0], BD_PLACES[k][1], v) for k, v in g.items() if k in BD_PLACES]
    if len(pts) < 3:
        return None
    mx = max(p[3] for p in pts) or 1
    fig = go.Figure(go.Scattergeo(
        lat=[p[1] for p in pts], lon=[p[2] for p in pts], text=[f"{p[0].title()}: {_fmt(p[3])}" for p in pts], hoverinfo="text",
        marker=dict(size=[14 + 46 * (p[3] / mx) ** 0.5 for p in pts], color=PALETTE[0], opacity=.75, line=dict(color="white", width=1))))
    fig.update_geos(lonaxis_range=[87.6, 93.0], lataxis_range=[20.4, 26.9], projection_type="mercator", showcountries=True, countrycolor=t["mut"],
                    showland=True, landcolor=t["line"], showocean=False, bgcolor="rgba(0,0,0,0)", resolution=50)
    return _style(fig, t, f"{c['measure']} by location (map)", 380)


# ---------------------------------------------------------------- layouts
PLANS = {
    "exec": ("exec", [[(b_trend, 2), (b_donut, 1)], [(b_group, 1), (b_top, 1)],
                      [(b_churn_driver, 2), (b_churn_pie, 1)], [(b_churn_cat, 1), (b_custtable, 1)], [(b_map, 1)]]),
    "sales": ("sales", [[(b_trend, 2), (b_donut, 1)], [(b_group, 1), (b_top, 1)], [(b_map, 1)]]),
    "forecast": ("forecast", [[(b_trend, 2), (b_mom, 1)]]),
    "value": ("value", [[(b_pareto, 1), (b_topcust, 1)], [(b_custtable, 1)]]),
    "churn": ("churn", [[(b_churn_driver, 2), (b_churn_pie, 1)], [(b_churn_cat, 1), (b_group, 1)]]),
    "recs": ("recs", [[(b_top, 1), (b_donut, 1)]]),
    "seg": ("seg", [[(b_scatter, 2), (b_hist, 1)]]),
    "data": ("data", [[(b_missing, 2), (b_types, 1)]]),
    "home": ("home", [[(b_trend, 2), (b_donut, 1)]]),
    "report": ("exec", []),
}
TITLES = {"exec": "Performance", "sales": "Sales overview", "forecast": "Trend & growth", "value": "Customer value overview",
          "churn": "Churn overview", "recs": "Product overview", "seg": "Data at a glance",
          "data": "Dataset health", "home": "Live snapshot", "report": "Key metrics"}


def df_fingerprint(df):
    """Cheap content fingerprint: shape, columns, sampled rows and column sums (for caching built charts)."""
    try:
        step = max(1, len(df) // 400)
        samp = int(pd.util.hash_pandas_object(df.iloc[::step].astype(str), index=False).sum() % (2 ** 61))
        nums = tuple(round(float(x), 4) for x in df.select_dtypes("number").sum().head(20))
        return (df.shape, tuple(map(str, df.columns)), samp, nums)
    except Exception:
        return (df.shape, id(df))


def render_module_overview(df, module, features=None, dark=False):
    """Visual strip shown at the top of a module page (KPI cards + charts) before the ML controls. Cached per dataset."""
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    kind, rows = PLANS[module]
    cache = st.session_state.setdefault("_bi_cache", {})
    ckey = (module, df_fingerprint(df), bool(dark), str(features)[:300])
    try:
        if ckey in cache:
            cards, built_rows = cache[ckey]
        else:
            with st.spinner(L("Preparing your dashboard...")):
                c = _ctx(df, features)
                cards = _kpis(c, kind)
                built_rows = []
                for row in rows:
                    built = [(w, fn(c, t)) for fn, w in row]
                    built = [b for b in built if b[1] is not None]
                    if built:
                        built_rows.append(built)
            if len(cache) > 30:
                cache.pop(next(iter(cache)))
            cache[ckey] = (cards, built_rows)
        if cards:
            st.markdown(f"<div class='bi-sec'>{L(TITLES[module])}</div><div class='bi-kpis'>{''.join(cards)}</div>", unsafe_allow_html=True)
        for r, built in enumerate(built_rows):
            cols = st.columns([w for w, _ in built])
            for i, (_, obj) in enumerate(built):
                with cols[i]:
                    with st.container(border=True):
                        if isinstance(obj, pd.DataFrame):
                            st.markdown("**" + L("Top customers") + "**")
                            st.dataframe(obj, hide_index=True)
                        else:
                            st.plotly_chart(obj, key=f"bi_{module}_{r}_{i}", config={"displayModeBar": False})
        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    except Exception as exc:  # a visual strip must never break the page
        st.caption(f"{L('Overview unavailable for this dataset')} ({type(exc).__name__}).")


def auto_insights(df, features=None, limit=8):
    """Plain-language findings about a dataset: list of (icon, text, level) where level is good / bad / info."""
    out = []
    try:
        c = _ctx(df, features)
        me, m, mo = c["measure"], c["m"], c["monthly"]
        out.append(("📌", f"The dataset has {len(df):,} records and {len(df.columns)} columns. Total {me}: {_fmt(m.sum())}.", "info"))
        if c["delta"] is not None:
            up = c["delta"] >= 0
            out.append(("📈" if up else "📉", f"{me} in the latest month ({mo.index[-1]:%b %Y}) is {'up' if up else 'down'} {abs(c['delta']):.1f}% compared with the month before.",
                        "good" if up else "bad"))
        if mo is not None:
            out.append(("🏆", f"Best month: {mo.idxmax():%b %Y} ({_fmt(mo.max())}). Weakest month: {mo.idxmin():%b %Y} ({_fmt(mo.min())}).", "info"))
        for col in (c["cat"], c["region"]):
            if col and df[col].nunique() > 1 and m.sum():
                g = m.groupby(df[col].astype(str)).sum().sort_values(ascending=False)
                share = g.iloc[0] / g.sum() * 100
                out.append(("🥇", f"Top {col}: {g.index[0]} brings {share:.0f}% of {me}." + (" This is a high dependence on one group." if share > 50 else ""),
                            "bad" if share > 50 else "info"))
        tb = c["cust_tbl"]
        if tb is not None and len(tb) >= 10 and tb["sum"].sum():
            k = max(1, int(len(tb) * 0.1))
            share = tb["sum"].head(k).sum() / tb["sum"].sum() * 100
            out.append(("💎", f"The top 10% of customers ({k:,}) generate {share:.0f}% of {me}.", "bad" if share > 60 else "info"))
        if c["flag"] is not None:
            rate = c["flag"].mean() * 100
            txt = f"Churn rate is {rate:.1f}%."
            if c["cat"] and df[c["cat"]].nunique() > 1:
                r = (c["flag"].groupby(df[c["cat"]].astype(str)).mean() * 100).sort_values(ascending=False)
                txt += f" Highest churn: {c['cat']} '{r.index[0]}' ({r.iloc[0]:.1f}%)."
            out.append(("⚠️" if rate >= 15 else "✅", txt, "bad" if rate >= 20 else ("good" if rate < 10 else "info")))
        miss = df.isna().mean().mean() * 100
        dup = int(df.duplicated().sum())
        if miss > 5 or dup:
            out.append(("🧹", f"Data quality: {miss:.1f}% of cells are empty and {dup:,} rows are duplicates. Clean them in Data Preprocessing.", "bad" if miss > 10 else "info"))
        else:
            out.append(("✅", "Data quality looks good: very few empty cells and no duplicate rows.", "good"))
    except Exception:
        pass
    return out[:limit]


def render_premium_theme(dark=False):
    """Final CSS layer: navy sidebar, readable hero, premium buttons/cards. Call once, at the very end of app.py."""
    t = _theme(dark)
    css = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Sans+Bengali:wght@400;500;600;700&display=swap');
.stApp{font-family:'Inter','Noto Sans Bengali','Nirmala UI',system-ui,-apple-system,'Segoe UI',sans-serif}
.block-container{padding-top:1.6rem !important;max-width:1440px}
[data-testid="stAppDeployButton"],[data-testid="stMainMenu"],footer{display:none !important}

/* ---- sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0a1530 0%%,#11284f 100%%) !important;border-right:0 !important}
[data-testid="stSidebar"] *{color:#d6e2f6 !important}
[data-testid="stSidebar"] [role="radiogroup"] label{border-radius:10px;padding:8px 12px;margin:2px 0;transition:background .15s}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(255,255,255,.08)}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:linear-gradient(90deg,#2563eb,#0ea5e9) !important;box-shadow:0 6px 16px rgba(37,99,235,.35)}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) *{color:#fff !important;font-weight:700}
[data-testid="stSidebar"] [data-baseweb="select"] > div{background:rgba(255,255,255,.09) !important;border:1px solid rgba(255,255,255,.2) !important}
[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.14) !important}
.sidebar-dataset{background:rgba(255,255,255,.08) !important;border:1px solid rgba(255,255,255,.18) !important}

/* ---- hero: always readable */
.hero-panel,.hero-panel *{color:#ffffff !important;-webkit-text-fill-color:#ffffff !important}
.hero-panel h1{font-weight:800 !important;letter-spacing:-.02em}
.hero-footnote{opacity:.8}

/* ---- buttons */
.stButton > button[kind="primary"],.stDownloadButton > button[kind="primary"]{background:linear-gradient(90deg,#2563eb,#0ea5e9) !important;
  color:#fff !important;border:0 !important;border-radius:12px !important;font-weight:700 !important;box-shadow:0 8px 20px rgba(37,99,235,.28);transition:transform .12s,box-shadow .12s}
.stButton > button[kind="primary"]:hover{transform:translateY(-1px);box-shadow:0 12px 26px rgba(37,99,235,.38)}
.stButton > button[kind="secondary"]{border-radius:12px !important;font-weight:600 !important;border:1px solid %(line)s !important}

/* ---- cards */
[data-testid="stMetric"]{background:%(card)s;border:1px solid %(line)s;border-radius:14px;padding:14px 18px;box-shadow:0 6px 18px %(shadow)s}
[data-testid="stMetricValue"]{font-weight:800 !important}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px !important;border-color:%(line)s !important;box-shadow:0 6px 20px %(shadow)s}
[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden;border:1px solid %(line)s}
[data-baseweb="tab-list"]{gap:6px}
[data-baseweb="tab"]{border-radius:10px 10px 0 0;font-weight:600}

/* ---- sidebar polish (readable selects, tidy buttons, no clipped brand) */
[data-testid="stSidebarUserContent"]{padding-top:1.1rem}
section[data-testid="stSidebar"] div[data-baseweb="select"] > div{background:#ffffff !important;border:1px solid rgba(255,255,255,.35) !important;border-radius:10px !important}
section[data-testid="stSidebar"] div[data-baseweb="select"] *{color:#14243b !important}
section[data-testid="stSidebar"] div[data-baseweb="select"] svg{fill:#14243b !important}
section[data-testid="stSidebar"] .stButton > button{background:rgba(255,255,255,.10) !important;border:1px solid rgba(255,255,255,.26) !important;color:#ffffff !important;border-radius:10px !important;font-weight:600 !important;box-shadow:none !important}
section[data-testid="stSidebar"] .stButton > button:hover{background:rgba(255,255,255,.22) !important}
section[data-testid="stSidebar"] .stButton > button *{color:#ffffff !important}
section[data-testid="stSidebar"] [data-testid="stExpander"]{background:rgba(255,255,255,.06) !important;border:1px solid rgba(255,255,255,.16) !important;border-radius:12px !important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary *{color:#ffffff !important;font-weight:600}
section[data-testid="stSidebar"] label[data-baseweb="radio"] > div:first-child:not(:has([data-testid="stMarkdownContainer"])){display:none !important}
section[data-testid="stSidebar"] label[data-baseweb="radio"]{padding-left:12px !important}

/* ---- polish: motion, focus, scrollbars, phones, print */
.bi-kpi{transition:transform .15s ease,box-shadow .15s ease}
.bi-kpi:hover{transform:translateY(-2px);box-shadow:0 12px 26px %(shadow)s}
:focus-visible{outline:2px solid #2563eb !important;outline-offset:2px}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:%(line)s;border-radius:8px}
[data-testid="stSidebar"] ::-webkit-scrollbar-thumb{background:rgba(255,255,255,.22)}
@media (max-width:768px){
  .block-container{padding:1rem .75rem !important}
  .bi-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
  .bi-kpi .v{font-size:1.45rem}
  h1{font-size:1.6rem !important}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important;animation:none !important}}
@media print{[data-testid="stSidebar"],header,[data-testid="stToolbar"]{display:none !important}.block-container{max-width:none !important}}
</style>""" % t
    st.markdown(css, unsafe_allow_html=True)


def render_bi_dashboard(df, features=None, dark=False, prefix="bi"):
    render_module_overview(df, "exec", features, dark)


def bi_demo_prompt(store_fn, key="demo"):
    """Shown when no dataset is loaded: pick a sample business and load it in one click."""
    st.markdown(_css(LIGHT), unsafe_allow_html=True)
    st.markdown("<div class='bi-note'><b>" + L("No data yet") + "</b><br>" + (
        "Upload your own file in Data Center, or load a sample business to see every dashboard working right away."
        if st.session_state.get("lang", "en") == "en" else
        "ডেটা সেন্টারে নিজের ফাইল আপলোড করুন, অথবা একটি নমুনা ব্যবসা লোড করে সব ড্যাশবোর্ড চালু অবস্থায় দেখুন।") + "</div>", unsafe_allow_html=True)
    kind = template_picker(key)
    if st.button("✨ " + L("Load demo data"), type="primary", key=f"bi_demo_{key}"):
        load_template(store_fn, kind)
        st.rerun()


def render_checklist(state, dark=False):
    """Getting-started tracker: shows which workflow steps are done."""
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    done = [
        ("Connect data", "Upload a file, a picture or the demo dataset", state.get("uploaded_df") is not None),
        ("Prepare", "Clean missing values and duplicates", bool(state.get("preprocessing_applied"))),
        ("Analyse", "Run segmentation, churn, value or forecast",
         any(state.get(k) is not None for k in ("model_results", "segmentation_result", "customer_value_result", "forecast_result", "recommendation_result"))),
        ("Share", "Download the report from Reports", bool(state.get("report_opened"))),
    ]
    n = sum(1 for *_, d in done if d)
    cards = "".join(
        f"<div class='bi-kpi' style='--a:{'#16a34a' if d else '#94a3b8'}'><div class='l'>{L('Step ')}{i}</div>"
        f"<div class='v' style='font-size:1.15rem'>{'✅' if d else '⬜'} {html.escape(L(a))}</div><div class='d nt'>{html.escape(L(b))}</div></div>"
        for i, (a, b, d) in enumerate(done, 1))
    st.markdown(f"<div class='bi-sec'>{L('Getting started')} - {n} {L('of 4 done')}</div><div class='bi-kpis'>{cards}</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------- credits, help, footer
DEV_NAME = "Safin Ahmed Sany"
DEV_GITHUB = "https://github.com/SAFIN-AHMED-SANY"
APP_VERSION = "2.0"
_GH_PATH = ("M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z")
_GH_SVG = f"<svg width='16' height='16' viewBox='0 0 16 16' fill='currentColor' aria-hidden='true'><path d='{_GH_PATH}'/></svg>"


def render_sidebar_extras(has_data, go_fn, store_fn):
    """Quick actions + help guide, placed under the dataset card in the sidebar."""
    st.divider()
    st.caption("QUICK ACTIONS")
    if not has_data:
        kind = template_picker("side")
        if st.button("✨ Try with demo data", key="sb_demo", width="stretch", help="Loads a ready-made dataset so every page shows charts immediately."):
            load_template(store_fn, kind)
            go_fn("📊 Executive Dashboard")
            st.rerun()
    else:
        a, b = st.columns(2)
        if a.button("📊 Dashboard", key="sb_dash", width="stretch"):
            go_fn("📊 Executive Dashboard")
            st.rerun()
        if b.button("🤖 Ask AI", key="sb_ai", width="stretch"):
            go_fn("🤖 AI Assistant")
            st.rerun()
        if st.button("📑 Create report", key="sb_rep", width="stretch"):
            go_fn("📑 Reports")
            st.rerun()
    with st.expander("❓ Help & guide"):
        if st.session_state.get("lang", "en") == "bn":
            st.markdown("**১. ডেটা যোগ করুন** - ডেটা সেন্টারে CSV/Excel ফাইল বা ছবি আপলোড করুন, অথবা ডেমো ডেটা নিন।\n\n"
                        "**২. পরিষ্কার করুন** - ডেটা পরিষ্কার অংশে ফাঁকা ঘর ও পুনরাবৃত্তি ঠিক করুন।\n\n"
                        "**৩. দেখুন** - এআই ইন্টেলিজেন্সে ড্যাশবোর্ড, চার্ন, সেগমেন্ট ও পূর্বাভাস দেখুন।\n\n"
                        "**৪. জিজ্ঞাসা করুন** - এআই সহকারীকে সহজ ভাষায় প্রশ্ন করুন।\n\n"
                        "**৫. শেয়ার করুন** - রিপোর্ট থেকে HTML, Excel বা PDF ডাউনলোড করুন।")
        else:
            st.markdown(
                "**1. Add data** - Data Center: upload a CSV/Excel file or a picture, or use the demo data.\n\n"
                "**2. Clean it** - Data Preprocessing fixes missing values and duplicates.\n\n"
                "**3. Explore** - AI Intelligence shows dashboards, churn, segments and forecasts.\n\n"
                "**4. Ask** - AI Assistant answers in plain words, e.g. *top 5 products by revenue*.\n\n"
                "**5. Share** - Reports: download an HTML, Excel or PDF report.\n\n"
                "Tip: use **Active Dataset** to switch between files, and **Appearance** for Light/Dark mode.")


def render_sidebar_credit():
    st.markdown(
        "<div style=\"margin-top:14px;padding:14px;border-radius:14px;"
        "background:linear-gradient(135deg,rgba(37,99,235,.38),rgba(14,165,233,.18));border:1px solid rgba(255,255,255,.2)\">"
        "<div style=\"font-size:.66rem;letter-spacing:.14em;color:#a9bdd8 !important\">DEVELOPED BY</div>"
        f"<div style=\"font-weight:800;font-size:1.02rem;color:#ffffff !important;margin:2px 0 10px\">{DEV_NAME}</div>"
        f"<a href=\"{DEV_GITHUB}\" target=\"_blank\" rel=\"noopener noreferrer\" style=\"display:flex;gap:8px;align-items:center;justify-content:center;"
        "background:#ffffff;color:#0a1530 !important;text-decoration:none;border-radius:10px;padding:8px 10px;font-weight:700;font-size:.85rem\">"
        f"{_GH_SVG}<span style=\"color:#0a1530 !important\">GitHub profile</span></a>"
        f"<div style=\"font-size:.68rem;color:#a9bdd8 !important;margin-top:10px\">Retail Intelligence Studio · v{APP_VERSION}</div></div>",
        unsafe_allow_html=True,
    )


def render_footer(dark=False):
    t = _theme(dark)
    st.markdown(
        f"<div style=\"text-align:center;margin:44px 0 8px;padding-top:16px;border-top:1px solid {t['line']};color:{t['mut']};font-size:.82rem\">"
        f"Retail Intelligence Studio · v{APP_VERSION} · {L('Developed by')} "
        f"<a href=\"{DEV_GITHUB}\" target=\"_blank\" rel=\"noopener noreferrer\" style=\"color:#2563eb;font-weight:700;text-decoration:none\">{DEV_NAME}</a>"
        f" · <a href=\"{DEV_GITHUB}\" target=\"_blank\" rel=\"noopener noreferrer\" style=\"color:{t['mut']};text-decoration:none\">GitHub</a></div>",
        unsafe_allow_html=True,
    )
