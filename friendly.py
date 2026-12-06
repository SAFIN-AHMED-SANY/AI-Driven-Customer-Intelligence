"""
friendly.py - customer-friendly extras: welcome guide, plain-language errors, undo for cleaning, feedback.
"""
import logging
import os
import traceback
import uuid

import streamlit as st

import accounts
from bi_dashboard import PALETTE, load_template, template_picker
from i18n import L, LANGS, lang


def _dialog(title):
    deco = getattr(st, "dialog", None) or getattr(st, "experimental_dialog", None)
    return deco(title) if deco else (lambda fn: fn)


def _t(en, bn):
    return bn if lang() == "bn" else en


# ------------------------------------------------------------------ plain-language errors
def explain_exception(exc):
    """Return (title, what happened, what to do) in the current language."""
    name = type(exc).__name__
    msg = str(exc)
    if isinstance(exc, KeyError):
        col = exc.args[0] if exc.args else "?"
        return (_t("A column was not found", "একটি কলাম পাওয়া যায়নি"),
                _t(f"This dataset has no column named '{col}'.", f"এই ডেটাসেটে '{col}' নামে কোনো কলাম নেই।"),
                _t("Open Data Center → Data Preprocessing and check the column names, or activate a different dataset.",
                   "ডেটা সেন্টার → ডেটা পরিষ্কার করা অংশে কলামের নাম দেখুন, অথবা অন্য ডেটাসেট চালু করুন।"))
    if isinstance(exc, (ModuleNotFoundError, ImportError)):
        pkg = getattr(exc, "name", None) or msg
        return (_t("A required package is missing", "একটি প্রয়োজনীয় প্যাকেজ নেই"),
                _t(f"The package '{pkg}' is not installed.", f"'{pkg}' প্যাকেজটি ইনস্টল করা নেই।"),
                _t(f"Stop the app and run:  pip install {pkg}  — then start it again.", f"অ্যাপ বন্ধ করে চালান:  pip install {pkg}  — তারপর আবার শুরু করুন।"))
    if isinstance(exc, (UnicodeDecodeError,)) or "ParserError" in name or "EmptyDataError" in name:
        return (_t("This file could not be read", "ফাইলটি পড়া যায়নি"),
                _t("The file may be damaged, empty, or saved in an unusual format.", "ফাইলটি নষ্ট, খালি বা অস্বাভাবিক ফরম্যাটে থাকতে পারে।"),
                _t("Save it again as CSV (UTF-8) or Excel (.xlsx) and upload it again.", "CSV (UTF-8) বা Excel (.xlsx) হিসেবে আবার সেভ করে আপলোড করুন।"))
    if isinstance(exc, MemoryError):
        return (_t("The dataset is too large", "ডেটাসেটটি অনেক বড়"), _t("The computer ran out of memory.", "কম্পিউটারের মেমোরি শেষ হয়ে গেছে।"),
                _t("Upload a smaller file or remove unused columns first.", "ছোট ফাইল আপলোড করুন বা অপ্রয়োজনীয় কলাম বাদ দিন।"))
    if isinstance(exc, (FileNotFoundError, PermissionError)):
        return (_t("A file could not be opened", "একটি ফাইল খোলা যায়নি"), _t("The file is missing or locked by another program.", "ফাইলটি নেই বা অন্য প্রোগ্রাম ব্যবহার করছে।"),
                _t("Close other programs using the file and try again.", "ফাইলটি ব্যবহার করা অন্য প্রোগ্রাম বন্ধ করে আবার চেষ্টা করুন।"))
    if isinstance(exc, ValueError) and any(k in msg.lower() for k in ("could not convert", "nan", "infinity", "numeric", "dtype")):
        return (_t("Some values are not numbers", "কিছু মান সংখ্যা নয়"),
                _t("This step needs numbers, but some cells contain text or are empty.", "এই ধাপে সংখ্যা দরকার, কিন্তু কিছু ঘরে লেখা বা ফাঁকা আছে।"),
                _t("Run Data Preprocessing to fill missing values and fix data types, then try again.", "ডেটা পরিষ্কার করা অংশ চালিয়ে ফাঁকা ঘর ও ধরন ঠিক করুন, তারপর আবার চেষ্টা করুন।"))
    if isinstance(exc, ValueError) and any(k in msg.lower() for k in ("at least", "n_samples", "n_clusters", "empty", "no objects")):
        return (_t("Not enough data for this step", "এই ধাপের জন্য যথেষ্ট ডেটা নেই"), _t("The dataset has too few usable rows or columns.", "ব্যবহারযোগ্য সারি বা কলাম খুব কম।"),
                _t("Try a larger dataset, fewer segments, or remove filters.", "বড় ডেটাসেট, কম সেগমেন্ট বা ফিল্টার সরিয়ে চেষ্টা করুন।"))
    return (_t("Something went wrong", "কিছু একটা সমস্যা হয়েছে"), _t("The app hit an unexpected problem while doing this.", "এই কাজ করার সময় অপ্রত্যাশিত সমস্যা হয়েছে।"),
            _t("Press R to reload. If it happens again, use 'Send feedback' in the sidebar and include the technical details below.",
               "R চেপে পেজ রিলোড করুন। আবার হলে সাইডবারের 'মতামত পাঠান' ব্যবহার করে নিচের প্রযুক্তিগত বিবরণ সহ জানান।"))


