"""Binomial Theorem questions (JEE style).

Every question has:
  question  text with LaTeX
  answer    correct answer (a number for typed questions, or one option for MCQ)
  options   (MCQ only) four choices
  hints     four hints, from gentle to strong (shown one at a time after wrong answers)
  hint      the first hint (kept so older code still works)
  solution  step by step, one step per block
"""
import math
import random
from fractions import Fraction

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

_BLACK = r"\color{black} "      # start of a LaTeX line to make it dark black


def _C(n, r):
    """LaTeX for nCr written like the exam: {}^{n}C_{r}."""
    return f"{{}}^{{{n}}}C_{{{r}}}"


def _m(s):
    """Display-math line."""
    return f"$${_BLACK}{s}$$"


def _step(i, title, *lines):
    """One solution step: a bold title, then each line of working on its own."""
    return f"**Step {i}: {title}**\n\n" + "\n\n".join(lines)


def _red(text):
    return f":red[({text})]"


def _join(*steps):
    return "\n\n".join(steps)


def _coef(a):
    return "" if a == 1 else str(a)


def _xpow(p):
    return "x" if p == 1 else f"x^{{{p}}}"


def _two_terms(a, p, b, q):
    """(a x^p + b / x^q) as LaTeX."""
    sign = "+" if b > 0 else "-"
    return (f"\\left({_coef(a)}{_xpow(p)} {sign} "
            f"\\frac{{{abs(b)}}}{{{_xpow(q)}}}\\right)")


def _frac_tex(f):
    f = Fraction(f)
    if f.denominator == 1:
        return str(f.numerator)
    sign = "-" if f < 0 else ""
    return f"{sign}\\frac{{{abs(f.numerator)}}}{{{f.denominator}}}"


def _mcq(correct, wrongs, fmt=str, pad=None):
    """Build four options: the correct one plus three different wrong ones.

    Returns (options, answer) where both are strings like "$3360$".
    """
    vals = []
    for w in wrongs:
        if w != correct and w not in vals:
            vals.append(w)
    tries = 0
    while len(vals) < 3 and pad is not None and tries < 100:
        tries += 1
        w = pad()
        if w != correct and w not in vals:
            vals.append(w)
    random.shuffle(vals)
    opts = [correct] + vals[:3]
    random.shuffle(opts)
    return [f"${fmt(x)}$" for x in opts], f"${fmt(correct)}$"


