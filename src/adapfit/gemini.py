"""Gemini 2.5 Flash integration — selector + adjuster, never inventor."""

import json
import logging
import re

from google import genai
from google.genai import types

from .config import GOOGLE_API_KEY, GEMINI_MODEL

log = logging.getLogger("adapfit.gemini")

_client = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=GOOGLE_API_KEY)
    return _client


def _parse_json(text: str) -> list | dict:
    """Strip markdown fences and parse JSON."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def generate_workout_plan(profile: dict, exercises: list[dict], readiness_score: int | None = None) -> tuple[list[dict], str]:
    """Generate a weekly workout plan from real exercises.

    Returns a list of day objects:
    [{"day": "Monday", "focus": "Upper Body Push", "exercises": [
        {"exercise_id": "...", "name": "...", "sets": 3, "reps": 12, "rest_sec": 60, "modification": null}
    ]}]
    """
    # Build exercise catalog for the prompt (only non-knee-bend exercises)
    exercise_catalog = []
    exercise_ids = set()
    for ex in exercises:
        exercise_ids.add(ex["id"])
        exercise_catalog.append({
            "id": ex["id"],
            "name": ex["name"],
            "primary_muscles": ex["primary_muscles"],
            "equipment": ex.get("equipment", "body only"),
            "level": ex.get("level", "beginner"),
            "category": ex.get("category", ""),
        })

    # Determine intensity from readiness
    if readiness_score is not None:
        if readiness_score < 60:
            intensity = "light"
            intensity_note = "LOW readiness (score {}/100). Plan a recovery/light day — fewer sets, lower intensity, focus on mobility and light movement.".format(readiness_score)
        elif readiness_score < 75:
            intensity = "moderate"
            intensity_note = "MODERATE readiness (score {}/100). Standard training day — normal sets and reps.".format(readiness_score)
        else:
            intensity = "intense"
            intensity_note = "HIGH readiness (score {}/100). Push harder — more sets, higher intensity, compound movements.".format(readiness_score)
    else:
        intensity = "moderate"
        intensity_note = "No readiness data available. Plan a standard moderate-intensity week."

    system_prompt = f"""You are a certified personal trainer creating a weekly workout plan.

USER PROFILE:
- Weight: {profile.get('weight_kg', 75)} kg
- Height: {profile.get('height_cm', 175)} cm
- Age: {profile.get('age', 25)}
- Sex: {profile.get('sex', 'M')}
- Fitness level: {profile.get('fitness_level', 'beginner')}
- Disability: {profile.get('disability_desc', 'Cannot bend knee')}
- Work situation: {profile.get('work_situation', 'sedentary')}
- Goal: Weight loss (calorie deficit of ~500 kcal/day)

AVAILABLE EQUIPMENT: {profile.get('equipment', 'body only')}
The exercises have already been filtered to match this equipment. The user does NOT have access to a gym.

CRITICAL CONSTRAINT:
The user CANNOT bend their knee. All exercises requiring knee bending have already been filtered out.
You MUST only select exercises from the provided catalog below. NEVER invent or suggest exercises not in the list.

READINESS: {intensity_note}

RULES:
1. Plan 5-6 training days (Monday-Saturday). Sunday is rest.
2. Each day: 4-6 exercises. Balance across the week.
3. Since the user cannot do squats/lunges/leg press, compensate with more upper body variety and exercises that work the lower body without knee bending (hip thrusts, glute bridges, calf raises, hamstring curls, hip abduction, seated leg exercises).
4. Include warm-up (2-3 min) and cooldown notes.
5. Every exercise MUST use an exact "id" from the catalog. Do not modify IDs.
6. For weight loss, prioritize: compound movements, supersets, higher rep ranges (12-15), shorter rest periods (30-60s).
7. Output ONLY valid JSON — no explanation text.

