"""
Math Practice App: AP, GP and Quadratic Sequences
Run with:  streamlit run app.py
"""
import random
import re

import streamlit as st
from sympy import Rational, latex, nan, nsimplify, oo, simplify, symbols, zoo
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

n = symbols("n")
TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
ALLOWED = re.compile(r"^[0-9n+\-*/^().\s]+$")   # only safe characters


# ---------------------------------------------------------------
# 1. Reading and checking the student's answer
# ---------------------------------------------------------------
def parse_answer(text):
    """Turn the student's typed text into a SymPy expression (or None)."""
    text = text.strip().replace("−", "-")
    if not text or not ALLOWED.match(text):
        return None
    try:
        expr = nsimplify(parse_expr(text, local_dict={"n": n}, transformations=TRANSFORMS),
                         rational=True)
    except Exception:
        return None
    if expr.has(zoo, nan, oo):      # e.g. 1/0
        return None
    return expr


def is_correct(student_text, correct):
    student = parse_answer(student_text)
    if student is None:
        return None            # could not read the answer
    return simplify(student - correct) == 0


# ---------------------------------------------------------------
# 2. Problem generators. Each returns a dictionary.
# ---------------------------------------------------------------
def ap_nth_term():
    a = random.randint(-10, 20)
    d = random.choice([x for x in range(-7, 11) if x != 0])
    k = random.randint(8, 30)
    ans = a + (k - 1) * d
    return dict(
        question=f"An AP has first term ${a}$ and common difference ${d}$. Find its ${k}$th term.",
        answer=ans,
        hint=r"Use $a_n = a + (n-1)d$.",
        solution=f"$a_{{{k}}} = {a} + ({k}-1)({d}) = {ans}$",
    )


def ap_sum():
    a = random.randint(-10, 20)
    d = random.choice([x for x in range(-6, 9) if x != 0])
    k = random.randint(6, 25)
    ans = Rational(k, 2) * (2 * a + (k - 1) * d)
    return dict(
        question=f"Find the sum of the first ${k}$ terms of the AP with first term ${a}$ "
                 f"and common difference ${d}$.",
        answer=ans,
        hint=r"Use $S_n = \frac{n}{2}\,[\,2a + (n-1)d\,]$.",
        solution=f"$S_{{{k}}} = \\frac{{{k}}}{{2}}[2({a}) + ({k}-1)({d})] = {latex(ans)}$",
    )


def ap_find_n():
    a = random.randint(-10, 15)
    d = random.choice([x for x in range(-6, 9) if x != 0])
    k = random.randint(8, 30)
    last = a + (k - 1) * d
    return dict(
        question=f"The first term of an AP is ${a}$, the common difference is ${d}$ and the "
                 f"last term is ${last}$. How many terms does the AP have?",
        answer=k,
        hint=r"Put $a_n = a + (n-1)d$ equal to the last term and solve for $n$.",
        solution=f"${last} = {a} + (n-1)({d}) \\Rightarrow n = {k}$",
    )


def gp_nth_term():
    a = random.randint(1, 6)
    r = random.choice([2, 3, -2, Rational(1, 2), Rational(-1, 2), Rational(3, 2)])
    k = random.randint(4, 8)
    ans = a * r ** (k - 1)
    return dict(
        question=f"A GP has first term ${a}$ and common ratio ${latex(r)}$. Find its ${k}$th term. "
                 f"(Type fractions like 3/64.)",
        answer=ans,
        hint=r"Use $a_n = a\,r^{\,n-1}$.",
        solution=f"$a_{{{k}}} = {a}\\left({latex(r)}\\right)^{{{k-1}}} = {latex(ans)}$",
    )


def gp_sum_finite():
    a = random.randint(1, 5)
    r = random.choice([2, 3, -2])
    k = random.randint(4, 8)
    ans = a * (r ** k - 1) / (r - 1)
    return dict(
        question=f"Find the sum of the first ${k}$ terms of the GP with first term ${a}$ "
                 f"and common ratio ${r}$.",
        answer=ans,
        hint=r"Use $S_n = \dfrac{a\,(r^n - 1)}{r - 1}$ when $r \neq 1$.",
        solution=f"$S_{{{k}}} = \\dfrac{{{a}\\,(({r})^{{{k}}} - 1)}}{{{r} - 1}} = {latex(ans)}$",
    )