def _int_pad(correct):
    step = max(1, abs(correct) // 10)
    return lambda: correct + random.choice([-3, -2, -1, 1, 2, 3]) * step


def _term_expression_solution(N, a, p, b, q, r, k, ans):
    """Shared working for 'coefficient of x^k' and 'term independent of x'."""
    s = p + q
    target = "0" if k == 0 else str(k)
    return _join(
        _step(1, "Write the general term",
              _m(f"T_{{r+1}} = {_C(N, 'r')}\\left({_coef(a)}{_xpow(p)}\\right)^{{{N}-r}}"
                 f"\\left(\\frac{{{b}}}{{{_xpow(q)}}}\\right)^{{r}}")),
        _step(2, "Collect the powers of $x$",
              _m(f"x^{{{p}({N}-r)}} \\cdot x^{{-{q}r}} = x^{{{p * N} - {s}r}}"),
              _red(f"power of $x$ = {p}({N} − r) − {q}r = {p * N} − {s}r")),
        _step(3, f"Put the power of $x$ equal to ${target}$",
              _m(f"{p * N} - {s}r = {target}"),
              _m(f"{s}r = {p * N - k} \\Rightarrow r = \\mathbf{{{r}}}")),
        _step(4, f"Substitute $r = {r}$ in the coefficient",
              _m(f"{_C(N, r)}\\,({a})^{{{N - r}}}\\,({b})^{{{r}}}"),
              _m(f"= {math.comb(N, r)} \\times {a ** (N - r)} \\times ({b ** r})"),
              _m(f"= \\mathbf{{{ans}}}")),
    )


# ----------------------------------------------------------------------------
# 1. Coefficient of x^k in (a x^p + b / x^q)^N      (multiple choice)
# ----------------------------------------------------------------------------

def bin_coeff_xk():
    while True:
        p = random.choice([1, 2, 3])
        q = random.choice([1, 2])
        N = random.randint(6, 10)
        r = random.randint(1, N - 1)
        k = p * (N - r) - q * r
        if k != 0 and abs(k) <= 25:
            break
    a = random.choice([1, 2, 3])
    b = random.choice([1, -1, 2, -2, 3])
    s = p + q
    ans = math.comb(N, r) * a ** (N - r) * b ** r

    wrongs = [
        math.comb(N, r) * a ** r * b ** (N - r),                 # powers swapped
        -ans,                                                    # sign error
        math.comb(N, r + 1) * a ** (N - r - 1) * b ** (r + 1),   # wrong r (one more)
        math.comb(N, r - 1) * a ** (N - r + 1) * b ** (r - 1),   # wrong r (one less)
        math.comb(N, r),                                         # forgot the a and b
    ]
    options, answer = _mcq(ans, wrongs, pad=_int_pad(ans))

    hints = [
        f"Use the general term: $T_{{r+1}} = {_C(N, 'r')}\\,(\\text{{first term}})^{{{N}-r}}"
        f"(\\text{{second term}})^{{r}}$.",
        f"Write both parts using powers of $x$ and add the powers. "
        f"The power of $x$ in $T_{{r+1}}$ is ${p}({N}-r) - {q}r$.",
        f"Simplify the power of $x$ to ${p * N} - {s}r$. Put it equal to ${k}$ and solve for $r$. "
        f"You should get a whole number between $0$ and ${N}$.",
        f"This gives $r = {r}$. Now calculate ${_C(N, r)}\\,({a})^{{{N - r}}}\\,({b})^{{{r}}}$ "
        f"(keep the sign of $b$).",
    ]
    return dict(
        question=f"The coefficient of $x^{{{k}}}$ in the expansion of "
                 f"${_two_terms(a, p, b, q)}^{{{N}}}$, $x \\neq 0$, is:",
        options=options, answer=answer,
        hints=hints, hint=hints[0],
        solution=_term_expression_solution(N, a, p, b, q, r, k, ans),
        meta=dict(kind="coeff_xk", N=N, a=a, b=b, p=p, q=q, k=k),
    )


# ----------------------------------------------------------------------------
# 2. Term independent of x                          (typed answer)
# ----------------------------------------------------------------------------

def bin_term_indep():
    while True:
        p = random.choice([1, 2, 3])
        q = random.choice([1, 2, 3])
        N = random.randint(6, 15)
        if (p * N) % (p + q) == 0:
            break
    r = p * N // (p + q)
    a = random.choice([1, 2, 3])
    b = random.choice([1, -1, 2, -2])
    s = p + q
    ans = math.comb(N, r) * a ** (N - r) * b ** r

    hints = [
        f"A term is independent of $x$ when the power of $x$ is $0$. "
        f"Start from the general term $T_{{r+1}} = {_C(N, 'r')}\\,(\\text{{first}})^{{{N}-r}}"
        f"(\\text{{second}})^{{r}}$.",
        f"Find the power of $x$ in $T_{{r+1}}$. The first part gives $x^{{{p}({N}-r)}}$ and "
        f"the second part gives $x^{{-{q}r}}$.",
        f"Add them: the power of $x$ is ${p * N} - {s}r$. Put it equal to $0$ and solve for $r$.",
        f"This gives $r = {r}$. Now calculate ${_C(N, r)}\\,({a})^{{{N - r}}}\\,({b})^{{{r}}}$.",
    ]
    return dict(
        question=f"Find the term independent of $x$ in the expansion of "
                 f"${_two_terms(a, p, b, q)}^{{{N}}}$, $x \\neq 0$.",
        answer=ans,
        hints=hints, hint=hints[0],
        solution=_term_expression_solution(N, a, p, b, q, r, 0, ans),
        meta=dict(kind="indep", N=N, a=a, b=b, p=p, q=q),
    )


# ----------------------------------------------------------------------------
# 3. Middle terms are equal  (find alpha)           (multiple choice)
# ----------------------------------------------------------------------------

def bin_middle_equal():
    m = random.choice([3, 5, 7, 9, 11, 13])          # m odd so that (-alpha)^(m+1) is positive
    alpha = Fraction(m + 1, 2 * (2 * m + 1))
    wrongs = [
        1 / alpha,
        Fraction(m + 1, 2 * m + 1),
        Fraction(m, 2 * (2 * m + 1)),
        Fraction(m + 2, 2 * (2 * m + 3)),
        Fraction(m + 1, 2 * (2 * m - 1)),
    ]
    options, answer = _mcq(alpha, wrongs, fmt=_frac_tex)
    n1, n2 = 2 * m, 2 * m + 2

    hints = [
        "If the power is even, say $2k$, the expansion has $2k+1$ terms, "
        "so there is exactly one middle term: the $(k+1)$th term.",
        f"$(1+\\alpha x)^{{{n1}}}$ has ${n1 + 1}$ terms, so its middle term is the ${m + 1}$th term. "
        f"$(1-\\alpha x)^{{{n2}}}$ has ${n2 + 1}$ terms, so its middle term is the ${m + 2}$th term.",
        f"Middle terms: ${_C(n1, m)}\\alpha^{{{m}}}x^{{{m}}}$ and "
        f"${_C(n2, m + 1)}(-\\alpha)^{{{m + 1}}}x^{{{m + 1}}}$. "
        f"Since ${m + 1}$ is even, $(-\\alpha)^{{{m + 1}}} = \\alpha^{{{m + 1}}}$.",
        f"Equate the coefficients: ${_C(n1, m)}\\alpha^{{{m}}} = {_C(n2, m + 1)}\\alpha^{{{m + 1}}}$. "
        f"Divide by $\\alpha^{{{m}}}$ (it is not zero) and use "
        f"$\\dfrac{{{_C(n2, m + 1)}}}{{{_C(n1, m)}}} = \\dfrac{{{n2}\\times{n1 + 1}}}{{{m + 1}\\times{m + 1}}}$.",
    ]
    solution = _join(
        _step(1, "Find the middle term of each expansion",
              _m(f"(1+\\alpha x)^{{{n1}}} \\text{{ has }} {n1 + 1} \\text{{ terms}}"
                 f" \\Rightarrow \\text{{middle term is }} T_{{{m + 1}}}"),
              _m(f"T_{{{m + 1}}} = {_C(n1, m)}\\,\\alpha^{{{m}}}x^{{{m}}}"),
              _m(f"(1-\\alpha x)^{{{n2}}} \\text{{ has }} {n2 + 1} \\text{{ terms}}"
                 f" \\Rightarrow \\text{{middle term is }} T_{{{m + 2}}}"),
              _m(f"T_{{{m + 2}}} = {_C(n2, m + 1)}\\,(-\\alpha)^{{{m + 1}}}x^{{{m + 1}}}"
                 f" = {_C(n2, m + 1)}\\,\\alpha^{{{m + 1}}}x^{{{m + 1}}}"),
              _red(f"${m + 1}$ is even, so $(-\\alpha)^{{{m + 1}}} = \\alpha^{{{m + 1}}}$")),
        _step(2, "Equate the two coefficients",
              _m(f"{_C(n1, m)}\\,\\alpha^{{{m}}} = {_C(n2, m + 1)}\\,\\alpha^{{{m + 1}}}"),
              _m(f"\\alpha = \\dfrac{{{_C(n1, m)}}}{{{_C(n2, m + 1)}}}"),
              _red("divide both sides by $\\alpha^{" + str(m) + "}$, since $\\alpha \\neq 0$")),
        _step(3, "Simplify the ratio",
              _m(f"\\dfrac{{{_C(n2, m + 1)}}}{{{_C(n1, m)}}} = "
                 f"\\dfrac{{{n2}\\times {n1 + 1}}}{{{m + 1}\\times {m + 1}}}"),
              _m(f"\\alpha = \\dfrac{{{(m + 1) ** 2}}}{{{n2 * (n1 + 1)}}} = "
                 f"\\mathbf{{{_frac_tex(alpha)}}}")),
    )
    return dict(
        question=f"If the coefficients of the middle terms in the binomial expansions of "
                 f"$(1+\\alpha x)^{{{n1}}}$ and $(1-\\alpha x)^{{{n2}}}$, $\\alpha \\neq 0$, "
                 f"are equal, then the value of $\\alpha$ is:",
        options=options, answer=answer,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="middle", m=m),
    )


