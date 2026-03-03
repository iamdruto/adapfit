import { neon } from "@neondatabase/serverless";

export function getDb() {
  const sql = neon(process.env.DATABASE_URL!);
  return sql;
}

// ── Schema Migration ────────────────────────────────────────────────────

export async function initDb() {
  const sql = getDb();

  // NextAuth tables
  await sql`
    CREATE TABLE IF NOT EXISTS users (
      id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
      name TEXT,
      email TEXT UNIQUE,
      "emailVerified" TIMESTAMPTZ,
      image TEXT
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS accounts (
      id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
      "userId" TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      type TEXT NOT NULL,
      provider TEXT NOT NULL,
      "providerAccountId" TEXT NOT NULL,
      refresh_token TEXT,
      access_token TEXT,
      expires_at INTEGER,
      token_type TEXT,
      scope TEXT,
      id_token TEXT,
      session_state TEXT,
      UNIQUE(provider, "providerAccountId")
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS sessions (
      id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
      "sessionToken" TEXT NOT NULL UNIQUE,
      "userId" TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      expires TIMESTAMPTZ NOT NULL
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS verification_tokens (
      identifier TEXT NOT NULL,
      token TEXT NOT NULL UNIQUE,
      expires TIMESTAMPTZ NOT NULL,
      UNIQUE(identifier, token)
    )
  `;

  // App tables
  await sql`
    CREATE TABLE IF NOT EXISTS profiles (
      id SERIAL PRIMARY KEY,
      user_id TEXT UNIQUE REFERENCES users(id) ON DELETE CASCADE,
      weight_kg REAL,
      height_cm REAL,
      age INTEGER,
      sex TEXT,
      fitness_level TEXT,
      disability_desc TEXT,
      knee_bending BOOLEAN DEFAULT FALSE,
      work_situation TEXT,
      calorie_target INTEGER,
      meal_mode BOOLEAN DEFAULT TRUE,
      equipment TEXT DEFAULT 'body only',
      updated_at TIMESTAMPTZ DEFAULT NOW()
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS goals (
      id SERIAL PRIMARY KEY,
      user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
      title TEXT NOT NULL,
      goal_type TEXT NOT NULL,
      target_value REAL,
      target_unit TEXT,
      start_value REAL,
      deadline DATE NOT NULL,
      display_order INTEGER DEFAULT 1,
      status TEXT DEFAULT 'active',
      created_at TIMESTAMPTZ DEFAULT NOW(),
      achieved_at TIMESTAMPTZ
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS food_preferences (
      id SERIAL PRIMARY KEY,
      user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
      ingredient TEXT NOT NULL,
      category TEXT,
      preference TEXT NOT NULL,
      swiped_at TIMESTAMPTZ DEFAULT NOW(),
      UNIQUE(user_id, ingredient)
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS exercises (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      force TEXT,
      level TEXT,
      mechanic TEXT,
      equipment TEXT,
      primary_muscles JSONB,
      secondary_muscles JSONB,
      instructions JSONB,
      category TEXT,
      images JSONB,
      requires_knee_bend BOOLEAN DEFAULT FALSE
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS recipes (
      id SERIAL PRIMARY KEY,
      title TEXT NOT NULL,
      source TEXT,
      source_url TEXT UNIQUE,
      image_url TEXT,
      ingredients JSONB,
      directions JSONB,
      prep_time_min INTEGER,
      cook_time_min INTEGER,
      total_time_min INTEGER,
      ingredient_count INTEGER,
      calories INTEGER,
      protein_g REAL,
      servings INTEGER DEFAULT 1,
      tags TEXT,
      created_at TIMESTAMPTZ DEFAULT NOW()
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS workout_plans (
      id SERIAL PRIMARY KEY,
      user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
      week_start DATE,
      plan_json JSONB,
      readiness_score INTEGER,
      intensity TEXT,
      status TEXT DEFAULT 'active',
      created_at TIMESTAMPTZ DEFAULT NOW()
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS meal_plans (
      id SERIAL PRIMARY KEY,
      user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
      week_start DATE,
      plan_json JSONB,
      calorie_target INTEGER,
      status TEXT DEFAULT 'active',
      created_at TIMESTAMPTZ DEFAULT NOW()
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS weight_log (
      id SERIAL PRIMARY KEY,
      user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
      weight_kg REAL NOT NULL,
      date DATE NOT NULL,
      logged_at TIMESTAMPTZ DEFAULT NOW(),
      UNIQUE(user_id, date)
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS workout_logs (
      id SERIAL PRIMARY KEY,
      user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
      plan_id INTEGER REFERENCES workout_plans(id),
      day TEXT,
      completed INTEGER DEFAULT 0,
      notes TEXT,
      logged_at TIMESTAMPTZ DEFAULT NOW()
    )
  `;

  await sql`
    CREATE TABLE IF NOT EXISTS grocery_items (
      id SERIAL PRIMARY KEY,
      user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
      meal_plan_id INTEGER REFERENCES meal_plans(id),
      ingredient TEXT,
      quantity TEXT,
      store_section TEXT,
      checked BOOLEAN DEFAULT FALSE,
      week_start DATE
    )
  `;
}

