"""
scheduling.py - e-mail a report now, or schedule it (daily / weekly / monthly).

Schedules are stored in the accounts database and use a signed-in user's SAVED dataset (cleaned version if available).
They are sent by:
  * the background scheduler inside the app      -> set environment variable RI_SCHEDULER=1, or
  * the stand-alone script send_scheduled_reports.py  (run it every hour with Windows Task Scheduler or cron).
Times use the server's local clock.
"""
import datetime as dt
import os
import threading
import time

import streamlit as st

import accounts
import mailer
from i18n import L
from reports_pro import build_html_report, recommended_actions, summary_text
from bi_dashboard import auto_insights

FREQUENCIES = ("daily", "weekly", "monthly")
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MAX_SCHEDULES = 10
RETRY_SECONDS = 1800


# ------------------------------------------------------------------ timing
def last_scheduled_time(freq, day, hour, now):
    """Most recent moment (<= now) at which the schedule should have fired."""
    at = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if freq == "daily":
        return at if at <= now else at - dt.timedelta(days=1)
    if freq == "weekly":
        t = at - dt.timedelta(days=(now.weekday() - day) % 7)
        return t if t <= now else t - dt.timedelta(days=7)
    day = min(max(int(day), 1), 28)
    t = at.replace(day=day)
    if t > now:
        prev = (now.replace(day=1) - dt.timedelta(days=1)).replace(day=day, hour=hour, minute=0, second=0, microsecond=0)
        return prev
    return t


def is_due(s, now=None):
    now = now or dt.datetime.now()
    if not s["active"]:
        return False
    t = last_scheduled_time(s["frequency"], s["day"], s["hour"], now).timestamp()
    return t > s["created_at"] and s["last_sent"] < t and now.timestamp() - (s.get("last_attempt") or 0) > RETRY_SECONDS


# ------------------------------------------------------------------ storage
def add_schedule(uid, dataset_name, frequency, day, hour, recipients, title):
    if frequency not in FREQUENCIES:
        return False, "Unknown frequency."
    good, bad = mailer.parse_recipients(",".join(recipients) if isinstance(recipients, (list, tuple)) else recipients)
    if not good or bad:
        return False, "Please enter valid e-mail addresses." + (f" Not valid: {', '.join(bad)}" if bad else "")
    if len(list_schedules(uid)) >= MAX_SCHEDULES:
        return False, f"You can have up to {MAX_SCHEDULES} schedules."
    with accounts._db() as c:
        c.execute("INSERT INTO schedules(user_id,dataset_name,frequency,day,hour,recipients,title,active,created_at) VALUES(?,?,?,?,?,?,?,1,?)",
                  (uid, dataset_name, frequency, int(day), int(hour), ",".join(good), (title or "Business report")[:120], time.time()))
    accounts.log("schedule_created", f"{dataset_name} {frequency}", accounts.get_user(uid))
    return True, ""


def list_schedules(uid=None):
    with accounts._db() as c:
        q = "SELECT * FROM schedules" + (" WHERE user_id=?" if uid is not None else "") + " ORDER BY id"
        return [dict(r) for r in c.execute(q, (uid,) if uid is not None else ())]


def set_active(uid, sid, flag):
    with accounts._db() as c:
        c.execute("UPDATE schedules SET active=? WHERE id=? AND user_id=?", (1 if flag else 0, sid, uid))


def delete_schedule(uid, sid):
    with accounts._db() as c:
        c.execute("DELETE FROM schedules WHERE id=? AND user_id=?", (sid, uid))


# ------------------------------------------------------------------ building and sending
def report_message(df, title, recipients, features=None, org="", author="", name="dataset", extra_tables=None):
    items = auto_insights(df, features, limit=8)
    acts = recommended_actions(df, features, {})
    text = summary_text(f"{title} - {name}", items, acts) + "\n\nThe full interactive report is attached (open it in your browser)."
    page = build_html_report(title, org or "-", author or "-", df, features, ["Executive summary", "Key metrics", "Revenue & trend", "Breakdown", "Customers", "Churn", "Data quality"],
                             extra_tables or {}, False, {})
    return mailer.build_message(recipients, title, text, attachments=[("Business_Report.html", page.encode("utf-8"), "text/html")])


def send_report(df, title, recipients, features=None, org="", author="", name="dataset"):
    good, bad = mailer.parse_recipients(recipients if isinstance(recipients, str) else ",".join(recipients))
    if not good or bad:
        return False, "Please enter valid e-mail addresses."
    return mailer.send(report_message(df, title, good, features, org, author, name))


