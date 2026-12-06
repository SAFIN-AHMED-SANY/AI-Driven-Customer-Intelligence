"""
assistant_pro.py - upgraded AI Assistant.

* Smart engine: answers real data questions with calculations AND charts
  ("top 5 products by revenue", "revenue by region", "monthly trend", "churn by category",
   "correlation between age and revenue", "find outliers", "summarize my data", "sales in Dhaka").
* Existing session-result answers (models, segments, forecasts) are kept through `fallback_fn`.
* Optional Claude mode: open-ended questions go to the Claude API (needs the user's own API key).
"""
import json
import os
import re
import urllib.request

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from bi_dashboard import PALETTE, _churn_flag, _css, _ctx, _fmt, _kpi, _num, _style, _theme, auto_insights, b_trend

SESSION_FIRST = re.compile(r"model|accuracy|f1 |roc|high.?risk|at.?risk|forecast|next month|recommend|retention|what should i do|data quality|duplicate|missing|null")
GENERIC_PREFIX = "I can help with dataset quality"
DEFAULT_MODEL = "claude-sonnet-5-5"


def _norm(s):
    return re.sub(r"[^a-z0-9\u0980-\u09ff]+", " ", str(s).lower()).strip()


def _mentioned(df, qn):
    padded = " " + qn + " "
    hits = []
    for col in df.columns:
        n = _norm(col)
        if not n:
            continue
        for form in (" " + n + " ", " " + n + "s ", " " + n + "es "):
            if form in padded:
                hits.append((padded.index(form), col))
                break
    return [c for _, c in sorted(hits)]


def _value_filter(df, qn):
    """'sales in Dhaka' -> filter rows where a low-cardinality text column has the mentioned value."""
    padded, applied, out = " " + qn + " ", [], df
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]) or df[col].nunique() > 60:
            continue
        for v in df[col].dropna().astype(str).unique():
            nv = _norm(v)
            if len(nv) >= 3 and " " + nv + " " in padded and nv != _norm(col):
                out = out[out[col].astype(str) == v]
                applied.append(f"{col} = {v}")
                break
        if len(applied) >= 2:
            break
    return out, applied


def _agg_of(qn):
    for pat, name in (("average|avg|mean", "mean"), ("maximum|highest value|largest value|max", "max"),
                      ("minimum|lowest value|smallest value|min", "min"), ("how many|count|number of", "count"),
                      ("total|sum", "sum")):
        if re.search(r"\b(" + pat + r")\b", qn):
            return name
    return None


AGG_LABEL = {"sum": "total", "mean": "average", "max": "maximum", "min": "minimum", "count": "count"}


def _lines(series, measure, total, agg):
    out = []
    for i, (k, v) in enumerate(series.items(), 1):
        share = f" ({v / total * 100:.0f}% of all)" if agg == "sum" and total else ""
        out.append(f"{i}. **{k}** - {_fmt(v) if abs(v) >= 1000 else f'{v:,.2f}'.rstrip('0').rstrip('.')}{share}")
    return "\n".join(out)


