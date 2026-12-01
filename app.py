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

    # ----- the normal screen -----
    if google_on:
        st.button("🔵 Continue with Google", on_click=st.login, type="primary")
        st.caption("New or returning, one click. Or use your email / phone below.")
    tab1, tab2 = st.tabs(["Login", "Sign up"])

    with tab1:
        login_role = st.radio(
            "Sign in as",
            ["Student / User (Email)", "Admin (Phone)"],
            horizontal=True,
            key="login_role",
        )
        if login_role == "Admin (Phone)":
            l_id = st.text_input("Admin phone number", key="l_admin_phone")
            l_pwd = st.text_input("Password", type="password", key="l_admin_pwd")
        else:
            l_id = st.text_input("Email address", key="l_email")
            l_pwd = st.text_input("Password", type="password", key="l_email_pwd")

        if st.button("Login"):
            if login_role == "Admin (Phone)":
                configured_admin_phone = str(st.secrets.get("ADMIN_PHONE", "")).strip()
                entered_phone = str(l_id or "").strip()
                if not configured_admin_phone or entered_phone != configured_admin_phone:
                    st.error("Invalid admin phone number.")
                else:
                    u, err = auth.login(entered_phone, l_pwd)
                    if err:
                        st.error(err)
                    else:
                        u["phone"] = configured_admin_phone
                        st.session_state.user = u
                        st.rerun()
            else:
                entered_email = str(l_id or "").strip().lower()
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
            for t in topics_list:
                if st.button(f"📂 {t['title']}", key=f"topic_btn_{t['id']}", use_container_width=True):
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
            for s in subtopics_list:
                if st.button(f"📝 {s['title']}", key=f"sub_btn_{s['id']}", use_container_width=True):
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

    if not deck:
        st.info("No problems in this subtopic yet.")
        st.stop()

    # Step 4: One problem at a time
    problem = deck[idx]
    hints = problem.get("hints") or ([problem["hint"]] if problem.get("hint") else [])

    st.subheader(f"Problem {idx + 1} of {len(deck)}")
    st.markdown(problem["question"])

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

    nav_c1, nav_c2, nav_c3 = st.columns(3)
    with nav_c1:
        if st.button("⬅️ Previous Problem", disabled=(idx <= 0)):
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
                )
                st.session_state.problem_deck.append(extra_q)
            st.session_state.problem_idx = idx + 1
            st.session_state.tries = 0
            st.session_state.hints_shown = 0
            st.session_state.show_solution = False
            st.rerun()
    with nav_c3:
        if st.button("🔄 New Set"):
            _load_subtopic_deck(course_data, topic_data, subtopic_data)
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
                vary_problems=True,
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
                vary_problems=True,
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
            if q.get("options"):
                for opt_i, opt in enumerate(q["options"]):
                    st.write(f"   ({chr(ord('A') + opt_i)}) {opt}")


