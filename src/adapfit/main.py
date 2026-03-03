"""FastAPI app — AdapFit adaptive fitness + meal prep."""

import json
import logging
import threading

from fastapi import FastAPI, Form, Query, Request
from typing import Optional
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from datetime import date, timedelta

from . import db, gemini, oura, scraper
from .seed import seed_exercises
from .config import STATIC_DIR, TEMPLATES_DIR, DATA_DIR, OURA_CLIENT_ID

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("adapfit.main")

app = FastAPI(title="adapfit")

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _ctx(request: Request, **kwargs) -> dict:
    """Build template context with common data."""
    profile = db.get_profile()
    return {"request": request, "profile": profile, **kwargs}


@app.on_event("startup")
def startup():
    db.init_db()
    t = threading.Thread(target=_startup_seed, daemon=True)
    t.start()
    log.info("adapfit ready — http://127.0.0.1:8002")


def _startup_seed():
    try:
        count = seed_exercises()
        if count:
            log.info("Seeded %d exercises", count)
    except Exception as e:
        log.error("Exercise seed failed: %s", e)


# ── Pages ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    profile = db.get_profile()
    if not profile:
        return RedirectResponse("/setup", status_code=303)
    week = _current_week_start()
    workout_plan = db.get_active_workout_plan(week)
    meal_plan = _enrich_meal_plan(db.get_active_meal_plan(week)) if profile.get("meal_mode") else None
    weight_history = db.get_weight_history(7)
    pref_stats = db.get_preference_stats()
    today_str = date.today().strftime("%A")
    return templates.TemplateResponse("dashboard.html", _ctx(
        request, active_page="dashboard",
        workout_plan=workout_plan, meal_plan=meal_plan,
        weight_history=weight_history, pref_stats=pref_stats,
        week=week, today_name=today_str,
    ))


@app.get("/setup", response_class=HTMLResponse)
def setup_page(request: Request):
    return templates.TemplateResponse("setup.html", _ctx(request, active_page="setup"))


@app.get("/exercises", response_class=HTMLResponse)
def exercises_page(request: Request):
    profile = db.get_profile()
    categories = db.get_exercise_categories()
    equipment_list = db.get_exercise_equipment()
    muscles = db.get_exercise_muscles()
    # Default to showing only exercises matching profile equipment
    profile_equip = set(e.strip() for e in (profile.get("equipment") or "body only").split(",")) if profile else {"body only"}
    allowed_equip = profile_equip | {"body only", "other"}
    all_exercises = db.get_exercises(requires_knee_bend=0)
    exercises = [ex for ex in all_exercises if (ex.get("equipment") or "body only") in allowed_equip]
    return templates.TemplateResponse("exercises.html", _ctx(
        request, active_page="exercises",
        exercises=exercises, categories=categories,
        equipment_list=equipment_list, muscles=muscles,
    ))


def _enrich_meal_plan(plan: dict) -> dict:
    """Add image_url to each meal in the plan from the recipes table."""
    if not plan or "plan" not in plan:
        return plan
    recipe_ids = set()
    for day in plan["plan"]:
        for meal in day.get("meals", []):
            rid = meal.get("recipe_id")
            if rid:
                recipe_ids.add(rid)
    if not recipe_ids:
        return plan
    placeholders = ",".join("?" for _ in recipe_ids)
    with db.connect() as conn:
        rows = conn.execute(
            f"SELECT id, image_url FROM recipes WHERE id IN ({placeholders})",
            list(recipe_ids),
        ).fetchall()
    img_map = {r["id"]: r["image_url"] for r in rows}
    for day in plan["plan"]:
        for meal in day.get("meals", []):
            meal["image_url"] = img_map.get(meal.get("recipe_id"))
    return plan


def _current_week_start() -> str:
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    return monday.isoformat()


@app.get("/workout", response_class=HTMLResponse)
def workout_page(request: Request):
    week = _current_week_start()
    plan = db.get_active_workout_plan(week)
    return templates.TemplateResponse("workout.html", _ctx(
        request, active_page="workout", plan=plan, week=week,
    ))


@app.get("/meals", response_class=HTMLResponse)
def meals_page(request: Request):
    week = _current_week_start()
    plan = _enrich_meal_plan(db.get_active_meal_plan(week))
    return templates.TemplateResponse("meals.html", _ctx(
        request, active_page="meals", plan=plan, week=week,
    ))


@app.get("/grocery", response_class=HTMLResponse)
def grocery_page(request: Request):
    week = _current_week_start()
    items = db.get_grocery_list(week)
    # Group by section
    sections = {}
    for item in items:
        sec = item.get("store_section", "Other")
        sections.setdefault(sec, []).append(item)
    return templates.TemplateResponse("grocery.html", _ctx(
        request, active_page="grocery", sections=sections, week=week,
        has_items=len(items) > 0,
    ))