// ── Profile ──────────────────────────────────────────────────────────────

export async function getProfile(userId: string) {
  const sql = getDb();
  const rows = await sql`SELECT * FROM profiles WHERE user_id = ${userId}`;
  return rows[0] || null;
}

export async function upsertProfile(userId: string, data: Record<string, unknown>) {
  const sql = getDb();
  const existing = await sql`SELECT id FROM profiles WHERE user_id = ${userId}`;
  if (existing.length > 0) {
    await sql`
      UPDATE profiles SET
        weight_kg = ${data.weight_kg as number},
        height_cm = ${data.height_cm as number},
        age = ${data.age as number},
        sex = ${data.sex as string},
        fitness_level = ${data.fitness_level as string},
        disability_desc = ${data.disability_desc as string},
        knee_bending = ${data.knee_bending as boolean},
        work_situation = ${data.work_situation as string},
        calorie_target = ${data.calorie_target as number},
        meal_mode = ${data.meal_mode as boolean},
        equipment = ${data.equipment as string},
        updated_at = NOW()
      WHERE user_id = ${userId}
    `;
  } else {
    await sql`
      INSERT INTO profiles (user_id, weight_kg, height_cm, age, sex, fitness_level,
        disability_desc, knee_bending, work_situation, calorie_target, meal_mode, equipment)
      VALUES (${userId}, ${data.weight_kg as number}, ${data.height_cm as number},
        ${data.age as number}, ${data.sex as string}, ${data.fitness_level as string},
        ${data.disability_desc as string}, ${data.knee_bending as boolean},
        ${data.work_situation as string}, ${data.calorie_target as number},
        ${data.meal_mode as boolean}, ${data.equipment as string})
    `;
  }
}

// ── Goals ────────────────────────────────────────────────────────────────

export async function getGoals(userId: string) {
  const sql = getDb();
  return sql`SELECT * FROM goals WHERE user_id = ${userId} ORDER BY display_order`;
}

export async function getActiveGoal(userId: string) {
  const sql = getDb();
  const rows = await sql`
    SELECT * FROM goals
    WHERE user_id = ${userId} AND status = 'active'
    ORDER BY display_order
    LIMIT 1
  `;
  return rows[0] || null;
}

export async function upsertGoals(userId: string, goals: Array<{
  title: string; goal_type: string; target_value: number;
  target_unit: string; start_value: number; deadline: string; display_order: number;
}>) {
  const sql = getDb();
  await sql`DELETE FROM goals WHERE user_id = ${userId}`;
  for (const g of goals) {
    if (!g.title || !g.deadline) continue;
    await sql`
      INSERT INTO goals (user_id, title, goal_type, target_value, target_unit,
        start_value, deadline, display_order)
      VALUES (${userId}, ${g.title}, ${g.goal_type}, ${g.target_value},
        ${g.target_unit}, ${g.start_value}, ${g.deadline}, ${g.display_order})
    `;
  }
}

export async function updateGoalStatus(goalId: number, status: string) {
  const sql = getDb();
  await sql`
    UPDATE goals SET status = ${status},
      achieved_at = ${status === "achieved" ? new Date().toISOString() : null}
    WHERE id = ${goalId}
  `;
}

export async function autoTransitionGoals(userId: string) {
  const sql = getDb();
  const today = new Date().toISOString().split("T")[0];
  // Expire active goals past deadline
  await sql`
    UPDATE goals SET status = 'expired'
    WHERE user_id = ${userId} AND status = 'active' AND deadline < ${today}
  `;
}

// ── Food Preferences ─────────────────────────────────────────────────────

export async function savePreference(userId: string, ingredient: string, category: string, preference: string) {
  const sql = getDb();
  await sql`
    INSERT INTO food_preferences (user_id, ingredient, category, preference)
    VALUES (${userId}, ${ingredient}, ${category}, ${preference})
    ON CONFLICT (user_id, ingredient)
    DO UPDATE SET preference = ${preference}, swiped_at = NOW()
  `;
}

export async function getSwipedIngredients(userId: string) {
  const sql = getDb();
  const rows = await sql`SELECT ingredient FROM food_preferences WHERE user_id = ${userId}`;
  return new Set(rows.map((r) => r.ingredient as string));
}

