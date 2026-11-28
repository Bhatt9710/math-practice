"""Geometric Progression (GP) questions."""
import random

from sympy import Rational, latex

from helpers import fmt_list, th
from topics.shared import sequence_identify


def gp_nth_term():
    a = random.randint(1, 6)
    r = random.choice([2, 3, -2, Rational(1, 2), Rational(-1, 2), Rational(3, 2)])
    k = random.randint(4, 8)
    ans = a * r ** (k - 1)
    return dict(
        question=f"A GP has first term ${a}$ and common ratio ${latex(r)}$. Find its {th(k)} term. "
                 f"(Type fractions like 3/64.)",
        answer=ans,
        hint=r"Use $a_n = a\,r^{\,n-1}$.",
        solution=f"$a_{{{k}}} = {a}\\left({latex(r)}\\right)^{{{k-1}}} = {latex(ans)}$",
    )



def gp_sum_finite():
    a = random.randint(1, 5)
    r = random.choice([2, 3, -2])
    k = random.randint(4, 8)
    ans = Rational(a * (r ** k - 1), r - 1)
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



def gp_find_ratio():
    a = random.choice([1, 2, 3, 4, 5, -2, -3])
    r = random.choice([2, 3, -2, -3, Rational(1, 2), Rational(-1, 2)])
    p = random.randint(1, 3)
    q = p + 3                     # odd gap, so the ratio is unique
    tp, tq = a * r ** (p - 1), a * r ** (q - 1)
    return dict(
        question=f"In a GP the {th(p)} term is ${latex(tp)}$ and the {th(q)} term is ${latex(tq)}$. "
                 f"Find the common ratio. (Type fractions like 3/2.)",
        answer=r,
        hint=r"Divide the later term by the earlier term: $\dfrac{a_q}{a_p} = r^{\,q-p}$.",
        solution=f"$r^3 = \\dfrac{{{latex(tq)}}}{{{latex(tp)}}} = {latex(r ** 3)}$, so $r = {latex(r)}$.",
        meta=dict(p=p, tp=tp, q=q, tq=tq),
    )



def gp_geometric_mean():
    u = random.randint(1, 5)
    s, t = random.sample(range(1, 7), 2)
    a, b = u * s * s, u * t * t
    ans = u * s * t
    return dict(
        question=f"Find the positive geometric mean between ${a}$ and ${b}$.",
        answer=ans,
        hint=r"The geometric mean of $a$ and $b$ is $\sqrt{ab}$.",
        solution=f"$\\sqrt{{{a} \\times {b}}} = \\sqrt{{{a*b}}} = {ans}$",
        meta=dict(a=a, b=b),
    )



def gp_bounce():
    h = random.choice([10, 12, 15, 20, 24, 30, 40])
    r = random.choice([Rational(1, 2), Rational(2, 3), Rational(3, 4), Rational(3, 5), Rational(4, 5)])
    ans = h * (1 + r) / (1 - r)
    return dict(
        question=f"A ball is dropped from a height of ${h}$ m. After each bounce it rises to "
                 f"${latex(r)}$ of the height from which it fell. Find the total distance (in m) "
                 f"travelled by the ball before it comes to rest. (Type fractions like 7/2.)",
        answer=ans,
        hint=r"Total distance $= h + 2(hr + hr^2 + hr^3 + \cdots)$. The bracket is an infinite GP.",
        solution=f"Total $= h\\cdot\\dfrac{{1+r}}{{1-r}} = {h}\\cdot\\dfrac{{1+{latex(r)}}}{{1-{latex(r)}}} "
                 f"= {latex(ans)}$ m.",
        meta=dict(h=h, r=r),
    )



def gp_which_term():
    a = random.randint(1, 5)
    r = random.choice([2, 3])
    k = random.randint(5, 10)
    last = a * r ** (k - 1)
    seq = [a * r ** i for i in range(3)]
    return dict(
        question=f"Which term of the GP ${fmt_list(seq)}, \\ldots$ is equal to ${last}$?",
        answer=k,
        hint=r"Find $a$ and $r$, then solve $a\,r^{\,n-1} = $ the given value.",
        solution=f"$a={a}$, $r={r}$. ${a}\\cdot {r}^{{n-1}} = {last} \\Rightarrow {r}^{{n-1}} = {r ** (k-1)}$, so $n = {k}$.",
        meta=dict(a=a, r=r, last=last),
    )



def gp_recurring_decimal():
    if random.random() < 0.5:
        digits, block = 1, random.randint(1, 8)
    else:
        digits, block = 2, random.randint(10, 98)
    ans = Rational(block, 10 ** digits - 1)
    return dict(
        question=f"Express the recurring decimal $0.\\overline{{{block}}}$ as a fraction using the "
                 f"sum of an infinite GP. (Type fractions like 7/9.)",
        answer=ans,
        hint=r"Write it as an infinite GP, e.g. $0.\overline{7} = \frac{7}{10} + \frac{7}{100} + \cdots$ "
             r"and use $S_\infty = \frac{a}{1-r}$.",
        solution=f"$a = \\frac{{{block}}}{{{10**digits}}}$ and $r = \\frac{{1}}{{{10**digits}}}$, "
                 f"so $S_\\infty = {latex(ans)}$.",
        meta=dict(block=block, digits=digits),
    )



def gp_word_growth():
    a = random.choice([100, 150, 200, 250, 500])
    r = random.choice([2, 3])
    k = random.randint(3, 7)
    word = "doubles" if r == 2 else "triples"
    ans = a * r ** k
    return dict(
        question=f"A culture starts with {a} bacteria and the number {word} every hour. "
                 f"How many bacteria are there after {k} hours?",
        answer=ans,
        hint=r"Each hour the number is multiplied by $r$. After $k$ hours it is $a\,r^{k}$.",
        solution=f"${a} \\times {r}^{{{k}}} = {ans}$",
        meta=dict(a=a, r=r, k=k),
    )


GP_TYPES = [
    gp_nth_term, gp_sum_finite, gp_sum_infinite, gp_find_ratio, gp_geometric_mean,
    gp_bounce, gp_which_term, gp_recurring_decimal, gp_word_growth,
    sequence_identify,
]
