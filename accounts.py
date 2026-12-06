"""
accounts.py - accounts, roles, saved & shared datasets, password recovery, audit log, feedback (SQLite, no extra packages).

Roles:  admin  = everything + manage users + see audit log
        analyst = upload, clean, analyse, save, share
        viewer  = look at shared datasets, dashboards and reports only (cannot upload / clean / save)
The first account created becomes admin.

Password safety: salted PBKDF2-HMAC-SHA256; 5 wrong tries lock the account for 5 minutes.
Recovery: every account gets a one-time RECOVERY CODE at sign-up (works without e-mail). If SMTP is configured
and the account has an e-mail address, a 6-digit code can be e-mailed instead.
Good for one computer / a small team. For a public website also use HTTPS and a hosted identity provider.
"""
import hashlib
import json
import hmac
import os
import re
import secrets
import sqlite3
import time
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st

import mailer
from i18n import L

BASE = Path(os.environ.get("RI_DATA_DIR", "user_data"))
DB_PATH = BASE / "app.db"
FILES = BASE / "datasets"
MAX_DATASETS = 25
MAX_FILE_MB = 100
LOCK_AFTER, LOCK_SECONDS = 5, 300
SESSION_DAYS = 7
RESET_MINUTES, RESET_TRIES = 15, 5
ROLES = ("admin", "analyst", "viewer")
USER_RE = re.compile(r"^[a-z0-9_.-]{3,30}$")