export async function getLikedIngredients(userId: string) {
  const sql = getDb();
  const rows = await sql`
    SELECT ingredient FROM food_preferences
    WHERE user_id = ${userId} AND preference = 'liked'
  `;
  return rows.map((r) => r.ingredient as string);
}

export async function getDislikedIngredients(userId: string) {
  const sql = getDb();
  const rows = await sql`
    SELECT ingredient FROM food_preferences
    WHERE user_id = ${userId} AND preference = 'disliked'
  `;
  return rows.map((r) => r.ingredient as string);
}

export async function getPreferenceStats(userId: string) {
  const sql = getDb();
  const rows = await sql`
    SELECT preference, COUNT(*) as cnt
    FROM food_preferences WHERE user_id = ${userId}
    GROUP BY preference
  `;
  const stats: Record<string, number> = {};
  for (const r of rows) stats[r.preference as string] = Number(r.cnt);
  return {
    liked: stats.liked || 0,
    disliked: stats.disliked || 0,
    maybe: stats.maybe || 0,
    total: Object.values(stats).reduce((a, b) => a + b, 0),
  };
}

// ── Exercises ────────────────────────────────────────────────────────────

export async function getExercises(filters: {
  requiresKneeBend?: boolean;
  category?: string;
  equipment?: string;
  muscle?: string;
  search?: string;
} = {}) {
  const sql = getDb();
  // Build dynamic query — Neon doesn't support dynamic WHERE easily,
  // so we use a broad query and filter in JS for simplicity
  const rows = await sql`SELECT * FROM exercises ORDER BY name`;
  let result = rows as Record<string, unknown>[];

  if (filters.requiresKneeBend === false) {
    result = result.filter((r) => !r.requires_knee_bend);
  }
  if (filters.category) {
    result = result.filter((r) => r.category === filters.category);
  }
  if (filters.equipment) {
    result = result.filter((r) => r.equipment === filters.equipment);
  }
  if (filters.muscle) {
    const m = filters.muscle.toLowerCase();
    result = result.filter((r) => {
      const muscles = r.primary_muscles as string[];
      return muscles?.some((mu) => mu.toLowerCase().includes(m));
    });
  }
  if (filters.search) {
    const s = filters.search.toLowerCase();
    result = result.filter((r) => (r.name as string).toLowerCase().includes(s));
  }
  return result;
}

export async function getExerciseCount() {
  const sql = getDb();
  const rows = await sql`SELECT COUNT(*) as cnt FROM exercises`;
  return Number(rows[0].cnt);
}

export async function insertExercise(ex: Record<string, unknown>) {
  const sql = getDb();
  await sql`
    INSERT INTO exercises (id, name, force, level, mechanic, equipment,
      primary_muscles, secondary_muscles, instructions, category, images, requires_knee_bend)
    VALUES (${ex.id as string}, ${ex.name as string}, ${ex.force as string},
      ${ex.level as string}, ${ex.mechanic as string}, ${ex.equipment as string},
      ${JSON.stringify(ex.primaryMuscles || [])}, ${JSON.stringify(ex.secondaryMuscles || [])},
      ${JSON.stringify(ex.instructions || [])}, ${ex.category as string},
      ${JSON.stringify(ex.images || [])}, ${ex.requires_knee_bend as boolean || false})
    ON CONFLICT (id) DO NOTHING
  `;
}

// ── Workout Plans ────────────────────────────────────────────────────────

export async function createWorkoutPlan(
  userId: string, weekStart: string, planJson: unknown,
  readiness: number | null, intensity: string
) {
  const sql = getDb();
  await sql`
    UPDATE workout_plans SET status = 'replaced'
    WHERE user_id = ${userId} AND week_start = ${weekStart} AND status = 'active'
  `;
  const rows = await sql`
    INSERT INTO workout_plans (user_id, week_start, plan_json, readiness_score, intensity)
    VALUES (${userId}, ${weekStart}, ${JSON.stringify(planJson)}, ${readiness}, ${intensity})
    RETURNING id
  `;
  return rows[0].id as number;
}

export async function getActiveWorkoutPlan(userId: string, weekStart?: string) {
  const sql = getDb();
  const rows = weekStart
    ? await sql`
        SELECT * FROM workout_plans
        WHERE user_id = ${userId} AND week_start = ${weekStart} AND status = 'active'
        ORDER BY created_at DESC LIMIT 1
      `
    : await sql`
        SELECT * FROM workout_plans
        WHERE user_id = ${userId} AND status = 'active'
        ORDER BY created_at DESC LIMIT 1
      `;
  return rows[0] || null;
}