def install_error_handler():
    """Replace Streamlit's red traceback page with a short, friendly message (keeps details in an expander)."""
    try:
        import streamlit.runtime.scriptrunner.exec_code as ec
    except Exception:
        return
    if getattr(ec, "_ri_patched", False) or not hasattr(ec, "handle_uncaught_app_exception"):
        return
    orig = ec.handle_uncaught_app_exception

    def friendly(exc):
        try:
            title, what, todo = explain_exception(exc)
            st.error(f"**{title}**\n\n{what}\n\n👉 {todo}")
            trace = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
            if os.environ.get("RI_PUBLIC") == "1":   # never show file paths / internals to visitors; keep them in the server log
                ref = uuid.uuid4().hex[:8]
                logging.getLogger("ri").error("Error ref %s\n%s", ref, trace)
                st.caption(f"{L('Reference')}: {ref}")
            else:
                with st.expander(L("Technical details")):
                    st.code(trace[-3500:], language=None)
        except Exception:
            orig(exc)

    ec.handle_uncaught_app_exception = friendly
    ec._ri_patched = True


# ------------------------------------------------------------------ welcome guide
@_dialog("👋 Welcome")
def _welcome(store_fn, nav_fn):
    cur = lang()
    pick = st.radio("Language", list(LANGS), index=list(LANGS).index(cur), format_func=lambda k: LANGS[k], horizontal=True,
                    key="welcome_lang", label_visibility="collapsed")
    if pick != cur:
        st.session_state["lang"] = pick
        st.session_state["welcome_open"] = True
        st.rerun()
    st.markdown(f"### {L('Welcome! What would you like to do first?')}")
    if st.button("📁 " + L("Upload my data file"), key="wl_upload", width="stretch", type="primary"):
        nav_fn("📁 Upload Dataset")
        st.rerun()
    if st.button("🖼️ " + L("Create a dataset from a picture"), key="wl_pic", width="stretch"):
        nav_fn("📁 Upload Dataset")
        st.session_state["welcome_hint"] = "picture"
        st.rerun()
    st.markdown("---")
    kind = template_picker("welcome")
    if st.button("✨ " + L("Explore with demo data"), key="wl_demo", width="stretch"):
        load_template(store_fn, kind)
        nav_fn("📊 Executive Dashboard")
        st.rerun()
    if st.button(L("Skip for now"), key="wl_skip", width="stretch"):
        st.rerun()


def maybe_show_welcome(store_fn, nav_fn):
    """Open the welcome guide on a person's first visit (or when they ask for it again)."""
    first = not st.session_state.get("welcome_seen") and not st.session_state.get("dataset_library") and not st.session_state.get("user")
    if first or st.session_state.get("welcome_open"):
        st.session_state["welcome_seen"] = True
        st.session_state["welcome_open"] = False
        _welcome(store_fn, nav_fn)


# ------------------------------------------------------------------ undo / redo cleaning
def render_undo(activate_fn):
    name = st.session_state.get("active_dataset_name")
    item = st.session_state.get("dataset_library", {}).get(name) if name else None
    if not item:
        return
    if item.get("cleaned_df") is not None:
        if st.button("↩️ " + L("Restore original data"), key="undo_clean", width="stretch",
                     help="Goes back to the data exactly as you uploaded it. You can re-apply the cleaned version afterwards."):
            item["_bk_cleaned"], item["_bk_report"] = item["cleaned_df"], item.get("preprocessing_report")
            item["cleaned_df"], item["preprocessing_report"] = None, None
            activate_fn(name)
            st.toast(_t("Original data restored.", "মূল ডেটা ফিরিয়ে আনা হয়েছে।"))
            st.rerun()
    elif item.get("_bk_cleaned") is not None:
        if st.button("↪️ " + L("Re-apply cleaned data"), key="redo_clean", width="stretch"):
            item["cleaned_df"], item["preprocessing_report"] = item["_bk_cleaned"], item.get("_bk_report")
            item["_bk_cleaned"] = None
            activate_fn(name, use_cleaned=True)
            st.rerun()


# ------------------------------------------------------------------ feedback
@_dialog("💬 Feedback")
def _feedback(page):
    user = accounts.current_user()
    with st.form("feedback_form"):
        rating = st.radio(L("Your rating"), [5, 4, 3, 2, 1], format_func=lambda n: "⭐" * n, horizontal=True)
        msg = st.text_area(L("Your message"), placeholder=_t("What worked well? What was confusing? What should we add?", "কোনটা ভালো লেগেছে? কোনটা বুঝতে অসুবিধা হয়েছে? কী যোগ করা উচিত?"))
        mail = st.text_input(L("Email (optional)"), value="")
        if st.form_submit_button(L("Send"), type="primary"):
            if not msg.strip():
                st.warning(_t("Please write a short message.", "অনুগ্রহ করে একটি ছোট বার্তা লিখুন।"))
            else:
                accounts.add_feedback(user["id"] if user else None, int(rating), msg, mail, page)
                st.success(L("Thank you! Your feedback was saved."))
    if user and user["username"] == os.environ.get("RI_ADMIN_USER", "").lower() and user["username"]:
        df = accounts.feedback_frame()
        st.markdown("**Admin - all feedback**")
        st.dataframe(df, hide_index=True)
        if not df.empty:
            st.download_button("Download feedback CSV", df.to_csv(index=False), "feedback.csv", "text/csv")


def render_feedback_button(page):
    if st.button("💬 " + L("Send feedback"), key="fb_open", width="stretch"):
        _feedback(page)


def render_welcome_link():
    if st.button("👋 " + L("Welcome guide"), key="wl_reopen", width="stretch"):
        st.session_state["welcome_open"] = True
        st.rerun()
