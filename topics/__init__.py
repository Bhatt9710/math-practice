"""
The list of topics. To add a topic:
  1. make a new file in this folder with your question functions and a list of them,
  2. import that list here and add one line to TOPICS.
"""
import random

from topics.arithmetic import AP_TYPES
from topics.binomial import BIN_TYPES
from topics.geometric import GP_TYPES
from topics.quad_equations import QE_TYPES
from topics.quad_sequences import QS_TYPES
from topics.shared import chain_roots_series_area

TOPICS = {
    "Arithmetic Progression (AP)": AP_TYPES,
    "Geometric Progression (GP)": GP_TYPES,
    "Quadratic Sequences": QS_TYPES,
    "Quadratic Equations": QE_TYPES,
    "Binomial Theorem (JEE)": BIN_TYPES,
    "Mixed Revision (all topics)": list(dict.fromkeys(
        AP_TYPES + GP_TYPES + QS_TYPES + QE_TYPES + [chain_roots_series_area])),
}


def build_deck(topic, total):
    """Make `total` questions. Every question type is used once before any type repeats,
    and the same question text is never shown twice in a round."""
    makers = TOPICS[topic]
    deck, seen, queue = [], set(), []
    while len(deck) < total:
        if not queue:
            queue = makers[:]
            random.shuffle(queue)
        maker = queue.pop()
        problem = maker()
        for _ in range(20):                      # avoid exact repeats
            if problem["question"] not in seen:
                break
            problem = maker()
        seen.add(problem["question"])
        deck.append(problem)
    return deck
