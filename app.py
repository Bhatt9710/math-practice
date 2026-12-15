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
import os
import re
import streamlit as st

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

# ---------- Login gate ----------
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

    st.session_state.problem_deck = deck
    st.session_state.problem_idx = 0
    st.session_state.pid = st.session_state.get("pid", 0) + 1
    st.session_state.tries = 0
    st.session_state.hints_shown = 0
    st.session_state.show_solution = False
    st.session_state.feedback = None


# ---------- Sidebar ----------
st.sidebar.write(f"👋 Hi, {name}")
if st.sidebar.button("Logout"):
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

app_mode = st.sidebar.radio("App Section", mode_options, key="app_mode")

if st.sidebar.button("🏠 All Classes & Courses"):
    _reset_to_courses()
    st.session_state.app_mode = "Practice"
    st.rerun()

st.sidebar.write(f"Good luck, {name}!")


def _extract_parent_and_part(item: dict):
    """Extract (parent_key, part_label) from a problem item like '1(a)' or '1.a' or base_number."""
    if not isinstance(item, dict):
        return None, None
    base_num = str(item.get("base_number") or "").strip()
    num_str = str(item.get("number") or "").strip()
    m = re.match(r"^([A-Za-z0-9_-]+?)[\s._-]*[\(\[]?([A-Za-z0-9]+)[\)\]]?$", num_str)
    if m and re.search(r"[\(\[]|\.[A-Za-z]+$\vert{}[0-9]+[A-Za-z]+$", num_str):
        parent = base_num or m.group(1)
        return parent, m.group(2)
    if base_num:
        return base_num, (num_str or None)
    return None, None


def _get_problem_group(deck: list, idx: int):
    """Return (group_indices, parts_list) so all parts of a multi-part problem render together."""
    if not deck or idx < 0 or idx >= len(deck):
        return [idx], []
    prob = deck[idx]
    if prob.get("parts"):
        return [idx], list(prob.get("parts") or [])

    parent_key, part_lbl = _extract_parent_and_part(prob)
    if not parent_key or not part_lbl:
        return [idx], []

    start = idx
    while start - 1 >= 0:
        p_prev, _ = _extract_parent_and_part(deck[start - 1])
        if p_prev == parent_key:
            start -= 1
        else:
            break
    end = idx
    while end + 1 < len(deck):
        p_next, _ = _extract_parent_and_part(deck[end + 1])
        if p_next == parent_key:
            end += 1
        else:
            break

    group_indices = list(range(start, end + 1))
    if len(group_indices) <= 1:
        return [idx], []

    parts = []
    for g_i in group_indices:
        g_item = deck[g_i]
        _, lbl = _extract_parent_and_part(g_item)
        q_txt = str(g_item.get("question") or "").strip()
        num_tok = re.escape(str(g_item.get("number") or "").strip())
        q_short = q_txt
        if num_tok:
            q_short = re.sub(
                r"^(?:\*\*)?.*?" + num_tok + r"(?:\*\*)?\s*[:\-—–]*\s*",
                "",
                q_txt,
                count=1,
            ).strip()
        parts.append({
            "label": lbl or str(g_i + 1),
            "question": q_short or q_txt,
            "options": g_item.get("options") or [],
            "answer": g_item.get("answer", ""),
            "solution": g_item.get("solution", ""),
            "hints": g_item.get("hints") or [],
        })
    return group_indices, parts


