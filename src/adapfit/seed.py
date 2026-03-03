"""Seed exercise database from free-exercise-db."""

import json
import logging
from pathlib import Path

from . import db
from .config import DATA_DIR, KNEE_BEND_PATTERNS, KNEE_BEND_INSTRUCTION_PHRASES

log = logging.getLogger("adapfit.seed")

EXERCISES_JSON = DATA_DIR / "exercises.json"
EXERCISES_URL = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/dist/exercises.json"


def _requires_knee_bend(exercise: dict) -> bool:
    """Check if an exercise requires knee bending based on name + instructions."""
    name_lower = exercise.get("name", "").lower()

    # Check name against patterns
    for pattern in KNEE_BEND_PATTERNS:
        if pattern in name_lower:
            return True

    # Check instructions for knee-bend phrases
    instructions = exercise.get("instructions", [])
    instructions_text = " ".join(instructions).lower()
    for phrase in KNEE_BEND_INSTRUCTION_PHRASES:
        if phrase in instructions_text:
            return True

    return False


def seed_exercises() -> int:
    """Seed exercises from JSON file. Returns count of exercises inserted."""
    if db.get_exercise_count() > 0:
        log.info("Exercises already seeded, skipping")
        return 0

    if not EXERCISES_JSON.exists():
        log.info("Downloading exercises.json from free-exercise-db...")
        import urllib.request
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(EXERCISES_URL, EXERCISES_JSON)
        log.info("Downloaded exercises.json")

    with open(EXERCISES_JSON) as f:
        exercises = json.load(f)

    count = 0
    knee_count = 0
    for ex in exercises:
        knee = _requires_knee_bend(ex)
        if knee:
            knee_count += 1
        ex["requires_knee_bend"] = 1 if knee else 0
        db.insert_exercise(ex)
        count += 1

    log.info("Seeded %d exercises (%d require knee bending)", count, knee_count)
    return count
