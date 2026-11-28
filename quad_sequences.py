"""Quadratic Sequence questions."""
import random

from sympy import latex

from helpers import n, nonzero


def _quad_terms():
    p = nonzero(-3, 5)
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
    return dict(
        question=f"The first five terms of a quadratic sequence are ${shown_text}$, "
                 f"where $?$ is a missing term. Find the missing term.",
        answer=ans,
        hint="Call the missing term $m$. Write the first and second differences in terms of $m$ "
             "and use the fact that the second differences are equal.",
        solution=f"The complete sequence is ${', '.join(map(str, t))}$ "
                 f"(constant second difference ${2*p}$), so the missing term is ${ans}$.",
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