def run_due(now=None, send=None):
    """Send every report that is due. Returns a list of (schedule_id, ok, message)."""
    send = send or mailer.send
    now = now or dt.datetime.now()
    results = []
    users = {}
    for s in list_schedules():
        if not is_due(s, now):
            continue
        uid = s["user_id"]
        user = users.setdefault(uid, accounts.get_user(uid))
        ok, err = False, ""
        try:
            item = next((d for d in accounts.list_datasets(uid) if d["name"] == s["dataset_name"]), None)
            if item is None:
                raise LookupError(f"dataset '{s['dataset_name']}' was not found (was it deleted?)")
            payload, _ = accounts.load_dataset(uid, item["id"])
            df = payload["cleaned"] if payload.get("cleaned") is not None else payload["raw"]
            msg = report_message(df, s["title"], s["recipients"].split(","), None, "", user["display_name"] if user else "", s["dataset_name"])
            ok, err = send(msg)
        except Exception as exc:
            ok, err = False, f"{type(exc).__name__}: {exc}"
        with accounts._db() as c:
            if ok:
                c.execute("UPDATE schedules SET last_sent=?, last_attempt=?, last_status='sent' WHERE id=?", (now.timestamp(), now.timestamp(), s["id"]))
            else:
                c.execute("UPDATE schedules SET last_attempt=?, last_status=? WHERE id=?", (now.timestamp(), ("failed: " + err)[:200], s["id"]))
        accounts.log("report_emailed" if ok else "report_failed", f"{s['title']} -> {s['recipients']}" + ("" if ok else f" ({err[:80]})"), user)
        results.append((s["id"], ok, err))
    return results


_THREAD = {"started": False}


def start_background_scheduler(interval=900):
    """Checks for due reports every 15 minutes while the app runs (only when RI_SCHEDULER=1)."""
    if os.environ.get("RI_SCHEDULER") != "1" or _THREAD["started"]:
        return

    def loop():
        while True:
            try:
                run_due()
            except Exception:
                pass
            time.sleep(interval)

    _THREAD["started"] = True
    threading.Thread(target=loop, daemon=True, name="ri-scheduler").start()


# ------------------------------------------------------------------ UI
def render_email_and_schedule(df, features, dataset_name, dark=False):
    user = accounts.current_user()
    with st.expander("📧 " + L("Email this report / schedule it"), expanded=False):
        if not mailer.is_configured():
            st.warning(L("E-mail is not set up yet. Add SMTP_HOST and SMTP_FROM (and SMTP_USER / SMTP_PASSWORD) to .streamlit/secrets.toml - see the README."))
        st.markdown("**" + L("Send now") + "**")
        to = st.text_input(L("Recipients (comma separated)"), key="em_to", placeholder="boss@company.com, team@company.com")
        title = st.text_input(L("Report title"), value=f"Business report - {dataset_name}", key="em_title")
        if st.button(L("Send report now"), type="primary", key="em_send"):
            with st.spinner(L("Sending...")):
                ok, err = send_report(df, title, to, features, "", user["display_name"] if user else "", dataset_name)
            st.success(L("Report sent.")) if ok else st.error(L("Could not send: ") + err)
        st.divider()
        st.markdown("**" + L("Schedule it") + "**")
        if not user:
            st.caption(L("Sign in to schedule reports. Schedules use your saved datasets."))
            return
        if not accounts.can("edit", user):
            st.caption(L("Viewers cannot create schedules."))
            return
        saved = [d["name"] for d in accounts.list_datasets(user["id"])]
        if not saved:
            st.caption(L("Your datasets are saved automatically. Add a dataset first, then come back."))
        else:
            c1, c2, c3 = st.columns(3)
            ds = c1.selectbox(L("Dataset"), saved, index=saved.index(dataset_name) if dataset_name in saved else 0, key="sc_ds")
            freq = c2.selectbox(L("How often"), FREQUENCIES, key="sc_freq")
            hour = c3.selectbox(L("Hour of day"), list(range(24)), index=8, key="sc_hour", format_func=lambda h: f"{h:02d}:00")
            if freq == "weekly":
                day = st.selectbox(L("Day of week"), list(range(7)), format_func=lambda i: WEEKDAYS[i], key="sc_wd")
            elif freq == "monthly":
                day = st.selectbox(L("Day of month"), list(range(1, 29)), key="sc_dom")
            else:
                day = 0
            rcpt = st.text_input(L("Recipients (comma separated)") + " ", key="sc_to", value=user.get("email") or "")
            stitle = st.text_input(L("Report title") + " ", value=f"Weekly business report - {ds}", key="sc_title")
            if st.button(L("Create schedule"), key="sc_add"):
                ok, err = add_schedule(user["id"], ds, freq, day, hour, rcpt, stitle)
                (st.success(L("Schedule created.")) if ok else st.error(L(err)))
                if ok:
                    st.rerun()
        for s in list_schedules(user["id"]):
            when = {"daily": "every day", "weekly": f"every {WEEKDAYS[s['day']] if 0 <= s['day'] < 7 else ''}", "monthly": f"on day {s['day']} of each month"}[s["frequency"]]
            a, b, c = st.columns([5, 1, 1])
            a.markdown(f"**{s['title']}**  \n<span style='opacity:.7;font-size:.8rem'>{s['dataset_name']} · {when} {s['hour']:02d}:00 → {s['recipients']} · {s['last_status'] or 'waiting'}</span>", unsafe_allow_html=True)
            if b.button("⏸" if s["active"] else "▶", key=f"sc_pause_{s['id']}"):
                set_active(user["id"], s["id"], not s["active"])
                st.rerun()
            if c.button("🗑", key=f"sc_del_{s['id']}"):
                delete_schedule(user["id"], s["id"])
                st.rerun()
        st.caption(L("Schedules run while the app is running with RI_SCHEDULER=1, or via send_scheduled_reports.py (see README)."))
