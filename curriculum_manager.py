"""Isolated curriculum data store and CRUD operations backed by JSON files."""

from __future__ import annotations

import copy
import json
import math
import os
import random
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
COURSES_DIR = os.path.join(DATA_DIR, "courses")
REGISTRY_PATH = os.path.join(DATA_DIR, "curriculum.json")
# Drop-in topics: any data/topics/<course_id>/*.json file is added to that course (no course file edits).
DROPIN_TOPICS_DIR = os.path.join(DATA_DIR, "topics")

_SHEET_SESSIONS: Dict[str, Any] = {}
# Cache external sheet problems keyed by resolved path -> (mtime, problems_list)
_EXTERNAL_PROBLEMS_CACHE: Dict[str, Tuple[float, List[Dict[str, Any]]]] = {}


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", (value or "").strip().lower()).strip("_")
    return cleaned or "item"


def _unique_id(base: str, existing_ids: List[str]) -> str:
    slug = _slugify(base)
    if slug not in existing_ids:
        return slug
    suffix = uuid.uuid4().hex[:6]
    return f"{slug}_{suffix}"


def _ensure_dirs() -> None:
    os.makedirs(COURSES_DIR, exist_ok=True)


def _resolve_problems_file(rel_path: str) -> Optional[str]:
    """Resolve a subtopic's problems_file path safely inside BASE_DIR / DATA_DIR."""
    clean = str(rel_path or "").strip().replace("\\", "/")
    if not clean:
        return None
    if os.path.isabs(clean):
        candidate = os.path.abspath(clean)
    else:
        candidate = os.path.abspath(os.path.join(BASE_DIR, clean))
        if not os.path.exists(candidate):
            alt = os.path.abspath(os.path.join(DATA_DIR, clean))
            if os.path.exists(alt):
                candidate = alt

    safe_root = os.path.abspath(BASE_DIR)
    try:
        if os.path.commonpath([safe_root, candidate]) != safe_root:
            return None
    except ValueError:
        return None
    return candidate


def _load_external_problems(rel_path: Any) -> List[Dict[str, Any]]:
    """Load problems from an external mini JSON file with mtime caching."""
    resolved = _resolve_problems_file(str(rel_path or ""))
    if not resolved or not os.path.isfile(resolved):
        return []

    try:
        mtime = os.path.getmtime(resolved)
    except OSError:
        return []

    cached = _EXTERNAL_PROBLEMS_CACHE.get(resolved)
    if cached is not None and cached[0] == mtime:
        return copy.deepcopy(cached[1])

    try:
        with open(resolved, "r", encoding="utf-8") as f:
            payload = json.load(f)
    except Exception:
        return []

    raw_list: List[Dict[str, Any]] = []
    if isinstance(payload, dict) and isinstance(payload.get("problems"), list):
        raw_list = [p for p in payload["problems"] if isinstance(p, dict)]
    elif isinstance(payload, list):
        raw_list = [p for p in payload if isinstance(p, dict)]

    _EXTERNAL_PROBLEMS_CACHE[resolved] = (mtime, raw_list)
    return copy.deepcopy(raw_list)


def get_subtopic_concept_content(subtopic_data: Optional[Dict[str, Any]]) -> str:
    """Return reading sheet markdown from subtopic_data or its external problems_file."""
    if not isinstance(subtopic_data, dict):
        return ""
    if isinstance(subtopic_data.get("content"), str) and subtopic_data["content"].strip():
        return subtopic_data["content"]
    problems_file = subtopic_data.get("problems_file")
    if problems_file:
        resolved = _resolve_problems_file(str(problems_file))
        if resolved and os.path.isfile(resolved):
            try:
                with open(resolved, "r", encoding="utf-8") as f:
                    payload = json.load(f)
                if isinstance(payload, dict) and isinstance(payload.get("content"), str):
                    return payload["content"]
            except Exception:
                pass
    return ""


