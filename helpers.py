"""Small tools shared by all topics."""
import random

from sympy import latex, symbols

n = symbols("n")
x = symbols("x")


def th(k):
    """21 -> $21$st, 22 -> $22$nd, 13 -> $13$th"""
    if 10 <= k % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
    return f"${k}$" + suffix



def fmt_list(values):
    return ", ".join(latex(v) for v in values)



def nonzero(lo, hi):
    return random.choice([v for v in range(lo, hi + 1) if v != 0])



def is_ap(seq):
    return all(seq[i + 1] - seq[i] == seq[1] - seq[0] for i in range(len(seq) - 1))



def is_gp(seq):
    return all(v != 0 for v in seq) and all(
        seq[i + 1] / seq[i] == seq[1] / seq[0] for i in range(len(seq) - 1))
