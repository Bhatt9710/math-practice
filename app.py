"""
Math Practice App: the web page.
Run with:  streamlit run app.py

Where things live:
  auth.py                sign up, login, blocking, forgot password
  checker.py             reads and checks the student's answer
  helpers.py             small shared tools
  curriculum_manager.py  isolated JSON curriculum store & CRUD operations
  worksheet_builder.py   custom 10/20-question worksheet generator & downloads
  data/curriculum.json   registry of classes/courses
  data/courses/*.json    isolated per-course topics, subtopics, and problems
  topics/                existing topic modules & problem generators
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import inspect
import json
import os
import re
import secrets
import tempfile
import threading
import streamlit as st
import streamlit.components.v1 as components

# This must be the FIRST Streamlit command in the file.
st.set_page_config(
    page_title="Math Practice",
    page_icon="🧮",
    initial_sidebar_state="expanded",
)

import auth
from curriculum_manager import (
    add_course,
    add_problem_to_subtopic,
    add_subtopic,
    add_topic,
    build_next_problem,
    collect_subtopic_problems,
    delete_course,
    delete_topic,
    edit_topic,
    get_sheet_session,
    get_subtopic_concept_content,
    list_courses,
    load_course,
    rename_course,
)
from worksheet_builder import (
    format_worksheet_markdown,
    format_worksheet_text,
    generate_class_worksheet,
    generate_topic_worksheet,
)

try:
    from checker import is_correct
except Exception:
    def is_correct(user_ans, correct_ans):
        if user_ans is None or str(user_ans).strip() == "":
            return None
        return str(user_ans).strip().lower() == str(correct_ans).strip().lower()

try:
    from topics import TOPICS, build_deck
except Exception:
    TOPICS = {}
    build_deck = None

auth.init_db()

_SESSION_SIGNING_KEY = (
    str(st.secrets.get("SESSION_SECRET", "") or "").encode("utf-8")
    or hashlib.sha256(
        (
            str(st.secrets.get("ADMIN_PHONE", "") or "")
            + "|"
            + os.path.abspath(__file__)
        ).encode("utf-8")
    ).digest()
)


def _sign_session_payload(user_dict: dict) -> str:
    if not isinstance(user_dict, dict) or not user_dict.get("phone"):
        return ""
    payload_obj = {
        "p": str(user_dict.get("phone", "")).strip(),
        "n": str(user_dict.get("name", "")).strip(),
        "e": str(user_dict.get("email", "") or "").strip().lower(),
    }
    raw = json.dumps(payload_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    sig = hmac.new(_SESSION_SIGNING_KEY, raw, hashlib.sha256).digest()
    return (
        base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        + "."
        + base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    )


def _verify_session_token(token: str) -> dict | None:
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    raw_b64, sig_b64 = parts
    try:
        raw = base64.urlsafe_b64decode(raw_b64 + "=" * (-len(raw_b64) % 4))
        sig = base64.urlsafe_b64decode(sig_b64 + "=" * (-len(sig_b64) % 4))
    except Exception:
        return None
    expected_sig = hmac.new(_SESSION_SIGNING_KEY, raw, hashlib.sha256).digest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    phone = str(data.get("p") or "").strip()
    if not phone or auth.is_blocked(phone):
        return None
    restored = {"phone": phone, "name": data.get("n") or phone}
    if data.get("e"):
        restored["email"] = data["e"]
    return restored


def _persist_login_session(user_dict: dict) -> str:
    token = _sign_session_payload(user_dict)
    if not token:
        return ""
    try:
        if not st.query_params.get("reset"):
            st.query_params["s"] = token
    except Exception:
        pass
    try:
        payload_js = json.dumps(token)
        components.html(
            f"""
            <script>
              try {{
                window.localStorage.setItem("math_practice_session_token", {payload_js});
              }} catch (e) {{}}
            </script>
            """,
            height=0,
        )
    except Exception:
        pass
    return token


def _restore_login_session() -> dict | None:
    token = ""
    try:
        token = str(st.query_params.get("s") or "").strip()
    except Exception:
        token = ""
    if token:
        restored = _verify_session_token(token)
        if restored:
            return restored
    return None


def _clear_login_session() -> None:
    try:
        if "s" in st.query_params:
            del st.query_params["s"]
    except Exception:
        pass
    try:
        components.html(
            """
            <script>
              try {
                window.localStorage.removeItem("math_practice_session_token");
              } catch (e) {}
            </script>
            """,
            height=0,
        )
    except Exception:
        pass


def _sync_local_storage_to_url() -> None:
    """If ?s= is missing on refresh (e.g., stripped by host), restore it from localStorage once."""
    try:
        if st.query_params.get("s") or st.query_params.get("reset"):
            return
    except Exception:
        return
    if st.session_state.get("_ls_restore_checked"):
        return
    st.session_state["_ls_restore_checked"] = True
    components.html(
        """
        <script>
          (function() {
            try {
              const tok = window.localStorage.getItem("math_practice_session_token");
              if (tok && tok.length > 10) {
                const url = new URL(window.parent.location.href);
                if (!url.searchParams.get("s")) {
                  url.searchParams.set("s", tok);
                  window.parent.location.replace(url.toString());
                }
              }
            } catch (e) {}
          })();
        </script>
        """,
        height=0,
    )


def _render_copy_button(text: str, label: str = "📋 Copy code", key: str = "copy_btn"):
    """Render a one-click clipboard copy button in Streamlit."""
    payload = json.dumps(str(text or ""))
    safe_label = str(label).replace("<", "&lt;").replace(">", "&gt;")
    safe_key = re.sub(r"[^A-Za-z0-9_-]", "_", str(key))
    html = f"""
    <div style="margin: 4px 0 10px 0;">
      <button id="{safe_key}" onclick="copy_{safe_key}()" style="
        background-color: #f0f2f6;
        color: #262730;
        border: 1px solid #d6d9e0;
        border-radius: 6px;
        padding: 5px 12px;
        font-size: 13px;
        cursor: pointer;
      ">{safe_label}</button>
      <span id="{safe_key}_status" style="margin-left: 8px; font-size: 12px; color: #0f766e;"></span>
    </div>
    <script>
      function copy_{safe_key}() {{
        const txt = {payload};
        const statusEl = document.getElementById("{safe_key}_status");
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(txt).then(function() {{
            statusEl.innerText = "Copied!";
            setTimeout(function() {{ statusEl.innerText = ""; }}, 2000);
          }}, function() {{
            fallbackCopy_{safe_key}(txt, statusEl);
          }});
        }} else {{
          fallbackCopy_{safe_key}(txt, statusEl);
        }}
      }}
      function fallbackCopy_{safe_key}(txt, statusEl) {{
        const ta = document.createElement("textarea");
        ta.value = txt;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        try {{
          document.execCommand("copy");
          statusEl.innerText = "Copied!";
        }} catch (e) {{
          statusEl.innerText = "Select and copy manually";
        }}
        document.body.removeChild(ta);
        setTimeout(function() {{ statusEl.innerText = ""; }}, 2000);
      }}
    </script>
    """
    components.html(html, height=42)


# ---------- Login gate ----------
if "user" not in st.session_state:
    _restored_user = _restore_login_session()
    if _restored_user:
        st.session_state.user = _restored_user
    else:
        _sync_local_storage_to_url()

if "user" in st.session_state and auth.is_blocked(st.session_state.user["phone"]):
    del st.session_state["user"]
    st.error("Your account has been blocked.")

# "Continue with Google" is switched on only when an [auth] section exists in Secrets.
google_on = "auth" in st.secrets
google_logged_in = google_on and getattr(st.user, "is_logged_in", False)

if "user" not in st.session_state:
    st.title("🧮 Math Practice Master")

    # ----- the student clicked the reset link from the email -----
    reset_token = st.query_params.get("reset")
    if reset_token:
        done_user = auth.reset_page_ui(reset_token)
        if done_user:
            st.session_state.user = done_user
            _persist_login_session(done_user)
            st.rerun()
        st.stop()

    # ----- the student came back from Google -----
    if google_logged_in:
        g_email = (getattr(st.user, "email", "") or "").strip().lower()
        g_name = (getattr(st.user, "name", "") or "").strip() or g_email.split("@")[0]
        if not g_email or getattr(st.user, "email_verified", True) is False:
            st.error("Google did not confirm your email address, so we cannot sign you in.")
            st.button("Back", on_click=st.logout)
            st.stop()
        found = auth.find_user_by_email(g_email)
        if found is not None:
            if found.is_blocked:
                st.error("Your account has been blocked. Contact the admin.")
                st.button("Back", on_click=st.logout)
                st.stop()
            st.session_state.user = {"phone": found.phone, "name": found.name}
            _persist_login_session(st.session_state.user)
            st.rerun()
        st.success(f"Signed in with Google as {g_email}")
        st.write("One last step: please confirm your name and add your phone number.")
        gf_name = st.text_input("Your name", value=g_name, key="gf_name")
        gf_phone = st.text_input("Phone number", key="gf_phone")
        if st.button("Finish sign up"):
            err = auth.create_google_user(gf_name, gf_phone, g_email)
            if err:
                st.error(err)
            else:
                f = auth.find_user_by_email(g_email)
                st.session_state.user = {"phone": f.phone, "name": f.name}
                _persist_login_session(st.session_state.user)
                st.rerun()
        st.button("Cancel", on_click=st.logout)
        st.stop()

    # ----- separate admin login link (?admin=1) -----
    is_admin_login_link = str(st.query_params.get("admin", "")).strip().lower() in ("1", "true", "yes")
    configured_admin_phone = str(st.secrets.get("ADMIN_PHONE", "")).strip()

    if is_admin_login_link:
        st.subheader("🔐 Admin Login")
        st.caption("Dedicated admin sign-in using phone number and password.")

        admin_phone_input = st.text_input("Admin phone number", key="admin_login_phone")
        admin_pwd_input = st.text_input("Password", type="password", key="admin_login_pwd")

        if st.button("Admin Login", type="primary", key="admin_login_btn"):
            u, err = auth.login_admin(
                admin_phone_input,
                admin_pwd_input,
                expected_admin_phone=configured_admin_phone,
            )
            if err:
                st.error(err)
            else:
                st.session_state.user = u
                st.query_params.clear()
                _persist_login_session(u)
                st.rerun()

        if st.button("⬅️ Go to Student / User Login", key="back_to_user_login"):
            st.query_params.clear()
            st.rerun()
        st.stop()

    # ----- standard student / user login screen -----
    if google_on:
        st.button("🔵 Continue with Google", on_click=st.login, type="primary")
        st.caption("New or returning, one click. Or use your email below.")

    tab1, tab2 = st.tabs(["Login", "Sign up"])

    with tab1:
        l_email = st.text_input("Email address", key="l_email")
        l_pwd = st.text_input("Password", type="password", key="l_email_pwd")

        if st.button("Login", key="user_login_btn"):
            entered_email = str(l_email or "").strip().lower()
            if "@" not in entered_email:
                st.error("Please enter a valid email address.")
            else:
                u, err = auth.login(entered_email, l_pwd)
                if err:
                    st.error(err)
                else:
                    st.session_state.user = u
                    _persist_login_session(u)
                    st.rerun()

        auth.forgot_password_ui()

    with tab2:
        if st.session_state.get("su_done"):
            st.success("Account created! Please go to the Login tab.")
        step = st.session_state.get("su_step", 1)

        if step == 1 or "su" not in st.session_state:
            r_name = st.text_input("Your name", key="r_name")
            r_phone = st.text_input("Phone number", key="r_phone")
            r_email = st.text_input("Email address", key="r_email")
            r_pwd = st.text_input("Set a password", type="password", key="r_pwd")
            if st.button("Send verification code"):
                err = auth.check_signup_details(r_name, r_phone, r_email, r_pwd)
                if not err:
                    err = auth.send_otp(r_email)
                if err:
                    st.error(err)
                else:
                    st.session_state.su = dict(
                        name=r_name, phone=r_phone, email=r_email, pwd=r_pwd
                    )
                    st.session_state.su_step = 2
                    st.session_state.su_done = False
                    st.rerun()
        else:
            d = st.session_state.su
            st.info(
                f"We sent a 6-digit code to **{auth.clean_email(d['email'])}**. "
                f"It works for {auth.OTP_MINUTES} minutes. Please check the spam folder too."
            )
            code = st.text_input("Enter the 6-digit code", key="r_code", max_chars=6)
            b1, b2, b3 = st.columns(3)
            if b1.button("Verify and create account"):
                err = auth.verify_otp(d["email"], code)
                if not err:
                    err = auth.register(d["name"], d["phone"], d["email"], d["pwd"])
                if err:
                    st.error(err)
                else:
                    st.session_state.pop("su", None)
                    st.session_state.su_step = 1
                    st.session_state.su_done = True
                    st.rerun()
            if b2.button("Send a new code"):
                err = auth.send_otp(d["email"])
                if err:
                    st.error(err)
                else:
                    st.success("A new code has been sent.")
            if b3.button("Change details"):
                st.session_state.pop("su", None)
                st.session_state.su_step = 1
                st.rerun()
    st.stop()


# ---------- Helper functions ----------
user = st.session_state.user
name = user["name"]
session_key = str(user.get("phone") or user.get("email") or name)
admin_phone = st.secrets.get("ADMIN_PHONE", "")
is_admin = bool(admin_phone and user.get("phone") == admin_phone)


def _get_generator_fn(gen_key):
    if not gen_key or not isinstance(TOPICS, dict):
        return None
    entry = TOPICS.get(gen_key)
    if callable(entry):
        return entry
    if isinstance(entry, dict):
        for candidate_key in ("generator", "fn", "func", "build"):
            if callable(entry.get(candidate_key)):
                return entry[candidate_key]
    return None


def _reset_to_courses():
    st.session_state.nav_course_id = None
    st.session_state.nav_topic_id = None
    st.session_state.nav_subtopic_id = None
    st.session_state.problem_deck = []
    st.session_state.problem_idx = 0
    st.session_state.tries = 0
    st.session_state.hints_shown = 0
    st.session_state.show_solution = False
    st.session_state.feedback = None


def _load_subtopic_deck(course_data, topic_data, subtopic_data):
    gen_fn = _get_generator_fn(topic_data.get("generator_key"))
    deck = []

    try:
        sig = inspect.signature(collect_subtopic_problems)
        params = sig.parameters
        candidate_kwargs = {
            "topic_title": topic_data.get("title", "Topic"),
            "subtopic_title": subtopic_data.get("title", "Subtopic"),
            "generator_key": topic_data.get("generator_key"),
            "generator_fn": gen_fn,
            "extra_generated": 2 if callable(gen_fn) else 0,
            "vary_problems": True,
            "course_id": course_data.get("id"),
            "topic_id": topic_data.get("id"),
            "session_key": session_key,
        }
        kwargs = {k: v for k, v in candidate_kwargs.items() if k in params}
        deck = collect_subtopic_problems(subtopic_data, **kwargs)
    except TypeError:
