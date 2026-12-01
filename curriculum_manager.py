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

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
COURSES_DIR = os.path.join(DATA_DIR, "courses")
REGISTRY_PATH = os.path.join(DATA_DIR, "curriculum.json")

_NAME_POOL = [
    "Aarav", "Ananya", "Rohan", "Meera", "Kabir", "Diya", "Vihaan", "Sara",
    "Arjun", "Kavya", "Dev", "Neha", "Ishaan", "Tara", "Siddharth", "Riya",
]
_COMMON_NAMES = [
    "Alice", "Bob", "Charlie", "David", "John", "Mary", "Rahul", "Priya", "Sam", "Alex",
]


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
                    "topics": [],
                }
            with open(path, "r", encoding="utf-8") as f:
                course_data = json.load(f)
            course_data.setdefault("id", entry["id"])
            course_data.setdefault("name", entry.get("name", entry["id"]))
            course_data.setdefault("category", entry.get("category", "General"))
            course_data.setdefault("topics", [])
            return course_data
    return None


def save_course(course_data: Dict[str, Any]) -> None:
    """Save only the specified course's isolated JSON file."""
    cid = course_data["id"]
    for entry in list_courses():
        if entry.get("id") == cid:
            path = course_file_path(entry)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(course_data, f, indent=2, ensure_ascii=False)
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
                "title": clean_title