// ── Meal Plans ───────────────────────────────────────────────────────────

export async function createMealPlan(userId: string, weekStart: string, planJson: unknown, calorieTarget: number) {
  const sql = getDb();
  await sql`
    UPDATE meal_plans SET status = 'replaced'
    WHERE user_id = ${userId} AND week_start = ${weekStart} AND status = 'active'
  `;
  const rows = await sql`
    INSERT INTO meal_plans (user_id, week_start, plan_json, calorie_target)
    VALUES (${userId}, ${weekStart}, ${JSON.stringify(planJson)}, ${calorieTarget})
    RETURNING id
  `;
  return rows[0].id as number;
}

export async function getActiveMealPlan(userId: string, weekStart?: string) {
  const sql = getDb();
  const rows = weekStart
    ? await sql`
        SELECT * FROM meal_plans
        WHERE user_id = ${userId} AND week_start = ${weekStart} AND status = 'active'
        ORDER BY created_at DESC LIMIT 1
      `
    : await sql`
        SELECT * FROM meal_plans
        WHERE user_id = ${userId} AND status = 'active'
        ORDER BY created_at DESC LIMIT 1
      `;
  return rows[0] || null;
}

// ── Weight Log ───────────────────────────────────────────────────────────

export async function logWeight(userId: string, weightKg: number, date: string) {
  const sql = getDb();
  await sql`
    INSERT INTO weight_log (user_id, weight_kg, date)
    VALUES (${userId}, ${weightKg}, ${date})
    ON CONFLICT (user_id, date) DO UPDATE SET weight_kg = ${weightKg}, logged_at = NOW()
  `;
}

export async function getWeightHistory(userId: string, limit = 90) {
  const sql = getDb();
  return sql`
    SELECT * FROM weight_log
    WHERE user_id = ${userId}
    ORDER BY date DESC LIMIT ${limit}
  `;
}

// ── Workout Logs ─────────────────────────────────────────────────────────

export async function logWorkout(userId: string, planId: number, day: string, completed: number, notes?: string) {
  const sql = getDb();
  await sql`
    INSERT INTO workout_logs (user_id, plan_id, day, completed, notes)
    VALUES (${userId}, ${planId}, ${day}, ${completed}, ${notes || null})
  `;
}

// ── Grocery Items ────────────────────────────────────────────────────────

export async function saveGroceryItems(userId: string, mealPlanId: number, weekStart: string, items: Array<{ ingredient: string; quantity: string; store_section: string }>) {
  const sql = getDb();
  await sql`DELETE FROM grocery_items WHERE user_id = ${userId} AND week_start = ${weekStart}`;
  for (const item of items) {
    await sql`
      INSERT INTO grocery_items (user_id, meal_plan_id, ingredient, quantity, store_section, week_start)
      VALUES (${userId}, ${mealPlanId}, ${item.ingredient}, ${item.quantity}, ${item.store_section}, ${weekStart})
    `;
  }
}

export async function getGroceryList(userId: string, weekStart: string) {
  const sql = getDb();
  return sql`
    SELECT * FROM grocery_items
    WHERE user_id = ${userId} AND week_start = ${weekStart}
    ORDER BY store_section, ingredient
  `;
}

export async function toggleGroceryItem(userId: string, itemId: number) {
  const sql = getDb();
  await sql`
    UPDATE grocery_items SET checked = NOT checked
    WHERE id = ${itemId} AND user_id = ${userId}
  `;
  const rows = await sql`SELECT * FROM grocery_items WHERE id = ${itemId}`;
  return rows[0] || null;
}

// ── Recipes ──────────────────────────────────────────────────────────────

export async function getRecipes(limit = 200) {
  const sql = getDb();
  return sql`SELECT * FROM recipes ORDER BY title LIMIT ${limit}`;
}

export async function insertRecipe(recipe: Record<string, unknown>) {
  const sql = getDb();
  await sql`
    INSERT INTO recipes (title, source, source_url, image_url, ingredients, directions,
      prep_time_min, cook_time_min, total_time_min, ingredient_count, calories, servings)
    VALUES (${recipe.title as string}, ${recipe.source as string}, ${recipe.source_url as string},
      ${recipe.image_url as string || null}, ${JSON.stringify(recipe.ingredients)},
      ${JSON.stringify(recipe.directions)}, ${recipe.prep_time_min as number || null},
      ${recipe.cook_time_min as number || null}, ${recipe.total_time_min as number || null},
      ${recipe.ingredient_count as number || null}, ${recipe.calories as number || null},
      ${recipe.servings as number || null})
    ON CONFLICT (source_url) DO NOTHING
  `;
}