def _render_multipart(problem, idx, hints, group_parts=None):
    """Render all parts of a problem together and check answers in one go."""
    parts = group_parts if group_parts is not None else (problem.get("parts") or [])
    base = f"mp_{st.session_state.get('pid', 0)}_{idx}"

    st.caption("All parts are shown below. Answer each part and click **Check answers**.")
    with st.form(f"{base}_form"):
        for i, part in enumerate(parts):
            part_label = str(part.get("label") or i + 1).strip()
            part_prompt = str(part.get("question") or part.get("prompt") or "").strip()
            part_opts = part.get("options") or []
            if part_prompt:
                st.markdown(f"**({part_label})** {part_prompt}")
            if part_opts:
                st.radio(f"Choose answer for ({part_label})", part_opts, index=None, key=f"{base}_ans_{i}")
            else:
                st.text_input(f"Answer for ({part_label})", key=f"{base}_ans_{i}")
        submitted = st.form_submit_button("Check answers")

    if submitted:
        results = []
        missing = False
        for i, part in enumerate(parts):
            part_opts = part.get("options") or []
            val = st.session_state.get(f"{base}_ans_{i}")
            if part_opts:
                if val is None or str(val).strip() == "":
                    missing = True
                    break
                chk = str(val).strip() == str(part.get("answer", "")).strip()
            else:
                raw = str(val or "").strip()
                if not raw:
                    missing = True
                    break
                chk = is_correct(raw, part.get("answer"))
                if chk is None:
                    chk = raw.lower() == str(part.get("answer", "")).strip().lower()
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
                st.markdown(str(problem.get("solution", "")))
        else:
            status_summary = "  |  ".join(
                f"{'✅' if ok else '❌'} **Part {parts[i].get('label', i + 1)}**"
                for i, ok in enumerate(results)
            )
            st.error("Some answers need another look: " + status_summary)

            for h_i, hint in enumerate(hints):
                st.warning(f"💡 **Hint {h_i + 1} of {len(hints)}**  \n{hint}")

            (sol_tab,) = st.tabs(["Solution"])
            with sol_tab:
                st.markdown(str(problem.get("solution", "")))

            if st.button("🔁 Try again", key=f"{base}_retry"):
                st.session_state.pop(f"{base}_results", None)
                st.rerun()