# ----------------------------------------------------------------------------
# 4. Coefficients of x, x^2, x^3 are in AP           (typed answer)
# ----------------------------------------------------------------------------

def bin_ap_condition():
    mm = random.choice([1, 2, 2, 2, 3, 4, 5])
    c = lambda n: (n, math.comb(n, 2) + mm, math.comb(n, 3) + mm * n)
    sols = [n for n in range(1, 80) if 2 * c(n)[1] == c(n)[0] + c(n)[2]]
    ans = sum(sols)
    sols_tex = ", ".join(str(s) for s in sols)

    expand_front = f"(1+x^2)^{{{mm}}}"
    hints = [
        f"Expand the first factor: $(1+x^2)^{{{mm}}} = 1 + {mm}x^2 + \\cdots$. "
        f"Only the terms $1$ and ${mm}x^2$ can help to make $x$, $x^2$ and $x^3$.",
        f"Coefficient of $x$ = ${_C('n', 1)} = n$. "
        f"Coefficient of $x^2$ = ${_C('n', 2)} + {mm}$ (from $1 \\times x^2$ and ${mm}x^2 \\times 1$).",
        f"Coefficient of $x^3$ = ${_C('n', 3)} + {mm}\\,n$ (from $1 \\times x^3$ and ${mm}x^2 \\times nx$). "
        f"Three numbers $p, q, r$ are in AP when $2q = p + r$.",
        f"Write $2\\left(\\dfrac{{n(n-1)}}{{2}} + {mm}\\right) = n + \\dfrac{{n(n-1)(n-2)}}{{6}} + {mm}n$, "
        f"multiply by $6$ and solve the cubic. Only natural-number roots are allowed.",
    ]
    # polynomial after multiplying by 6 and moving everything to one side
    # 6(n^2 - n + 2m) = 6n + n(n-1)(n-2) + 6mn
    # n^3 - 3n^2 + 2n + 6n + 6mn - 6n^2 + 6n - 12m = n^3 - 9n^2 + (14+6m)n - 12m
    cubic = f"n^3 - 9n^2 + {14 + 6 * mm}n - {12 * mm}"
    solution = _join(
        _step(1, "Expand the first factor",
              _m(f"{expand_front} = 1 + {mm}x^2 + \\cdots")),
        _step(2, "Find the three coefficients in the product",
              _m(f"\\text{{coefficient of }} x = {_C('n', 1)} = n"),
              _m(f"\\text{{coefficient of }} x^2 = {_C('n', 2)} + {mm} = \\dfrac{{n(n-1)}}{{2}} + {mm}"),
              _m(f"\\text{{coefficient of }} x^3 = {_C('n', 3)} + {mm}n = "
                 f"\\dfrac{{n(n-1)(n-2)}}{{6}} + {mm}n")),
        _step(3, "Use the AP condition $2q = p + r$",
              _m(f"2\\left(\\dfrac{{n(n-1)}}{{2}} + {mm}\\right) = n + "
                 f"\\dfrac{{n(n-1)(n-2)}}{{6}} + {mm}n")),
        _step(4, "Multiply by $6$ and collect terms",
              _m(f"6n(n-1) + {12 * mm} = 6n + n(n-1)(n-2) + {6 * mm}n"),
              _m(f"{cubic} = 0")),
        _step(5, "Solve the cubic",
              _m(f"n = {sols_tex}"),
              _red("only natural numbers are allowed")),
        _step(6, "Add all possible values of $n$",
              _m(f"{' + '.join(str(s) for s in sols)} = \\mathbf{{{ans}}}")),
    )
    return dict(
        question=f"The sum of all possible values of $n \\in N$, so that the coefficients of "
                 f"$x$, $x^2$ and $x^3$ in the expansion of ${expand_front}(1+x)^n$ "
                 f"are in arithmetic progression, is:",
        answer=ans,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="ap", m=mm),
    )


