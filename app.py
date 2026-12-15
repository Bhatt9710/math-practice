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

import inspect
import json
import os
import re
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

import hashlib
import secrets
import tempfile
import threading

_SESSION_LOCK = threading.Lock()
_SESSION_STORE_PATH = os.path.join(tempfile.gettempdir(), "math_practice_active_sessions.json")
_COMPUTE_BOOT_ID = secrets.token_hex(16)


def _load_session_store() -> dict:
    try:
        if not os.path.exists(_SESSION_STORE_PATH):
            return {"boot_id": _COMPUTE_BOOT_ID, "sessions": {}}
        with open(_SESSION_STORE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or data.get("boot_id") != _COMPUTE_BOOT_ID:
            # Compute restarted/booted fresh: clear sessions from prior compute run
            return {"boot_id": _COMPUTE_BOOT_ID, "sessions": {}}
        if not isinstance(data.get("sessions"), dict):
            data["sessions"] = {}
        return data
    except Exception:
        return {"boot_id": _COMPUTE_BOOT_ID, "sessions": {}}


def _save_session_store(data: dict) -> None:
    try:
        with open(_SESSION_STORE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


def _persist_login_session(user_dict: dict) -> str:
    if not isinstance(user_dict, dict) or not user_dict.get("phone"):
        return ""
    token = secrets.token_urlsafe(24)
    with _SESSION_LOCK:
        store = _load_session_store()
        store["boot_id"] = _COMPUTE_BOOT_ID
        store["sessions"][token] = {
            "phone": str(user_dict.get("phone", "")).strip(),
            "name": str(user_dict.get("name", "")).strip(),
            "email": str(user_dict.get("email", "") or "").strip().lower(),
        }
        _save_session_store(store)
    try:
        if not st.query_params.get("reset"):
            st.query_params["s"] = token
    except Exception:
        pass
    return token


def _restore_login_session() -> dict | None:
    try:
        token = str(st.query_params.get("s") or "").strip()
    except Exception:
        return None
    if not token:
        return None
    with _SESSION_LOCK:
        store = _load_session_store()
        entry = store.get("sessions", {}).get(token)
    if not isinstance(entry, dict):
        return None
    phone = str(entry.get("phone") or "").strip()
    if not phone or auth.is_blocked(phone):
        return None
    restored = {"phone": phone, "name": entry.get("name") or phone}
    if entry.get("email"):
        restored["email"] = entry["email"]
    return restored


def _clear_login_session() -> None:
    try:
        token = str(st.query_params.get("s") or "").strip()
    except Exception:
        token = ""
    if token:
        with _SESSION_LOCK:
            store = _load_session_store()
            if token in store.get("sessions", {}):
                del store["sessions"][token]
                _save_session_store(store)
    try:
        if "s" in st.query_params:
            del st.query_params["s"]
    except Exception:
        pass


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
        try:
            deck = collect_subtopic_problems(subtopic_data)
        except Exception:
            deck = []
    except Exception:
        deck = []

    if not deck and callable(build_deck) and topic_data.get("generator_key") in TOPICS:
        try:
            deck = build_deck(topic_data["generator_key"], 5)
        except Exception:
            deck = []

    st.session_state.problem_deck = _group_deck_problems(deck)
    st.session_state.problem_idx = 0
    st.session_state.pid = st.session_state.get("pid", 0) + 1
    st.session_state.tries = 0
    st.session_state.hints_shown = 0
    st.session_state.show_solution = False
    st.session_state.feedback = None


# ---------- Sidebar ----------
st.sidebar.write(f"👋 Hi, {name}")
if st.sidebar.button("Logout"):
    _clear_login_session()
    del st.session_state["user"]
    if google_logged_in:
        st.logout()
    else:
        st.rerun()

if is_admin:
    with st.sidebar.expander("🔧 Admin panel"):
        for u in auth.list_users():
            c1, c2, c3 = st.columns([3, 2, 2])
            c1.write(f"{u.name} ({u.phone})" + (f" · {u.email}" if u.email else ""))
            c2.write("🚫 Blocked" if u.is_blocked else "✅ Active")
            label = "Unblock" if u.is_blocked else "Block"
            if c3.button(label, key=f"b_{u.phone}"):
                auth.set_blocked(u.phone, not u.is_blocked)
                st.rerun()

st.sidebar.markdown("---")
mode_options = ["Practice", "Worksheet Generator"]
if is_admin:
    mode_options.append("Manage Curriculum")

if st.session_state.pop("_reset_app_mode_to_practice", False):
    st.session_state["app_mode"] = "Practice"

app_mode = st.sidebar.radio("App Section", mode_options, key="app_mode")

if st.sidebar.button("🏠 All Classes & Courses"):
    _reset_to_courses()
    st.session_state["_reset_app_mode_to_practice"] = True
    st.rerun()

st.sidebar.write(f"Good luck, {name}!")


def _extract_parts_from_question(question_text: str):
    """If a question embeds '(a) ... (b) ...', return (stem, parts) so all parts show together."""
    if not isinstance(question_text, str) or not question_text.strip():
        return str(question_text or ""), []
    matches = list(re.finditer(r"(?:^|[\r\n]+|\s+)\(([A-Za-z0-9]+)\)\s+", question_text))
    if len(matches) < 2:
        return question_text.strip(), []
    stem = question_text[:matches[0].start()].strip()
    parts = []
    for i, m in enumerate(matches):
        lbl = m.group(1)
        s = m.end()
        e = matches[i + 1].start() if i + 1 < len(matches) else len(question_text)
        body = question_text[s:e].strip().rstrip(";.,")
        parts.append({"label": lbl, "question": body, "answer": "", "options": []})
    return stem, parts


def _group_deck_problems(deck: list) -> list:
    """Combine split sub-part entries (like 1(a), 1(b) or (a), (b)) into single multi-part problems."""
    if not deck:
        return []

    grouped = []
    current_parent = None
    current_key = None

    def flush():
        nonlocal current_parent, current_key
        if current_parent is not None:
            grouped.append(current_parent)
        current_parent = None
        current_key = None

    for item in deck:
        if not isinstance(item, dict):
            continue
        entry = dict(item)

        if isinstance(entry.get("parts"), list) and len(entry["parts"]) >= 1:
            flush()
            grouped.append(entry)
            continue

        num_raw = str(entry.get("number") or "").strip()
        q_raw = str(entry.get("question") or "").strip()

        # Pattern 1: e.g. number="1(a)", "1.a", "1-b"
        m_sub = re.match(r"^([A-Za-z0-9_-]+?)[\s._-]*[\(\[]([A-Za-z0-9]+)[\)\]]$", num_raw)
        if not m_sub:
            m_sub = re.match(r"^(\d+)\.([A-Za-z]+)$", num_raw)

        if m_sub:
            p_key, p_lbl = m_sub.group(1), m_sub.group(2)
            part_obj = {
                "label": p_lbl,
                "question": q_raw,
                "options": entry.get("options") or [],
                "answer": entry.get("answer", ""),
                "solution": entry.get("solution", ""),
                "hints": entry.get("hints") or ([entry["hint"]] if entry.get("hint") else []),
            }
            if current_parent is not None and current_key == p_key:
                current_parent.setdefault("parts", []).append(part_obj)
            else:
                flush()
                current_key = p_key
                current_parent = dict(entry)
                current_parent["question"] = str(entry.get("stem") or entry.get("parent_question") or "").strip()
                current_parent["parts"] = [part_obj]
            continue

        # Pattern 2: number="(a)" or "(b)" following a parent problem
        m_paren = re.match(r"^\(([A-Za-z0-9]+)\)$", num_raw)
        if m_paren and current_parent is not None:
            part_obj = {
                "label": m_paren.group(1),
                "question": q_raw,
                "options": entry.get("options") or [],
                "answer": entry.get("answer", ""),
                "solution": entry.get("solution", ""),
                "hints": entry.get("hints") or ([entry["hint"]] if entry.get("hint") else []),
            }
            current_parent.setdefault("parts", []).append(part_obj)
            continue

        # Pattern 3: inline '(a) ... (b) ...' inside question text
        stem, inline_parts = _extract_parts_from_question(q_raw)
        if inline_parts and not entry.get("answer"):
            flush()
            entry["question"] = stem
            entry["parts"] = inline_parts
            grouped.append(entry)
            continue

        flush()
        grouped.append(entry)
        current_parent = entry
        current_key = num_raw if num_raw else None

    flush()
    return grouped


def _render_multipart(problem, idx, hints):
    """Display all parts of a problem together and check every part in a single submission."""
    parts = problem.get("parts") or []
    base = f"mp_{st.session_state.get('pid', 0)}_{idx}"

    st.caption("All parts of this problem appear together. Answer each part and click **Check answers**.")
    with st.form(f"{base}_form"):
        for i, part in enumerate(parts):
            lbl = str(part.get("label") or i + 1).strip()
            prompt = str(part.get("question") or part.get("prompt") or "").strip()
            opts = part.get("options") or []
            if prompt:
                st.markdown(f"**({lbl})** {prompt}")
            if opts:
                st.radio(f"Part ({lbl})", opts, index=None, key=f"{base}_ans_{i}")
            else:
                st.text_input(f"Part ({lbl})", key=f"{base}_ans_{i}")
        submitted = st.form_submit_button("Check answers")

    if submitted:
        results = []
        missing = False
        for i, part in enumerate(parts):
            opts = part.get("options") or []
            expected = part.get("answer") if part.get("answer") is not None else problem.get("answer", "")
            val = st.session_state.get(f"{base}_ans_{i}")
            if opts:
                if val is None or str(val).strip() == "":
                    missing = True
                    break
                results.append(str(val).strip() == str(expected).strip())
            else:
                raw = str(val or "").strip()
                if not raw:
                    missing = True
                    break
                chk = is_correct(raw, expected)
                if chk is None:
                    chk = raw.lower() == str(expected).strip().lower()
                results.append(bool(chk))

        if missing:
            st.warning("Please enter an answer for every part before checking.")
        else:
            st.session_state[f"{base}_results"] = results
            st.session_state.tries = st.session_state.get("tries", 0) + 1

    results = st.session_state.get(f"{base}_results")
    if results is not None:
        if all(results):
            st.success("All parts are correct! Well done.")
            with st.expander("Solution"):
                st.markdown(str(problem.get("