# ---------- Mode 3: Curriculum Manager (Admin Only, Isolated JSON Updates) ----------
elif app_mode == "Manage Curriculum" and is_admin:
    st.title("🛠️ Curriculum Manager")
    st.caption("Add, edit, or delete classes, courses, chapters/topics, and subtopics independently without affecting unrelated items.")

    tab_add_c, tab_manage_t, tab_add_q, tab_del = st.tabs([
        "➕ Add Class / Course",
        "✏️ Add or Edit Topic / Subtopic",
        "❓ Add Problem",
        "🗑️ Delete Class or Topic",
    ])

    with tab_add_c:
        new_c_name = st.text_input("New Class or Course Name", key="mgr_new_cname")
        new_c_cat = st.text_input("Category (optional)", value="Custom", key="mgr_new_ccat")
        if st.button("Create Class / Course", key="mgr_create_c_btn"):
            ok, msg = add_course(new_c_name, new_c_cat)
            (st.success if ok else st.error)(msg)
            if ok:
                st.rerun()

    courses = list_courses()
    course_map = {c["name"]: c["id"] for c in courses}

    with tab_manage_t:
        if not course_map:
            st.info("No classes available.")
        else:
            sel_cname = st.selectbox("Select Class / Course", list(course_map.keys()), key="mgr_t_course")
            c_data = load_course(course_map[sel_cname])
            topics_list = c_data.get("topics", []) if c_data else []

            st.markdown("#### Add a New Chapter / Topic")
            t_title_new = st.text_input("Topic / Chapter Title", key="mgr_new_ttitle")
            t_sub_new = st.text_input("First Subtopic Title", value="Part 1", key="mgr_new_tsub")
            gen_choices = ["(None - use subtopic problems)"] + sorted(list(TOPICS.keys())) if isinstance(TOPICS, dict) else ["(None - use subtopic problems)"]
            t_gen_new = st.selectbox("Optional Existing Topic Generator", gen_choices, key="mgr_new_tgen")
            if st.button("Add Topic", key="mgr_add_t_btn"):
                chosen_gen = None if t_gen_new.startswith("(None") else t_gen_new
                ok, msg = add_topic(c_data["id"], t_title_new, chosen_gen, t_sub_new)
                (st.success if ok else st.error)(msg)
                if ok:
                    st.rerun()

            if topics_list:
                st.markdown("---")
                st.markdown("#### Edit Existing Topic or Add a Subtopic")
                t_map = {t["title"]: t["id"] for t in topics_list}
                edit_t_name = st.selectbox("Choose Topic to Edit", list(t_map.keys()), key="mgr_edit_tpick")
                target_t = next((t for t in topics_list if t["id"] == t_map[edit_t_name]), None)
                if target_t:
                    updated_t_title = st.text_input("Updated Topic Title", value=target_t["title"], key="mgr_edit_ttitle")
                    cur_gen = target_t.get("generator_key")
                    default_gen_idx = gen_choices.index(cur_gen) if cur_gen in gen_choices else 0
                    updated_t_gen = st.selectbox("Generator", gen_choices, index=default_gen_idx, key="mgr_edit_tgen")
                    if st.button("Save Topic Changes", key="mgr_save_t_btn"):
                        c_gen = None if updated_t_gen.startswith("(None") else updated_t_gen
                        ok, msg = edit_topic(c_data["id"], target_t["id"], updated_t_title, c_gen)
                        (st.success if ok else st.error)(msg)
                        if ok:
                            st.rerun()

                    new_sub_title = st.text_input("Add Subtopic (e.g., Part 1)", key="mgr_add_sub_title")
                    if st.button("Add Subtopic to Topic", key="mgr_add_sub_btn"):
                        ok, msg = add_subtopic(c_data["id"], target_t["id"], new_sub_title)
                        (st.success if ok else st.error)(msg)
                        if ok:
                            st.rerun()

    with tab_add_q:
        if not course_map:
            st.info("No classes available.")
        else:
            q_cname = st.selectbox("Class / Course", list(course_map.keys()), key="mgr_q_course")
            q_cdata = load_course(course_map[q_cname])
            q_topics = q_cdata.get("topics", []) if q_cdata else []
            if not q_topics:
                st.info("Add a topic first.")
            else:
                qt_map = {t["title"]: t["id"] for t in q_topics}
                q_tname = st.selectbox("Topic", list(qt_map.keys()), key="mgr_q_topic")
                q_tdata = next((t for t in q_topics if t["id"] == qt_map[q_tname]), None)
                q_subs = q_tdata.get("subtopics", []) if q_tdata else []
                if not q_subs:
                    st.info("Add a subtopic first.")
                else:
                    qs_map = {s["title"]: s["id"] for s in q_subs}
                    q_sname = st.selectbox("Subtopic", list(qs_map.keys()), key="mgr_q_sub")
                    q_text = st.text_area("Question Text", key="mgr_q_text")
                    q_ans = st.text_input("Correct Answer", key="mgr_q_ans")
                    q_hint = st.text_input("Hint (optional)", key="mgr_q_hint")
                    q_sol = st.text_area("Step-by-step Solution (optional)", key="mgr_q_sol")
                    if st.button("Save Problem", key="mgr_save_q_btn"):
                        ok, msg = add_problem_to_subtopic(
                            q_cdata["id"], q_tdata["id"], qs_map[q_sname],
                            q_text, q_ans, q_hint, q_sol
                        )
                        (st.success if ok else st.error)(msg)

    with tab_del:
        if not course_map:
            st.info("No classes to delete.")
        else:
            st.markdown("#### Delete a Specific Topic")
            del_cname = st.selectbox("Select Class", list(course_map.keys()), key="mgr_del_course_for_topic")
            del_cdata = load_course(course_map[del_cname])
            del_topics = del_cdata.get("topics", []) if del_cdata else []
            if del_topics:
                dt_map = {t["title"]: t["id"] for t in del_topics}
                del_tname = st.selectbox("Select Topic to Delete", list(dt_map.keys()), key="mgr_del_topic_pick")
                confirm_t = st.checkbox("Confirm deleting this topic only", key="mgr_confirm_del_t")
                if st.button("Delete Topic", key="mgr_del_t_btn", disabled=not confirm_t):
                    ok, msg = delete_topic(del_cdata["id"], dt_map[del_tname])
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()
            else:
                st.caption("No topics in this class.")

            st.markdown("---")
            st.markdown("#### Delete an Entire Class / Course")
            del_c_pick = st.selectbox("Select Class / Course to Delete", list(course_map.keys()), key="mgr_del_c_pick")
            confirm_c = st.checkbox("Confirm deleting this class/course and its data file", key="mgr_confirm_del_c")
            if st.button("Delete Class / Course", key="mgr_del_c_btn", disabled=not confirm_c):
                ok, msg = delete_course(course_map[del_c_pick])
                (st.success if ok else st.error)(msg)
                if ok:
                    _reset_to_courses()
                    st.rerun()