# ----------------------------------------------------------------------------
# 5. Coefficient of x^k in  1(1+x) + 2(1+x)^2 + ... + N(1+x)^N     (typed answer)
# ----------------------------------------------------------------------------

def bin_series_coeff():
    N = random.randint(6, 10)
    k = random.randint(2, N - 3)
    terms = [(j, j * math.comb(j, k)) for j in range(k, N + 1)]
    ans = sum(v for _, v in terms)

    hints = [
        f"The coefficient of $x^{{{k}}}$ in $(1+x)^j$ is ${_C('j', k)}$. "
        f"So the coefficient in $j(1+x)^j$ is $j \\cdot {_C('j', k)}$.",
        f"$(1+x)^j$ has no $x^{{{k}}}$ term when $j < {k}$. "
        f"So only the terms from $j = {k}$ to $j = {N}$ matter.",
        f"Work out $j \\cdot {_C('j', k)}$ separately for $j = {k}, {k + 1}, \\ldots, {N}$.",
        f"The values are ${', '.join(str(v) for _, v in terms)}$. Now add them.",
    ]
    lines = [_m(f"{j}\\cdot {_C(j, k)} = {j} \\times {math.comb(j, k)} = {v}") for j, v in terms]
    solution = _join(
        _step(1, "Coefficient of $x^{" + str(k) + "}$ in one term",
              _m(f"\\text{{In }} j(1+x)^j \\text{{ it is }} j \\cdot {_C('j', k)}")),
        _step(2, "Which terms contribute?",
              _m(f"j \\ge {k}"),
              _red(f"$(1+x)^j$ has no $x^{{{k}}}$ term when $j < {k}$")),
        _step(3, f"Work out each term from $j={k}$ to $j={N}$", *lines),
        _step(4, "Add them all",
              _m(f"{' + '.join(str(v) for _, v in terms)} = \\mathbf{{{ans}}}")),
    )
    return dict(
        question=f"Find the coefficient of $x^{{{k}}}$ in "
                 f"$(1+x) + 2(1+x)^2 + 3(1+x)^3 + \\cdots + {N}(1+x)^{{{N}}}$.",
        answer=ans,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="series", N=N, k=k),
    )


# ----------------------------------------------------------------------------
# 6. C(n,0)/1 + C(n,1)/2 + ... + C(n,n)/(n+1)       (multiple choice)
# ----------------------------------------------------------------------------

