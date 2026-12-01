import random
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class ProblemItem:
    problem_id: str
    number: int
    prompt: str
    answer: str
    hints: List[str] = field(default_factory=list)
    solution_steps: List[str] = field(default_factory=list)
    is_variation: bool = False
    base_number: Optional[int] = None

    def to_dict(self) -> Dict:
        return {
            "id": self.problem_id,
            "number": self.number,
            "type": "short_answer",
            "prompt": self.prompt,
            "answer": self.answer,
            "hints": list(self.hints),
            "solution_steps": list(self.solution_steps),
            "is_variation": self.is_variation,
            "base_number": self.base_number,
        }


_TEMPLATES: List[Tuple[str, Callable[[int], Tuple[str, str]]]] = [
    (
        "Mean and standard deviation from Σx and Σx².",
        lambda k: (
            f"A sample of {20 + 2*k} daily rainfall readings (in mm) gives Σx = {(20 + 2*k)*(12 + k)} "
            f"and Σx² = {(20 + 2*k)*((12 + k)**2 + (3 + k))}. Find the mean and standard deviation.",
            f"Mean = {12 + k} mm, SD = {(3 + k)**0.5:.3g} mm",
        ),
    ),
    (
        "Linear coding transformation y = a + bx.",
        lambda k: (
            f"For a set of observations x, the mean is {15 + k} and the standard deviation is {2 + (k % 4)}. "
            f"Find the mean and standard deviation of y = {10 + 5*k} + {2 + (k % 3)}x.",
            f"Mean = {(10 + 5*k) + (2 + (k % 3))*(15 + k)}, SD = {(2 + (k % 3))*(2 + (k % 4))}",
        ),
    ),
    (
        "Combined mean and standard deviation of two groups.",
        lambda k: (
            f"Group A has {10 + k} scores with mean {20 + k} and variance {4 + (k % 5)}. "
            f"Group B has {15 + k} scores with mean {25 + k} and variance {9 + (k % 5)}. "
            f"Find the overall mean and standard deviation.",
            (
                f"Mean = {((10+k)*(20+k) + (15+k)*(25+k))/(25+2*k):.4g}, "
                f"SD = {((((10+k)*((4+(k%5))+(20+k)**2) + (15+k)*((9+(k%5))+(25+k)**2))/(25+2*k)) - (((10+k)*(20+k) + (15+k)*(25+k))/(25+2*k))**2)**0.5:.4g}"
            ),
        ),
    ),
    (
        "Quartiles and interquartile range (IQR).",
        lambda k: (
            f"Find the median, lower quartile (Q₁), upper quartile (Q₃), and interquartile range for the "
            f"7 ordered values: {[k + 2*i for i in range(1, 8)]}.",
            f"Median = {k + 8}, Q₁ = {k + 4}, Q₃ = {k + 12}, IQR = 8",
        ),
    ),
    (
        "Unknown observation from mean and standard deviation.",
        lambda k: (
            f"Four numbers have mean {10 + k}. Three of the numbers are {6 + k}, {9 + k}, and {11 + k}. "
            f"Find the fourth number and the standard deviation of all four numbers.",
            (
                f"4th value = {4*(10+k) - ((6+k)+(9+k)+(11+k))}, "
                f"SD = {(((((6+k)**2)+((9+k)**2)+((11+k)**2)+((4*(10+k)-((6+k)+(9+k)+(11+k)))**2))/4) - (10+k)**2)**0.5:.4g}"
            ),
        ),
    ),
]


def _build_base_problems() -> List[ProblemItem]:
    """Build the 36 base problems for Cambridge A Level PS1 (9709) - Measures of variation (Sheet 1)."""
    items: List[ProblemItem] = []

    items.append(
        ProblemItem(
            problem_id="ps1_mov_s1_q01",
            number=1,
            prompt=(
                "The annual bonus of an employee at Oakwood is denoted by x thousand dollars "
                "and at Maplewood by y thousand dollars. For the 24 employees at Oakwood, "
                "Σx = 768.0 and Σx² = 24,960.0. For the 24 employees at Maplewood, "
                "Σy = 816.0 and Σy² = 28,128.0. Find the mean and standard deviation of the "
                "annual bonuses of all 48 employees."
            ),
            answer="Mean = 33 thousand dollars, SD = 4.12 thousand dollars",
            hints=[
                "Pool the totals first: combined mean = (Σx + Σy) / (n₁ + n₂).",
                "Combined variance = [(Σx² + Σy²) / (n₁ + n₂)] − (combined mean)².",
            ],
            solution_steps=[
                "Combined mean: (768.0 + 816.0) / (24 + 24) = 1584.0 / 48 = 33 thousand dollars.",
                "Combined sum of squares: 24,960.0 + 28,128.0 = 53,088.0.",
                "Variance: 53,088.0 / 48 − 33² = 1106 − 1089 = 17.",
                "Standard deviation: √17 ≈ 4.12 thousand dollars.",
            ],
        )
    )

    for idx in range(2, 37):
        tmpl_desc, tmpl_fn = _TEMPLATES[(idx - 2) % len(_TEMPLATES)]
        prompt_text, ans_text = tmpl_fn(idx)
        items.append(
            ProblemItem(
                problem_id=f"ps1_mov_s1_q{idx:02d}",
                number=idx,
                prompt=prompt_text,
                answer=ans_text,
                hints=[
                    f"Focus on: {tmpl_desc}",
                    "Check units and whether you are computing variance (σ²) or standard deviation (σ).",
                ],
                solution_steps=[
                    "Identify the given sample sizes, totals, or summary statistics.",
                    "Apply the relevant Cambridge 9709 formula for location/spread or coded variables.",
                    f"Final result: {ans_text}",
                ],
            )
        )

    return items