def smart_answer(df, features, question, dark=False):
    """Return dict(text, fig, table) or None when the question is not a data calculation."""
    t = _theme(dark)
    qn = _norm(question)
    if not qn:
        return None
    work, applied = _value_filter(df, qn)
    if work.empty:
        return None
    c = _ctx(work, features)
    mention = _mentioned(work, qn)
    num_m = [x for x in mention if pd.api.types.is_numeric_dtype(work[x])]
    cat_m = [x for x in mention if not pd.api.types.is_numeric_dtype(work[x])]
    scope = f" _(filtered: {', '.join(applied)})_" if applied else ""

    # role words -> detected columns
    measure = num_m[0] if num_m else (c["sales"] if re.search(r"revenue|sales|income|turnover|earning|amount|profit", qn) or not num_m else None)
    if "churn" in qn:
        cat_m = [x for x in cat_m if x != c.get("churn_col")]
    group = cat_m[0] if cat_m else None
    if group is None:
        for pat, col in ((r"product|item|sku", c["prod"]), (r"region|area|city|branch|zone", c["region"]),
                         (r"categor|segment|department", c["cat"]), (r"customer|client", c["cust"])):
            if col and re.search(pat, qn):
                group = col
                break
    agg = _agg_of(qn)

    # 1. summary
    if re.search(r"summar|overview|insight|key finding|tell me about|analy[sz]e my data|what is happening", qn):
        items = auto_insights(work, features, limit=8)
        if items:
            return dict(text=f"**Here is what stands out in your data**{scope}\n\n" + "\n".join(f"- {i} {tx}" for i, tx, _ in items))

    # 2. outliers
    if re.search(r"outlier|anomal|unusual|abnormal", qn):
        col = (num_m or [c["sales"]])[0]
        if col:
            s = _num(work[col]).dropna()
            if len(s) > 8:
                q1, q3 = s.quantile([.25, .75])
                lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
                bad = work.loc[s.index[(s < lo) | (s > hi)]]
                fig = go.Figure(go.Box(x=s, name=str(col), marker_color=PALETTE[0], boxpoints="outliers"))
                txt = f"**{len(bad):,} outliers** found in **{col}** (normal range {_fmt(max(lo, s.min()))} to {_fmt(hi)}).{scope}"
                return dict(text=txt, fig=_style(fig, t, f"Outliers in {col}", 280), table=bad.head(10) if len(bad) else None)

    # 3. correlation
    if re.search(r"correlat|relationship|related|depend|impact|affect", qn):
        cols = (num_m + [x for x in _num_cols(work) if x not in num_m])[:2] if len(num_m) >= 1 else _num_cols(work)[:2]
        if len(cols) == 2:
            a, b = _num(work[cols[0]]), _num(work[cols[1]])
            r = a.corr(b)
            if pd.notna(r):
                strength = "very weak" if abs(r) < .2 else "weak" if abs(r) < .4 else "moderate" if abs(r) < .7 else "strong"
                d = pd.DataFrame({"x": a, "y": b}).dropna().sample(min(1500, len(work)), random_state=1)
                fig = go.Figure(go.Scatter(x=d.x, y=d.y, mode="markers", marker=dict(size=7, opacity=.65, color=PALETTE[0])))
                fig.update_xaxes(title=cols[0], showgrid=True, gridcolor=t["line"])
                fig.update_yaxes(title=cols[1])
                return dict(text=f"The correlation between **{cols[0]}** and **{cols[1]}** is **{r:+.2f}** - a {strength} {'positive' if r > 0 else 'negative'} relationship. Correlation does not prove cause.{scope}",
                            fig=_style(fig, t, f"{cols[1]} vs {cols[0]}"))

    # 4. distribution
    if re.search(r"distribution|histogram|spread|range of", qn) and (num_m or c["sales"]):
        col = (num_m or [c["sales"]])[0]
        s = _num(work[col]).dropna()
        if len(s):
            fig = go.Figure(go.Histogram(x=s, nbinsx=24, marker=dict(color=PALETTE[1])))
            return dict(text=f"**{col}**: average {s.mean():,.2f}, median {s.median():,.2f}, min {s.min():,.2f}, max {s.max():,.2f}.{scope}",
                        fig=_style(fig, t, f"Distribution of {col}", 300))

    # 5. trend over time
    if re.search(r"trend|monthly|over time|by month|per month|each month|growth|seasonal", qn) and c["monthly"] is not None:
        mo = c["monthly"]
        up = c["delta"] is not None and c["delta"] >= 0
        txt = (f"**{c['measure']} by month**: latest month {_fmt(mo.iloc[-1])}"
               + (f" ({'up' if up else 'down'} {abs(c['delta']):.1f}% vs previous)" if c["delta"] is not None else "")
               + f". Best month: **{mo.idxmax():%b %Y}** ({_fmt(mo.max())}); weakest: **{mo.idxmin():%b %Y}** ({_fmt(mo.min())}).{scope}")
        return dict(text=txt, fig=b_trend(c, t))

    # 6. churn
    if "churn" in qn and c["flag"] is not None:
        g = group if group and group != c["cust"] else (c["cat"] if re.search(r"\bby\b|each|per", qn) else None)
        if g:
            r = (c["flag"].groupby(work[g].astype(str)).mean() * 100).sort_values(ascending=False)
            fig = go.Figure(go.Bar(x=r.values[::-1], y=r.index[::-1], orientation="h", marker=dict(color=PALETTE[3], cornerradius=6)))
            fig.update_xaxes(ticksuffix="%")
            return dict(text=f"Churn rate by **{g}**: highest is **{r.index[0]}** at {r.iloc[0]:.1f}%, lowest is {r.index[-1]} at {r.iloc[-1]:.1f}%. Overall: {c['flag'].mean() * 100:.1f}%.{scope}",
                        fig=_style(fig, t, f"Churn rate by {g}", 300))
        return dict(text=f"The overall churn rate is **{c['flag'].mean() * 100:.1f}%** ({int(c['flag'].sum()):,} of {len(c['flag']):,} records).{scope}")

    # 7. ranking / breakdown by a group
    wants_rank = re.search(r"top|bottom|best|worst|highest|lowest|\bby\b|\bper\b|each|share|breakdown|compare|which|rank|most|least", qn)
    if group and wants_rank:
        n_match = re.search(r"(?:top|bottom|best|worst)\s+(\d+)|(\d+)\s+(?:best|worst|top|bottom)", qn)
        n = int(next(x for x in n_match.groups() if x)) if n_match else (5 if re.search(r"top|bottom|best|worst|which|most|least", qn) else 10)
        asc = bool(re.search(r"bottom|worst|lowest|least|weakest", qn))
        use_count = agg == "count" or measure is None
        a = "count" if use_count else (agg or ("mean" if re.search(r"age|rate|score|rating|price|tenure|percent", _norm(measure or "")) else "sum"))
        s = work.groupby(work[group].astype(str)).size() if use_count else _num(work[measure]).groupby(work[group].astype(str)).agg(a)
        s = s.dropna().sort_values(ascending=asc).head(n)
        if len(s):
            total = (work.groupby(work[group].astype(str)).size().sum() if use_count else _num(work[measure]).sum())
            label = "records" if use_count else f"{AGG_LABEL[a]} {measure}"
            ordered = s[::-1]
            fig = go.Figure(go.Bar(x=ordered.values, y=ordered.index, orientation="h", marker=dict(color=PALETTE[0] if not asc else PALETTE[2], cornerradius=6)))
            ranked = re.search(r"top|bottom|best|worst|lowest|highest|most|least|which|rank", qn)
            title = f"{'Bottom' if asc else 'Top'} {len(s)} {group} by {label}" if ranked else f"{label.capitalize()} by {group}"
            return dict(text=f"**{title}**{scope}\n\n" + _lines(s, measure, total, "sum" if a in ("sum", "count") else a),
                        fig=_style(fig, t, title, max(260, 60 + 34 * len(s))),
                        table=s.rename(label).reset_index().rename(columns={"index": group}))

    # 8. single numbers
    if re.search(r"how many|number of|count", qn):
        for pat, col, name in ((r"customer|client", c["cust"], "unique customers"), (r"product|item", c["prod"], "unique products")):
            if col and re.search(pat, qn):
                return dict(text=f"There are **{work[col].nunique():,}** {name}.{scope}")
        if re.search(r"row|record|order|transaction|entr", qn):
            return dict(text=f"There are **{len(work):,}** records.{scope}")
    if measure and (agg or re.search(r"revenue|sales|income|profit|amount|earning", qn)):
        s = _num(work[measure]).dropna()
        a = agg if agg in ("sum", "mean", "max", "min") else "sum"
        if len(s):
            v = getattr(s, a)()
            return dict(text=f"The {AGG_LABEL[a]} **{measure}** is **{v:,.2f}** across {len(s):,} records.{scope}")
    return None


