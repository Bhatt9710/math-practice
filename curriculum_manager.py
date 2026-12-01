_NAME_POOL = [
    "Aarav", "Ananya", "Rohan", "Meera", "Kabir", "Diya", "Vihaan", "Sara",
    "Arjun", "Kavya", "Dev", "Neha", "Ishaan", "Tara", "Siddharth", "Riya",
]
_COMMON_NAMES = [
    "Alice", "Bob", "Charlie", "David", "John", "Mary", "Rahul", "Priya", "Sam", "Alex",
]


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return str(round(val, 4)).rstrip("0").rstrip(".")


def vary_problem_item(problem: Dict[str, Any], rng: Optional[random.Random] = None) -> Dict[str, Any]:
    """Return a problem either as-is or with varied numbers/bases/names and matching answer."""
    r = rng or random.Random()
    p = copy.deepcopy(problem)
    if p.get("options"):
        return p

    q = str(p.get("question", ""))
    ans_raw = str(p.get("answer", "")).strip()

    # 1. Binomial coefficient of x^r in (a + bx)^n
    m_binom_coeff = re.search(
        r"coefficient of\s+x\^(\d+)\s+in\s+\((\d+)\s*\+\s*(\d*)x\)\^(\d+)", q
    )
    if m_binom_coeff:
        a_val = r.randint(1, 4)
        b_str = m_binom_coeff.group(3)
        b_val = r.randint(1, 4) if b_str != "" else 1
        n_val = r.randint(5, 9)
        r_val = r.randint(1, n_val - 1)
        coeff = math.comb(n_val, r_val) * (a_val ** (n_val - r_val)) * (b_val ** r_val)
        b_disp = "" if (b_val == 1 and b_str == "") else (str(b_val) if b_val != 1 else "")
        return {
            **p,
            "question": f"Find the coefficient of $x^{r_val}$ in $({a_val} + {b_disp}x)^{n_val}$.",
            "answer": str(coeff),
            "hints": [
                f"Use $\\binom{{n}}{{r}} a^{{n-r}} b^r x^r$ with $a={a_val}$, $b={b_val}$, $n={n_val}$, and $r={r_val}$."
            ],
            "solution": f"$\\binom{{{n_val}}}{{{r_val}}} \\cdot {a_val}^{{{n_val - r_val}}} \\cdot {b_val}^{{{r_val}}} = {coeff}$.",
        }

    # 2. Sum of all binomial coefficients in (a + bx)^n
    m_binom_sum = re.search(
        r"sum of all binomial coefficients in the expansion of\s+\((\d+)\s*\+\s*(\d+)x\)\^(\d+)", q
    )
    if m_binom_sum:
        a_val = r.randint(1, 4)
        b_val = r.randint(1, 4)
        n_val = r.randint(3, 6)
        base_sum = a_val + b_val
        val = base_sum ** n_val
        return {
            **p,
            "question": f"Find the sum of all binomial coefficients in the expansion of $({a_val} + {b_val}x)^{n_val}$.",
            "answer": str(val),
            "hints": [f"Set $x = 1$ in $({a_val} + {b_val}x)^{n_val}$."],
            "solution": f"$({a_val} + {b_val}(1))^{n_val} = {base_sum}^{n_val} = {val}$.",
        }

    # 3. Sum to infinity of a GP
    if "sum to infinity of the GP" in q:
        a_val = r.choice([6, 8, 10, 12, 15, 18, 20, 24])
        r_val = r.choice([0.5, 0.25, -0.5])
        t1 = float(a_val)
        t2 = t1 * r_val
        t3 = t2 * r_val
        t4 = t3 * r_val
        s_inf = _fmt_num(t1 / (1.0 - r_val))
        return {
            **p,
            "question": f"Find the sum to infinity of the GP: ${_fmt_num(t1)}, {_fmt_num(t2)}, {_fmt_num(t3)}, {_fmt_num(t4)}, \\dots$",
            "answer": s_inf,
            "hints": [f"Here $a = {_fmt_num(t1)}$ and $r = {_fmt_num(r_val)}$. Use $S_\\infty = \\frac{{a}}{{1 - r}}$."],
            "solution": f"$S_\\infty = \\frac{{{_fmt_num(t1)}}}{{1 - ({_fmt_num(r_val)})}} = {s_inf}$.",
        }

    # 4. nth term of a GP
    if re.search(r"(\d+)(?:st|nd|rd|th) term of the GP", q):
        k_val = r.randint(4, 7)
        a_val = r.choice([2, 3, 4, 5])
        r_val = r.choice([2, 3])
        terms = [a_val * (r_val ** i) for i in range(4)]
        nth_val = a_val * (r_val ** (k_val - 1))
        suf = (
            "st" if k_val % 10 == 1 and k_val != 11
            else "nd" if k_val % 10 == 2 and k_val != 12
            else "rd" if k_val % 10 == 3 and k_val != 13
            else "th"
        )
        return {
            **p,
            "question": f"Find the {k_val}{suf} term of the GP: ${', '.join(str(x) for x in terms)}, \\dots$",
            "answer": str(nth_val),
            "hints": [f"Use $a_n = a \\cdot r^{{n-1}}$ with $a = {a_val}$, $r = {r_val}$, and $n = {k_val}$."],
            "solution": f"$a_{{{k_val}}} = {a_val} \\cdot {r_val}^{{{k_val - 1}}} = {nth_val}$.",
        }

    # 5. Swap common names if any appear in the problem
    new_name = r.choice(_NAME_POOL)
    replaced = False
    for cname in _COMMON_NAMES:
        if re.search(rf"\b{cname}\b", q):
            q = re.sub(rf"\b{cname}\b", new_name, q)
            replaced = True
    if replaced:
        p["question"] = q
        if isinstance(p.get("solution"), str):
            for cname in _COMMON_NAMES:
                p["solution"] = re.sub(rf"\b{cname}\b", new_name, p["solution"])
        if isinstance(p.get("hints"), list):
            p["hints"] = [
                re.sub(rf"\b{r'\b|\b'.join(_COMMON_NAMES)}\b", new_name, h) if isinstance(h, str) else h
                for h in p["hints"]
            ]
        return p

    # 6. Clean integer arithmetic fallback when no LaTeX is present
    if "\\" not in q and re.fullmatch(r"-?\d+", ans_raw):
        base_ans = int(ans_raw)
        if re.findall(r"(?<![A-Za-z0-9_])-?\d+(?![A-Za-z0-9_])", q):
            delta = r.choice([-2, -1, 1, 2])
            new_q = re.sub(
                r"(?<![A-Za-z0-9_])-?\d+(?![A-Za-z0-9_])",
                lambda m: str(int(m.group(0)) + delta),
                q,
            )
            if new_q != q:
                new_ans = base_ans + delta
                p["question"] = new_q
                p["answer"] = str(new_ans)
                p["solution"] = f"Updated calculation gives answer {new_ans}."
                return p

    return p


def build_next_problem(
    subtopic: Dict[str, Any],
    topic_title: str = "Topic",
    subtopic_title: str = "Subtopic",
    generator_fn: Optional[Any] = None,
    vary_problems: bool = True,
) -> Dict[str, Any]:
    """Return a continuous stream problem: stored problem as-is or varied by numbers/bases/names."""
    rng = random.Random()
    stored = subtopic.get("problems", [])

    if callable(generator_fn):
        gen_p = _call_generator_varied(generator_fn)
        if isinstance(gen_p, dict) and "question" in gen_p:
            gen_p["_topic_title"] = topic_title
            gen_p["_subtopic_title"] = subtopic_title
            return gen_p

    if stored:
        base = rng.choice(stored)
        chosen = vary_problem_item(base, rng) if (vary_problems and rng.random() < 0.75) else copy.deepcopy(base)
        chosen["_topic_title"] = topic_title
        chosen["_subtopic_title"] = subtopic_title
        return chosen

    return {
        "question": "Calculate $12 + 8$.",
        "answer": "20",
        "hints": ["Add $12$ and $8$."],
        "solution": "$12 + 8 = 20$.",
        "_topic_title": topic_title,
        "_subtopic_title": subtopic_title,
    }
