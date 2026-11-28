"""Quadratic Sequence questions."""
import random

from sympy import latex, Symbol, Eq, solve, expand

from helpers import n, nonzero


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

# Put this at the start of any LaTeX line to make it dark black.
_BLACK = r"\color{black} "

# Colour of the first and second difference rows (dark brown).
_BROWN = "#5C3A1E"


def _quad_terms():
    p = nonzero(-3, 5)
    q = random.randint(-6, 8)
    c = random.randint(-5, 10)
    return p, q, c, [p * i * i + q * i + c for i in range(1, 6)]


def _diffs(t):
    """First and second differences of a list of numbers."""
    d1 = [t[i + 1] - t[i] for i in range(len(t) - 1)]
    d2 = [d1[i + 1] - d1[i] for i in range(len(d1) - 1)]
    return d1, d2


def _diff_table(ts, d1, d2):
    """Staggered difference diagram written in LaTeX (needs no HTML).

    Terms sit in columns 1,3,5,7,9; first differences in 2,4,6,8; second
    differences in 3,5,7, so every value sits between the two above it.
    Terms are bold black; the differences are dark brown (_BROWN).
    """
    def grey(x):  # name kept for simplicity; the colour is _BROWN
        return rf"\textcolor{{{_BROWN}}}{{{latex(x)}}}"

    r1 = " & & ".join(rf"\color{{black}}\mathbf{{{latex(x)}}}" for x in ts)
    r2 = " & " + " & & ".join(grey(x) for x in d1) + " & "
    r3 = " & & " + " & & ".join(grey(x) for x in d2) + " & & "
    return (
        "$$\n\\begin{array}{ccccccccc}\n"
        + r1 + " \\\\[8pt]\n"
        + r2 + " \\\\[8pt]\n"
        + r3 + "\n"
        "\\end{array}\n$$"
    )


def _abc_steps(t, p, q, c):
    """Difference table, then a, b, c found one equation per line.

    The values of a, b and c are bold; the notes in brackets are red.
    """
    d1, d2 = _diffs(t)
    return (
        f"{_diff_table(t, d1, d2)}\n\n"
        f"$${_BLACK}a_n = an^2 + bn + c$$\n\n"
        f"${_BLACK}2a = {d2[0]} \\Rightarrow a = \\mathbf{{{p}}}$ "
        f":red[(Plug in the value of *a* in the next equations)]\n\n"
        f"${_BLACK}3a + b = {d1[0]} \\Rightarrow 3({p}) + b = {d1[0]} "
        f"\\Rightarrow b = \\mathbf{{{q}}}$ "
        f":red[(Plug in the values of *a* and *b* in the next equation)]\n\n"
        f"${_BLACK}a + b + c = {t[0]} \\Rightarrow ({p}) + ({q}) + c = {t[0]} "
        f"\\Rightarrow c = \\mathbf{{{c}}}$\n\n"
        f"$${_BLACK}a_n = {latex(p * n ** 2 + q * n + c)}$$"
    )


_ABC_HINT = (
    "Write the first differences and then the second differences, and assume "
    "$a_n = an^2 + bn + c$. "
    "The first term of the second difference row is $2a$, which gives the value of $a$. "
    "The first term of the first difference row is $3a + b$. "
    "The first term of the original sequence is $a + b + c$. "
    "Use these three equations to solve for $a$, $b$ and $c$."
)


# ----------------------------------------------------------------------------
# Questions
# ----------------------------------------------------------------------------

def quad_next_term():
    p, q, c, t = _quad_terms()
    ans = p * 10 * 10 + q * 10 + c
    solution = (
        _abc_steps(t, p, q, c)
        + "\n\n"
        f"${_BLACK}a_{{10}} = ({p})(10)^2 + ({q})(10) + ({c}) = {ans}$"
    )
    return dict(
        question=f"The first five terms of a quadratic sequence are "
                 f"${', '.join(map(str, t))}$. Find the $10$th term.",
        answer=ans,
        hint=_ABC_HINT + " Then put $n = 10$ into the rule.",
        solution=solution,
        meta=dict(t=t),
    )


def quad_nth_term():
    p, q, c, t = _quad_terms()
    ans = p * n ** 2 + q * n + c
    return dict(
        question=f"The first five terms of a quadratic sequence are "
                 f"${', '.join(map(str, t))}$. Find the $n$th term. "
                 f"(Type it like 2n^2 + 3n - 1.)",
        answer=ans,
        hint=_ABC_HINT,
        solution=_abc_steps(t, p, q, c),
        meta=dict(t=t),
    )


