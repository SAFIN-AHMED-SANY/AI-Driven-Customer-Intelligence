"""
connectors.py - bring data in from a link (CSV / Excel / Google Sheets) or from a SQL database.

Safety: links must be http(s); only read-only SELECT queries are allowed; SQLite files are opened read-only.
For a public website set RI_BLOCK_PRIVATE=1 so links to private/internal addresses are refused.
"""
import ipaddress
import os
import re
import socket
import sqlite3
import urllib.parse
from pathlib import Path

import pandas as pd
import streamlit as st

from i18n import L

MAX_ROWS = 500_000
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|truncate|grant|revoke|exec|execute|merge|call|vacuum)\b", re.I)


def is_public():
    """RI_PUBLIC=1 marks a server open to the internet: database connections are switched off, private links are blocked."""
    return os.environ.get("RI_PUBLIC") == "1"


def sheets_to_csv_url(url):
    """Turn a Google Sheets share link into a direct CSV download link."""
    m = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)", url)
    if not m:
        return url
    gid = re.search(r"[#&?]gid=(\d+)", url)
    return f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv" + (f"&gid={gid.group(1)}" if gid else "")


def _blocked_host(host):
    if not (os.environ.get("RI_BLOCK_PRIVATE") == "1" or is_public()) or not host:
        return False
    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return True
    except Exception:
        return True
    return False


def read_url(url):
    u = sheets_to_csv_url((url or "").strip())
    p = urllib.parse.urlparse(u)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Please enter a link that starts with http:// or https://")
    if _blocked_host(p.hostname):
        raise ValueError("This address is not allowed.")
    df = pd.read_excel(u) if p.path.lower().endswith((".xlsx", ".xls")) else pd.read_csv(u)
    return df.head(MAX_ROWS)


def safe_select(query):
    q = (query or "").strip().rstrip(";").strip()
    if not q:
        raise ValueError("Please write a SELECT query.")
    if ";" in q:
        raise ValueError("Only one query at a time is allowed.")
    if not re.match(r"(?is)^(select|with)\b", q):
        raise ValueError("Only SELECT queries are allowed.")
    if FORBIDDEN.search(q):
        raise ValueError("This query contains a word that is not allowed (read-only access).")
    return q


def read_sql(conn_str, query):
    if is_public():
        raise PermissionError("Database connections are switched off on this public server.")
    q = safe_select(query)
    conn_str = (conn_str or "").strip()
    if conn_str.startswith("sqlite:///"):
        path = Path(conn_str[len("sqlite:///"):]).expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(str(path))
        con = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            df = pd.read_sql_query(q, con)
        finally:
            con.close()
    else:
        try:
            from sqlalchemy import create_engine
        except ImportError as exc:
            raise ModuleNotFoundError("sqlalchemy (and your database driver, e.g. psycopg2-binary or pymysql)", name="sqlalchemy") from exc
        engine = create_engine(conn_str)
        try:
            with engine.connect() as con:
                df = pd.read_sql_query(q, con)
        finally:
            engine.dispose()
    return df.head(MAX_ROWS)


def _use_box(df, store_fn, key, default_name, source):
    st.success(f"✅ {len(df):,} × {len(df.columns)}")
    st.dataframe(df.head(10), hide_index=True)
    name = st.text_input(L("Dataset name"), value=default_name, key=f"{key}_name")
    if st.button(L("Use as dataset"), type="primary", key=f"{key}_use"):
        store_fn(name.strip() or default_name, df, f"{key}.csv", source)
        st.session_state.pop(f"{key}_df", None)
        st.rerun()


def render_connectors(store_fn):
    with st.expander("🔌 " + L("Connect to a link or database"), expanded=False):
        tab1, tab2 = st.tabs([L("Link / Google Sheets"), L("SQL database")])
        with tab1:
            st.caption("Paste a link to a CSV/Excel file, or a Google Sheets link (share it as 'Anyone with the link can view').")
            url = st.text_input("Link", key="conn_url", placeholder="https://docs.google.com/spreadsheets/d/...")
            if st.button("Load from link", key="conn_url_go") and url:
                try:
                    st.session_state["conn_url_df"] = read_url(url)
                except Exception as exc:
                    st.error(f"Could not load the link: {exc}")
            if st.session_state.get("conn_url_df") is not None:
                _use_box(st.session_state["conn_url_df"], store_fn, "conn_url", "Linked Dataset", "Web link")
        with tab2:
            if is_public():
                st.info(L("Database connections are switched off on this public server. Use a Google Sheet, a link or a file instead."))
                return
            st.caption("Read-only. SQLite example: sqlite:///C:/data/shop.db  ·  PostgreSQL: postgresql+psycopg2://user:pass@host/db (needs sqlalchemy + driver).")
            cs = st.text_input("Connection string", key="conn_sql_str", type="password")
            q = st.text_area("SELECT query", key="conn_sql_q", placeholder="SELECT * FROM orders LIMIT 50000")
            if st.button("Run query", key="conn_sql_go") and cs and q:
                try:
                    st.session_state["conn_sql_df"] = read_sql(cs, q)
                except Exception as exc:
                    st.error(f"Query failed: {exc}")
            if st.session_state.get("conn_sql_df") is not None:
                _use_box(st.session_state["conn_sql_df"], store_fn, "conn_sql", "SQL Dataset", "SQL query")
