"""Custom worksheet generator for 10 or 20 questions at class or topic level."""

from __future__ import annotations

import copy
import random
from typing import Any, Callable, Dict, List, Optional

from curriculum_manager import collect_subtopic_problems


def _sample_with_replacement_fallback(pool: List[Dict[str, Any]], count: int) -> List[Dict[str, Any]]:
    if not pool or count <= 0:
        return []
    if len(pool) >= count:
        return [copy.deepcopy(x) for x in random.sample(pool, count)]
    chosen = [copy.deepcopy(x) for x in pool]
    while len(chosen) < count:
        chosen.append(copy.deepcopy(random.choice(pool)))
    random.shuffle(chosen)
    return chosen


def generate_class_worksheet(
    course_data: Dict[str, Any],
    question_count: int,
    selected_topic_ids: Optional[List[str]] = None,
    generator_lookup: Optional[Callable[[Optional[str]], Optional[Callable[[], Dict[str, Any]]]]] = None,
) -> List[Dict[str, Any]]:
    """
    Generate a worksheet of `question_count` (10 or 20) questions at the class level.

    Rules when `selected_topic_ids` is empty/None:
    - Pull questions randomly from all topics within that class.
    - If `question_count > num_topics`: ensure at least 1 question from every topic,
      then fill the remainder randomly from available questions across topics.
    - If `question_count < num_topics`: select 1 question each from `question_count`
      randomly chosen topics.
    - If `question_count == num_topics`: select 1 question each from every topic.
    """
    all_topics = course_data.get("topics", [])
    if not all_topics:
        return []

    selected_set = set(selected_topic_ids or [])
    if selected_set:
        target_topics = [t for t in all_topics if t.get("id") in selected_set]
        if not target_topics:
            target_topics = all_topics
    else:
        target_topics = all_topics

    topic_pools: List[TupleOrDict] = []
    combined_pool: List[Dict[str, Any]] = []

    for topic in target_topics:
        t_title = topic.get("title", "Topic")
        gen_fn = generator_lookup(topic.get("generator_key")) if generator_lookup else None
        t_pool: List[Dict[str, Any]] = []
        for sub in topic.get("subtopics", []):
            s_title = sub.get("title", "Subtopic")
            t_pool.extend(
                collect_subtopic_problems(
                    sub,
                    topic_title=t_title,
                    subtopic_title=s_title,
                    generator_key=topic.get("generator_key"),
                    generator_fn=gen_fn,
                    extra_generated=2 if callable(gen_fn) else 0,
                )
            )
        if not t_pool:
            t_pool.append({
                "question": f"Practice question for {t_title}: Simplify $2x + 3x$.",
                "answer": "5x",
                "solution": "$2x + 3x = 5x$.",
                "_topic_title": t_title,
                "_subtopic_title": "General",
            })
        topic_pools.append(t_pool)
        combined_pool.extend(t_pool)

    num_topics = len(topic_pools)
    selected: List[Dict[str, Any]] = []

    if not selected_set:
        if question_count > num_topics:
            # Guarantee at least 1 question from every topic
            for pool in topic_pools:
                selected.append(copy.deepcopy(random.choice(pool)))
            needed = question_count - len(selected)
            selected.extend(_sample_with_replacement_fallback(combined_pool, needed))
            random.shuffle(selected)
        elif question_count < num_topics:
            # Select 1 question each from `question_count` randomly chosen topics
            chosen_pools = random.sample(topic_pools, question_count)
            for pool in chosen_pools:
                selected.append(copy.deepcopy(random.choice(pool)))
        else:
            for pool in topic_pools:
                selected.append(copy.deepcopy(random.choice(pool)))
            random.shuffle(selected)
    else:
        # Specific topics selected: ensure coverage across selected topics, then fill to `question_count`
        for pool in topic_pools:
            if len(selected) < question_count:
                selected.append(copy.deepcopy(random.choice(pool)))
        if len(selected) < question_count:
            selected.extend(_sample_with_replacement_fallback(combined_pool, question_count - len(selected)))
        random.shuffle(selected)

    return selected[:question_count]


