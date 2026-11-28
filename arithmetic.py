"""Arithmetic Progression (AP) questions."""
import random

from sympy import Rational, latex

from helpers import fmt_list, n, nonzero, th
from topics.shared import sequence_identify


def ap_nth_term():
    a = random.randint(-10, 20)
    d = nonzero(-7, 10)
    k = random.randint(8, 30)
    ans = a + (k - 1) * d
    return dict(
        question=f"An AP has first term ${a}$ and common difference ${d}$. Find its {th(k)} term.",
        answer=ans,
        hint=r"Use $a_n = a + (n-1)d$.",
        solution=f"$a_{{{k}}} = {a} + ({k}-1)({d}) = {ans}$",
    )



def ap_sum():
    a = random.randint(-10, 20)
    d = nonzero(-6, 8)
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
    d = nonzero(-6, 8)
    k = random.randint(8, 30)
    last = a + (k - 1) * d
    return dict(
        question=f"The first term of an AP is ${a}$, the common difference is ${d}$ and the "
                 f"last term is ${last}$. How many terms does the AP have?",
        answer=k,
        hint=r"Put $a_n = a + (n-1)d$ equal to the last term and solve for $n$.",
        solution=f"${last} = {a} + (n-1)({d}) \\Rightarrow n = {k}$",
    )



def ap_find_d_from_terms():
    a = random.randint(-10, 15)
    d = nonzero(-6, 8)
    p, q = sorted(random.sample(range(2, 20), 2))
    tp, tq = a + (p - 1) * d, a + (q - 1) * d
    return dict(
        question=f"In an AP the {th(p)} term is ${tp}$ and the {th(q)} term is ${tq}$. "
                 f"Find the common difference.",
        answer=d,
        hint=r"Subtract the two terms: $a_q - a_p = (q-p)\,d$.",
        solution=f"${tq} - ({tp}) = ({q}-{p})d \\Rightarrow d = {d}$",
        meta=dict(p=p, tp=tp, q=q, tq=tq),
    )



def ap_sum_from_two_terms():
    a = random.randint(-8, 12)
    d = nonzero(-4, 6)
    p, q = sorted(random.sample(range(2, 12), 2))
    k = random.randint(8, 20)
    tp, tq = a + (p - 1) * d, a + (q - 1) * d
    ans = Rational(k, 2) * (2 * a + (k - 1) * d)
    return dict(
        question=f"In an AP the {th(p)} term is ${tp}$ and the {th(q)} term is ${tq}$. "
                 f"Find the sum of the first ${k}$ terms.",
        answer=ans,
        hint=r"First find $d$ from the two terms, then $a$, then use $S_n = \frac{n}{2}[2a+(n-1)d]$.",
        solution=f"$d = {d}$ and $a = {a}$, so $S_{{{k}}} = {latex(ans)}$.",
        meta=dict(p=p, tp=tp, q=q, tq=tq, k=k),
    )



def ap_means():
    A = random.randint(-10, 15)
    d = nonzero(-5, 7)
    m = random.randint(3, 6)
    B = A + (m + 1) * d
    means = [A + i * d for i in range(1, m + 1)]
    ans = sum(means)
    return dict(
        question=f"Insert ${m}$ arithmetic means between ${A}$ and ${B}$. "
                 f"Find the sum of these ${m}$ means.",
        answer=ans,
        hint=r"The two end numbers and the means form an AP with $m+2$ terms, "
             r"so $B = A + (m+1)d$. Find $d$ first.",
        solution=f"${B} = {A} + ({m}+1)d \\Rightarrow d = {d}$. The means are "
                 f"${', '.join(map(str, means))}$, and their sum is ${ans}$.",
        meta=dict(A=A, B=B, m=m),
    )



def ap_word_savings():
    a = random.choice([100, 150, 200, 250, 300, 500])
    d = random.choice([20, 25, 30, 50, 100])
    k = random.randint(6, 18)
    intro = (f"Riya saves ₹{a} in the first month and increases her saving by ₹{d} "
             f"every month. ")
    if random.random() < 0.5:
        ans = a + (k - 1) * d
        q = intro + f"How much (in ₹) does she save in month {k}?"
        sol = f"$a_{{{k}}} = {a} + ({k}-1)({d}) = {ans}$"
        kind = "term"
    else:
        ans = k * (2 * a + (k - 1) * d) // 2
        q = intro + f"What is her total saving (in ₹) in the first {k} months?"
        sol = f"$S_{{{k}}} = \\frac{{{k}}}{{2}}[2({a}) + ({k}-1)({d})] = {ans}$"
        kind = "sum"
    return dict(
        question=q,
        answer=ans,
        hint="The monthly savings form an AP. Decide whether you need one term or a sum.",
        solution=sol,
        meta=dict(a=a, d=d, k=k, kind=kind),
    )



def ap_which_term():
    a = random.randint(-5, 15)
    d = random.choice([2, 3, 4, 5, 6, 7, -3, -4, -5])
    k = random.randint(10, 40)
    last = a + (k - 1) * d
    seq = [a + i * d for i in range(3)]
    return dict(
        question=f"Which term of the AP ${fmt_list(seq)}, \\ldots$ is equal to ${last}$?",
        answer=k,
        hint=r"Find $a$ and $d$ from the first terms, then solve $a + (n-1)d = $ the given value.",
        solution=f"$a = {a}$, $d = {d}$. ${last} = {a} + (n-1)({d}) \\Rightarrow n = {k}$",
        meta=dict(a=a, d=d, last=last),
    )



def ap_sum_multiples():
    m = random.choice([3, 4, 5, 6, 7, 8, 9, 11, 12, 13])
    N = random.randint(100, 400)
    k = N // m
    ans = m * k * (k + 1) // 2
    return dict(
        question=f"Find the sum of all positive multiples of ${m}$ that are at most ${N}$.",
        answer=ans,
        hint=f"The multiples ${m}, {2*m}, {3*m}, \\ldots$ form an AP. "
             f"Find how many of them are at most ${N}$.",
        solution=f"The largest multiple is ${m*k}$, so there are ${k}$ terms. "
                 f"$S = \\frac{{{k}}}{{2}}({m} + {m*k}) = {ans}$",
        meta=dict(m=m, N=N),
    )



def ap_sum_condition():
    p = random.randint(1, 5)
    q = random.randint(-4, 8)
    k = random.randint(6, 20)
    Sn = p * n ** 2 + q * n
    ans = Sn.subs(n, k) - Sn.subs(n, k - 1)
    return dict(
        question=f"The sum of the first $n$ terms of a sequence is $S_n = {latex(Sn)}$. "
                 f"Find its {th(k)} term.",
        answer=ans,
        hint=r"The $k$th term equals $S_k - S_{k-1}$.",
        solution=f"$a_{{{k}}} = S_{{{k}}} - S_{{{k-1}}} = {Sn.subs(n, k)} - {Sn.subs(n, k-1)} = {ans}$",
        meta=dict(p=p, q=q, k=k),
    )


AP_TYPES = [
    ap_nth_term, ap_sum, ap_find_n, ap_find_d_from_terms, ap_sum_from_two_terms,
    ap_means, ap_word_savings, ap_which_term, ap_sum_multiples, ap_sum_condition,
    sequence_identify,
]