def bin_sum_over_r_plus_1():
    n = random.randint(8, 60)
    correct = f"\\frac{{2^{{{n + 1}}}-1}}{{{n + 1}}}"
    wrongs = [
        f"\\frac{{2^{{{n + 1}}}}}{{{n + 1}}}",
        f"\\frac{{2^{{{n}}}-1}}{{{n}}}",
        f"\\frac{{2^{{{n + 1}}}-1}}{{{n}}}",
        f"\\frac{{2^{{{n + 1}}}-2}}{{{n + 1}}}",
    ]
    options, answer = _mcq(correct, wrongs, fmt=lambda s: s)

    hints = [
        f"Look at the general term $\\dfrac{{{_C(n, 'r')}}}{{r+1}}$. "
        f"Try to turn it into a binomial coefficient with a $(r+1)$ at the bottom.",
        f"Use ${_C(n + 1, 'r+1')} = \\dfrac{{{n + 1}}}{{r+1}}\\,{_C(n, 'r')}$, so "
        f"$\\dfrac{{{_C(n, 'r')}}}{{r+1}} = \\dfrac{{{_C(n + 1, 'r+1')}}}{{{n + 1}}}$.",
        f"The sum becomes $\\dfrac{{1}}{{{n + 1}}}\\left({_C(n + 1, 1)} + {_C(n + 1, 2)} + \\cdots + "
        f"{_C(n + 1, n + 1)}\\right)$.",
        f"The sum of all ${_C(n + 1, 'j')}$ from $j=0$ to $j={n + 1}$ is $2^{{{n + 1}}}$. "
        f"Our bracket starts from $j=1$, so take away ${_C(n + 1, 0)} = 1$.",
    ]
    solution = _join(
        _step(1, "Write the general term",
              _m(f"T_r = \\dfrac{{{_C(n, 'r')}}}{{r+1}}, \\quad r = 0, 1, \\ldots, {n}")),
        _step(2, "Change it into a coefficient of $n+1$",
              _m(f"{_C(n + 1, 'r+1')} = \\dfrac{{{n + 1}}}{{r+1}}\\,{_C(n, 'r')}"),
              _m(f"\\dfrac{{{_C(n, 'r')}}}{{r+1}} = \\dfrac{{{_C(n + 1, 'r+1')}}}{{{n + 1}}}")),
        _step(3, "Add all the terms",
              _m(f"S = \\dfrac{{1}}{{{n + 1}}}\\left({_C(n + 1, 1)} + {_C(n + 1, 2)} + \\cdots + "
                 f"{_C(n + 1, n + 1)}\\right)")),
        _step(4, "Use the sum of all binomial coefficients",
              _m(f"{_C(n + 1, 0)} + {_C(n + 1, 1)} + \\cdots + {_C(n + 1, n + 1)} = 2^{{{n + 1}}}"),
              _m(f"{_C(n + 1, 1)} + \\cdots + {_C(n + 1, n + 1)} = 2^{{{n + 1}}} - 1"),
              _red(f"the missing first term is ${_C(n + 1, 0)} = 1$")),
        _step(5, "Final answer",
              _m(f"S = \\mathbf{{{correct}}}")),
    )
    return dict(
        question=f"The value of $\\dfrac{{{_C(n, 0)}}}{{1}} + \\dfrac{{{_C(n, 1)}}}{{2}} + "
                 f"\\dfrac{{{_C(n, 2)}}}{{3}} + \\cdots + \\dfrac{{{_C(n, n)}}}{{{n + 1}}}$ is:",
        options=options, answer=answer,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="over_r1", n=n),
    )


# ----------------------------------------------------------------------------
# 7. Pascal / Vandermonde:  C(N,N-r) + 3C(N,N+1-r) + 3C(N,N+2-r) + C(N,N+3-r) = C(m,r)
# ----------------------------------------------------------------------------

def bin_pascal_m():
    N = random.randint(12, 40)
    m = N + 3
    start = m - random.randint(0, 3)
    values = [start, start + 1, start + 2, start + 3]
    options = [f"${v}$" for v in values]
    answer = f"${m}$"

    hints = [
        f"Use the symmetry ${_C('n', 'k')} = {_C('n', 'n-k')}$ to rewrite every term "
        f"so that the bottom number is $r, r-1, r-2, r-3$.",
        f"After using symmetry the left side is "
        f"${_C(N, 'r')} + 3\\,{_C(N, 'r-1')} + 3\\,{_C(N, 'r-2')} + {_C(N, 'r-3')}$. "
        f"Notice the numbers $1, 3, 3, 1$.",
        f"$1, 3, 3, 1$ are the coefficients in $(1+x)^3 = 1 + 3x + 3x^2 + x^3$. "
        f"So the left side is the coefficient of $x^r$ in $(1+x)^{{{N}}}(1+x)^3$.",
        f"$(1+x)^{{{N}}}(1+x)^3 = (1+x)^{{?}}$. Find the new power, "
        f"then the coefficient of $x^r$ in it is ${_C('?', 'r')}$.",
    ]
    solution = _join(
        _step(1, "Use symmetry $ {}^{n}C_{k} = {}^{n}C_{n-k}$",
              _m(f"{_C(N, f'{N}-r')} = {_C(N, 'r')}"),
              _m(f"{_C(N, f'{N + 1}-r')} = {_C(N, 'r-1')}"),
              _m(f"{_C(N, f'{N + 2}-r')} = {_C(N, 'r-2')}"),
              _m(f"{_C(N, f'{N + 3}-r')} = {_C(N, 'r-3')}")),
        _step(2, "Rewrite the left side",
              _m(f"{_C(N, 'r')} + 3\\,{_C(N, 'r-1')} + 3\\,{_C(N, 'r-2')} + {_C(N, 'r-3')}")),
        _step(3, "Spot the pattern $1, 3, 3, 1$",
              _m("(1+x)^3 = 1 + 3x + 3x^2 + x^3"),
              _red(f"the left side is the coefficient of $x^r$ in $(1+x)^{{{N}}}(1+x)^3$")),
        _step(4, "Multiply the two powers",
              _m(f"(1+x)^{{{N}}}(1+x)^3 = (1+x)^{{{N + 3}}}"),
              _m(f"\\text{{coefficient of }} x^r = {_C(N + 3, 'r')}")),
        _step(5, "Compare with ${}^{m}C_{r}$",
              _m(f"m = \\mathbf{{{m}}}")),
    )
    return dict(
        question=f"If for $3 \\le r \\le {N}$, "
                 f"$\\left({_C(N, f'{N}-r')}\\right) + 3\\left({_C(N, f'{N + 1}-r')}\\right) + "
                 f"3\\left({_C(N, f'{N + 2}-r')}\\right) + \\left({_C(N, f'{N + 3}-r')}\\right) "
                 f"= {_C('m', 'r')}$, then $m$ equals:",
        options=options, answer=answer,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="pascal", N=N),
    )