def generate_topic_worksheet(
    topic_data: Dict[str, Any],
    question_count: int,
    selected_subtopic_ids: Optional[List[str]] = None,
    generator_fn: Optional[Callable[[], Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    Generate a worksheet of `question_count` (10 or 20) questions for a specific topic.
    If no sub-parts are selected, questions are drawn randomly from all parts of that topic.
    """
    all_subs = topic_data.get("subtopics", [])
    t_title = topic_data.get("title", "Topic")
    selected_set = set(selected_subtopic_ids or [])

    if selected_set:
        target_subs = [s for s in all_subs if s.get("id") in selected_set]
        if not target_subs:
            target_subs = all_subs
    else:
        target_subs = all_subs

    pool: List[Dict[str, Any]] = []
    for sub in target_subs:
        s_title = sub.get("title", "Subtopic")
        pool.extend(
            collect_subtopic_problems(
                sub,
                topic_title=t_title,
                subtopic_title=s_title,
                generator_key=topic_data.get("generator_key"),
                generator_fn=generator_fn,
                extra_generated=3 if callable(generator_fn) else 0,
            )
        )

    if not pool:
        pool.append({
            "question": f"Practice question for {t_title}: Evaluate $5 + 5$.",
            "answer": "10",
            "solution": "$5 + 5 = 10$.",
            "_topic_title": t_title,
            "_subtopic_title": "General",
        })

    return _sample_with_replacement_fallback(pool, question_count)


def format_worksheet_text(
    title: str,
    subtitle: str,
    questions: List[Dict[str, Any]],
    include_answer_key: bool = True,
) -> str:
    """Format questions with sequential numbering (1, 2, 3...) for download."""
    lines = [
        title,
        "=" * len(title),
        subtitle,
        f"Total Questions: {len(questions)}",
        "",
    ]

    for idx, q in enumerate(questions, start=1):
        meta_parts = [p for p in [q.get("_topic_title"), q.get("_subtopic_title")] if p]
        meta_str = f" [{' - '.join(meta_parts)}]" if meta_parts else ""
        q_text = str(q.get("question", "")).replace("$", "")
        lines.append(f"{idx}. {q_text}{meta_str}")
        if q.get("options"):
            for opt_idx, opt in enumerate(q["options"]):
                letter = chr(ord("A") + opt_idx)
                lines.append(f"   ({letter}) {str(opt).replace('$', '')}")
        lines.append("")

    if include_answer_key and questions:
        lines.extend(["", "Answer Key", "----------"])
        for idx, q in enumerate(questions, start=1):
            ans = str(q.get("answer", "")).replace("$", "")
            lines.append(f"{idx}. {ans}")

    return "\n".join(lines).strip() + "\n"


def format_worksheet_markdown(
    title: str,
    subtitle: str,
    questions: List[Dict[str, Any]],
    include_answer_key: bool = True,
) -> str:
    """Format questions as Markdown with sequential numbering for download."""
    lines = [
        f"# {title}",
        f"**{subtitle}** | Total Questions: **{len(questions)}**",
        "",
    ]
    for idx, q in enumerate(questions, start=1):
        meta_parts = [p for p in [q.get("_topic_title"), q.get("_subtopic_title")] if p]
        badge = f" *({' · '.join(meta_parts)})*" if meta_parts else ""
        lines.append(f"{idx}. {q.get('question', '')}{badge}")
        if q.get("options"):
            for opt_idx, opt in enumerate(q["options"]):
                letter = chr(ord("A") + opt_idx)
                lines.append(f"   - ({letter}) {opt}")
        lines.append("")

    if include_answer_key and questions:
        lines.extend(["---", "## Answer Key", ""])
        for idx, q in enumerate(questions, start=1):
            lines.append(f"{idx}. **{q.get('answer', '')}**")

    return "\n".join(lines).strip() + "\n"
