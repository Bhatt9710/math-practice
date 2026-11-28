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
    text = text.strip().replace("−", "-")
    if not text or not ALLOWED.match(text):
        return None
    try:
        expr = nsimplify(parse_expr(text, local_dict={"n": n}, transformations=TRANSFORMS),
                         rational=True)
    except Exception:
        return None
    if expr.has(zoo, nan, oo):      # e.g. 1/0
        return None
    return expr



def is_correct(student_text, correct):
    student = parse_answer(student_text)
    if student is None:
        return None            # could not read the answer
    return simplify(student - correct) == 0