# ----------------------------------------------------------------------------
# 8. Coefficients of x^(M-1) and x^M in (1+x)^N + x(1+x)^(N-1) + ... + x^N
# ----------------------------------------------------------------------------

def bin_geometric_sum():
    M = random.randint(10, 60)
    N = 2 * M
    correct = (N + 2, M)
    cands = [(N + 2, M + 1), (N + 1, M), (N, M + 1), (N + 1, M - 1),
             (N + 2, M - 1), (N, M), (N + 1, M + 2)]
    good = []
    seen = {math.comb(*correct)}
    for c in cands:
        v = math.comb(*c)
        if v not in seen:
            seen.add(v)
            good.append(c)
    options, answer = _mcq(correct, good, fmt=lambda t: _C(*t))

    hints = [
        f"The terms $(1+x)^{{{N}}},\\ x(1+x)^{{{N - 1}}},\\ x^2(1+x)^{{{N - 2}}},\\ldots$ "
        f"form a geometric progression. Find its common ratio.",
        f"The common ratio is $\\dfrac{{x}}{{1+x}}$ and there are ${N + 1}$ terms. "
        f"Use $S = a\\,\\dfrac{{1-r^{{{N + 1}}}}}{{1-r}}$.",
        f"The sum simplifies to $(1+x)^{{{N + 1}}} - x^{{{N + 1}}}$. "
        f"Now read off the coefficients of $x^{{{M - 1}}}$ and $x^{{{M}}}$.",
        f"The coefficients are ${_C(N + 1, M - 1)}$ and ${_C(N + 1, M)}$ "
        f"($x^{{{N + 1}}}$ does not affect them). Add them using Pascal's rule "
        f"${_C('n', 'r-1')} + {_C('n', 'r')} = {_C('n+1', 'r')}$.",
    ]
    solution = _join(
        _step(1, "Recognise a geometric progression",
              _m(f"\\text{{first term }} a = (1+x)^{{{N}}}, \\quad "
                 f"\\text{{common ratio }} r = \\dfrac{{x}}{{1+x}}, \\quad {N + 1} \\text{{ terms}}")),
        _step(2, "Use the sum formula",
              _m(f"S = (1+x)^{{{N}}}\\cdot\\dfrac{{1 - \\left(\\frac{{x}}{{1+x}}\\right)^{{{N + 1}}}}}"
                 f"{{1 - \\frac{{x}}{{1+x}}}}"),
              _m(f"S = (1+x)^{{{N}}}\\cdot\\dfrac{{(1+x)^{{{N + 1}}} - x^{{{N + 1}}}}}{{(1+x)^{{{N + 1}}}}}"
                 f"\\cdot (1+x)"),
              _m(f"S = (1+x)^{{{N + 1}}} - x^{{{N + 1}}}")),
        _step(3, f"Coefficients of $x^{{{M - 1}}}$ and $x^{{{M}}}$",
              _m(f"x^{{{M - 1}}}: \\ {_C(N + 1, M - 1)}"),
              _m(f"x^{{{M}}}: \\ {_C(N + 1, M)}"),
              _red(f"$x^{{{N + 1}}}$ is a much higher power, so it does not change these")),
        _step(4, "Add using Pascal's rule",
              _m(f"{_C(N + 1, M - 1)} + {_C(N + 1, M)} = \\mathbf{{{_C(N + 2, M)}}}")),
    )
    return dict(
        question=f"The sum of the coefficients of $x^{{{M - 1}}}$ and $x^{{{M}}}$ in "
                 f"$(1+x)^{{{N}}} + x(1+x)^{{{N - 1}}} + x^2(1+x)^{{{N - 2}}} + \\cdots + x^{{{N}}}$ is:",
        options=options, answer=answer,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="geometric", N=N),
    )


