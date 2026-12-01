"""Reads the student's typed answer and checks it with SymPy."""
import re

from sympy import nan, nsimplify, oo, simplify, symbols, zoo
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

n = symbols("n")
TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
ALLOWED = re.compile(r"^[0-9n+\-*/^().\s]+$")   # only safe characters


def parse_answer(text):
    """Turn the student's typed text into a SymPy expression (or None)."""
    if text is None:
        return None
    text = str(text).strip().replace("−", "-")
    if not text or not ALLOWED.match(text):
        return None
    try:
        expr = nsimplify(
            parse_expr(text, local_dict={"n": n}, transformations=TRANSFORMS),
            rational=True,
        )
    except Exception:
        return None
    if expr.has(zoo, nan, oo):      # e.g. 1/0
        return None
    return expr


def _parse_correct(correct):
    """Normalize the expected answer into a SymPy expression (or None)."""
    if correct is None:
        return None
    if hasattr(correct, "free_symbols"):
        return correct
    text = str(correct).strip().replace("−", "-")
    if not text:
        return None
    try:
        expr = nsimplify(
            parse_expr(text, local_dict={"n": n}, transformations=TRANSFORMS),
            rational=True,
        )
        if expr.has(zoo, nan, oo):
            return None
        return expr
    except Exception:
        return text.lower()


def is_correct(student_text, correct):
    student = parse_answer(student_text)
    if student is None:
        return None            # could not read the answer

    target = _parse_correct(correct)
    if target is None:
        return False

    if isinstance(target, str):
        return str(student).strip().lower() == target

    try:
        diff = simplify(student - target)
        if diff == 0:
            return True
        if not diff.free_symbols:
            return bool(abs(complex(diff.evalf())) < 1e-9)
        return False
    except Exception:
        return str(student).strip().lower() == str(target).strip().lower()
