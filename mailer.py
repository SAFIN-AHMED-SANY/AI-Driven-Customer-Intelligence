"""
mailer.py - send e-mail (password codes, reports). Works with any SMTP service (Gmail, Outlook, Zoho, SendGrid...).

Settings (environment variables or .streamlit/secrets.toml):
    SMTP_HOST, SMTP_PORT (default 587), SMTP_USER, SMTP_PASSWORD, SMTP_FROM,
    SMTP_MODE = starttls (default) | ssl | none
Gmail: use an "App password", not your normal password.
"""
import os
import re
import smtplib
import ssl
from email.message import EmailMessage

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _cfg(name, default=""):
    value = os.environ.get(name)
    if value:
        return value
    try:
        import streamlit as st
        return str(st.secrets.get(name, default) or default)
    except Exception:
        return default


def is_configured():
    return bool(_cfg("SMTP_HOST") and _cfg("SMTP_FROM"))


def parse_recipients(text, limit=20):
    """'a@x.com, b@y.com' -> (valid_list, invalid_list)."""
    parts = [p.strip() for p in re.split(r"[,;\s]+", text or "") if p.strip()]
    good = [p for p in parts if EMAIL_RE.match(p)][:limit]
    return good, [p for p in parts if not EMAIL_RE.match(p)]


def build_message(to, subject, text, html=None, attachments=()):
    msg = EmailMessage()
    msg["From"] = _cfg("SMTP_FROM")
    msg["To"] = ", ".join(to) if isinstance(to, (list, tuple)) else str(to)
    msg["Subject"] = re.sub(r"[\r\n]+", " ", subject)[:200]
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    for name, data, mime in attachments:
        main, sub = mime.split("/", 1)
        msg.add_attachment(data, maintype=main, subtype=sub, filename=name)
    return msg


def send(msg):
    """Return (ok, error_text)."""
    if not is_configured():
        return False, "E-mail is not set up yet. Add SMTP_HOST and SMTP_FROM (and SMTP_USER / SMTP_PASSWORD) to .streamlit/secrets.toml."
    host, mode = _cfg("SMTP_HOST"), _cfg("SMTP_MODE", "starttls").lower()
    try:
        port = int(_cfg("SMTP_PORT", "587") or 587)
        server = smtplib.SMTP_SSL(host, port, timeout=30, context=ssl.create_default_context()) if mode == "ssl" else smtplib.SMTP(host, port, timeout=30)
        with server:
            if mode == "starttls":
                server.starttls(context=ssl.create_default_context())
            if _cfg("SMTP_USER"):
                server.login(_cfg("SMTP_USER"), _cfg("SMTP_PASSWORD"))
            server.send_message(msg)
        return True, ""
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"