# ----------------------------------------------------------------------------
# 9. Product of (1/C(N,r) + 1/C(N,r+1))             (typed answer)
# ----------------------------------------------------------------------------

def bin_product_alpha():
    N = random.randint(7, 20)
    ans = 2 * (N + 1)                                # 2N * alpha, with alpha = (N+1)/N
    last = N - 3

    hints = [
        f"Add the two fractions in one bracket: "
        f"$\\dfrac{{1}}{{{_C(N, 'r')}}} + \\dfrac{{1}}{{{_C(N, 'r+1')}}}$. "
        f"Write each ${_C(N, 'r')}$ using factorials.",
        f"$\\dfrac{{1}}{{{_C(N, 'r')}}} = \\dfrac{{r!\\,({N}-r)!}}{{{N}!}}$ and "
        f"$\\dfrac{{1}}{{{_C(N, 'r+1')}}} = \\dfrac{{(r+1)!\\,({N}-r-1)!}}{{{N}!}}$. "
        f"Take $r!\\,({N}-r-1)!$ common.",
        f"The bracket becomes $\\dfrac{{r!\\,({N - 1}-r)!}}{{{N}!}}\\,\\big[({N}-r) + (r+1)\\big] = "
        f"\\dfrac{{{N + 1}\\; r!\\,({N - 1}-r)!}}{{{N}!}}$. "
        f"Now compare with ${_C(N - 1, 'r')} = \\dfrac{{{N - 1}!}}{{r!\\,({N - 1}-r)!}}$.",
        f"Each bracket equals $\\dfrac{{{N + 1}}}{{{N}\\,{_C(N - 1, 'r')}}}$. "
        f"Multiply all ${N - 2}$ brackets and compare with $\\dfrac{{\\alpha^{{{N - 2}}}}}"
        f"{{{_C(N - 1, 0)}\\cdots{_C(N - 1, last)}}}$ to get $\\alpha$.",
    ]
    solution = _join(
        _step(1, "Add the two fractions in one bracket",
              _m(f"\\dfrac{{1}}{{{_C(N, 'r')}}} + \\dfrac{{1}}{{{_C(N, 'r+1')}}} = "
                 f"\\dfrac{{r!\\,({N}-r)! + (r+1)!\\,({N}-r-1)!}}{{{N}!}}")),
        _step(2, "Take $r!\\,(" + str(N) + "-r-1)!$ common",
              _m(f"= \\dfrac{{r!\\,({N}-r-1)!\\,\\big[({N}-r) + (r+1)\\big]}}{{{N}!}}"),
              _m(f"= \\dfrac{{{N + 1}\\; r!\\,({N - 1}-r)!}}{{{N}!}}")),
        _step(3, f"Connect with ${_C(N - 1, 'r')}$",
              _m(f"{_C(N - 1, 'r')} = \\dfrac{{{N - 1}!}}{{r!\\,({N - 1}-r)!}} "
                 f"\\Rightarrow \\dfrac{{r!\\,({N - 1}-r)!}}{{{N}!}} = \\dfrac{{1}}{{{N}\\,{_C(N - 1, 'r')}}}"),
              _m(f"\\text{{each bracket}} = \\dfrac{{{N + 1}}}{{{N}}}\\cdot\\dfrac{{1}}{{{_C(N - 1, 'r')}}}")),
        _step(4, f"Multiply all {N - 2} brackets ($r = 0$ to ${last}$)",
              _m(f"\\text{{Product}} = \\left(\\dfrac{{{N + 1}}}{{{N}}}\\right)^{{{N - 2}}}"
                 f"\\dfrac{{1}}{{{_C(N - 1, 0)}\\,{_C(N - 1, 1)}\\cdots {_C(N - 1, last)}}}")),
        _step(5, "Compare with the given form",
              _m(f"\\alpha = \\dfrac{{{N + 1}}}{{{N}}}"),
              _m(f"{2 * N}\\alpha = {2 * N} \\times \\dfrac{{{N + 1}}}{{{N}}} = \\mathbf{{{ans}}}")),
    )
    return dict(
        question=f"If $\\left(\\dfrac{{1}}{{{_C(N, 0)}}} + \\dfrac{{1}}{{{_C(N, 1)}}}\\right)"
                 f"\\left(\\dfrac{{1}}{{{_C(N, 1)}}} + \\dfrac{{1}}{{{_C(N, 2)}}}\\right)\\cdots"
                 f"\\left(\\dfrac{{1}}{{{_C(N, last)}}} + \\dfrac{{1}}{{{_C(N, N - 2)}}}\\right)"
                 f" = \\dfrac{{\\alpha^{{{N - 2}}}}}{{{_C(N - 1, 0)}\\,{_C(N - 1, 1)}\\cdots{_C(N - 1, last)}}}$, "
                 f"then ${2 * N}\\alpha$ is equal to:",
        answer=ans,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="product", N=N),
    )