def gp_sum_infinite():
    a = random.randint(1, 9)
    r = random.choice([Rational(1, 2), Rational(1, 3), Rational(-1, 2), Rational(2, 3), Rational(1, 4)])
    ans = a / (1 - r)
    return dict(
        question=f"Find the sum to infinity of the GP with first term ${a}$ and common ratio "
                 f"${latex(r)}$. (Type fractions like 3/2.)",
        answer=ans,
        hint=r"The sum to infinity exists when $|r|<1$ and equals $\dfrac{a}{1-r}$.",
        solution=f"$S_\\infty = \\dfrac{{{a}}}{{1-({latex(r)})}} = {latex(ans)}$",
    )


def _quad_terms():
    p = random.choice([x for x in range(-3, 6) if x != 0])
    q = random.randint(-6, 8)
    c = random.randint(-5, 10)
    return p, q, c, [p * i * i + q * i + c for i in range(1, 6)]


def quad_next_term():
    p, q, c, t = _quad_terms()
    d1 = [t[i + 1] - t[i] for i in range(4)]
    d2 = [d1[i + 1] - d1[i] for i in range(3)]
    ans = p * 10 * 10 + q * 10 + c
    return dict(
        question=f"The first five terms of a quadratic sequence are "
                 f"${', '.join(map(str, t))}$. Find the $10$th term.",
        answer=ans,
        hint="Find the first differences, then the second differences. "
             "The second difference is constant and equals $2p$ in $T_n = pn^2 + qn + c$.",
        solution=f"First differences: ${', '.join(map(str, d1))}$. "
                 f"Second differences: ${', '.join(map(str, d2))}$, so $2p = {2*p}$ and $p = {p}$. "
                 f"Then $T_n = {latex(p*n**2 + q*n + c)}$, so $T_{{10}} = {ans}$.",
    )


def quad_nth_term():
    p, q, c, t = _quad_terms()
    ans = p * n ** 2 + q * n + c
    d1 = [t[i + 1] - t[i] for i in range(4)]
    return dict(
        question=f"The first five terms of a quadratic sequence are "
                 f"${', '.join(map(str, t))}$. Find the $n$th term. "
                 f"(Type it like 2n^2 + 3n - 1.)",
        answer=ans,
        hint="Second difference $= 2p$. Subtract $pn^2$ from each term; what is left is linear.",
        solution=f"First differences: ${', '.join(map(str, d1))}$; second difference $= {2*p}$, "
                 f"so $p = {p}$. Then $T_n = {latex(ans)}$.",
    )


TOPICS = {
    "Arithmetic Progression (AP)": [ap_nth_term, ap_sum, ap_find_n],
    "Geometric Progression (GP)": [gp_nth_term, gp_sum_finite, gp_sum_infinite],
    "Quadratic Sequences": [quad_next_term, quad_nth_term],
}


# ---------------------------------------------------------------
# 3. The web page (Streamlit)
# ---------------------------------------------------------------
st.set_page_config(page_title="Math Practice", page_icon="🧮")
st.title("🧮 Math Practice")
st.caption("AP, GP and Quadratic Sequences. Every answer is checked by computer.")

topic = st.sidebar.selectbox("Choose a topic", list(TOPICS.keys()))
name = st.sidebar.text_input("Your name (optional)")


def new_problem():
    maker = random.choice(TOPICS[topic])
    st.session_state.problem = maker()
    st.session_state.pid = st.session_state.get("pid", 0) + 1
    st.session_state.tries = 0
    st.session_state.solved = False
    st.session_state.show_solution = False


if "score" not in st.session_state:
    st.session_state.score = 0
    st.session_state.answered = 0
if "problem" not in st.session_state or st.session_state.get("topic") != topic:
    st.session_state.topic = topic
    new_problem()

problem = st.session_state.problem

st.sidebar.metric("First-try score", f"{st.session_state.score} / {st.session_state.answered}")
if name:
    st.sidebar.write(f"Good luck, {name}!")

st.subheader(topic)
st.markdown(problem["question"])

with st.form(f"form_{st.session_state.pid}"):
    user_text = st.text_input("Your answer")
    submitted = st.form_submit_button("Check answer")

if submitted:
    result = is_correct(user_text, problem["answer"])
    if result is None:
        st.warning("I could not read that. Use numbers, +, -, *, /, ^, brackets and n only. "
                   "Example: 3/4 or 2n^2 + 1")
    else:
        if st.session_state.tries == 0:
            st.session_state.answered += 1
            if result:
                st.session_state.score += 1
        st.session_state.tries += 1
        if result:
            st.session_state.solved = True
            st.success("Correct! Well done.")
        else:
            st.error("Not quite. Check your working, or open the hint.")

with st.expander("Need a hint?"):
    st.markdown(problem["hint"])

if st.button("Show solution"):
    st.session_state.show_solution = True
if st.session_state.show_solution:
    st.info(problem["solution"])

if st.button("Next question ➡️"):
    new_problem()
    st.rerun()
