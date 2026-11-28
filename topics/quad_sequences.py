"""Quadratic Sequence questions."""
import math
import random

from sympy import Eq, Rational, Symbol, expand, factor, latex, solve, sympify

from helpers import n, nonzero


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

# Put this at the start of any LaTeX line to make it dark black.
_BLACK = r"\color{black} "

# Colour of the first and second difference rows (dark brown).
_BROWN = "#5C3A1E"


def _num(x):
    """Exact number -> plain text. Whole numbers stay whole, halves become 2.5 etc."""
    x = sympify(x)
    if x.q == 1:
        return str(int(x))
    return f"{float(x):.4f}".rstrip("0").rstrip(".")


def _tex(x):
    """Number -> plain text; expression with a letter (like m - 6) -> LaTeX."""
    x = sympify(x)
    return _num(x) if x.is_number else latex(x)


def _poly_tex(a, b, c):
    """a n^2 + b n + c as neat LaTeX text, e.g. -16n^2 + 90n + 1 or 0.5n^2 + n + 1."""
    out = ""
    for coef, var in ((a, "n^2"), (b, "n"), (c, "")):
        coef = sympify(coef)
        if coef == 0:
            continue
        mag = abs(coef)
        body = var if (var and mag == 1) else _num(mag) + var
        if not out:
            out = ("-" if coef < 0 else "") + body
        else:
            out += (" - " if coef < 0 else " + ") + body
    return out or "0"


def _quad_terms():
    """Whole-number quadratic: returns p, q, c and the first five terms."""
    p = nonzero(-3, 5)
    q = random.randint(-6, 8)
    c = random.randint(-5, 10) if random.random() < 0.75 else random.randint(20, 110)
    return p, q, c, [p * i * i + q * i + c for i in range(1, 6)]


def _half_terms():
    """Quadratic whose a is a half-integer (odd second difference), like 2.5, 5, 8.5, ..."""
    a = Rational(random.choice([-5, -3, -1, 1, 3, 5]), 2)
    b = Rational(random.randint(-8, 9), 2)
    c = Rational(random.randint(-8, 12), 2)
    return a, b, c, [a * i * i + b * i + c for i in range(1, 6)]


def _diffs(t):
    """First and second differences of a list of numbers."""
    d1 = [t[i + 1] - t[i] for i in range(len(t) - 1)]
    d2 = [d1[i + 1] - d1[i] for i in range(len(d1) - 1)]
    return d1, d2


def _diff_table(ts, d1, d2):
    """Staggered difference diagram written in LaTeX (needs no HTML).

    With k terms the table has 2k - 1 columns: terms sit in columns 1,3,5,...;
    first differences in 2,4,6,...; second differences in 3,5,7,..., so every
    value sits between the two above it.
    Terms are bold black; the differences are dark brown (_BROWN).
    """
    def brown(x):
        return rf"\textcolor{{{_BROWN}}}{{{_tex(x)}}}"

    cols = "c" * (2 * len(ts) - 1)
    r1 = " & & ".join(rf"\color{{black}}\mathbf{{{_tex(x)}}}" for x in ts)
    r2 = " & " + " & & ".join(brown(x) for x in d1) + " & "
    r3 = " & & " + " & & ".join(brown(x) for x in d2) + " & & "
    return (
        f"$$\n\\begin{{array}}{{{cols}}}\n"
        + r1 + " \\\\[8pt]\n"
        + r2 + " \\\\[8pt]\n"
        + r3 + "\n"
        "\\end{array}\n$$"
    )