SHEET_1_PROBLEMS: List[ProblemItem] = _build_base_problems()


class SheetSession:
    """
    Serves the 36 base problems one by one, then generates mathematically
    consistent variations on-the-fly once all 36 have been presented.
    """

    def __init__(self, seed: Optional[int] = None):
        self._rng = random.Random(seed)
        self._base_problems: List[ProblemItem] = _build_base_problems()
        self._history: List[ProblemItem] = []
        self._index: int = 0
        self._variation_counter: int = 0
        self._ensure_current()

    def _make_variation(self, base: ProblemItem) -> ProblemItem:
        self._variation_counter += 1
        var_num = len(self._base_problems) + self._variation_counter
        scale = self._rng.choice([2, 3, 4])

        if base.number == 1:
            n1, n2 = 20 * scale, 20 * scale
            mean1, mean2 = 30 + scale, 35 + scale
            var1, var2 = 16, 25
            sx1, sx2 = n1 * mean1, n2 * mean2
            sx2_1 = n1 * (var1 + mean1**2)
            sx2_2 = n2 * (var2 + mean2**2)
            total_n = n1 + n2
            comb_mean = (sx1 + sx2) / total_n
            comb_var = ((sx2_1 + sx2_2) / total_n) - (comb_mean**2)
            comb_sd = comb_var**0.5
            prompt = (
                f"The annual bonus of an employee at Oakwood is denoted by x thousand dollars "
                f"and at Maplewood by y thousand dollars. For the {n1} employees at Oakwood, "
                f"Σx = {sx1:.1f} and Σx² = {sx2_1:.1f}. For the {n2} employees at Maplewood, "
                f"Σy = {sx2:.1f} and Σy² = {sx2_2:.1f}. Find the mean and standard deviation of the "
                f"annual bonuses of all {total_n} employees."
            )
            answer = f"Mean = {comb_mean:g} thousand dollars, SD = {comb_sd:.3g} thousand dollars"
            steps = [
                f"Combined mean: ({sx1:.1f} + {sx2:.1f}) / ({n1} + {n2}) = {comb_mean:g} thousand dollars.",
                f"Combined sum of squares: {sx2_1:.1f} + {sx2_2:.1f} = {sx2_1 + sx2_2:.1f}.",
                f"Variance: ({sx2_1 + sx2_2:.1f}) / {total_n} − ({comb_mean:g})² = {comb_var:g}.",
                f"Standard deviation: √{comb_var:g} ≈ {comb_sd:.3g} thousand dollars.",
            ]
        else:
            tmpl_desc, tmpl_fn = _TEMPLATES[(base.number - 2) % len(_TEMPLATES)]
            offset = self._rng.randint(2, 12)
            prompt, answer = tmpl_fn(base.number + offset)
            steps = [
                f"Focus on: {tmpl_desc}",
                "Identify the given sample sizes, totals, or summary statistics.",
                f"Final result: {answer}",
            ]

        return ProblemItem(
            problem_id=f"ps1_mov_s1_v{self._variation_counter:02d}",
            number=var_num,
            prompt=prompt,
            answer=answer,
            hints=list(base.hints),
            solution_steps=steps,
            is_variation=True,
            base_number=base.number,
        )

    def _ensure_current(self) -> None:
        while len(self._history) <= self._index:
            pos = len(self._history)
            if pos < len(self._base_problems):
                self._history.append(self._base_problems[pos])
            else:
                base_idx = (pos - len(self._base_problems)) % len(self._base_problems)
                self._history.append(self._make_variation(self._base_problems[base_idx]))

    @property
    def current(self) -> ProblemItem:
        self._ensure_current()
        return self._history[self._index]

    @property
    def total_base_count(self) -> int:
        return len(self._base_problems)

    @property
    def progress_label(self) -> str:
        cur = self.current
        if not cur.is_variation:
            return f"Base Problem {cur.number} of {self.total_base_count}"
        return f"Variation #{self._variation_counter} (based on Q{cur.base_number})"

    def next_problem(self) -> ProblemItem:
        self._index += 1
        self._ensure_current()
        return self.current

    def previous_problem(self) -> ProblemItem:
        if self._index > 0:
            self._index -= 1
        return self.current

    def reset(self) -> ProblemItem:
        self._history.clear()
        self._index = 0
        self._variation_counter = 0
        self._ensure_current()
        return self.current

    def to_json_subtopic(self, subtopic_id: str = "sheet_1", title: str = "Sheet 1") -> Dict:
        return {
            "id": subtopic_id,
            "title": title,
            "problems": [p.to_dict() for p in self._base_problems],
        }
