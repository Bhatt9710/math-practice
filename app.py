"""
Math Practice App: the web page.
Run with:  streamlit run app.py

Where things live:
  auth.py             sign up, login, blocking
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

if "user" not in st.session_state:
    st.title("🧮 Math Practice Master")
    tab1, tab2 = st.tabs(["Login", "Sign up"])

    with tab1:
        l_phone = st.text_input("Phone number", key="l_phone")
        l_pwd = st.text_input("Password", type="password", key="l_pwd")
        if st.button("Login"):
            u, err = auth.login(l_phone, l_pwd)
            if err:
                st.error(err)
            else:
                st.session_state.user = u
                st.rerun()

    with tab2:
        r_name = st.text_input("Your name", key="r_name")
        r_phone = st.text_input("Phone number", key="r_phone")
        r_pwd = st.text_input("Set a password", type="password", key="r_pwd")
        if st.button("Create account"):
            err = auth.register(r_name, r_phone, r_pwd)
            if err:
                st.error(err)
            else:
                st.success("Account created! Please log in.")
    st.stop()   # nothing below runs until the user is logged in

# ---------- Logged in ----------
user = st.session_state.user
st.sidebar.write(f"👋 Hi, {user['name']}")
if st.sidebar.button("Logout"):
    del st.session_state["user"]
    st.rerun()

# ---------- Admin panel (only for you) ----------
if user["phone"] == st.secrets["ADMIN_PHONE"]:
    with st.expander("🔧 Admin panel"):
        for u in auth.list_users():
            c1, c2, c3 = st.columns([3, 2, 2])
            c1.write(f"{u.name} ({u.phone})")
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
