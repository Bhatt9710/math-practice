"""
Math Practice App: the web page.
Run with:  streamlit run app.py

Where things live:
  auth.py             sign up, login, blocking, forgot password
  checker.py          reads and checks the student's answer
  helpers.py          small shared tools
  topics/             one file per topic (questions, hints, solutions)

Each question (problem dict) can have:
  "question"  text shown to the student
  "answer"    correct answer
  "options"   (optional) list of choices for multiple choice
  "hints"     (optional) list of up to 4 hints, shown one by one after wrong answers
  "hint"      (old style) a single hint, still supported
  "solution"  step-by-step solution, one step per line
"""
import streamlit as st

# This must be the FIRST Streamlit command in the file.
st.set_page_config(page_title="Math Practice", page_icon="🧮",
                   initial_sidebar_state="expanded")

import auth
from checker import is_correct
from topics import TOPICS, build_deck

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
        if done_user:                      # new password saved: log the student in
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
        # first time with Google: one short step to finish the account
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
        l_id = st.text_input("Email or phone number", key="l_id")
        l_pwd = st.text_input("Password", type="password", key="l_pwd")
        if st.button("Login"):
            u, err = auth.login(l_id, l_pwd)
            if err:
                st.error(err)
            else:
                st.session_state.user = u
                st.rerun()
        auth.forgot_password_ui()          # "Forgot password?" box: emails a reset link

    with tab2:
        # Sign up has two steps: 1) fill the form and get a code by email, 2) type the code.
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
                    st.session_state.su = dict(name=r_name, phone=r_phone,
                                               email=r_email, pwd=r_pwd)
                    st.session_state.su_step = 2
                    st.session_state.su_done = False
                    st.rerun()
        else:
            d = st.session_state.su
            st.info(f"We sent a 6-digit code to **{auth.clean_email(d['email'])}**. "
                    f"It works for {auth.OTP_MINUTES} minutes. Please check the spam folder too.")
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
    st.stop()   # nothing below runs until the user is logged in

# ---------- Logged in ----------
user = st.session_state.user
st.sidebar.write(f"👋 Hi, {user['name']}")
if st.sidebar.button("Logout"):
    del st.session_state["user"]
    if google_logged_in:
        st.logout()          # also clears the Google sign-in and starts a fresh session
    else:
        st.rerun()

# ---------- Admin panel (only for you) ----------
if user["phone"] == st.secrets["ADMIN_PHONE"]:
    with st.expander("🔧 Admin panel"):
        for u in auth.list_users():
            c1, c2, c3 = st.columns([3, 2, 2])
            c1.write(f"{u.name} ({u.phone})" + (f" · {u.email}" if u.email else ""))
            c2.write("🚫 Blocked" if u.is_blocked else "✅ Active")
            label = "Unblock" if u.is_blocked else "Block"
            if c3.button(label, key=f"b_{u.phone}"):
                auth.set_blocked(u.phone, not u.is_blocked)
                st.rerun()

# ---------- Math practice ----------
st.title("🧮 Math Practice")

# Topics are listed one below the other on the left.
topic = st.sidebar.radio("Topics", list(TOPICS.keys()))
total = st.sidebar.number_input("Questions per round", min_value=5, max_value=50, value=20, step=5)
name = user["name"]


def load_question():
    st.session_state.problem = st.session_state.deck[st.session_state.qnum - 1]
    st.session_state.pid = st.session_state.get("pid", 0) + 1
    st.session_state.tries = 0
    st.session_state.hints_shown = 0
    st.session_state.show_solution = False


def start_round():
    st.session_state.deck = build_deck(topic, total)
    st.session_state.topic = topic
    st.session_state.total = total
    st.session_state.score = 0
    st.session_state.answered = 0
    st.session_state.results = [None] * total
    st.session_state.qnum = 1
    st.session_state.finished = False
    load_question()


if ("deck" not in st.session_state or st.session_state.topic != topic
        or st.session_state.total != total):
    start_round()          # a new topic or a new round length starts a fresh round

st.sidebar.metric("First-try score", f"{st.session_state.score} / {st.session_state.answered}")
st.sidebar.write(f"Good luck, {name}!")

# ----- end of round screen -----
if st.session_state.finished:
    st.subheader("Round complete! 🎉")
    st.write(f"You got **{st.session_state.score} out of {total}** right on the first try.")
    st.write(f"Well done, {name}!")
    marks = " ".join(
        f"{i + 1}{'✅' if r else '❌' if r is False else '⬜'}"
        for i, r in enumerate(st.session_state.results))
    st.write(marks)
    st.caption("✅ right first time   ❌ wrong first time   ⬜ not attempted")
    if st.button("Start a new round"):
        start_round()
        st.rerun()
    st.stop()

problem = st.session_state.problem

# Hints: a list of up to 4 (new style), or one string (old style).
hints = problem.get("hints") or ([problem["hint"]] if problem.get("hint") else [])

st.subheader(topic)
st.caption(f"Question {st.session_state.qnum} of {total}")
st.markdown(problem["question"])

is_mcq = "options" in problem
with st.form(f"form_{st.session_state.pid}"):
    if is_mcq:
        choice = st.radio("Choose one answer", problem["options"], index=None)
    else:
        user_text = st.text_input("Your answer")
    submitted = st.form_submit_button("Check answer")

if submitted:
    if is_mcq:
        result = None if choice is None else (choice == problem["answer"])
        unreadable = "Please choose one of the options."
    else:
        result = is_correct(user_text, problem["answer"])
        unreadable = ("I could not read that. Use numbers, +, -, *, /, ^, brackets and n only. "
                      "Example: 3/4 or 2n^2 + 1")
    if result is None:
        st.warning(unreadable)
    else:
        if st.session_state.tries == 0:
            st.session_state.answered += 1
            st.session_state.results[st.session_state.qnum - 1] = bool(result)
            if result:
                st.session_state.score += 1
        st.session_state.tries += 1
        if result:
            st.success("Correct! Well done.")
        else:
            # Each wrong answer unlocks the next hint.
            if st.session_state.hints_shown < len(hints):
                st.session_state.hints_shown += 1
                st.error(f"Not quite. Hint {st.session_state.hints_shown} is unlocked below.")
            else:
                # All hints used and still wrong: show the full solution.
                st.session_state.show_solution = True
                st.error("Not quite. Here is the full solution so you can learn from it.")

# Show every hint unlocked so far, in order.
for i in range(st.session_state.hints_shown):
    st.warning(f"💡 **Hint {i + 1} of {len(hints)}**\n\n{hints[i]}")

if st.button("Show solution"):
    st.session_state.show_solution = True
if st.session_state.show_solution:
    st.info("### ✅ Solution\n\n" + problem["solution"])

label = "Finish round ✅" if st.session_state.qnum >= total else "Next question ➡️"
if st.button(label):
    if st.session_state.qnum >= total:
        st.session_state.finished = True
    else:
        st.session_state.qnum += 1
        load_question()
    st.rerun()
