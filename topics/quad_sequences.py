"""Quadratic Sequence questions."""
import random

from sympy import latex, Symbol, Eq, solve, expand

from helpers import n, nonzero


def _quad_terms():
    p = nonzero(-3, 5)
    q = random.randint(-6, 8)
    c = random.randint(-5, 10)
    return p, q, c, [p * i * i + q * i + c for i in range(1, 6)]


def _plain(e):
    """sympy expression -> plain text like '−2m − 20' (no LaTeX, safe inside HTML)."""
    return str(e).replace("*", "").replace("-", "−")


def _diff_table_html(ts, d1, d2):
    """Staggered difference diagram: terms, then 1st and 2nd differences offset below.

    Each term spans 2 columns; the 1st differences are shifted by 1 column and
    the 2nd differences by 2 columns, so every value sits between the two
    values above it.
    """
    grey = "color:#8a8a8a;"
    cell = "text-align:center; padding:4px 10px; font-size:1.1em;"

    def row(cells, lead, trail, style):
        out = f'<td colspan="{lead}"></td>' if lead else ""
        out += "".join(
            f'<td colspan="2" style="{cell}{style}">{_plain(x)}</td>' for x in cells
        )
        out += f'<td colspan="{trail}"></td>' if trail else ""
        return f"<tr>{out}</tr>"

    return (
        '<table style="border-collapse:collapse; margin:8px auto;">'
        + row(ts, 0, 0, "font-weight:600;")
        + row(d1, 1, 1, grey)
        + row(d2, 2, 2, grey)
        + "</table>"
    )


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
        meta=dict(t=t),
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
        meta=dict(t=t),
    )


def quad_second_difference():
    p, q, c, t = _quad_terms()
    return dict(
        question=f"The sequence ${', '.join(map(str, t))}, \\ldots$ is quadratic. "
                 f"What is its constant second difference?",
        answer=2 * p,
        hint="Work out the differences between consecutive terms, then the differences of those differences.",
        solution=f"First differences: ${', '.join(str(t[i+1]-t[i]) for i in range(4))}$. "
                 f"Second differences are all ${2*p}$.",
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
        solution=f"$T_{{{k}}} = ({p})({k})^2 + ({q})({k}) + ({c}) = {ans}$",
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
    checked = [expand(e.subs(m, sol)) for e in d2]

    table = _diff_table_html(ts, d1, d2)

    solution = (
        f"**Step 1: Name the unknown.** Let the missing term be $m$.\n\n"
        f"**Step 2: Find the differences.** First differences are "
        f"(next term) $-$ (term before). Second differences are the differences "
        f"of the first differences.\n\n"
        f"{table}\n\n"
        f"**Step 3: Use the rule.** In a quadratic sequence the second difference "
        f"is constant, so the second differences must be equal:\n\n"
        f"${latex(d2[i])} = {latex(d2[j])}$\n\n"
        f"**Step 4: Solve for $m$.**\n\n"
        f"$m = {latex(sol)}$\n\n"
        f"**Step 5: Check.** Put $m = {latex(sol)}$ back in. "
        f"The second differences are ${', '.join(latex(x) for x in checked)}$, "
        f"all equal, so the sequence is quadratic.\n\n"
        f"**Answer:** the missing term is ${ans}$, and the complete sequence is "
        f"${', '.join(map(str, t))}$."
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
        solution=f"${latex(Tn)} = {val} \\Rightarrow n = {k}$ (the other root is negative, so it is rejected).",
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
        solution=f"Adding the first ${k}$ terms gives ${ans}$.",
        meta=dict(p=p, q=q, c=c, k=k),
    )


QS_TYPES = [
    quad_next_term, quad_nth_term, quad_second_difference, quad_formula_value,
    quad_missing_term, quad_which_n, quad_sum_terms,
]