def _get_subtopic_raw_problems(subtopic_data: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return problems for a subtopic from problems_file if present, else inline problems."""
    if not isinstance(subtopic_data, dict):
        return []
    problems_file = subtopic_data.get("problems_file")
    if problems_file:
        ext_probs = _load_external_problems(problems_file)
        if ext_probs:
            return ext_probs
    inline = subtopic_data.get("problems")
    return [p for p in inline if isinstance(p, dict)] if isinstance(inline, list) else []


def load_registry() -> Dict[str, Any]:
    """Load the central course index from data/curriculum.json."""
    _ensure_dirs()
    if not os.path.exists(REGISTRY_PATH):
        return {"courses": []}
    with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("courses"), list):
        return {"courses": []}
    return data


def save_registry(registry: Dict[str, Any]) -> None:
    """Persist the central course index to data/curriculum.json."""
    _ensure_dirs()
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2, ensure_ascii=False)


def list_courses() -> List[Dict[str, Any]]:
    """Return all registered courses in display order."""
    reg = load_registry()
    return list(reg.get("courses", []))


def course_file_path(course_entry: Dict[str, Any]) -> str:
    rel = course_entry.get("file") or f"courses/{course_entry['id']}.json"
    return os.path.join(DATA_DIR, rel)


def _load_dropin_topics(course_id: str, existing_ids: List[str]) -> List[Dict[str, Any]]:
    """Read extra topics from data/topics/<course_id>/*.json (one topic object per file)."""
    folder = os.path.join(DROPIN_TOPICS_DIR, course_id)
    found: List[Dict[str, Any]] = []
    if not os.path.isdir(folder):
        return found
    seen = set(existing_ids)
    for fname in sorted(os.listdir(folder)):
        if not fname.lower().endswith(".json"):
            continue
        try:
            with open(os.path.join(folder, fname), "r", encoding="utf-8") as f:
                payload = json.load(f)
        except Exception:
            continue
        for topic in (payload if isinstance(payload, list) else [payload]):
            if not isinstance(topic, dict) or not topic.get("id") or topic["id"] in seen:
                continue
            topic.setdefault("title", topic["id"])
            topic.setdefault("generator_key", None)
            topic.setdefault("subtopics", [])
            topic["_dropin"] = True      # marks it as file-based so it is never copied into the course file
            seen.add(topic["id"])
            found.append(topic)
    return found


def load_course(course_id: str) -> Optional[Dict[str, Any]]:
    """Load a single course's isolated JSON data."""
    for entry in list_courses():
        if entry.get("id") == course_id:
            path = course_file_path(entry)
            if not os.path.exists(path):
                return {
                    "id": entry["id"],
                    "name": entry.get("name", entry["id"]),
                    "category": entry.get("category", "General"),
                    "topics": _load_dropin_topics(entry["id"], []),
                }
            with open(path, "r", encoding="utf-8") as f:
                course_data = json.load(f)
            course_data.setdefault("id", entry["id"])
            course_data.setdefault("name", entry.get("name", entry["id"]))
            course_data.setdefault("category", entry.get("category", "General"))
            course_data.setdefault("topics", [])
            course_data["topics"].extend(
                _load_dropin_topics(entry["id"], [t.get("id") for t in course_data["topics"]])
            )
            return course_data
    return None


def save_course(course_data: Dict[str, Any]) -> None:
    """Save only the specified course's isolated JSON file."""
    cid = course_data["id"]
    for entry in list_courses():
        if entry.get("id") == cid:
            path = course_file_path(entry)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            to_save = dict(course_data)
            to_save["topics"] = [t for t in course_data.get("topics", []) if not t.get("_dropin")]
            with open(path, "w", encoding="utf-8") as f:
                json.dump(to_save, f, indent=2, ensure_ascii=False)
            return


def add_course(name: str, category: str = "Custom") -> Tuple[bool, str]:
    """Add a new class or course independently without touching other courses."""
    clean_name = (name or "").strip()
    if not clean_name:
        return False, "Please enter a class or course name."

    reg = load_registry()
    existing_ids = [c.get("id", "") for c in reg["courses"]]
    existing_names = [c.get("name", "").strip().lower() for c in reg["courses"]]
    if clean_name.lower() in existing_names:
        return False, f"'{clean_name}' already exists."

    new_id = _unique_id(clean_name, existing_ids)
    rel_file = f"courses/{new_id}.json"

    reg["courses"].append({
        "id": new_id,
        "name": clean_name,
        "category": (category or "Custom").strip() or "Custom",
        "file": rel_file,
    })
    save_registry(reg)

    course_payload = {
        "id": new_id,
        "name": clean_name,
        "category": (category or "Custom").strip() or "Custom",
        "topics": [
            {
                "id": f"{new_id}_part_1_intro",
                "title": f"{clean_name} - Introduction",
                "generator_key": None,
                "subtopics": [
                    {
                        "id": "part_1",
                        "title": "Part 1",
                        "problems": [
                            {
                                "question": f"Sample question for {clean_name}: Calculate $8 + 7$.",
                                "answer": "15",
                                "hints": ["Add $8$ and $7$ together."],
                                "solution": "$8 + 7 = 15$.",
                            }
                        ],
                    }
                ],
            }
        ],
    }
    os.makedirs(COURSES_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, rel_file), "w", encoding="utf-8") as f:
        json.dump(course_payload, f, indent=2, ensure_ascii=False)

    return True, f"Added '{clean_name}'."


def rename_course(course_id: str, new_name: str, new_category: Optional[str] = None) -> Tuple[bool, str]:
    """Rename or update category of a single course."""
    clean_name = (new_name or "").strip()
    if not clean_name:
        return False, "Course name cannot be empty."

    reg = load_registry()
    found = False
    for entry in reg["courses"]:
        if entry.get("id") == course_id:
            entry["name"] = clean_name
            if new_category is not None and new_category.strip():
                entry["category"] = new_category.strip()
            found = True
            break
    if not found:
        return False, "Course not found."

    save_registry(reg)
    course_data = load_course(course_id)
    if course_data is not None:
        course_data["name"] = clean_name
        if new_category is not None and new_category.strip():
            course_data["category"] = new_category.strip()
        save_course(course_data)

    return True, f"Updated course to '{clean_name}'."


def delete_course(course_id: str) -> Tuple[bool, str]:
    """Delete a course and its own JSON file without affecting any other course."""
    reg = load_registry()
    target = None
    remaining = []
    for entry in reg["courses"]:
        if entry.get("id") == course_id:
            target = entry
        else:
            remaining.append(entry)

    if target is None:
        return False, "Course not found."

    reg["courses"] = remaining
    save_registry(reg)

    path = course_file_path(target)
    if os.path.exists(path):
        os.remove(path)

    return True, f"Deleted '{target.get('name', course_id)}'."


def add_topic(
    course_id: str,
    topic_title: str,
    generator_key: Optional[str] = None,
    initial_subtopic_title: str = "Part 1",
) -> Tuple[bool, str]:
    """Add a new chapter/topic to a specific course."""
    clean_title = (topic_title or "").strip()
    if not clean_title:
        return False, "Please enter a chapter or topic name."

    course_data = load_course(course_id)
    if course_data is None:
        return False, "Course not found."

    existing_ids = [t.get("id", "") for t in course_data.get("topics", [])]
    topic_id = _unique_id(clean_title, existing_ids)
    sub_title = (initial_subtopic_title or "Part 1").strip() or "Part 1"

    new_topic = {
        "id": topic_id,
        "title": clean_title,
        "generator_key": generator_key or None,
        "subtopics": [
            {
                "id": "part_1",
                "title": sub_title,
                "problems": [
                    {
                        "question": f"Practice item for {clean_title}: Evaluate $6 \\times 4$.",
                        "answer": "24",
                        "hints": ["Multiply $6$ by $4$."],
                        "solution": "$6 \\times 4 = 24$.",
                    }
                ],
            }
        ],
    }
    course_data.setdefault("topics", []).append(new_topic)
    save_course(course_data)
    return True, f"Added topic '{clean_title}'."


def edit_topic(
    course_id: str,
    topic_id: str,
    new_title: str,
    generator_key: Optional[str] = None,
) -> Tuple[bool, str]:
    """Edit only the specified topic's title/generator without altering other topics."""
    clean_title = (new_title or "").strip()
    if not clean_title:
        return False, "Topic title cannot be empty."

    course_data = load_course(course_id)
    if course_data is None:
        return False, "Course not found."

    for topic in course_data.get("topics", []):
        if topic.get("id") == topic_id:
            topic["title"] = clean_title
            topic["generator_key"] = generator_key or None
            save_course(course_data)
            return True, f"Updated topic '{clean_title}'."

    return False, "Topic not found."


def delete_topic(course_id: str, topic_id: str) -> Tuple[bool, str]:
    """Delete only the specified topic from its course."""
    course_data = load_course(course_id)
    if course_data is None:
        return False, "Course not found."

    topics = course_data.get("topics", [])
    filtered = [t for t in topics if t.get("id") != topic_id]
    if len(filtered) == len(topics):
        return False, "Topic not found."

    course_data["topics"] = filtered
    save_course(course_data)
    return True, "Topic deleted."


def add_subtopic(course_id: str, topic_id: str, subtopic_title: str) -> Tuple[bool, str]:
    """Add a subtopic to a specific topic."""
    clean_title = (subtopic_title or "").strip()
    if not clean_title:
        return False, "Please enter a subtopic name (e.g., Part 1)."

    course_data = load_course(course_id)
    if course_data is None:
        return False, "Course not found."

    for topic in course_data.get("topics", []):
        if topic.get("id") == topic_id:
            subs = topic.setdefault("subtopics", [])
            sub_id = _unique_id(clean_title, [s.get("id", "") for s in subs])
            subs.append({
                "id": sub_id,
                "title": clean_title,
                "problems": [],
            })
            save_course(course_data)
            return True, f"Added subtopic '{clean_title}'."

    return False, "Topic not found."


def add_problem_to_subtopic(
    course_id: str,
    topic_id: str,
    subtopic_id: str,
    question: str,
    answer: str,
    hint: str = "",
    solution: str = "",
) -> Tuple[bool, str]:
    """Add a problem to a specific subtopic."""
    q_clean = (question or "").strip()
    a_clean = (answer or "").strip()
    if not q_clean or not a_clean:
        return False, "Both question and answer are required."

    course_data = load_course(course_id)
    if course_data is None:
        return False, "Course not found."

    for topic in course_data.get("topics", []):
        if topic.get("id") == topic_id:
            for sub in topic.get("subtopics", []):
                if sub.get("id") == subtopic_id:
                    prob = {
                        "question": q_clean,
                        "answer": a_clean,
                        "hints": [hint.strip()] if (hint or "").strip() else [],
                        "solution": (solution or "").strip() or f"Answer: {a_clean}",
                    }
                    sub.setdefault("problems", []).append(prob)
                    save_course(course_data)
                    return True, "Problem added to subtopic."

    return False, "Subtopic not found."


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return str(round(val, 4)).rstrip("0").rstrip(".")


def _call_generator_varied(generator_fn: Any) -> Optional[Dict[str, Any]]:
    """Call a topic generator function whether it takes 0 args or optional seed/variant args."""
    if not callable(generator_fn):
        return None
    for _ in range(3):
        try:
            gen_p = generator_fn()
            if isinstance(gen_p, dict) and "question" in gen_p:
                return copy.deepcopy(gen_p)
            if isinstance(gen_p, list) and gen_p:
                pick = random.choice(gen_p)
                if isinstance(pick, dict) and "question" in pick:
                    return copy.deepcopy(pick)
        except TypeError:
            try:
                gen_p = generator_fn(random.randint(1, 10**6))
                if isinstance(gen_p, dict) and "question" in gen_p:
                    return copy.deepcopy(gen_p)
                if isinstance(gen_p, list) and gen_p:
                    pick = random.choice(gen_p)
                    if isinstance(pick, dict) and "question" in pick:
                        return copy.deepcopy(pick)
            except Exception:
                pass
        except Exception:
            pass
    return None


def vary_problem_item(problem: Dict[str, Any], rng: Optional[random.Random] = None) -> Dict[str, Any]:
    """Return a problem either as-is or with varied numbers, rates, bases, and exponents.

    Multiple-choice problems (anything with an "options" list) are always returned
    unchanged, so their answer, hints and solution stay consistent with the question.
    A problem can also opt out explicitly with  "variate": false.
    """
    r = rng or random.Random()
    p = copy.deepcopy(problem)
    if p.get("options") or p.get("variate") is False:
        return p

    q = str(p.get("question", ""))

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

    return p


def _normalize_problem(
    problem: Dict[str, Any], topic_title: str = "", subtopic_title: str = ""
) -> Dict[str, Any]:
    """Make every problem dict have the same keys, and tag it for worksheets."""
    p = copy.deepcopy(problem)
    hints = p.get("hints")
    if not hints and p.get("hint"):
        hints = [p["hint"]]
    p["hints"] = [str(h) for h in (hints or [])]
    p["question"] = str(p.get("question", ""))
    p["answer"] = str(p.get("answer", ""))
    p.setdefault("solution", f"Answer: {p['answer']}")
    p["_topic_title"] = topic_title
    p["_subtopic_title"] = subtopic_title
    return p


def _load_sheet_1_session_cls():
    try:
        from generators.cambridge_a_level_ps1.measures_of_variation.sheet_1 import SheetSession
        return SheetSession
    except Exception:
        return None


def _item_to_problem_dict(
    item: Any, topic_title: str = "", subtopic_title: str = "", progress_label: Optional[str] = None
) -> Dict[str, Any]:
    raw = item.to_dict() if hasattr(item, "to_dict") else dict(item)
    steps = raw.get("solution_steps") or []
    return _normalize_problem(
        {
            "id": raw.get("id"),
            "number": raw.get("number"),
            "type": raw.get("type", "short_answer"),
            "question": raw.get("prompt", ""),
            "answer": raw.get("answer", ""),
            "hints": list(raw.get("hints") or []),
            "solution": "\n".join(f"{i}. {s}" for i, s in enumerate(steps, start=1)),
            "is_variation": raw.get("is_variation", False),
            "base_number": raw.get("base_number"),
            "_progress_label": progress_label,
        },
        topic_title=topic_title,
        subtopic_title=subtopic_title,
    )


def get_sheet_session(
    course_id: Optional[str],
    topic_id: Optional[str],
    subtopic_id: Optional[str],
    session_key: str = "default",
    reset: bool = False,
):
    """Return a SheetSession for supported generator sheets, or None if not applicable."""
    if (
        course_id == "cambridge_a_level_ps1"
        and topic_id == "measures_of_variation"
        and subtopic_id == "sheet_1"
    ):
        cls = _load_sheet_1_session_cls()
        if cls is None:
            return None
        full_key = f"{course_id}:{topic_id}:{subtopic_id}:{session_key}"
        if reset or full_key not in _SHEET_SESSIONS:
            _SHEET_SESSIONS[full_key] = cls()
        return _SHEET_SESSIONS[full_key]
    return None


def collect_subtopic_problems(
    subtopic_data: Dict[str, Any],
    topic_title: str = "Topic",
    subtopic_title: str = "Subtopic",
    generator_key: Optional[str] = None,
    generator_fn: Any = None,
    extra_generated: int = 0,
    vary_problems: bool = True,
    rng: Optional[random.Random] = None,
    course_id: Optional[str] = None,
    topic_id: Optional[str] = None,
    session_key: str = "default",
) -> List[Dict[str, Any]]:
    """Build the practice deck for one subtopic: saved problems, then generated extras."""
    sub_id = (subtopic_data or {}).get("id")
    sheet_sess = get_sheet_session(course_id, topic_id, sub_id, session_key=session_key, reset=True)
    if sheet_sess is not None:
        return [
            _item_to_problem_dict(
                sheet_sess.current,
                topic_title=topic_title,
                subtopic_title=subtopic_title,
                progress_label=sheet_sess.progress_label,
            )
        ]

    r = rng or random.Random()
    deck: List[Dict[str, Any]] = []
    for raw in _get_subtopic_raw_problems(subtopic_data):
        if not raw.get("question"):
            continue
        item = vary_problem_item(raw, r) if vary_problems else copy.deepcopy(raw)
        deck.append(_normalize_problem(item, topic_title, subtopic_title))

    wanted = extra_generated if deck else max(extra_generated, 5)
    if callable(generator_fn):
        for _ in range(wanted):
            gen = _call_generator_varied(generator_fn)
            if gen:
                deck.append(_normalize_problem(gen, topic_title, subtopic_title))
    return deck


def build_next_problem(
    subtopic_data: Dict[str, Any],
    topic_title: str = "Topic",
    subtopic_title: str = "Subtopic",
    generator_fn: Any = None,
    vary_problems: bool = True,
    rng: Optional[random.Random] = None,
    course_id: Optional[str] = None,
    topic_id: Optional[str] = None,
    session_key: str = "default",
) -> Dict[str, Any]:
    """Return ONE more problem when the student clicks Next past the end of the deck."""
    sub_id = (subtopic_data or {}).get("id")
    sheet_sess = get_sheet_session(course_id, topic_id, sub_id, session_key=session_key, reset=False)
    if sheet_sess is not None:
        nxt = sheet_sess.next_problem()
        return _item_to_problem_dict(
            nxt,
            topic_title=topic_title,
            subtopic_title=subtopic_title,
            progress_label=sheet_sess.progress_label,
        )

    r = rng or random.Random()
    gen = _call_generator_varied(generator_fn) if callable(generator_fn) else None
    if gen:
        return _normalize_problem(gen, topic_title, subtopic_title)

    bank = [
        p for p in _get_subtopic_raw_problems(subtopic_data)
        if p.get("question")
    ]
    if bank:
        pick = r.choice(bank)
        item = vary_problem_item(pick, r) if vary_problems else copy.deepcopy(pick)
        return _normalize_problem(item, topic_title, subtopic_title)

    return _normalize_problem(
        {
            "question": "No more problems are available in this subtopic yet.",
            "answer": "",
            "hints": [],
            "solution": "Ask your teacher to add more problems.",
        },
        topic_title,
        subtopic_title,
    )