# ---------- Mode 1: Practice Flow (Class -> Topic -> Subtopic -> One Problem at a Time) ----------
if app_mode == "Practice":
    st.title("🧮 Math Practice")

    courses = list_courses()
    course_ids = [c["id"] for c in courses]
    selected_cid = st.session_state.get("nav_course_id")
    if selected_cid and selected_cid not in course_ids:
        selected_cid = None
        st.session_state.nav_course_id = None

    # Step 1: Show all classes/courses on the main screen
    if not selected_cid:
        st.subheader("Select a Class or Course")
        st.caption("Choose a class or math course to view its topics and subtopics.")

        if not courses:
            st.info("No classes or courses found yet. Check that `data/curriculum.json` and `data/courses/` are included in your deployment.")
        else:
            cols = st.columns(2)
            for idx, c in enumerate(courses):
                with cols[idx % 2]:
                    if st.button(f"📘 {c['name']}", key=f"course_btn_{c['id']}", use_container_width=True):
                        st.session_state.nav_course_id = c["id"]
                        st.session_state.nav_topic_id = None
                        st.session_state.nav_subtopic_id = None
                        st.rerun()
        st.stop()

    course_data = load_course(selected_cid)
    if not course_data:
        st.warning("This class or course could not be found.")
        if st.button("Back to Classes & Courses"):
            _reset_to_courses()
            st.rerun()
        st.stop()

    # Breadcrumb + Back button
    st.caption(f"**{course_data['name']}**")
    if st.button("⬅️ Back to Classes & Courses"):
        _reset_to_courses()
        st.rerun()

    topics_list = course_data.get("topics", [])
    topic_ids = [t["id"] for t in topics_list]
    selected_tid = st.session_state.get("nav_topic_id")
    if selected_tid and selected_tid not in topic_ids:
        selected_tid = None
        st.session_state.nav_topic_id = None

    # Step 2: Select Topic
    if not selected_tid:
        st.subheader(f"{course_data['name']} — Select a Topic")
        if not topics_list:
            st.info("No topics added to this class yet.")
        else:
            for t_i, t in enumerate(topics_list):
                if st.button(f"📂 {t['title']}", key=f"topic_btn_{selected_cid}_{t_i}_{t['id']}", use_container_width=True):
                    st.session_state.nav_topic_id = t["id"]
                    st.session_state.nav_subtopic_id = None
                    st.rerun()
        st.stop()

    topic_data = next((t for t in topics_list if t["id"] == selected_tid), None)
    if not topic_data:
        st.session_state.nav_topic_id = None
        st.rerun()

    st.caption(f"**{course_data['name']}** → **{topic_data['title']}**")
    if st.button("⬅️ Back to Topics"):
        st.session_state.nav_topic_id = None
        st.session_state.nav_subtopic_id = None
        st.rerun()

    subtopics_list = topic_data.get("subtopics", [])
    sub_ids = [s["id"] for s in subtopics_list]
    selected_sid = st.session_state.get("nav_subtopic_id")
    if selected_sid and selected_sid not in sub_ids:
        selected_sid = None
        st.session_state.nav_subtopic_id = None

    # Step 3: Select Subtopic (Part 1, etc.)
    if not selected_sid:
        st.subheader(f"{topic_data['title']} — Select a Subtopic")
        if not subtopics_list:
            st.info("No subtopics available for this topic yet.")
        else:
            for s_i, s in enumerate(subtopics_list):
                if st.button(f"📝 {s['title']}", key=f"sub_btn_{selected_cid}_{selected_tid}_{s_i}_{s['id']}", use_container_width=True):
                    st.session_state.nav_subtopic_id = s["id"]
                    _load_subtopic_deck(course_data, topic_data, s)
                    st.rerun()
        st.stop()

    subtopic_data = next((s for s in subtopics_list if s["id"] == selected_sid), None)
    if not subtopic_data:
        st.session_state.nav_subtopic_id = None
        st.rerun()

    if not st.session_state.get("problem_deck"):
        _load_subtopic_deck(course_data, topic_data, subtopic_data)

    deck = st.session_state.get("problem_deck", [])
    idx = st.session_state.get("problem_idx", 0)
    idx = max(0, min(idx, len(deck) - 1)) if deck else 0

    st.caption(f"**{course_data['name']}** → **{topic_data['title']}** → **{subtopic_data['title']}**")
    if st.button("⬅️ Back to Subtopics"):
        st.session_state.nav_subtopic_id = None
        st.rerun()

    concept_text = get_subtopic_concept_content(subtopic_data)
    if subtopic_data.get("type") == "concept_sheet" or concept_text:
        if concept_text:
            st.markdown(concept_text)
        else:
            st.info("No reading content in this concept sheet yet.")
        st.stop()

    if not deck:
        st.info("No problems in this subtopic yet.")
        st.stop()

    # Step 4: One problem (with all its parts together) at a time
    group_indices, grouped_parts = _get_problem_group(deck, idx)
    problem = deck[group_indices[0]] if grouped_parts else deck[idx]
    hints = problem.get("hints") or ([problem["hint"]] if problem.get("hint") else [])
    if not hints and grouped_parts:
        for gp in grouped_parts:
            if gp.get("hints"):
                hints.extend(gp["hints"])
    sheet_sess = get_sheet_session(
        selected_cid, selected_tid, selected_sid, session_key=session_key, reset=False
    )

    heading = (
        problem.get("_progress_label")
        or (sheet_sess.progress_label if sheet_sess is not None else f"Problem {idx + 1} of {len(deck)}")
    )
    st.subheader(heading)
    q_stem = str(problem.get("question") or "")
    if grouped_parts:
        first_num = str(problem.get("number") or "").strip()
        if first_num:
            q_stem = re.sub(r"\s*(?:\*\*)?" + re.escape(first_num) + r".*$", "", q_stem).strip()
            q_stem = re.sub(r"[—–\-]+\s*\*\*$", "", q_stem).strip()
    if q_stem:
        st.markdown(q_stem)
    if problem.get("image"):
        _img_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), problem["image"])
        if os.path.exists(_img_path):
            st.image(_img_path, width=420)

    effective_parts = grouped_parts if grouped_parts else (problem.get("parts") or [])
    is_multipart = len(effective_parts) >= 1
    if is_multipart:
        _render_multipart(problem, group_indices[0], hints, group_parts=effective_parts)
    else:
        is_mcq = "options" in problem and bool(problem["options"])
        with st.form(f"practice_form_{st.session_state.get('pid', 0)}_{idx}"):
            if is_mcq:
                choice = st.radio("Choose one answer", problem["options"], index=None)
                user_text = None
            else:
                user_text = st.text_input("Your answer")
                choice = None
            submitted = st.form_submit_button("Check answer")

        if submitted:
            if is_mcq:
                result = None if choice is None else (choice == problem.get("answer"))
                unreadable = "Please choose one of the options."
            else:
                result = is_correct(user_text, problem.get("answer"))
                unreadable = "Please enter an answer."

            if result is None:
                st.warning(unreadable)
            else:
                st.session_state.tries = st.session_state.get("tries", 0) + 1
                if result:
                    st.success("Correct! Well done.")
                else:
                    shown = st.session_state.get("hints_shown", 0)
                    if shown < len(hints):
                        st.session_state.hints_shown = shown + 1
                        st.error(f"Not quite. Hint {st.session_state.hints_shown} is unlocked below.")
                    else:
                        st.session_state.show_solution = True
                        st.error("Not quite. Here is the full solution so you can learn from it.")

        for h_i in range(st.session_state.get("hints_shown", 0)):
            st.warning(f"💡 **Hint {h_i + 1} of {len(hints)}**  \n{hints[h_i]}")

        if st.button("Show solution"):
            st.session_state.show_solution = True

        if st.session_state.get("show_solution"):
            st.info("### ✅ Solution  \n" + str(problem.get("solution", "")))

    nav_c1, nav_c2, nav_c3 = st.columns([2, 2, 2])
    with nav_c1:
        if st.button("⬅️ Previous Problem", disabled=(idx <= 0)):
            if sheet_sess is not None:
                sheet_sess.previous_problem()
            st.session_state.problem_idx = idx - 1
            st.session_state.tries = 0
            st.session_state.hints_shown = 0
            st.session_state.show_solution = False
            st.rerun()
    with nav_c2:
        if st.button("Next Problem ➡️"):
            if idx + 1 >= len(deck):
                extra_q = build_next_problem(
                    subtopic_data,
                    topic_title=topic_data.get("title", "Topic"),
                    subtopic_title=subtopic_data.get("title", "Subtopic"),
                    generator_fn=_get_generator_fn(topic_data.get("generator_key")),
                    vary_problems=True,
                    course_id=selected_cid,
                    topic_id=selected_tid,
                    session_key=session_key,
                )
                st.session_state.problem_deck.append(extra_q)
            elif sheet_sess is not None:
                sheet_sess.next_problem()
            st.session_state.problem_idx = idx + 1
            st.session_state.tries = 0
            st.session_state.hints_shown = 0
            st.session_state.show_solution = False
            st.rerun()
    with nav_c3:
        jump_options = list(range(1, len(deck) + 1))

        def _format_jump_label(p_num: int) -> str:
            p_item = deck[p_num - 1]
            q_num = str(p_item.get("number") or "").strip()
            return f"#{p_num} ({q_num})" if q_num else f"#{p_num}"

        target_num = st.selectbox(
            "Problem number",
            options=jump_options,
            index=idx,
            format_func=_format_jump_label,
            key=f"jump_prob_{st.session_state.get('pid', 0)}_{selected_cid}_{selected_tid}_{selected_sid}",
            label_visibility="collapsed",
        )
        if target_num is not None and (target_num - 1) != idx:
            st.session_state.problem_idx = target_num - 1
            st.session_state.tries = 0
            st.session_state.hints_shown = 0
            st.session_state.show_solution = False
            st.rerun()