def _num_cols(df):
    return [x for x in df.columns if pd.api.types.is_numeric_dtype(df[x]) and df[x].nunique() > 5]


# ------------------------------------------------------------------ Claude (optional)
def _secret(name):
    try:
        return st.secrets.get(name)
    except Exception:
        return None


def get_api_key():
    return st.session_state.get("anthropic_key") or _secret("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY") or ""


def build_context(df, features, extra=None):
    parts = [f"Dataset: {len(df):,} rows, {len(df.columns)} columns."]
    cols = []
    for col in list(df.columns)[:40]:
        s = df[col]
        cols.append(f"- {col} [{s.dtype}] missing {s.isna().mean() * 100:.1f}%, unique {s.nunique()}, e.g. {list(s.dropna().astype(str).unique()[:4])}")
    parts.append("Columns:\n" + "\n".join(cols))
    num = df.select_dtypes("number")
    if not num.empty:
        parts.append("Numeric summary:\n" + num.describe().T.round(2).head(15).to_string())
    for col in [x for x in df.columns if df[x].dtype == object and df[x].nunique() <= 30][:6]:
        parts.append(f"Top values of {col}: " + ", ".join(f"{k} ({v})" for k, v in df[col].value_counts().head(6).items()))
    ins = auto_insights(df, features, limit=8)
    if ins:
        parts.append("Computed findings:\n" + "\n".join(f"- {tx}" for _, tx, _ in ins))
    parts.append("Sample rows:\n" + df.head(8).to_csv(index=False))
    if extra:
        parts.append("Analyses already run in this session:\n" + "\n".join(f"- {k}: {v}" for k, v in extra.items()))
    return "\n\n".join(parts)[:14000]