@app.get("/recipes", response_class=HTMLResponse)
def recipes_page(request: Request):
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM recipes ORDER BY title LIMIT 200"
        ).fetchall()
    recipes = [dict(r) for r in rows]
    for r in recipes:
        r["ingredients"] = json.loads(r["ingredients"]) if isinstance(r["ingredients"], str) else r["ingredients"]
    return templates.TemplateResponse("recipes.html", _ctx(
        request, active_page="recipes", recipes=recipes,
    ))


@app.get("/swiper", response_class=HTMLResponse)
def swiper_page(request: Request):
    return templates.TemplateResponse("swiper.html", _ctx(request, active_page="swiper"))


@app.get("/progress", response_class=HTMLResponse)
def progress_page(request: Request):
    weight_history = db.get_weight_history(90)
    return templates.TemplateResponse("progress.html", _ctx(
        request, active_page="progress",
        weight_history=weight_history,
        weight_history_json=json.dumps(weight_history),
        today=date.today().isoformat(),
    ))


@app.get("/oura/widget", response_class=HTMLResponse)
def oura_widget(request: Request):
    oura_data = oura.get_daily_data() if oura.is_configured() else {}
    return templates.TemplateResponse("_oura_widget.html", {
        "request": request,
        "oura": oura_data,
        "oura_configured": oura.is_configured(),
        "oura_client_configured": bool(OURA_CLIENT_ID),
    })


@app.get("/oura/connect")
def oura_connect():
    """Redirect user to Oura's OAuth authorization page."""
    if not OURA_CLIENT_ID:
        return RedirectResponse("/setup", status_code=303)
    return RedirectResponse(oura.get_authorize_url(), status_code=303)


@app.get("/oura/callback")
def oura_callback(request: Request, code: str = Query(None), error: str = Query(None)):
    """Handle OAuth callback from Oura."""
    if error:
        log.warning("Oura OAuth denied: %s", error)
        return templates.TemplateResponse("dashboard.html", _ctx(
            request, active_page="dashboard",
            oura_error=f"Oura connection denied: {error}",
            week=_current_week_start(),
        ))
    if not code:
        return RedirectResponse("/", status_code=303)

    token = oura.exchange_code(code)
    if token:
        log.info("Oura Ring connected successfully")
    else:
        log.error("Oura token exchange failed")
    return RedirectResponse("/", status_code=303)


# ── API routes ───────────────────────────────────────────────────────────────

@app.post("/setup")
async def setup_save(
    request: Request,
    name: str = Form(""),
    weight_kg: float = Form(...),
    height_cm: float = Form(...),
    age: int = Form(...),
    sex: str = Form(...),
    fitness_level: str = Form(...),
    disability_desc: str = Form(""),
    knee_bending: int = Form(0),
    work_situation: str = Form(...),
    calorie_target: Optional[int] = Form(None),
    meal_mode: int = Form(0),
    equipment: list[str] = Form([]),
):
    equipment_str = ",".join(equipment) if equipment else "body only"
    db.upsert_profile({
        "name": name or "User",
        "weight_kg": weight_kg,
        "height_cm": height_cm,
        "age": age,
        "sex": sex,
        "fitness_level": fitness_level,
        "disability_desc": disability_desc,
        "knee_bending": knee_bending,
        "work_situation": work_situation,
        "calorie_target": calorie_target,
        "meal_mode": meal_mode,
        "equipment": equipment_str,
    })
    return RedirectResponse("/", status_code=303)


@app.get("/api/exercises", response_class=HTMLResponse)
def exercises_filter(
    request: Request,
    category: str = Query(""),
    equipment: str = Query(""),
    muscle: str = Query(""),
    search: str = Query(""),
    show_knee: int = Query(0),
):
    knee_filter = None if show_knee else 0
    exercises = db.get_exercises(
        requires_knee_bend=knee_filter,
        category=category or None,
        equipment=equipment or None,
        muscle=muscle or None,
        search=search or None,
    )
    # If no specific equipment filter selected, restrict to profile equipment
    if not equipment:
        profile = db.get_profile()
        profile_equip = set(e.strip() for e in (profile.get("equipment") or "body only").split(",")) if profile else {"body only"}
        allowed_equip = profile_equip | {"body only", "other"}
        exercises = [ex for ex in exercises if (ex.get("equipment") or "body only") in allowed_equip]
    return templates.TemplateResponse("_exercise_grid.html", {
        "request": request, "exercises": exercises,
    })