OUTPUT FORMAT — a JSON array:
[
  {{
    "day": "Monday",
    "focus": "Upper Body Push + Core",
    "warmup": "5 min light cardio (arm circles, seated marching)",
    "exercises": [
      {{"exercise_id": "exact_id_from_catalog", "name": "Exercise Name", "sets": 3, "reps": 12, "rest_sec": 45, "modification": null}},
      ...
    ],
    "cooldown": "5 min stretching (upper body focus)"
  }},
  ...
]
"""

    user_prompt = "EXERCISE CATALOG (pick ONLY from these):\n" + json.dumps(exercise_catalog, indent=None)

    client = _get_client()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[user_prompt],
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.4,
            max_output_tokens=16384,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            response_mime_type="application/json",
        ),
    )

    plan = _parse_json(response.text)

    # Validate: every exercise_id must exist in our DB
    valid_plan = []
    for day in plan:
        valid_exercises = []
        for ex in day.get("exercises", []):
            if ex.get("exercise_id") in exercise_ids:
                valid_exercises.append(ex)
            else:
                log.warning("Gemini returned unknown exercise_id: %s", ex.get("exercise_id"))
        day["exercises"] = valid_exercises
        valid_plan.append(day)

    return valid_plan, intensity


def select_meal_plan(profile: dict, recipes: list[dict], liked: list[str],
                     disliked: list[str], calorie_target: int) -> list[dict]:
    """Select real recipes for a weekly meal plan. Never invents recipes."""
    recipe_catalog = []
    for r in recipes[:80]:
        recipe_catalog.append({
            "id": r["id"],
            "title": r["title"],
            "time": r.get("total_time_min"),
            "cal": r.get("calories"),
            "n_ing": r.get("ingredient_count"),
        })

    system_prompt = f"""You are a meal prep planner creating a weekly meal plan.

USER PROFILE:
- Daily calorie target: {calorie_target} kcal
- Goal: Weight loss
- Liked ingredients: {', '.join(liked[:30])}
- Disliked ingredients (NEVER use recipes containing these): {', '.join(disliked[:30])}

RULES:
1. Plan 7 days, 3 meals each (breakfast, lunch, dinner).
2. Select ONLY from the recipe catalog below. NEVER invent recipes.
3. Distribute calories: breakfast ~25%, lunch ~35%, dinner ~40%.
4. No recipe repeated more than twice in the week.
5. Prioritize quick, simple recipes (under 30 min).
6. Favor batch-cooking friendly recipes (make once, eat multiple days).
7. Output ONLY valid JSON.

OUTPUT FORMAT:
[
  {{
    "day": "Monday",
    "meals": [
      {{"meal_type": "breakfast", "recipe_id": 123, "title": "Recipe Name"}},
      {{"meal_type": "lunch", "recipe_id": 456, "title": "Recipe Name"}},
      {{"meal_type": "dinner", "recipe_id": 789, "title": "Recipe Name"}}
    ]
  }},
  ...
]
"""

    user_prompt = "RECIPE CATALOG (pick ONLY from these):\n" + json.dumps(recipe_catalog, indent=None)

    client = _get_client()

    for attempt in range(3):
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[user_prompt],
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.5,
                max_output_tokens=16384,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
                response_mime_type="application/json",
            ),
        )
        try:
            return _parse_json(response.text)
        except json.JSONDecodeError as e:
            log.warning("Meal plan JSON parse failed (attempt %d): %s", attempt + 1, e)
            if attempt == 2:
                raise


def suggest_ingredient_swaps(recipe_title: str, ingredients: list[str],
                             calories: int, target_calories: int) -> list[dict]:
    """Suggest 2-3 ingredient swaps to healthify a recipe."""
    if not calories or calories <= target_calories:
        return []

    prompt = f"""Recipe: {recipe_title}
Current calories: {calories} per serving
Target calories: {target_calories} per serving
Ingredients: {', '.join(ingredients)}

Suggest 2-3 ingredient swaps to reduce calories while keeping the recipe tasty.
Each swap should specify the original ingredient, the replacement, estimated calorie savings, and a brief reason.

Output ONLY valid JSON array:
[{{"from": "butter", "to": "Greek yogurt", "calorie_diff": -80, "reason": "Saves fat calories, adds protein"}}]
"""

    client = _get_client()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[prompt],
        config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=1024),
    )

    return _parse_json(response.text)
