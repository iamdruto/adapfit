import sqlite3
import json
from contextlib import contextmanager
from .config import DB_PATH


def init_db() -> None:
    with connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS profile (
                id              INTEGER PRIMARY KEY DEFAULT 1,
                name            TEXT DEFAULT 'User',
                weight_kg       REAL,
                height_cm       REAL,
                age             INTEGER,
                sex             TEXT,
                fitness_level   TEXT,
                disability_desc TEXT,
                knee_bending    INTEGER DEFAULT 0,
                work_situation  TEXT,
                calorie_target  INTEGER,
                meal_mode       INTEGER DEFAULT 1,
                equipment       TEXT DEFAULT 'body only',
                updated_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS exercises (
                id                  TEXT PRIMARY KEY,
                name                TEXT NOT NULL,
                force               TEXT,
                level               TEXT,
                mechanic            TEXT,
                equipment           TEXT,
                primary_muscles     TEXT NOT NULL,
                secondary_muscles   TEXT,
                instructions        TEXT NOT NULL,
                category            TEXT,
                images              TEXT,
                requires_knee_bend  INTEGER DEFAULT 0,
                created_at          TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS food_preferences (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                ingredient  TEXT NOT NULL UNIQUE,
                category    TEXT,
                preference  TEXT NOT NULL,
                swiped_at   TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS recipes (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                title             TEXT NOT NULL,
                source            TEXT,
                source_url        TEXT,
                image_url         TEXT,
                ingredients       TEXT NOT NULL,
                directions        TEXT NOT NULL,
                prep_time_min     INTEGER,
                cook_time_min     INTEGER,
                total_time_min    INTEGER,
                ingredient_count  INTEGER,
                calories          INTEGER,
                protein_g         REAL,
                servings          INTEGER DEFAULT 1,
                tags              TEXT,
                created_at        TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS workout_plans (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start      TEXT NOT NULL,
                plan_json       TEXT NOT NULL,
                readiness_score INTEGER,
                intensity       TEXT,
                status          TEXT DEFAULT 'active',
                created_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS meal_plans (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start      TEXT NOT NULL,
                plan_json       TEXT NOT NULL,
                calorie_target  INTEGER,
                status          TEXT DEFAULT 'active',
                created_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS workout_logs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id     INTEGER REFERENCES workout_plans(id),
                day         TEXT NOT NULL,
                completed   INTEGER DEFAULT 0,
                notes       TEXT,
                logged_at   TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS weight_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                weight_kg   REAL NOT NULL,
                date        TEXT NOT NULL UNIQUE,
                logged_at   TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS oura_cache (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                date            TEXT NOT NULL UNIQUE,
                readiness_score INTEGER,
                readiness_json  TEXT,
                sleep_score     INTEGER,
                sleep_json      TEXT,
                activity_score  INTEGER,
                activity_json   TEXT,
                fetched_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS grocery_items (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                meal_plan_id    INTEGER REFERENCES meal_plans(id),
                ingredient      TEXT NOT NULL,
                quantity        TEXT,
                store_section   TEXT,
                checked         INTEGER DEFAULT 0,
                week_start      TEXT NOT NULL
            );
        """)
        # Migrations for existing DBs
        _migrate(conn)


def _migrate(conn) -> None:
    """Run schema migrations for existing databases."""
    recipe_cols = {r[1] for r in conn.execute("PRAGMA table_info(recipes)").fetchall()}
    if "image_url" not in recipe_cols:
        conn.execute("ALTER TABLE recipes ADD COLUMN image_url TEXT")
    profile_cols = {r[1] for r in conn.execute("PRAGMA table_info(profile)").fetchall()}
    if "equipment" not in profile_cols:
        conn.execute("ALTER TABLE profile ADD COLUMN equipment TEXT DEFAULT 'body only'")


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# ── Profile ──────────────────────────────────────────────────────────────────

def get_profile() -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id=1").fetchone()
    return dict(row) if row else None


def upsert_profile(data: dict) -> None:
    with connect() as conn:
        existing = conn.execute("SELECT id FROM profile WHERE id=1").fetchone()
        if existing:
            fields = ", ".join(f"{k}=?" for k in data)
            conn.execute(
                f"UPDATE profile SET {fields}, updated_at=datetime('now') WHERE id=1",
                list(data.values()),
            )
        else:
            keys = ", ".join(data.keys())
            placeholders = ", ".join("?" for _ in data)
            conn.execute(
                f"INSERT INTO profile (id, {keys}) VALUES (1, {placeholders})",
                list(data.values()),
            )


# ── Exercises ────────────────────────────────────────────────────────────────

def get_exercise_count() -> int:
    with connect() as conn:
        row = conn.execute("SELECT COUNT(*) as cnt FROM exercises").fetchone()
    return row["cnt"]


def insert_exercise(ex: dict) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO exercises
               (id, name, force, level, mechanic, equipment,
                primary_muscles, secondary_muscles, instructions,
                category, images, requires_knee_bend)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                ex["id"], ex["name"], ex.get("force"), ex.get("level"),
                ex.get("mechanic"), ex.get("equipment"),
                json.dumps(ex.get("primaryMuscles", [])),
                json.dumps(ex.get("secondaryMuscles", [])),
                json.dumps(ex.get("instructions", [])),
                ex.get("category"), json.dumps(ex.get("images", [])),
                ex.get("requires_knee_bend", 0),
            ),
        )


def get_exercises(requires_knee_bend: int | None = None, category: str = None,
                  muscle: str = None, equipment: str = None,
                  level: str = None, search: str = None) -> list[dict]:
    clauses, params = [], []
    if requires_knee_bend is not None:
        clauses.append("requires_knee_bend = ?")
        params.append(requires_knee_bend)
    if category:
        clauses.append("category = ?")
        params.append(category)
    if equipment:
        clauses.append("equipment = ?")
        params.append(equipment)
    if level:
        clauses.append("level = ?")
        params.append(level)
    if muscle:
        clauses.append("primary_muscles LIKE ?")
        params.append(f"%{muscle}%")
    if search:
        clauses.append("name LIKE ?")
        params.append(f"%{search}%")
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM exercises {where} ORDER BY name", params
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["primary_muscles"] = json.loads(d["primary_muscles"] or "[]")
        d["secondary_muscles"] = json.loads(d["secondary_muscles"] or "[]")
        d["instructions"] = json.loads(d["instructions"] or "[]")
        d["images"] = json.loads(d["images"] or "[]")
        result.append(d)
    return result


def get_exercise(exercise_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM exercises WHERE id=?", (exercise_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["primary_muscles"] = json.loads(d["primary_muscles"] or "[]")
    d["secondary_muscles"] = json.loads(d["secondary_muscles"] or "[]")
    d["instructions"] = json.loads(d["instructions"] or "[]")
    d["images"] = json.loads(d["images"] or "[]")
    return d


def get_exercise_categories() -> list[str]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT category FROM exercises WHERE category IS NOT NULL ORDER BY category"
        ).fetchall()
    return [r["category"] for r in rows]


def get_exercise_equipment() -> list[str]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT equipment FROM exercises WHERE equipment IS NOT NULL ORDER BY equipment"
        ).fetchall()
    return [r["equipment"] for r in rows]


def get_exercise_muscles() -> list[str]:
    with connect() as conn:
        rows = conn.execute("SELECT primary_muscles FROM exercises").fetchall()
    muscles = set()
    for r in rows:
        for m in json.loads(r["primary_muscles"] or "[]"):
            muscles.add(m)
    return sorted(muscles)


# ── Food Preferences ─────────────────────────────────────────────────────────

def save_preference(ingredient: str, category: str, preference: str) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO food_preferences (ingredient, category, preference)
               VALUES (?, ?, ?)
               ON CONFLICT(ingredient) DO UPDATE SET preference=?, swiped_at=datetime('now')""",
            (ingredient, category, preference, preference),
        )


def get_preferences() -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM food_preferences ORDER BY swiped_at DESC").fetchall()
    return [dict(r) for r in rows]


def get_swiped_ingredients() -> set[str]:
    with connect() as conn:
        rows = conn.execute("SELECT ingredient FROM food_preferences").fetchall()
    return {r["ingredient"] for r in rows}


def get_liked_ingredients() -> list[str]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT ingredient FROM food_preferences WHERE preference='liked'"
        ).fetchall()
    return [r["ingredient"] for r in rows]


def get_disliked_ingredients() -> list[str]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT ingredient FROM food_preferences WHERE preference='disliked'"
        ).fetchall()
    return [r["ingredient"] for r in rows]


def get_preference_stats() -> dict:
    with connect() as conn:
        rows = conn.execute(
            "SELECT preference, COUNT(*) as cnt FROM food_preferences GROUP BY preference"
        ).fetchall()
    stats = {r["preference"]: r["cnt"] for r in rows}
    return {
        "liked": stats.get("liked", 0),
        "disliked": stats.get("disliked", 0),
        "maybe": stats.get("maybe", 0),
        "total": sum(stats.values()),
    }


# ── Workout Plans ────────────────────────────────────────────────────────────

def create_workout_plan(week_start: str, plan_json: str,
                        readiness: int = None, intensity: str = "moderate") -> int:
    with connect() as conn:
        # Deactivate old plans for this week
        conn.execute(
            "UPDATE workout_plans SET status='replaced' WHERE week_start=? AND status='active'",
            (week_start,),
        )
        cursor = conn.execute(
            """INSERT INTO workout_plans (week_start, plan_json, readiness_score, intensity)
               VALUES (?, ?, ?, ?)""",
            (week_start, plan_json, readiness, intensity),
        )
        return cursor.lastrowid


def get_active_workout_plan(week_start: str = None) -> dict | None:
    with connect() as conn:
        if week_start:
            row = conn.execute(
                "SELECT * FROM workout_plans WHERE week_start=? AND status='active' ORDER BY created_at DESC LIMIT 1",
                (week_start,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM workout_plans WHERE status='active' ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["plan"] = json.loads(d["plan_json"])
    return d


# ── Meal Plans ───────────────────────────────────────────────────────────────

def create_meal_plan(week_start: str, plan_json: str, calorie_target: int = None) -> int:
    with connect() as conn:
        conn.execute(
            "UPDATE meal_plans SET status='replaced' WHERE week_start=? AND status='active'",
            (week_start,),
        )
        cursor = conn.execute(
            "INSERT INTO meal_plans (week_start, plan_json, calorie_target) VALUES (?, ?, ?)",
            (week_start, plan_json, calorie_target),
        )
        return cursor.lastrowid


def get_active_meal_plan(week_start: str = None) -> dict | None:
    with connect() as conn:
        if week_start:
            row = conn.execute(
                "SELECT * FROM meal_plans WHERE week_start=? AND status='active' ORDER BY created_at DESC LIMIT 1",
                (week_start,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM meal_plans WHERE status='active' ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["plan"] = json.loads(d["plan_json"])
    return d


# ── Workout Logs ─────────────────────────────────────────────────────────────

def log_workout(plan_id: int, day: str, completed: int, notes: str = None) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO workout_logs (plan_id, day, completed, notes)
               VALUES (?, ?, ?, ?)
               ON CONFLICT DO NOTHING""",
            (plan_id, day, completed, notes),
        )


def get_workout_logs(plan_id: int = None, limit: int = 30) -> list[dict]:
    with connect() as conn:
        if plan_id:
            rows = conn.execute(
                "SELECT * FROM workout_logs WHERE plan_id=? ORDER BY day DESC LIMIT ?",
                (plan_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM workout_logs ORDER BY day DESC LIMIT ?", (limit,)
            ).fetchall()
    return [dict(r) for r in rows]


# ── Weight Log ───────────────────────────────────────────────────────────────

def log_weight(weight_kg: float, date: str) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO weight_log (weight_kg, date)
               VALUES (?, ?)
               ON CONFLICT(date) DO UPDATE SET weight_kg=?, logged_at=datetime('now')""",
            (weight_kg, date, weight_kg),
        )


def get_weight_history(limit: int = 90) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM weight_log ORDER BY date DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Grocery Items ────────────────────────────────────────────────────────────

def save_grocery_items(meal_plan_id: int, week_start: str, items: list[dict]) -> None:
    with connect() as conn:
        conn.execute(
            "DELETE FROM grocery_items WHERE week_start=?", (week_start,)
        )
        for item in items:
            conn.execute(
                """INSERT INTO grocery_items
                   (meal_plan_id, ingredient, quantity, store_section, week_start)
                   VALUES (?, ?, ?, ?, ?)""",
                (meal_plan_id, item["ingredient"], item.get("quantity", ""),
                 item.get("store_section", "Other"), week_start),
            )


def get_grocery_list(week_start: str) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM grocery_items WHERE week_start=? ORDER BY store_section, ingredient",
            (week_start,),
        ).fetchall()
    return [dict(r) for r in rows]


def toggle_grocery_item(item_id: int) -> dict:
    with connect() as conn:
        conn.execute(
            "UPDATE grocery_items SET checked = 1 - checked WHERE id=?", (item_id,)
        )
        row = conn.execute("SELECT * FROM grocery_items WHERE id=?", (item_id,)).fetchone()
    return dict(row) if row else {}