# ----------------------------------------------------------------------------
# 10. (a x^2 + b x + c)(1 - p x)^N with given coefficients   (typed answer)
# ----------------------------------------------------------------------------

def bin_linear_system():
    while True:
        N = random.randint(8, 16)
        p = random.choice([1, 2, 3])
        e1 = Fraction(-p * N)
        e2 = Fraction(math.comb(N, 2) * p ** 2)
        e3 = Fraction(-math.comb(N, 3) * p ** 3)
        D = e2 - e1 * e1
        if D == 0:
            continue
        A = (-e2 * e2 + e1 * e3) / D                # a = A c
        B = (-e3 + e1 * e2) / D                     # b = B c
        c = math.lcm(A.denominator, B.denominator)
        a, b = A * c, B * c
        V = b + c * e1
        if V == 0 or max(abs(a), abs(b), abs(c), abs(V)) > 5000:
            continue
        break
    a, b, V = int(a), int(b), int(V)
    ans = a + b + c
    E1, E2, E3 = int(e1), int(e2), int(e3)
    px = "x" if p == 1 else f"{p}x"

    hints = [
        f"Expand $(1 - {px})^{{{N}}}$ for its first four terms: "
        f"$1 + {_C(N, 1)}(-{px}) + {_C(N, 2)}(-{px})^2 + {_C(N, 3)}(-{px})^3 + \\cdots$.",
        f"The expansion starts $1 {E1:+d}x {E2:+d}x^2 {E3:+d}x^3 + \\cdots$. "
        f"Multiply by $(ax^2 + bx + c)$ and collect the terms in $x$, $x^2$ and $x^3$.",
        f"Coefficient of $x$: $b + ({E1})c = {V}$. "
        f"Coefficient of $x^2$: $a + ({E1})b + ({E2})c = 0$. "
        f"Coefficient of $x^3$: $({E1})a + ({E2})b + ({E3})c = 0$.",
        f"Use the last two equations to write $a$ and $b$ in terms of $c$: "
        f"$a = {_frac_tex(A)}\\,c$ and $b = {_frac_tex(B)}\\,c$. "
        f"Put these in the first equation to find $c$.",
    ]
    solution = _join(
        _step(1, f"Expand $(1 - {px})^{{{N}}}$ up to $x^3$",
              _m(f"(1 - {px})^{{{N}}} = 1 + ({E1})x + ({E2})x^2 + ({E3})x^3 + \\cdots"),
              _red(f"coefficient of $x^j$ is ${_C(N, 'j')}(-{p})^j$")),
        _step(2, "Multiply by $(ax^2 + bx + c)$ and collect terms",
              _m(f"x: \\quad b + ({E1})c = {V} \\quad \\cdots (1)"),
              _m(f"x^2: \\quad a + ({E1})b + ({E2})c = 0 \\quad \\cdots (2)"),
              _m(f"x^3: \\quad ({E1})a + ({E2})b + ({E3})c = 0 \\quad \\cdots (3)")),
        _step(3, "Solve (2) and (3) for $a$ and $b$ in terms of $c$",
              _m(f"a = {_frac_tex(A)}\\,c, \\qquad b = {_frac_tex(B)}\\,c")),
        _step(4, "Put $b$ in equation (1)",
              _m(f"{_frac_tex(B)}\\,c + ({E1})c = {V}"),
              _m(f"{_frac_tex(B + e1)}\\,c = {V} \\Rightarrow c = \\mathbf{{{c}}}")),
        _step(5, "Find $a$ and $b$",
              _m(f"a = {_frac_tex(A)} \\times {c} = {a}"),
              _m(f"b = {_frac_tex(B)} \\times {c} = {b}")),
        _step(6, "Add them",
              _m(f"a + b + c = {a} + ({b}) + {c} = \\mathbf{{{ans}}}")),
    )
    return dict(
        question=f"If the coefficient of $x$ in the expansion of $(ax^2 + bx + c)(1 - {px})^{{{N}}}$ "
                 f"is ${V}$ and the coefficients of $x^2$ and $x^3$ are both zero, "
                 f"then $a + b + c$ is equal to:",
        answer=ans,
        hints=hints, hint=hints[0], solution=solution,
        meta=dict(kind="linear", N=N, p=p, V=V),
    )


BIN_TYPES = [
    bin_coeff_xk, bin_term_indep, bin_middle_equal, bin_ap_condition,
    bin_series_coeff, bin_sum_over_r_plus_1, bin_pascal_m,
    bin_geometric_sum, bin_product_alpha, bin_linear_system,
]
