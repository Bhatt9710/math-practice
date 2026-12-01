"""On-the-fly problem variation (names, percentages, and safe numeric values) in memory."""

from __future__ import annotations

import copy
import random
import re
from typing import Any, Dict

NAME_POOL = [
    "Tom",
    "Harry",
    "Maya",
    "Rohan",
    "Aria",
    "Liam",
    "Neha",
    "David",
    "Priya",
    "Noah",
]

# Matches standalone capitalized name words (e.g., "Tom", "Harry")
_NAME_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(n) for n in NAME_POOL) + r")\b"
)

# Matches percentages like "5%" or "12.5%"
_PCT_PATTERN = re.compile(r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)\s*%")

# Matches standalone integers not inside LaTeX commands (e.g. \frac, \binom, \text, x^2)
_STANDALONE_INT_PATTERN = re.compile(r"(?<![A-Za-z0-9_\\^])(\b\d+\b)(?![A-Za-z0-9_])")


def _pick_different_name(current_name: str) -> str:
    candidates = [n for n in NAME_POOL if n.lower() != current_name.lower()]
    return random.choice(candidates) if candidates else current_name


def _vary_percentage_str(pct_str: str) -> str:
    try:
        if "." in pct_str:
            val = float(pct_str)
            delta = random.choice([-2.5, -1.5, 1.5, 2.5, 3.0])
            new_val = max(0.5, round(val + delta, 2))
            if new_val == val:
                new_val = round(val + 2.0, 2)
            return f"{new_val:g}"
        val = int(pct_str)
        delta = random.choice([-3, -2, 2, 3, 4])
        new_val = max(1, val + delta)
        if new_val == val:
            new_val = val + 2
        return str(new_val)
    except Exception:
        return pct_str


def _vary_int_str(num_str: str) -> str:
    try:
        val = int(num_str)
        if val <= 1:
            return str(val + random.choice([1, 2, 3]))
        delta = random.choice([-2, -1, 1, 2, 3])
        new_val = max(2, val + delta)
        if new_val == val:
            new_val = val + 2
        return str(new_val)
    except Exception:
        return num_str


def _replace_names_in_text(text: str, name_map: Dict[str, str]) -> str:
    if not text or not name_map:
        return text

    def _sub_name(match: re.Match) -> str:
        orig = match.group(0)
        return name_map.get(orig, orig)

    return _NAME_PATTERN.sub(_sub_name, text)


def _replace_percentages_in_text(text: str, pct_map: Dict[str, str]) -> str:
    if not text or not pct_map:
        return text

    def _sub_pct(match: re.Match) -> str:
        orig_num = match.group(1)
        new_num = pct_map.get(orig_num, orig_num)
        return f"{new_num}%"

    return _PCT_PATTERN.sub(_sub_pct, text)


def _is_safe_numeric_variation(problem: Dict[str, Any]) -> bool:
    """
    Only auto-mutate raw numbers when the problem doesn't rely on complex symbolic
    equations/sequences/answers that would become mathematically inconsistent.
    """
    ans = str(problem.get("answer", "")).strip()
    q_text = str(problem.get("question", ""))
    if not ans or not re.fullmatch(r"-?\d+(?:\.\d+)?", ans):
        return False
    if any(tok in q_text for tok in ("=", "\\sum", "\\int", "^", "dots")):
        return False
    return True


def vary_problem(problem: Dict[str, Any], enabled: bool = True) -> Dict[str, Any]:
    """
    Return a varied copy of `problem` in memory without modifying the source dict.
    Swaps character names (e.g., Tom -> Harry), varies percentages (e.g., 5% -> 7%),
    and safely varies simple standalone numbers when appropriate.
    """
    varied = copy.deepcopy(problem)
    if not enabled or not isinstance(varied, dict):
        return varied

    q_text = str(varied.get("question", ""))
    sol_text = str(varied.get("solution", ""))
    ans_val = varied.get("answer")
    hints = varied.get("hints")
    options = varied.get("options")

    # 1. Build consistent name mapping across question, hints, options, answer, and solution
    found_names = sorted(set(_NAME_PATTERN.findall(q_text)))
    name_map: Dict[str, str] = {}
    used_targets = set()
    for n in found_names:
        replacement = _pick_different_name(n)
        while replacement in used_targets and len(used_targets) < len(NAME_POOL) - 1:
            replacement = _pick_different_name(n)
        used_targets.add(replacement)
        name_map[n] = replacement

    if name_map:
        q_text = _replace_names_in_text(q_text, name_map)
        sol_text = _replace_names_in_text(sol_text, name_map)
        if isinstance(ans_val, str):
            ans_val = _replace_names_in_text(ans_val, name_map)
        if isinstance(hints, list):
            hints = [_replace_names_in_text(str(h), name_map) for h in hints]
        if isinstance(options, list):
            options = [_replace_names_in_text(str(o), name_map) for o in options]

    # 2. Vary percentages (e.g. 5% -> 7%) in question text
    found_pcts = sorted(set(_PCT_PATTERN.findall(q_text)))
    pct_map: Dict[str, str] = {}
    for p in found_pcts:
        pct_map[p] = _vary_percentage_str(p)
    if pct_map:
        q_text = _replace_percentages_in_text(q_text, pct_map)

    # 3. Safely vary standalone numbers when safe & answer is a plain number
    if _is_safe_numeric_variation({"question": q_text, "answer": ans_val}):
        q_nums = _STANDALONE_INT_PATTERN.findall(q_text)
        if q_nums:
            target_num = random.choice(q_nums)
            new_num = _vary_int_str(target_num)
            if new_num != target_num:
                try:
                    if target_num in sol_text and not re.fullmatch(r"-?\d+", str(ans_val).strip()):
                        pass
                    elif (
                        re.fullmatch(r"-?\d+", str(ans_val).strip())
                        and sol_text.count(target_num) == 1
                        and q_text.count(target_num) == 1
                    ):
                        q_text = re.sub(
                            r"(?<![A-Za-z0-9_\\^])\b" + re.escape(target_num) + r"\b(?![A-Za-z0-9_])",
                            new_num,
                            q_text,
                            count=1,
                        )
                        if isinstance(hints, list):
                            hints = [
                                re.sub(
                                    r"(?<![A-Za-z0-9_\\^])\b" + re.escape(target_num) + r"\b(?![A-Za-z0-9_])",
                                    new_num,
                                    str(h),
                                )
                                for h in hints
                            ]
                        m_add = re.search(r"\b" + re.escape(new_num) + r"\b\s*\+\s*(\d+)", q_text)
                        m_mul = re.search(r"\b" + re.escape(new_num) + r"\b\s*\\times\s*(\d+)", q_text)
                        if m_add:
                            ans_val = str(int(new_num) + int(m_add.group(1)))
                        elif m_mul:
                            ans_val = str(int(new_num) * int(m_mul.group(1)))
                        else:
                            q_text = re.sub(
                                r"(?<![A-Za-z0-9_\\^])\b" + re.escape(new_num) + r"\b(?![A-Za-z0-9_])",
                                target_num,
                                q_text,
                                count=1,
                            )
                except Exception:
                    pass

    varied["question"] = q_text
    varied["solution"] = sol_text
    varied["answer"] = ans_val
    if hints is not None:
        varied["hints"] = hints
    if options is not None:
        varied["options"] = options
    return varied