def _abc_steps(t, p, q, c):
    """Difference table, then a, b, c found one equation per line.

    The values of a, b and c are bold; the notes in brackets are red.
    Works for whole numbers and for halves (shown as decimals).
    """
    d1, d2 = _diffs(t)
    P, Q, C = _num(p), _num(q), _num(c)
    return (
        f"{_diff_table(t, d1, d2)}\n\n"
        f"$${_BLACK}a_n = an^2 + bn + c$$\n\n"
        f"${_BLACK}2a = {_num(d2[0])} \\Rightarrow a = \\mathbf{{{P}}}$ "
        f":red[(Plug in the value of *a* in the next equations)]\n\n"
        f"${_BLACK}3a + b = {_num(d1[0])} \\Rightarrow 3({P}) + b = {_num(d1[0])} "
        f"\\Rightarrow b = \\mathbf{{{Q}}}$ "
        f":red[(Plug in the values of *a* and *b* in the next equation)]\n\n"
        f"${_BLACK}a + b + c = {_num(t[0])} \\Rightarrow ({P}) + ({Q}) + c = {_num(t[0])} "
        f"\\Rightarrow c = \\mathbf{{{C}}}$\n\n"
        f"$${_BLACK}a_n = {_poly_tex(p, q, c)}$$"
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
    """Five terms given; find the 10th term (a, b, c method)."""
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


def quad_next_term_four():
    """Four terms given; work out the next term by extending the differences."""
    p, q, c, t5 = _quad_terms()
    t = t5[:4]
    ans = t5[4]
    d1, d2 = _diffs(t)
    D = d2[0]
    last = d1[-1]
    nxt = last + D
    solution = (
        f"{_diff_table(t, d1, d2)}\n\n"
        f"${_BLACK}\\text{{The second difference is always }} {D}$\n\n"
        f"${_BLACK}\\text{{Next first difference}} = {last} + ({D}) = {nxt}$\n\n"
        f"${_BLACK}\\text{{Next term}} = {t[-1]} + ({nxt}) = \\mathbf{{{ans}}}$"
    )
    return dict(
        question=f"The first four terms of a quadratic sequence are "
                 f"${', '.join(map(str, t))}$. Work out the next term.",
        answer=ans,
        hint="Find the first differences, then the second differences. The second difference "
             "is the same every time, so continue the pattern to get the next first difference "
             "and then the next term.",
        solution=solution,
        meta=dict(t=t),
    )


def quad_nth_term():
    """Five terms given (whole numbers); find the nth term."""
    p, q, c, t = _quad_terms()
    ans = p * n ** 2 + q * n + c
    return dict(
        question=f"The first five terms of a sequence are "
                 f"${', '.join(map(str, t))}$. Work out an expression for the $n$th term. "
                 f"(Type it like 2n^2 + 3n - 1.)",
        answer=ans,
        hint=_ABC_HINT,
        solution=_abc_steps(t, p, q, c),
        meta=dict(t=t),
    )


def quad_nth_term_half():
    """Five terms with halves (like 2.5, 5, 8.5, ...); find the nth term."""
    a, b, c, t = _half_terms()
    ans = a * n ** 2 + b * n + c
    return dict(
        question=f"The first five terms of a sequence are "
                 f"${', '.join(_num(x) for x in t)}$. Work out an expression for the $n$th term. "
                 f"(Type it like 0.5n^2 + 1.5n - 1, or with fractions like n^2/2 + 3n/2 - 1.)",
        answer=ans,
        hint=_ABC_HINT + " Here $a$ and $b$ can be decimals or fractions.",
        solution=_abc_steps(t, a, b, c),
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
    """T_n is given; which term equals a stated value?"""
    p = random.choice([1, 2, 3])
    q = random.randint(-6, 6)
    c = random.randint(-8, 11)
    # k must be larger than -q/p so that the other root is negative
    k = random.randint(max(5, (-q) // p + 1), 14)
    Tn = p * n ** 2 + q * n + c
    val = Tn.subs(n, k)
    expr = Tn - val
    roots = sorted(solve(expr, n))
    roots_tex = " \\text{ or } ".join(f"n = {latex(r)}" for r in roots)
    solution = (
        f"${_BLACK}{latex(Tn)} = {val}$\n\n"
        f"${_BLACK}{latex(expand(expr))} = 0$ "
        f":red[(move everything to one side)]\n\n"
        f"${_BLACK}{latex(factor(expr))} = 0$\n\n"
        f"${_BLACK}{roots_tex}$\n\n"
        f"${_BLACK}\\text{{The term number must be positive, so }} n = \\mathbf{{{k}}}$ "
        f":red[(the other root is negative, so it is rejected)]"
    )
    return dict(
        question=f"The $n$th term of a sequence is $T_n = {latex(Tn)}$. "
                 f"Which term of the sequence is equal to ${val}$?",
        answer=k,
        hint="Put $T_n$ equal to the given value, move everything to one side so it equals $0$, "
             "solve the quadratic equation, and reject the negative root.",
        solution=solution,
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


def quad_first_negative():
    """Four terms of a falling quadratic sequence; which term is the first to be negative?"""
    while True:
        p = random.choice([-1, -2, -3])
        q = random.randint(-3, 6)
        k = random.randint(8, 18)
        lo = -(p * (k - 1) ** 2 + q * (k - 1)) + 1   # makes term k-1 at least 1
        hi = -(p * k * k + q * k) - 1                # makes term k at most -1
        if lo <= hi:
            c = random.randint(lo, hi)
            break
    t = [p * i * i + q * i + c for i in range(1, 5)]
    root = (-q - math.sqrt(q * q - 4 * p * c)) / (2 * p)   # the positive root
    Tk1 = p * (k - 1) ** 2 + q * (k - 1) + c
    Tk = p * k * k + q * k + c
    solution = (
        _abc_steps(t, p, q, c)
        + "\n\n"
        f"${_BLACK}{_poly_tex(p, q, c)} = 0 \\Rightarrow n \\approx {root:.2f}$ "
        f":red[(positive root, found with the quadratic formula)]\n\n"
        f"${_BLACK}a_{{{k - 1}}} = ({p})({k - 1})^2 + ({q})({k - 1}) + ({c}) = {Tk1}$ "
        f":red[(still positive)]\n\n"
        f"${_BLACK}a_{{{k}}} = ({p})({k})^2 + ({q})({k}) + ({c}) = {Tk}$ "
        f":red[(negative)]\n\n"
        f"${_BLACK}\\text{{The first negative term is term number }} \\mathbf{{{k}}}$"
    )
    return dict(
        question=f"The first 4 terms of a sequence are ${', '.join(map(str, t))}, \\ldots$ "
                 f"The sequence is quadratic. Which term is the first to be negative?",
        answer=k,
        hint="Find the $n$th term first. Then solve $a_n = 0$ (use the quadratic formula) and "
             "take the positive root. The first negative term is the first whole number above it. "
             "Check by working out the two terms either side.",
        solution=solution,
        meta=dict(t=t, p=p, q=q, c=c),
    )


def quad_consecutive_diff():
    """Two consecutive terms differ by D; find the smaller of the two terms."""
    p = random.choice([1, 2, 3])
    q = random.randint(0, 8)
    c = random.choice([0, random.randint(-5, 10)])
    k = random.randint(5, 20)
    Tn = p * n ** 2 + q * n + c
    D = p * (2 * k + 1) + q
    diff = expand(Tn.subs(n, n + 1) - Tn)
    tk = Tn.subs(n, k)
    tk1 = Tn.subs(n, k + 1)
    solution = (
        f"${_BLACK}T_{{n+1}} - T_n = {latex(diff)}$ "
        f":red[(expand the bracket in $T_{{n+1}}$, then subtract $T_n$)]\n\n"
        f"${_BLACK}{latex(diff)} = {D} \\Rightarrow n = \\mathbf{{{k}}}$\n\n"
        f"${_BLACK}T_{{{k}}} = ({p})({k})^2 + ({q})({k}) + ({c}) = {tk}$\n\n"
        f"${_BLACK}T_{{{k + 1}}} = ({p})({k + 1})^2 + ({q})({k + 1}) + ({c}) = {tk1}$\n\n"
        f"${_BLACK}\\text{{The two terms are }} {tk} \\text{{ and }} {tk1}$"
    )
    return dict(
        question=f"The $n$th term of a sequence is $T_n = {latex(Tn)}$. "
                 f"Two consecutive terms in the sequence have a difference of ${D}$. "
                 f"Work out the smaller of the two terms.",
        answer=tk,
        hint="Call the two terms $T_n$ and $T_{n+1}$. Work out $T_{n+1} - T_n$, set it equal to "
             f"${D}$ and solve for $n$. Then work out the smaller term.",
        solution=solution,
        meta=dict(p=p, q=q, c=c, k=k),
    )


def quad_complete_square():
    """Write T_n in the form (n - a)^2 + b, then use b to see every term is positive."""
    h = random.choice([-8, -7, -6, -5, -4, -3, -2, 2, 3, 4, 5, 6, 7, 8, 9])
    b = random.randint(1, 12)
    A, C = -2 * h, h * h + b
    sq = f"(n {'-' if h > 0 else '+'} {abs(h)})^2"
    solution = (
        f"${_BLACK}T_n = {_poly_tex(1, A, C)}$\n\n"
        f"${_BLACK}T_n = {sq} - {h * h} + {C}$ "
        f":red[(half of {A} is {-h}; the bracket squared gives an extra {h * h}, "
        f"so subtract {h * h})]\n\n"
        f"${_BLACK}T_n = {sq} + {b} \\Rightarrow b = \\mathbf{{{b}}}$\n\n"
        f"${_BLACK}\\text{{Since }} {sq} \\ge 0 \\text{{, every term is at least }} {b} "
        f"\\text{{, so every term is positive.}}$"
    )
    return dict(
        question=f"The $n$th term of a sequence is $T_n = {_poly_tex(1, A, C)}$. "
                 f"Write $T_n$ in the form $(n - a)^2 + b$, where $a$ and $b$ are numbers. "
                 f"What is the value of $b$? "
                 f"(This shows that every term of the sequence is positive.)",
        answer=b,
        hint="Complete the square. Half of the number in front of $n$ goes inside the bracket "
             "(it can be negative). Squaring the bracket gives an extra number, "
             "so take that number away again.",
        solution=solution,
        meta=dict(h=h, b=b),
    )


QS_TYPES = [
    quad_next_term, quad_next_term_four, quad_nth_term, quad_nth_term_half,
    quad_second_difference, quad_formula_value, quad_missing_term,
    quad_which_n, quad_sum_terms, quad_first_negative,
    quad_consecutive_diff, quad_complete_square,
]