def quad_second_difference():
    p, q, c, t = _quad_terms()
    d1, d2 = _diffs(t)
    solution = (
        f"{_diff_table(t, d1, d2)}\n\n"
        f"${_BLACK}\\text{{Second difference}} = {2 * p}$"
    )
    return dict(
        question=f"The sequence ${', '.join(map(str, t))}, \\ldots$ is quadratic. "
                 f"What is its constant second difference?",
        answer=2 * p,
        hint="Work out the differences between consecutive terms, then the differences of those differences.",
        solution=solution,
        meta=dict(t=t),
    )


def quad_formula_value():
    p, q, c = nonzero(-3, 5), random.randint(-6, 8), random.randint(-8, 10)
    k = random.randint(6, 15)
    Tn = p * n ** 2 + q * n + c
    ans = Tn.subs(n, k)
    return dict(
        question=f"A sequence has $T_n = {latex(Tn)}$. Find $T_{{{k}}}$.",
        answer=ans,
        hint="Substitute the value of $n$ into the formula. Work carefully with the signs.",
        solution=f"${_BLACK}T_{{{k}}} = ({p})({k})^2 + ({q})({k}) + ({c}) = {ans}$",
        meta=dict(p=p, q=q, c=c, k=k),
    )


def quad_missing_term():
    p, q, c, t = _quad_terms()
    pos = random.choice([2, 3, 4])
    shown = ["?" if i + 1 == pos else str(v) for i, v in enumerate(t)]
    shown_text = ",\\ ".join(shown)
    ans = t[pos - 1]

    # --- build the working with the unknown m ---
    m = Symbol("m")
    ts = [m if i + 1 == pos else v for i, v in enumerate(t)]
    d1 = [expand(ts[i + 1] - ts[i]) for i in range(4)]
    d2 = [expand(d1[i + 1] - d1[i]) for i in range(3)]

    # choose which two second differences to equate
    with_m = [i for i in range(3) if d2[i].has(m)]
    known = [i for i in range(3) if not d2[i].has(m)]
    if known:
        i, j = with_m[0], known[0]  # one containing m = one that is a plain number
    else:
        i, j = 0, 1  # all contain m (missing 3rd term)
    sol = solve(Eq(d2[i], d2[j]), m)[0]

    solution = (
        f"${_BLACK}\\text{{Let the missing term be }} m$\n\n"
        f"{_diff_table(ts, d1, d2)}\n\n"
        f"${_BLACK}\\text{{The second differences are equal:}}$\n\n"
        f"${_BLACK}{latex(d2[i])} = {latex(d2[j])} \\Rightarrow m = \\mathbf{{{latex(sol)}}}$\n\n"
        f"${_BLACK}\\text{{Sequence: }} {', '.join(map(str, t))}$"
    )

    return dict(
        question=f"The first five terms of a quadratic sequence are ${shown_text}$, "
                 f"where $?$ is a missing term. Find the missing term.",
        answer=ans,
        hint="Call the missing term $m$. Write the first and second differences in terms of $m$ "
             "and use the fact that the second differences are equal.",
        solution=solution,
        meta=dict(t=t, pos=pos),
    )


def quad_which_n():
    p = random.choice([1, 2, 3])
    q = random.randint(-3, 6)
    c = random.randint(-8, 6)
    k = random.randint(5, 14)
    Tn = p * n ** 2 + q * n + c
    val = Tn.subs(n, k)
    return dict(
        question=f"The $n$th term of a sequence is $T_n = {latex(Tn)}$. "
                 f"Which term of the sequence is equal to ${val}$?",
        answer=k,
        hint="Put $T_n$ equal to the given value, solve the quadratic equation, "
             "and reject the negative root.",
        solution=f"${_BLACK}{latex(Tn)} = {val} \\Rightarrow n = {k}$ "
                 f":red[(the other root is negative, so it is rejected)]",
        meta=dict(p=p, q=q, c=c, val=val),
    )


def quad_sum_terms():
    p, q, c = nonzero(-3, 5), random.randint(-6, 8), random.randint(-8, 10)
    k = random.randint(6, 9)
    Tn = p * n ** 2 + q * n + c
    ans = sum(Tn.subs(n, i) for i in range(1, k + 1))
    return dict(
        question=f"The $n$th term of a sequence is $T_n = {latex(Tn)}$. "
                 f"Find the sum of the first ${k}$ terms.",
        answer=ans,
        hint=r"Use $\sum n = \frac{k(k+1)}{2}$, $\sum n^2 = \frac{k(k+1)(2k+1)}{6}$ "
             r"and $\sum 1 = k$.",
        solution=f"${_BLACK}\\text{{Sum of the first }} {k} \\text{{ terms}} = {ans}$",
        meta=dict(p=p, q=q, c=c, k=k),
    )


QS_TYPES = [
    quad_next_term, quad_nth_term, quad_second_difference, quad_formula_value,
    quad_missing_term, quad_which_n, quad_sum_terms,
]