# ---------- Mode 2: Custom Worksheet Generator (10 or 20 Questions) ----------
elif app_mode == "Worksheet Generator":
    st.title("📄 Custom Worksheet Generator")
    st.write("Generate a 10- or 20-question worksheet at the **Class** or **Topic** level and download it sequentially numbered.")

    courses = list_courses()
    if not courses:
        st.warning("No classes or courses available.")
        st.stop()

    course_map = {c["name"]: c["id"] for c in courses}
    chosen_course_name = st.selectbox("Select Class or Course", list(course_map.keys()), key="ws_course")
    course_data = load_course(course_map[chosen_course_name])
    topics_list = course_data.get("topics", []) if course_data else []

    level = st.radio("Worksheet Level", ["Class Level", "Topic Level"], horizontal=True, key="ws_level")
    q_count = st.radio("Number of Questions", [10, 20], horizontal=True, key="ws_qcount")
    include_key = st.checkbox("Include Answer Key at the end", value=True, key="ws_key")
    file_fmt = st.selectbox("Download Format", ["Plain Text (.txt)", "Markdown (.md)"], key="ws_fmt")

    if level == "Class Level":
        topic_label_map = {t["title"]: t["id"] for t in topics_list}
        chosen_topics = st.multiselect(
            "Select Topics to Cover (leave empty to draw randomly across all topics in this class)",
            options=list(topic_label_map.keys()),
            default=[],
            key="ws_class_topics",
        )
        selected_tids = [topic_label_map[lbl] for lbl in chosen_topics]

        if st.button("Generate Class Worksheet", type="primary"):
            ws_questions = generate_class_worksheet(
                course_data=course_data,
                question_count=int(q_count),
                selected_topic_ids=selected_tids,
                generator_lookup=_get_generator_fn,
            )
            st.session_state.generated_worksheet = {
                "title": f"{course_data['name']} — Custom Worksheet",
                "subtitle": f"Level: Class | Topics: {', '.join(chosen_topics) if chosen_topics else 'All Topics'}",
                "questions": ws_questions,
            }

    else:  # Topic Level
        if not topics_list:
            st.info("This class has no topics yet.")
            st.stop()
        topic_label_map = {t["title"]: t["id"] for t in topics_list}
        chosen_topic_name = st.selectbox("Select Topic", list(topic_label_map.keys()), key="ws_topic_pick")
        topic_data = next((t for t in topics_list if t["id"] == topic_label_map[chosen_topic_name]), None)
        subtopics_list = topic_data.get("subtopics", []) if topic_data else []
        sub_label_map = {s["title"]: s["id"] for s in subtopics_list}

        chosen_subs = st.multiselect(
            "Select Sub-parts to Include (leave empty to draw randomly from all parts of this topic)",
            options=list(sub_label_map.keys()),
            default=[],
            key="ws_topic_subs",
        )
        selected_sids = [sub_label_map[lbl] for lbl in chosen_subs]

        if st.button("Generate Topic Worksheet", type="primary"):
            ws_questions = generate_topic_worksheet(
                topic_data=topic_data,
                question_count=int(q_count),
                selected_subtopic_ids=selected_sids,
                generator_fn=_get_generator_fn(topic_data.get("generator_key")),
            )
            st.session_state.generated_worksheet = {
                "title": f"{course_data['name']} — {topic_data['title']} Worksheet",
                "subtitle": f"Level: Topic | Sub-parts: {', '.join(chosen_subs) if chosen_subs else 'All Parts'}",
                "questions": ws_questions,
            }

    ws_data = st.session_state.get("generated_worksheet")
    if ws_data and ws_data.get("questions"):
        st.markdown("---")
        st.subheader(ws_data["title"])
        st.caption(ws_data["subtitle"])

        if file_fmt == "Plain Text (.txt)":
            rendered = format_worksheet_text(
                ws_data["title"],
                ws_data["subtitle"],
                ws_data["questions"],
                include_answer_key=include_key,
            )
            dl_name = "worksheet.txt"
            mime = "text/plain"
        else:
            rendered = format_worksheet_markdown(
                ws_data["title"],
                ws_data["subtitle"],
                ws_data["questions"],
                include_answer_key=include_key,
            )
            dl_name = "worksheet.md"
            mime = "text/markdown"

        st.download_button(
            label=f"⬇️ Download Worksheet ({dl_name})",
            data=rendered,
            file_name=dl_name,
            mime=mime,
        )

        for idx, q in enumerate(ws_data["questions"], start=1):
            meta_parts = [p for p in [q.get("_topic_title"), q.get("_subtopic_title")] if p]
            meta_badge = f" — *{' · '.join(meta_parts)}*" if meta_parts else ""
            st.markdown(f"**{idx}.** {q.get('question', '')}{meta_badge}")
            if q.get("image"):
                _wi = os.path.join(os.path.dirname(os.path.abspath(__file__)), q["image"])
                if os.path.exists(_wi):
                    st.image(_wi, width=360)
            if q.get("options"):
                for opt_i, opt in enumerate(q["options"]):
                    st.write(f"   ({chr