# ── Food Swiper API ─────────────────────────────────────────────────────────

def _load_ingredients() -> list[dict]:
    with open(DATA_DIR / "common_ingredients.json") as f:
        return json.load(f)


@app.get("/api/swipe/ingredients")
def swipe_ingredients():
    all_items = _load_ingredients()
    swiped = db.get_swiped_ingredients()
    unswiped = [i for i in all_items if i["name"] not in swiped]
    return JSONResponse({
        "ingredients": unswiped,
        "total": len(all_items),
        "swiped": len(swiped),
    })


@app.post("/api/swipe")
async def swipe_save(request: Request):
    body = await request.json()
    db.save_preference(body["ingredient"], body.get("category", ""), body["preference"])
    return JSONResponse({"ok": True})


# ── Workout Generation ──────────────────────────────────────────────────────

_workout_lock = threading.Lock()
_workout_generating = False
_workout_result = None
_workout_error = None


@app.post("/workout/generate", response_class=HTMLResponse)
def workout_generate(request: Request):
    global _workout_generating, _workout_result, _workout_error

    with _workout_lock:
        if _workout_generating:
            return templates.TemplateResponse("_generation_status.html", {
                "request": request, "generating": True, "target": "workout",
            })
        _workout_generating = True
        _workout_result = None
        _workout_error = None

    t = threading.Thread(target=_generate_workout_bg, daemon=True)
    t.start()

    return templates.TemplateResponse("_generation_status.html", {
        "request": request, "generating": True, "target": "workout",
    })


def _generate_workout_bg():
    global _workout_generating, _workout_result, _workout_error
    try:
        profile = db.get_profile()
        # Filter exercises to only those matching user's equipment
        profile_equip = set(e.strip() for e in (profile.get("equipment") or "body only").split(","))
        # Always include "body only" and exercises with no equipment listed
        allowed_equip = profile_equip | {"body only", "other"}
        all_exercises = db.get_exercises(requires_knee_bend=0)
        exercises = [ex for ex in all_exercises if (ex.get("equipment") or "body only") in allowed_equip]
        log.info("Equipment filter: %s → %d/%d exercises", allowed_equip, len(exercises), len(all_exercises))
        readiness = oura.get_readiness_score() if oura.is_configured() else None
        plan, intensity = gemini.generate_workout_plan(profile, exercises, readiness_score=readiness)
        week = _current_week_start()
        db.create_workout_plan(week, json.dumps(plan), readiness=None, intensity=intensity)
        _workout_result = plan
        log.info("Workout plan generated: %d days", len(plan))
    except Exception as e:
        log.error("Workout generation failed: %s", e)
        _workout_error = str(e)
    finally:
        with _workout_lock:
            _workout_generating = False


@app.get("/workout/status", response_class=HTMLResponse)
def workout_status(request: Request):
    if _workout_generating:
        return templates.TemplateResponse("_generation_status.html", {
            "request": request, "generating": True, "target": "workout",
        })

    if _workout_error:
        return templates.TemplateResponse("_generation_status.html", {
            "request": request, "generating": False, "error": _workout_error, "target": "workout",
        })

    week = _current_week_start()
    plan = db.get_active_workout_plan(week)
    if plan:
        return templates.TemplateResponse("_workout_plan.html", {
            "request": request, "plan": plan,
        })

    return templates.TemplateResponse("_generation_status.html", {
        "request": request, "generating": False, "target": "workout",
    })


# ── Weight + Progress API ───────────────────────────────────────────────────

@app.post("/progress/weight")
async def weight_save(request: Request):
    body = await request.json()
    db.log_weight(float(body["weight_kg"]), body["date"])
    return JSONResponse({"ok": True})


@app.post("/progress/workout")
async def workout_log_save(request: Request):
    body = await request.json()
    db.log_workout(int(body["plan_id"]), body["day"], int(body["completed"]), body.get("notes"))
    return JSONResponse({"ok": True})


# ── Recipe Scraping ─────────────────────────────────────────────────────────

_scrape_lock = threading.Lock()
_scraping = False


@app.post("/recipes/scrape", response_class=HTMLResponse)
def recipes_scrape(request: Request):
    global _scraping

    with _scrape_lock:
        if _scraping:
            return HTMLResponse("<div class='text-sm text-dim'>Scraping in progress...</div>")
        _scraping = True

    def _scrape_bg():
        global _scraping
        try:
            count = scraper.scrape_all(limit_per_source=30)
            log.info("Scraping complete: %d recipes", count)
        except Exception as e:
            log.error("Scraping failed: %s", e)
        finally:
            with _scrape_lock:
                _scraping = False

    t = threading.Thread(target=_scrape_bg, daemon=True)
    t.start()

    return HTMLResponse(
        '<div class="text-sm" style="color: var(--accent);">'
        '<span class="spinner" style="width:12px;height:12px;margin-right:6px;vertical-align:middle;"></span>'
        'Scraping recipes... refresh in a minute.</div>'
    )