# ------------------------------------------------------------------ database
def _db():
    BASE.mkdir(parents=True, exist_ok=True)
    FILES.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def _ensure_columns(c, table, cols):
    have = {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}
    for name, decl in cols.items():
        if name not in have:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def init_db():
    with _db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, display_name TEXT, salt BLOB, pw_hash BLOB,
            created_at REAL, failed INTEGER DEFAULT 0, locked_until REAL DEFAULT 0, lang TEXT DEFAULT 'en', theme TEXT DEFAULT 'Light');
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires REAL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS datasets(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, name TEXT, filename TEXT, source_info TEXT,
            rows INTEGER, cols INTEGER, path TEXT, saved_at REAL, UNIQUE(user_id, name),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY, user_id INTEGER, rating INTEGER, message TEXT, email TEXT, page TEXT, created_at REAL);
        CREATE TABLE IF NOT EXISTS reset_codes(user_id INTEGER PRIMARY KEY, code_hash TEXT, expires REAL, attempts INTEGER DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts REAL, user_id INTEGER, username TEXT, action TEXT, detail TEXT);
        CREATE TABLE IF NOT EXISTS schedules(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, dataset_name TEXT, frequency TEXT, day INTEGER, hour INTEGER,
            recipients TEXT, title TEXT, active INTEGER DEFAULT 1, created_at REAL, last_sent REAL DEFAULT 0, last_status TEXT DEFAULT '',
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS dashboards(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, name TEXT, payload TEXT, saved_at REAL, UNIQUE(user_id, name),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
        """)
        _ensure_columns(c, "users", {"email": "TEXT DEFAULT ''", "role": "TEXT DEFAULT 'analyst'", "recovery_salt": "BLOB", "recovery_hash": "BLOB"})
        _ensure_columns(c, "datasets", {"shared": "INTEGER DEFAULT 0"})
        _ensure_columns(c, "schedules", {"last_attempt": "REAL DEFAULT 0"})
        if _admin_name():   # on a public server only the named account can ever become admin
            c.execute("UPDATE users SET role='admin' WHERE username=?", (_admin_name(),))
        else:
            c.execute("UPDATE users SET role='admin' WHERE id=(SELECT MIN(id) FROM users) AND NOT EXISTS (SELECT 1 FROM users WHERE role='admin')")


def _admin_name():
    """RI_ADMIN_USER pins who may be admin. Set it before opening a public server, then register that user first."""
    return os.environ.get("RI_ADMIN_USER", "").strip().lower()


def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, 200_000)


def _norm_code(code):
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


# ------------------------------------------------------------------ audit log
def log(action, detail="", user=None, username=None):
    try:
        uid = user["id"] if user else None
        name = username or (user["username"] if user else "")
        with _db() as c:
            c.execute("INSERT INTO audit(ts,user_id,username,action,detail) VALUES(?,?,?,?,?)", (time.time(), uid, name, action, str(detail)[:300]))
    except Exception:
        pass


def audit_frame(limit=500):
    with _db() as c:
        rows = c.execute("SELECT ts,username,action,detail FROM audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    df = pd.DataFrame([dict(r) for r in rows], columns=["ts", "username", "action", "detail"])
    if not df.empty:
        df["ts"] = pd.to_datetime(df["ts"], unit="s")
    return df


# ------------------------------------------------------------------ users
def _new_recovery_code():
    raw = secrets.token_hex(5).upper()
    return f"{raw[:5]}-{raw[5:]}"


def _set_recovery(c, uid):
    code = _new_recovery_code()
    salt = os.urandom(16)
    c.execute("UPDATE users SET recovery_salt=?, recovery_hash=? WHERE id=?", (salt, _hash(_norm_code(code), salt), uid))
    return code


def _check_password(pw):
    if len(pw or "") < 8:
        return "Password must be at least 8 characters."
    return None


def register(username, password, display_name="", email=""):
    """Return (user_dict | None, error). The user dict includes 'recovery_code' - show it once."""
    u = (username or "").strip().lower()
    if not USER_RE.match(u):
        return None, "Username must be 3-30 characters: letters, numbers, dot, dash or underscore."
    err = _check_password(password)
    if err:
        return None, err
    email = (email or "").strip()
    if email and not mailer.EMAIL_RE.match(email):
        return None, "Please enter a valid e-mail address (or leave it empty)."
    salt = os.urandom(16)
    try:
        with _db() as c:
            count = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if os.environ.get("RI_ALLOW_SIGNUP", "1") == "0" and count > 0 and u != _admin_name():
                return None, "Sign-ups are closed on this server."
            is_admin = (u == _admin_name()) if _admin_name() else count == 0
            cur = c.execute("INSERT INTO users(username,display_name,salt,pw_hash,created_at,email,role) VALUES(?,?,?,?,?,?,?)",
                            (u, (display_name or u).strip()[:40], salt, _hash(password, salt), time.time(), email, "admin" if is_admin else "analyst"))
            uid = cur.lastrowid
            code = _set_recovery(c, uid)
    except sqlite3.IntegrityError:
        return None, "This username is already taken."
    user = get_user(uid)
    user["recovery_code"] = code
    log("register", f"role={user['role']}", user)
    return user, None


def get_user(uid):
    with _db() as c:
        r = c.execute("SELECT id,username,display_name,lang,theme,role,email FROM users WHERE id=?", (uid,)).fetchone()
    return dict(r) if r else None


def _locked_message(r):
    return f"Too many attempts. Try again in {int((r['locked_until'] - time.time()) // 60) + 1} minute(s)."


def _count_failure(c, r):
    failed = r["failed"] + 1
    lock = time.time() + LOCK_SECONDS if failed >= LOCK_AFTER else 0
    c.execute("UPDATE users SET failed=?, locked_until=? WHERE id=?", (0 if lock else failed, lock, r["id"]))


def login(username, password):
    u = (username or "").strip().lower()
    with _db() as c:
        r = c.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
        if not r:
            _hash(password or "", b"0" * 16)
            return None, "Wrong username or password."
        if r["locked_until"] and r["locked_until"] > time.time():
            return None, _locked_message(r)
        if hmac.compare_digest(_hash(password or "", r["salt"]), r["pw_hash"]):
            c.execute("UPDATE users SET failed=0, locked_until=0 WHERE id=?", (r["id"],))
            user = get_user(r["id"])
            log("login", "", user)
            return user, None
        _count_failure(c, r)
    log("login_failed", "", username=u)
    return None, "Wrong username or password."


def _set_password(c, uid, new_pw):
    salt = os.urandom(16)
    c.execute("UPDATE users SET salt=?, pw_hash=?, failed=0, locked_until=0 WHERE id=?", (salt, _hash(new_pw, salt), uid))
    c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))  # sign out everywhere


def change_password(uid, old_pw, new_pw):
    err = _check_password(new_pw)
    if err:
        return False, err
    with _db() as c:
        r = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not r or not hmac.compare_digest(_hash(old_pw or "", r["salt"]), r["pw_hash"]):
            return False, "Current password is wrong."
        _set_password(c, uid, new_pw)
    log("password_changed", "", get_user(uid))
    return True, ""


def set_profile(uid, display_name=None, email=None):
    if email is not None and email.strip() and not mailer.EMAIL_RE.match(email.strip()):
        return False, "Please enter a valid e-mail address."
    with _db() as c:
        if display_name is not None:
            c.execute("UPDATE users SET display_name=? WHERE id=?", (display_name.strip()[:40] or None, uid))
        if email is not None:
            c.execute("UPDATE users SET email=? WHERE id=?", (email.strip(), uid))
    return True, ""


def save_settings(uid, lang, theme):
    with _db() as c:
        c.execute("UPDATE users SET lang=?, theme=? WHERE id=?", (lang, theme, uid))


def delete_user(uid):
    user = get_user(uid)
    for d in list_datasets(uid):
        _rm_file(d["path"])
    with _db() as c:
        c.execute("DELETE FROM users WHERE id=?", (uid,))
    log("account_deleted", "", user)


# ------------------------------------------------------------------ roles / admin
def can(action, user=None):
    """action: 'edit' (upload / clean / save / share) | 'admin'."""
    user = user or st.session_state.get("user")
    if not user:
        return action != "admin"  # guests work on their own temporary data
    role = user.get("role", "analyst")
    if action == "admin":
        return role == "admin"
    return role != "viewer"


def require_edit():
    """Call at the top of a page that changes data: viewers see a note and the page stops."""
    if not can("edit"):
        st.info(L("Your role is Viewer: you can look at shared datasets, dashboards and reports, but not upload or change data. Ask an admin to change your role."))
        st.stop()


def list_users():
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT id,username,display_name,role,email,created_at FROM users ORDER BY id")]


def set_role(actor, user_id, role):
    if not actor or actor.get("role") != "admin":
        return False, "Only an admin can change roles."
    if role not in ROLES:
        return False, "Unknown role."
    with _db() as c:
        admins = c.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
        cur = c.execute("SELECT role,username FROM users WHERE id=?", (user_id,)).fetchone()
        if not cur:
            return False, "User not found."
        if cur["role"] == "admin" and role != "admin" and admins <= 1:
            return False, "There must be at least one admin."
        c.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
    log("role_changed", f"{cur['username']}: {cur['role']} -> {role}", actor)
    return True, ""


# ------------------------------------------------------------------ password recovery
def reset_with_recovery(username, code, new_pw):
    """Return (ok, error, new_recovery_code)."""
    err = _check_password(new_pw)
    if err:
        return False, err, None
    u = (username or "").strip().lower()
    with _db() as c:
        r = c.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
        if not r or not r["recovery_hash"]:
            return False, "Username or recovery code is wrong.", None
        if r["locked_until"] and r["locked_until"] > time.time():
            return False, _locked_message(r), None
        if not hmac.compare_digest(_hash(_norm_code(code), r["recovery_salt"]), r["recovery_hash"]):
            _count_failure(c, r)
            log("reset_failed", "recovery code", username=u)
            return False, "Username or recovery code is wrong.", None
        _set_password(c, r["id"], new_pw)
        new_code = _set_recovery(c, r["id"])
    log("password_reset", "recovery code", get_user(r["id"]))
    return True, "", new_code


def request_email_reset(username):
    """Always looks the same from outside (no account guessing). Returns True if an e-mail was actually sent."""
    u = (username or "").strip().lower()
    with _db() as c:
        r = c.execute("SELECT id,email FROM users WHERE username=?", (u,)).fetchone()
        if not r or not r["email"] or not mailer.is_configured():
            return False
        code = f"{secrets.randbelow(10 ** 6):06d}"
        c.execute("INSERT INTO reset_codes(user_id,code_hash,expires,attempts) VALUES(?,?,?,0) ON CONFLICT(user_id) DO UPDATE SET "
                  "code_hash=excluded.code_hash, expires=excluded.expires, attempts=0",
                  (r["id"], hashlib.sha256(f"{r['id']}:{code}".encode()).hexdigest(), time.time() + RESET_MINUTES * 60))
    msg = mailer.build_message(r["email"], "Your password reset code", f"Your password reset code is {code}. It works for {RESET_MINUTES} minutes.\n"
                               "If you did not ask for this, ignore this e-mail.")
    ok, _ = mailer.send(msg)
    log("reset_requested", "e-mail", username=u)
    return ok


def reset_with_email_code(username, code, new_pw):
    err = _check_password(new_pw)
    if err:
        return False, err
    u = (username or "").strip().lower()
    with _db() as c:
        r = c.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()
        row = c.execute("SELECT * FROM reset_codes WHERE user_id=?", (r["id"],)).fetchone() if r else None
        if not row or row["expires"] < time.time() or row["attempts"] >= RESET_TRIES:
            return False, "The code is wrong or expired."
        if not hmac.compare_digest(hashlib.sha256(f"{r['id']}:{(code or '').strip()}".encode()).hexdigest(), row["code_hash"]):
            c.execute("UPDATE reset_codes SET attempts=attempts+1 WHERE user_id=?", (r["id"],))
            return False, "The code is wrong or expired."
        _set_password(c, r["id"], new_pw)
        c.execute("DELETE FROM reset_codes WHERE user_id=?", (r["id"],))
    log("password_reset", "e-mail code", get_user(r["id"]))
    return True, ""


# ------------------------------------------------------------------ keep-me-signed-in tokens
def create_token(uid):
    token = secrets.token_urlsafe(32)
    with _db() as c:
        c.execute("DELETE FROM sessions WHERE expires<?", (time.time(),))
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), uid, time.time() + SESSION_DAYS * 86400))
    return token


def user_from_token(token):
    if not token:
        return None
    with _db() as c:
        r = c.execute("SELECT user_id FROM sessions WHERE token_hash=? AND expires>?", (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
    return get_user(r["user_id"]) if r else None


def drop_token(token):
    if token:
        with _db() as c:
            c.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))


# ------------------------------------------------------------------ datasets
def _rm_file(path):
    try:
        Path(path).unlink()
    except Exception:
        pass


def list_datasets(uid):
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM datasets WHERE user_id=? ORDER BY saved_at DESC", (uid,))]


def list_shared(uid):
    """Datasets other people shared with the team."""
    with _db() as c:
        return [dict(r) for r in c.execute(
            "SELECT d.*, COALESCE(u.display_name,u.username) AS owner FROM datasets d JOIN users u ON u.id=d.user_id "
            "WHERE d.shared=1 AND d.user_id<>? ORDER BY d.saved_at DESC", (uid,))]


def set_shared(uid, ds_id, flag):
    with _db() as c:
        c.execute("UPDATE datasets SET shared=? WHERE id=? AND user_id=?", (1 if flag else 0, ds_id, uid))
    log("dataset_shared" if flag else "dataset_unshared", f"id={ds_id}", get_user(uid))


def save_dataset(uid, name, payload, filename="", source_info=""):
    """payload = {"raw": DataFrame, "cleaned": DataFrame | None}. Returns (ok, message)."""
    existing = {d["name"]: d for d in list_datasets(uid)}
    if name not in existing and len(existing) >= MAX_DATASETS:
        return False, f"You can save up to {MAX_DATASETS} datasets. Delete one first."
    folder = FILES / str(uid)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}.pkl.gz"
    pd.to_pickle(payload, path, compression="gzip")
    if path.stat().st_size > MAX_FILE_MB * 1024 * 1024:
        _rm_file(path)
        return False, f"Dataset is larger than {MAX_FILE_MB} MB and was not saved."
    raw = payload["raw"]
    with _db() as c:
        if name in existing:
            _rm_file(existing[name]["path"])
        c.execute("INSERT INTO datasets(user_id,name,filename,source_info,rows,cols,path,saved_at) VALUES(?,?,?,?,?,?,?,?) "
                  "ON CONFLICT(user_id,name) DO UPDATE SET filename=excluded.filename, source_info=excluded.source_info, rows=excluded.rows, "
                  "cols=excluded.cols, path=excluded.path, saved_at=excluded.saved_at",
                  (uid, name, filename, source_info, len(raw), raw.shape[1], str(path), time.time()))
    log("dataset_saved", name, get_user(uid))
    return True, ""


def _read_payload(path):
    payload = pd.read_pickle(path, compression="gzip")
    return payload if isinstance(payload, dict) else {"raw": payload, "cleaned": None}


def load_dataset(uid, ds_id):
    with _db() as c:
        r = c.execute("SELECT * FROM datasets WHERE id=? AND user_id=?", (ds_id, uid)).fetchone()
    return (_read_payload(r["path"]), dict(r)) if r else (None, None)


def load_shared(ds_id):
    with _db() as c:
        r = c.execute("SELECT * FROM datasets WHERE id=? AND shared=1", (ds_id,)).fetchone()
    return (_read_payload(r["path"]), dict(r)) if r else (None, None)


def delete_dataset(uid, ds_id):
    with _db() as c:
        r = c.execute("SELECT path,name FROM datasets WHERE id=? AND user_id=?", (ds_id, uid)).fetchone()
        if r:
            _rm_file(r["path"])
            c.execute("DELETE FROM datasets WHERE id=? AND user_id=?", (ds_id, uid))
    if r:
        log("dataset_deleted", r["name"], get_user(uid))


# ------------------------------------------------------------------ saved dashboards (chart layouts)
MAX_DASHBOARDS = 20


def list_dashboards(uid):
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT id,name,saved_at,length(payload) AS size FROM dashboards WHERE user_id=? ORDER BY saved_at DESC", (uid,))]


def save_dashboard(uid, name, charts):
    """charts: list of chart-config dicts. Returns (ok, message)."""
    name = (name or "").strip()[:60]
    if not name:
        return False, "Please give the dashboard a name."
    payload = json.dumps(charts, ensure_ascii=False)
    if len(payload) > 200_000:
        return False, "This dashboard is too large to save."
    have = {d["name"] for d in list_dashboards(uid)}
    if name not in have and len(have) >= MAX_DASHBOARDS:
        return False, f"You can save up to {MAX_DASHBOARDS} dashboards. Delete one first."
    with _db() as c:
        c.execute("INSERT INTO dashboards(user_id,name,payload,saved_at) VALUES(?,?,?,?) ON CONFLICT(user_id,name) DO UPDATE SET payload=excluded.payload, saved_at=excluded.saved_at",
                  (uid, name, payload, time.time()))
    log("dashboard_saved", name, get_user(uid))
    return True, ""


def load_dashboard(uid, dash_id):
    with _db() as c:
        r = c.execute("SELECT payload FROM dashboards WHERE id=? AND user_id=?", (dash_id, uid)).fetchone()
    if not r:
        return None
    try:
        data = json.loads(r["payload"])
    except ValueError:
        return None
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else None


def delete_dashboard(uid, dash_id):
    with _db() as c:
        c.execute("DELETE FROM dashboards WHERE id=? AND user_id=?", (dash_id, uid))


def render_dashboard_tools():
    """Save / load custom dashboards (Visual Analytics) in the signed-in user's account."""
    user = current_user()
    with st.expander("💾 " + L("Saved dashboards (in my account)")):
        if not user:
            st.caption(L("Sign in (sidebar) to keep your dashboards after you close the browser."))
            return
        charts = st.session_state.get("custom_charts", [])
        c1, c2 = st.columns([3, 1])
        nm = c1.text_input(L("Dashboard name"), key="dash_save_name", placeholder="e.g. Monthly sales review")
        if c2.button(L("Save"), key="dash_save_btn", width="stretch", disabled=not charts or not can("edit")):
            ok, msg = save_dashboard(user["id"], nm, charts)
            st.success(L("Saved.")) if ok else st.error(L(msg))
        for d in list_dashboards(user["id"]):
            a, b, cdel = st.columns([3, 1, 1])
            a.markdown(f"**{d['name']}**")
            if b.button(L("Load"), key=f"dash_ld_{d['id']}", width="stretch"):
                loaded = load_dashboard(user["id"], d["id"])
                if loaded is not None:
                    st.session_state["custom_charts"] = loaded
                    st.rerun()
            if cdel.button(L("Delete"), key=f"dash_del_{d['id']}", width="stretch"):
                delete_dashboard(user["id"], d["id"])
                st.rerun()


# ------------------------------------------------------------------ feedback
def add_feedback(uid, rating, message, email, page):
    with _db() as c:
        c.execute("INSERT INTO feedback(user_id,rating,message,email,page,created_at) VALUES(?,?,?,?,?,?)",
                  (uid, rating, (message or "")[:2000], (email or "")[:120], page, time.time()))


def feedback_frame():
    with _db() as c:
        rows = c.execute("SELECT f.created_at, u.username, f.rating, f.message, f.email, f.page FROM feedback f LEFT JOIN users u ON u.id=f.user_id ORDER BY f.id DESC").fetchall()
    df = pd.DataFrame([dict(r) for r in rows])
    if not df.empty:
        df["created_at"] = pd.to_datetime(df["created_at"], unit="s")
    return df


# ------------------------------------------------------------------ Streamlit UI
def _dialog(title):
    deco = getattr(st, "dialog", None) or getattr(st, "experimental_dialog", None)
    return deco(title) if deco else (lambda fn: fn)


def current_user():
    return st.session_state.get("user")


def start():
    """Call once per run, before the sidebar: prepares the DB and restores a remembered sign-in."""
    init_db()
    if st.session_state.get("user") is None and not st.session_state.get("signed_out"):
        try:
            tok = st.query_params.get("sid")
        except Exception:
            tok = None
        user = user_from_token(tok)
        if user:
            _set_user(user)


def _set_user(user):
    st.session_state["user"] = {k: v for k, v in user.items() if k != "recovery_code"}
    st.session_state["signed_out"] = False
    st.session_state["lang"] = user.get("lang") or st.session_state.get("lang", "en")
    if user.get("theme") in ("Light", "Dark"):
        st.session_state["theme_mode"] = user["theme"]
    st.session_state["_account_loaded"] = False


def restore_datasets(store_fn, library):
    """Load saved datasets into the session once after sign-in."""
    user = current_user()
    if not user or st.session_state.get("_account_loaded"):
        return
    st.session_state["_account_loaded"] = True
    saved = st.session_state.setdefault("_saved_sig", {})
    for d in reversed(list_datasets(user["id"])):
        if d["name"] in library:
            continue
        payload, _ = load_dataset(user["id"], d["id"])
        if payload is None:
            continue
        store_fn(d["name"], payload["raw"], d["filename"], d["source_info"] or "Saved dataset")
        if payload.get("cleaned") is not None:
            library[d["name"]]["cleaned_df"] = payload["cleaned"]
        saved[d["name"]] = _sig(library[d["name"]])


def _sig(item):
    raw, cl = item.get("raw_df"), item.get("cleaned_df")
    return (len(raw), raw.shape[1], None if cl is None else (len(cl), cl.shape[1]))


def autosave(library):
    """Save new / changed datasets for the signed-in user (not for viewers and guests)."""
    user = current_user()
    if not user or not can("edit", user):
        return
    saved = st.session_state.setdefault("_saved_sig", {})
    for name, item in list(library.items()):
        if item.get("raw_df") is None:
            continue
        sig = _sig(item)
        if saved.get(name) == sig:
            continue
        ok, msg = save_dataset(user["id"], name, {"raw": item["raw_df"], "cleaned": item.get("cleaned_df")}, item.get("filename", ""), item.get("source_info", ""))
        saved[name] = sig
        if not ok:
            st.toast(L(msg))


@_dialog("👤 Account")
def auth_dialog():
    if st.session_state.get("_new_recovery"):
        st.success(L("Your account is ready!"))
        st.markdown(L("**Save this recovery code now.** It is the only way to reset your password without e-mail, and it is shown only once."))
        st.code(st.session_state["_new_recovery"], language=None)
        if st.button(L("I saved it - continue"), type="primary", key="rec_done"):
            st.session_state.pop("_new_recovery", None)
            st.rerun()
        return
    tab1, tab2, tab3 = st.tabs([L("Sign in"), L("Create account"), L("Forgot password")])
    with tab1:
        with st.form("signin_form"):
            u = st.text_input(L("Username"))
            p = st.text_input(L("Password"), type="password")
            keep = st.checkbox("Keep me signed in on this device", value=False,
                               help="Adds a private token to the page address so you stay signed in after a refresh. Do not share that address.")
            if st.form_submit_button(L("Sign in"), type="primary"):
                user, err = login(u, p)
                if err:
                    st.error(L(err))
                else:
                    _after_login(user, keep)
    with tab2:
        with st.form("signup_form"):
            n = st.text_input(L("Your name"))
            u2 = st.text_input(L("Username") + " ", key="su_user")
            em = st.text_input(L("Email (optional)") + " ", key="su_mail", help="Only used for password reset codes and scheduled reports.")
            p2 = st.text_input(L("Password") + " ", type="password", key="su_pass", help="At least 8 characters.")
            if st.form_submit_button(L("Create account"), type="primary"):
                user, err = register(u2, p2, n, em)
                if err:
                    st.error(L(err))
                else:
                    st.session_state["_new_recovery"] = user["recovery_code"]
                    _set_user(user)
                    st.rerun()
    with tab3:
        st.caption(L("Use the recovery code you received at sign-up, or an e-mail code if e-mail is set up."))
        ru = st.text_input(L("Username") + "  ", key="fp_user")
        method = st.radio(L("Method"), ["recovery", "email"], format_func=lambda m: L("Recovery code") if m == "recovery" else L("E-mail code"), horizontal=True, key="fp_method")
        if method == "email" and st.button(L("Send me a code"), key="fp_send"):
            request_email_reset(ru)
            st.info(L("If this account has an e-mail address and e-mail is set up, a code was sent."))
        code = st.text_input(L("Code"), key="fp_code")
        newp = st.text_input(L("New password"), type="password", key="fp_new")
        if st.button(L("Reset password"), type="primary", key="fp_go"):
            if method == "recovery":
                ok, err, nc = reset_with_recovery(ru, code, newp)
                if ok:
                    st.success(L("Password changed. Your NEW recovery code is:"))
                    st.code(nc, language=None)
                else:
                    st.error(L(err))
            else:
                ok, err = reset_with_email_code(ru, code, newp)
                st.success(L("Password changed. You can sign in now.")) if ok else st.error(L(err))


def _after_login(user, keep):
    _set_user(user)
    if keep:
        try:
            st.query_params["sid"] = create_token(user["id"])
        except Exception:
            pass
    st.rerun()


def sign_out():
    user = current_user()
    try:
        drop_token(st.query_params.get("sid"))
        if "sid" in st.query_params:
            del st.query_params["sid"]
    except Exception:
        pass
    log("logout", "", user)
    for k in ("user", "_account_loaded", "_saved_sig"):
        st.session_state.pop(k, None)
    st.session_state["signed_out"] = True


def _load_into_session(store_fn, payload, name, filename, source, track=True):
    store_fn(name, payload["raw"], filename, source)
    lib = st.session_state["dataset_library"]
    if payload.get("cleaned") is not None:
        lib[name]["cleaned_df"] = payload["cleaned"]
    if track:
        st.session_state.setdefault("_saved_sig", {})[name] = _sig(lib[name])


def render_account_sidebar(store_fn, activate_fn, remove_fn):
    user = current_user()
    if not user:
        st.markdown(
            "<div style='padding:10px 12px;border-radius:12px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);font-size:.8rem'>"
            f"👤 <b>{L('Guest mode')}</b><br><span style='opacity:.8'>{L('your data is lost when you refresh')}</span></div>", unsafe_allow_html=True)
        if st.button("🔐 " + L("Sign in / Create account"), key="acct_open", width="stretch"):
            auth_dialog()
        return
    if st.session_state.get("_new_recovery"):
        auth_dialog()
    items = list_datasets(user["id"])
    role = user.get("role", "analyst")
    st.markdown(f"<div style='padding:10px 12px;border-radius:12px;background:rgba(34,197,94,.14);border:1px solid rgba(34,197,94,.35);font-size:.85rem'>"
                f"👤 <b>{user['display_name']}</b> · <span style='opacity:.85'>{role}</span><br><span style='opacity:.85'>{len(items)} "
                + ("saved" if st.session_state.get('lang', 'en') == 'en' else "টি সংরক্ষিত") + "</span></div>", unsafe_allow_html=True)

    with st.expander("💾 " + L("My saved datasets")):
        if not items:
            st.caption("Datasets you add are saved here automatically." if st.session_state.get("lang", "en") == "en" else "আপনার যোগ করা ডেটাসেট এখানে স্বয়ংক্রিয়ভাবে সংরক্ষিত হবে।")
        for d in items:
            st.markdown(f"**{d['name']}**  \n<span style='opacity:.7;font-size:.75rem'>{d['rows']:,} × {d['cols']}</span>", unsafe_allow_html=True)
            share = st.checkbox(L("Share with team"), value=bool(d["shared"]), key=f"sh_{d['id']}", disabled=not can("edit", user))
            if share != bool(d["shared"]):
                set_shared(user["id"], d["id"], share)
                st.rerun()
            a, b = st.columns(2)
            if a.button(L("Load"), key=f"ld_{d['id']}", width="stretch"):
                payload, _ = load_dataset(user["id"], d["id"])
                if payload is not None:
                    _load_into_session(store_fn, payload, d["name"], d["filename"], d["source_info"] or "Saved dataset")
                    st.rerun()
            if b.button(L("Delete"), key=f"dl_{d['id']}", width="stretch"):
                delete_dataset(user["id"], d["id"])
                if d["name"] in st.session_state.get("dataset_library", {}):
                    remove_fn(d["name"])
                st.session_state.get("_saved_sig", {}).pop(d["name"], None)
                st.rerun()

    shared = list_shared(user["id"])
    with st.expander(f"👥 {L('Shared with team')} ({len(shared)})"):
        if not shared:
            st.caption(L("Nobody has shared a dataset yet."))
        for d in shared:
            st.markdown(f"**{d['name']}**  \n<span style='opacity:.7;font-size:.75rem'>{d['owner']} · {d['rows']:,} × {d['cols']}</span>", unsafe_allow_html=True)
            if st.button(L("Open (read-only copy)"), key=f"shl_{d['id']}", width="stretch"):
                payload, _ = load_shared(d["id"])
                if payload is not None:
                    _load_into_session(store_fn, payload, f"{d['name']} (from {d['owner']})", d["filename"], "Shared dataset", track=False)
                    st.session_state.setdefault("_saved_sig", {})[f"{d['name']} (from {d['owner']})"] = _sig(st.session_state["dataset_library"][f"{d['name']} (from {d['owner']})"])
                    st.rerun()

    with st.expander("⚙️ " + L("Profile & security")):
        dn = st.text_input(L("Your name"), value=user["display_name"] or "", key="pf_name")
        em = st.text_input(L("Email (optional)"), value=user.get("email") or "", key="pf_mail")
        if st.button(L("Save profile"), key="pf_save", width="stretch"):
            ok, err = set_profile(user["id"], dn, em)
            if ok:
                user["display_name"], user["email"] = dn.strip() or user["username"], em.strip()
                st.toast(L("Saved"))
            else:
                st.error(L(err))
        st.divider()
        old = st.text_input(L("Current password"), type="password", key="pf_old")
        new = st.text_input(L("New password"), type="password", key="pf_new")
        if st.button(L("Change password"), key="pf_pw", width="stretch"):
            ok, err = change_password(user["id"], old, new)
            st.success(L("Password changed.")) if ok else st.error(L(err))
        st.divider()
        sure = st.checkbox("Delete my account and all saved data", key="acct_del_ok")
        if sure and st.button("⚠️ Delete account permanently", key="acct_del"):
            delete_user(user["id"])
            sign_out()
            st.rerun()

    if can("admin", user):
        with st.expander("🛠️ Admin"):
            st.caption(L("Users and roles"))
            for u in list_users():
                col1, col2 = st.columns([3, 2])
                col1.markdown(f"**{u['username']}**  \n<span style='opacity:.7;font-size:.75rem'>{u['email'] or '-'}</span>", unsafe_allow_html=True)
                new_role = col2.selectbox(L("Role"), ROLES, index=ROLES.index(u["role"]) if u["role"] in ROLES else 1, key=f"role_{u['id']}", label_visibility="collapsed")
                if new_role != u["role"]:
                    ok, err = set_role(user, u["id"], new_role)
                    st.rerun() if ok else st.error(L(err))
            st.divider()
            st.caption(L("Audit log (latest 200)"))
            audit = audit_frame(200)
            st.dataframe(audit, hide_index=True)
            if not audit.empty:
                st.download_button("⬇️ audit_log.csv", audit.to_csv(index=False), "audit_log.csv", "text/csv", width="stretch")
            st.caption(("✅ " if mailer.is_configured() else "⚠️ ") + L("E-mail is set up") if mailer.is_configured() else "⚠️ " + L("E-mail is not set up (see README)"))

    if st.button("🚪 " + L("Sign out"), key="acct_out", width="stretch"):
        sign_out()
        st.rerun()
