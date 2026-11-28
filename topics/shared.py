"""Questions used by more than one topic, and harder mixed-concept problems."""
import random

from sympy import Rational, latex

from helpers import fmt_list, is_ap, is_gp, nonzero


def sequence_identify():
    """Multiple choice: is the sequence an AP, a GP or neither?"""
    options = ["Arithmetic progression (AP)", "Geometric progression (GP)", "Neither AP nor GP"]
    while True:
        kind = random.choice([0, 1, 2])
        if kind == 0:
            a, d = random.randint(-6, 12), nonzero(-5, 7)
            seq = [a + i * d for i in range(5)]
        elif kind == 1:
            a = random.randint(1, 5)
            r = random.choice([2, 3, -2, Rational(1, 2), Rational(3, 2)])
            seq = [a * r ** i for i in range(5)]
        else:
            p, q = nonzero(1, 4), random.randint(-3, 5)
            seq = [p * i * i + q for i in range(1, 6)]
        found = 0 if is_ap(seq) else 1 if is_gp(seq) else 2
        if found == kind:
            break
    why = ["consecutive terms differ by the same amount",
           "consecutive terms have the same ratio",
           "the differences are not all equal and the ratios are not all equal"][kind]
    return dict(
        question=f"What type of sequence is ${fmt_list(seq)}, \\ldots$?",
        options=options,
        answer=options[kind],
        hint="Check whether the differences between consecutive terms are equal (AP), "
             "or the ratios are equal (GP).",
        solution=f"It is **{options[kind]}**, because {why}.",
        meta=dict(seq=seq),
    )



def chain_roots_series_area():
    a, b = sorted(random.sample(range(1, 10), 2))
    p, q = a + b, a * b
    ratio = Rational(a, b)
    S = ratio / (1 - ratio)
    area = S ** 3 / 6
    return dict(
        question=f"Let $\\alpha < \\beta$ be the roots of $x^2 - {p}x + {q} = 0$. "
                 f"Let $S = \\sum_{{n=1}}^{{\\infty}} \\left(\\dfrac{{\\alpha}}{{\\beta}}\\right)^n$. "
                 f"Find the area enclosed by $y = x^2$ and $y = Sx$. (Type fractions like 9/2.)",
        answer=area,
        hint="Step 1: find the roots. Step 2: the series is an infinite GP. "
             "Step 3: the curves meet at $x = 0$ and $x = S$; integrate $Sx - x^2$ between them.",
        solution=f"Roots: ${a}$ and ${b}$. $S = \\dfrac{{{latex(ratio)}}}{{1-{latex(ratio)}}} = {latex(S)}$. "
                 f"Area $= \\int_0^{{S}} (Sx - x^2)\\,dx = \\dfrac{{S^3}}{{6}} = {latex(area)}$.",
        meta=dict(a=a, b=b),
    )