SYSTEM = ("You are a senior business-intelligence analyst inside a retail analytics platform. Answer ONLY from the data context "
          "provided. Never invent numbers; if the context is not enough, say what extra column or analysis is needed. "
          "Be concise, use short bullet points, give one clear recommendation when useful. "
          "Reply in the same language the user writes in (Bengali or English).")


def claude_answer(question, ctx_text, history, key, model):
    msgs = []
    for m in history[-6:]:
        if m.get("role") in ("user", "assistant") and m.get("content"):
            if msgs and msgs[-1]["role"] == m["role"]:
                continue
            msgs.append({"role": m["role"], "content": str(m["content"])[:1500]})
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    if msgs and msgs[-1]["role"] == "user":
        msgs.pop()
    msgs.append({"role": "user", "content": question})
    body = {"model": model, "max_tokens": 900, "system": SYSTEM + "\n\nDATA CONTEXT:\n" + ctx_text, "messages": msgs}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()


# ------------------------------------------------------------------ page
def _suggestions(df, features):
    c = _ctx(df, features)
    m = c["sales"] or "Revenue"
    s = []
    if c["prod"] and c["sales"]:
        s.append(f"Top 5 {c['prod']} by {m}")
    if c["region"] and c["sales"]:
        s.append(f"{m} by {c['region']}")
    if c["cat"] and c["sales"]:
        s.append(f"Which {c['cat']} has the lowest {m}?")
    if c["monthly"] is not None:
        s.append(f"Show the monthly {m} trend")
    if c["flag"] is not None and c["cat"]:
        s.append(f"Churn rate by {c['cat']}")
    nf = _num_cols(df)
    if len(nf) >= 2:
        s.append(f"Correlation between {nf[0]} and {nf[1]}")
    if c["sales"]:
        s.append(f"Find outliers in {c['sales']}")
    s += ["Summarize my data", "How many records are there?"]
    return s[:9]


