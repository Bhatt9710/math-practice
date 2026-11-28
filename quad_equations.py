"""Quadratic Equation questions."""
import random

from sympy import Rational, latex

from helpers import nonzero, x


def qe_discriminant():
    a = random.choice([1, 2, 3])
    b = random.randint(-9, 9)
    c = random.randint(-8, 8)
    ans = b * b - 4 * a * c
    return dict(
        question=f"Find the discriminant of the equation ${latex(a*x**2 + b*x + c)} = 0$.",
        answer=ans,
        hint=r"For $ax^2+bx+c=0$, the discriminant is $D = b^2 - 4ac$.",
        solution=f"$D = ({b})^2 - 4({a})({c}) = {ans}$",
        meta=dict(a=a, b=b, c=c),
    )



def qe_sum_roots():
    a = random.choice([1, 2, 3, 4])
    b = random.randint(-9, 9)
    c = random.randint(-8, 8)
    ans = Rational(-b, a)
    return dict(
        question=f"Find the sum of the roots of ${latex(a*x**2 + b*x + c)} = 0$. "
                 f"(Type fractions like 3/2.)",
        answer=ans,
        hint=r"For $ax^2+bx+c=0$, the sum of the roots is $-\dfrac{b}{a}$.",
        solution=f"Sum of roots $= -\\dfrac{{{b}}}{{{a}}} = {latex(ans)}$",
        meta=dict(a=a, b=b, c=c),
    )



def qe_product_roots():
    a = random.choice([1, 2, 3, 4])
    b = random.randint(-9, 9)
    c = nonzero(-9, 9)
    ans = Rational(c, a)
    return dict(
        question=f"Find the product of the roots of ${latex(a*x**2 + b*x + c)} = 0$. "
                 f"(Type fractions like 3/2.)",
        answer=ans,
        hint=r"For $ax^2+bx+c=0$, the product of the roots is $\dfrac{c}{a}$.",
        solution=f"Product of roots $= \\dfrac{{{c}}}{{{a}}} = {latex(ans)}$",
        meta=dict(a=a, b=b, c=c),
    )



def qe_larger_root():
    a = random.choice([1, 2, 3])
    r1, r2 = random.sample(range(-8, 9), 2)
    poly = a * (x - r1) * (x - r2)
    return dict(
        question=f"Find the larger root of ${latex(poly.expand())} = 0$.",
        answer=max(r1, r2),
        hint=r"Try to factorise, or use the quadratic formula $x = \dfrac{-b \pm \sqrt{b^2-4ac}}{2a}$.",
        solution=f"The equation factorises as ${latex(poly)} = 0$, so the roots are "
                 f"${r1}$ and ${r2}$. The larger root is ${max(r1, r2)}$.",
        meta=dict(r1=r1, r2=r2),
    )



def qe_nature_roots():
    """Multiple choice: nature of the roots."""
    options = ["Real and distinct", "Real and equal", "Not real (complex)"]
    while True:
        a = random.choice([1, 2, 3])
        b = random.randint(-8, 8)
        c = random.randint(-6, 8)
        D = b * b - 4 * a * c
        if D != 0 or random.random() < 0.3:
            break
    idx = 0 if D > 0 else 1 if D == 0 else 2
    return dict(
        question=f"What is the nature of the roots of ${latex(a*x**2 + b*x + c)} = 0$?",
        options=options,
        answer=options[idx],
        hint=r"Find the discriminant $D = b^2 - 4ac$. $D>0$: real and distinct; "
             r"$D=0$: real and equal; $D<0$: not real.",
        solution=f"$D = ({b})^2 - 4({a})({c}) = {D}$, so the roots are **{options[idx].lower()}**.",
        meta=dict(a=a, b=b, c=c),
    )



def qe_form_equation():
    r1, r2 = random.sample(range(-7, 8), 2)
    b, c = -(r1 + r2), r1 * r2
    return dict(
        question=f"The roots of $x^2 + bx + c = 0$ are ${r1}$ and ${r2}$. Find the value of $b + c$.",
        answer=b + c,
        hint=r"For $x^2+bx+c=0$: sum of roots $= -b$ and product of roots $= c$.",
        solution=f"Sum $= {r1 + r2} = -b \\Rightarrow b = {b}$. Product $= {c} = c$. So $b + c = {b + c}$.",
        meta=dict(r1=r1, r2=r2),
    )



def qe_equal_roots_k():
    m = random.randint(1, 9)
    c = m * m
    return dict(
        question=f"Find the positive value of $k$ for which $x^2 + kx + {c} = 0$ has equal roots.",
        answer=2 * m,
        hint=r"Equal roots means $D = 0$, so $k^2 - 4(1)(c) = 0$.",
        solution=f"$k^2 - 4({c}) = 0 \\Rightarrow k^2 = {4*c} \\Rightarrow k = \\pm {2*m}$. The positive value is ${2*m}$.",
        meta=dict(c=c),
    )



def qe_sum_squares_roots():
    while True:
        a = random.choice([1, 2, 3])
        b = nonzero(-6, 6)
        c = nonzero(-6, 6)
        if b * b - 4 * a * c >= 0:
            break
    ans = Rational(b * b - 2 * a * c, a * a)
    return dict(
        question=f"If $\\alpha$ and $\\beta$ are the roots of ${latex(a*x**2 + b*x + c)} = 0$, "
                 f"find the value of $\\alpha^2 + \\beta^2$. (Type fractions like 3/2.)",
        answer=ans,
        hint=r"Use $\alpha^2+\beta^2 = (\alpha+\beta)^2 - 2\alpha\beta$, with "
             r"$\alpha+\beta = -\frac{b}{a}$ and $\alpha\beta = \frac{c}{a}$.",
        solution=f"$\\alpha+\\beta = {latex(Rational(-b, a))}$, $\\alpha\\beta = {latex(Rational(c, a))}$, "
                 f"so $\\alpha^2+\\beta^2 = {latex(ans)}$.",
        meta=dict(a=a, b=b, c=c),
    )



def qe_word_consecutive():
    m = random.randint(4, 25)
    N = m * (m + 1)
    return dict(
        question=f"The product of two consecutive positive integers is ${N}$. Find the larger integer.",
        answer=m + 1,
        hint="Let the integers be $x$ and $x+1$. Form and solve a quadratic equation.",
        solution=f"$x(x+1) = {N} \\Rightarrow x^2 + x - {N} = 0 \\Rightarrow x = {m}$. "
                 f"The larger integer is ${m+1}$.",
        meta=dict(N=N),
    )



def qe_word_rectangle():
    w = random.randint(3, 15)
    d = random.randint(2, 8)
    area = w * (w + d)
    return dict(
        question=f"The length of a rectangle is ${d}$ cm more than its width, and its area is "
                 f"${area}$ cm². Find the width (in cm).",
        answer=w,
        hint="Let the width be $w$. Then $w(w + d) = $ area. Solve the quadratic and reject the negative root.",
        solution=f"$w(w+{d}) = {area} \\Rightarrow w^2 + {d}w - {area} = 0 \\Rightarrow w = {w}$ cm.",
        meta=dict(d=d, area=area),
    )


QE_TYPES = [
    qe_discriminant, qe_sum_roots, qe_product_roots, qe_larger_root, qe_nature_roots,
    qe_form_equation, qe_equal_roots_k, qe_sum_squares_roots, qe_word_consecutive,
    qe_word_rectangle,
]