# ── Meal Plan Generation ───────────────────────────────────────────────────

_meal_lock = threading.Lock()
_meal_generating = False
_meal_error = None


@app.post("/meals/generate", response_class=HTMLResponse)
def meals_generate(request: Request):
    global _meal_generating, _meal_error

    with _meal_lock:
        if _meal_generating:
            return templates.TemplateResponse("_generation_status.html", {
                "request": request, "generating": True, "target": "meals",
            })
        _meal_generating = True
        _meal_error = None

    t = threading.Thread(target=_generate_meals_bg, daemon=True)
    t.start()

    return templates.TemplateResponse("_generation_status.html", {
        "request": request, "generating": True, "target": "meals",
    })


def _generate_meals_bg():
    global _meal_generating, _meal_error
    try:
        profile = db.get_profile()
        liked = db.get_liked_ingredients()
        disliked = db.get_disliked_ingredients()
        calorie_target = profile.get("calorie_target", 1800)

        # Get available recipes
        with db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM recipes ORDER BY RANDOM() LIMIT 100"
            ).fetchall()
        recipes = [dict(r) for r in rows]

        if len(recipes) < 10:
            _meal_error = "Not enough recipes. Scrape some first from the Recipes page."
            return

        plan = gemini.select_meal_plan(profile, recipes, liked, disliked, calorie_target)
        week = _current_week_start()
        db.create_meal_plan(week, json.dumps(plan), calorie_target)
        log.info("Meal plan generated: %d days", len(plan))
    except Exception as e:
        log.error("Meal generation failed: %s", e)
        _meal_error = str(e)
    finally:
        with _meal_lock:
            _meal_generating = False


@app.get("/meals/status", response_class=HTMLResponse)
def meals_status(request: Request):
    if _meal_generating:
        return templates.TemplateResponse("_generation_status.html", {
            "request": request, "generating": True, "target": "meals",
        })

    if _meal_error:
        return templates.TemplateResponse("_generation_status.html", {
            "request": request, "generating": False, "error": _meal_error, "target": "meals",
        })

    week = _current_week_start()
    plan = _enrich_meal_plan(db.get_active_meal_plan(week))
    if plan:
        return templates.TemplateResponse("_meal_plan.html", {
            "request": request, "plan": plan,
        })

    return templates.TemplateResponse("_generation_status.html", {
        "request": request, "generating": False, "target": "meals",
    })


# ── Grocery List ────────────────────────────────────────────────────────────

@app.post("/grocery/generate", response_class=HTMLResponse)
def grocery_generate(request: Request):
    week = _current_week_start()
    plan = db.get_active_meal_plan(week)
    if not plan:
        return HTMLResponse('<div class="text-sm" style="color: var(--red);">No meal plan found. Generate one first.</div>')

    # Aggregate all ingredients from meal plan recipes
    all_ingredients = []
    for day in plan["plan"]:
        for meal in day.get("meals", []):
            recipe_id = meal.get("recipe_id")
            if recipe_id:
                with db.connect() as conn:
                    row = conn.execute("SELECT ingredients FROM recipes WHERE id=?", (recipe_id,)).fetchone()
                if row:
                    ingredients = json.loads(row["ingredients"]) if isinstance(row["ingredients"], str) else row["ingredients"]
                    all_ingredients.extend(ingredients)

    if not all_ingredients:
        return HTMLResponse('<div class="text-sm text-dim">No ingredients found in meal plan.</div>')

    # Map ingredients to store sections
    from .config import STORE_SECTIONS
    items = []
    seen = set()
    for ing in all_ingredients:
        ing_lower = ing.lower()
        if ing_lower in seen:
            continue
        seen.add(ing_lower)

        section = "Other"
        for sec_name, keywords in STORE_SECTIONS.items():
            if any(kw in ing_lower for kw in keywords):
                section = sec_name
                break

        items.append({
            "ingredient": ing,
            "quantity": "",
            "store_section": section,
        })

    meal_plan_row = db.get_active_meal_plan(week)
    db.save_grocery_items(meal_plan_row["id"], week, items)

    return RedirectResponse("/grocery", status_code=303)


@app.post("/grocery/toggle/{item_id}")
def grocery_toggle(item_id: int):
    item = db.toggle_grocery_item(item_id)
    return JSONResponse({"ok": True, "checked": item.get("checked", 0)})