def render_assistant_page(df, features, fallback_fn, dark=False, dataset_name="active dataset", extra_ctx=None):
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    hist = st.session_state.setdefault("chat_history", [])
    key = get_api_key()
    use_claude = bool(key) and st.session_state.get("assistant_use_claude", True)
    st.markdown("<div class='bi-kpis'>" + "".join([
        _kpi("Dataset", str(dataset_name)[:22], accent=PALETTE[0], note="connected"),
        _kpi("Records", f"{len(df):,}", accent=PALETTE[1], note=f"{len(df.columns)} columns"),
        _kpi("Questions asked", f"{sum(1 for m in hist if m['role'] == 'user')}", accent=PALETTE[2]),
        _kpi("Mode", "Smart + Claude" if use_claude else "Smart (offline)", accent=PALETTE[4],
             note="open questions use Claude" if use_claude else "add an API key for open questions"),
    ]) + "</div>", unsafe_allow_html=True)

    with st.expander("✨ Claude mode (optional) - answer open-ended questions", expanded=False):
        st.markdown("Calculations, rankings, trends and charts always run **on your computer**. "
                    "For open questions (\"why might sales be falling?\") the assistant can ask Claude. "
                    "Only column names, summary statistics and 8 sample rows are sent - never the full dataset.")
        k = st.text_input("Anthropic API key", value=st.session_state.get("anthropic_key", ""), type="password", key="assistant_key_input",
                          help="Or set ANTHROPIC_API_KEY in .streamlit/secrets.toml or as an environment variable.")
        if k != st.session_state.get("anthropic_key", ""):
            st.session_state["anthropic_key"] = k.strip()
            st.rerun()
        st.checkbox("Use Claude for open-ended questions", value=True, key="assistant_use_claude")
        st.text_input("Model", value=os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL), key="assistant_model")

    st.markdown("<div class='bi-sec'>Try asking</div>", unsafe_allow_html=True)
    sug = _suggestions(df, features)
    cols = st.columns(3)
    for i, q in enumerate(sug):
        with cols[i % 3]:
            if st.button(q, key=f"assistant_sug_{i}", width="stretch"):
                st.session_state["assistant_pending_question"] = q

    question = st.chat_input("Ask anything about your data - totals, rankings, trends, churn, correlations...")
    question = question or st.session_state.pop("assistant_pending_question", None)
    if question:
        with st.spinner("Analyzing your data..."):
            msg = _answer(question, df, features, fallback_fn, dark, hist, key if use_claude else "", extra_ctx)
        hist.append({"role": "user", "content": question})
        hist.append(msg)

    if not hist:
        st.info("👋 Hi! I can calculate, rank, chart and explain your data. Pick a suggestion above or type your own question.")
    for i, m in enumerate(hist):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("fig") is not None:
                st.plotly_chart(m["fig"], key=f"chat_fig_{i}", config={"displayModeBar": False})
            if m.get("table") is not None:
                with st.expander("Show table"):
                    st.dataframe(m["table"], hide_index=True)
            if m.get("source"):
                st.caption(m["source"])

    if hist:
        a, b = st.columns(2)
        with a:
            if st.button("🗑️ Clear conversation", width="stretch", key="assistant_clear"):
                st.session_state.chat_history = []
                st.rerun()
        with b:
            text = "\n\n".join(f"{m['role'].upper()}: {m['content']}" for m in hist)
            st.download_button("⬇️ Download conversation", text, "assistant_conversation.txt", width="stretch")


def _answer(question, df, features, fallback_fn, dark, hist, key, extra_ctx):
    qn = _norm(question)
    if SESSION_FIRST.search(qn):
        txt = fallback_fn(question)
        if not str(txt).startswith(GENERIC_PREFIX):
            return {"role": "assistant", "content": txt, "source": "📋 From your analyses in this session"}
    try:
        res = smart_answer(df, features, question, dark)
    except Exception:
        res = None
    if res:
        return {"role": "assistant", "content": res["text"], "fig": res.get("fig"), "table": res.get("table"),
                "source": "⚙️ Calculated from your data"}
    if key:
        try:
            ctx = build_context(df, features, extra_ctx)
            txt = claude_answer(question, ctx, hist, key, st.session_state.get("assistant_model") or DEFAULT_MODEL)
            if txt:
                return {"role": "assistant", "content": txt, "source": "✨ Claude (based on a summary of your data)"}
        except Exception as exc:
            return {"role": "assistant", "content": f"Claude could not be reached ({type(exc).__name__}). Check the API key and internet connection. Meanwhile, try a calculation question such as \"top 5 products by revenue\"."}
    return {"role": "assistant", "content": fallback_fn(question), "source": "💡 Add a Claude API key for open-ended questions"}
