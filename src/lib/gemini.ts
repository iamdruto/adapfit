import { GoogleGenAI } from "@google/genai";

const MODEL = "gemini-2.5-flash";

function getClient() {
  return new GoogleGenAI({ apiKey: process.env.GOOGLE_API_KEY! });
}

function parseJson(text: string): unknown {
  let clean = text.trim();
  clean = clean.replace(/^```(?:json)?\s*/, "").replace(/\s*```$/, "");
  return JSON.parse(clean);
}

export async function generateWorkoutPlan(
  profile: Record<string, unknown>,
  exercises: Record<string, unknown>[],
  readinessScore: number | null,
  goal: Record<string, unknown> | null
): Promise<{ plan: unknown[]; intensity: string }> {
  const exerciseCatalog = exercises.map((ex) => ({
    id: ex.id,
    name: ex.name,
    primary_muscles: ex.primary_muscles,
    equipment: ex.equipment || "body only",
    level: ex.level || "beginner",
    category: ex.category || "",
  }));

  const exerciseIds = new Set(exercises.map((ex) => ex.id));

  let intensity = "moderate";
  let intensityNote = "No readiness data available. Plan a standard moderate-intensity week.";
  if (readinessScore !== null) {
    if (readinessScore < 60) {
      intensity = "light";
      intensityNote = `LOW readiness (score ${readinessScore}/100). Plan a recovery/light day.`;
    } else if (readinessScore < 75) {
      intensity = "moderate";
      intensityNote = `MODERATE readiness (score ${readinessScore}/100). Standard training day.`;
    } else {
      intensity = "intense";
      intensityNote = `HIGH readiness (score ${readinessScore}/100). Push harder.`;
    }
  }

  let goalText = "Goal: General fitness improvement.";
  if (goal) {
    if (goal.goal_type === "weight_loss") {
      goalText = `Goal: Weight loss — target ${goal.target_value} ${goal.target_unit} by ${goal.deadline}. Prioritize calorie-burning compound movements, supersets, higher rep ranges (12-15), shorter rest (30-60s).`;
    } else if (goal.goal_type === "muscle_gain") {
      goalText = `Goal: Muscle gain by ${goal.deadline}. Prioritize progressive overload, compound movements, moderate rep ranges (8-12), adequate rest (60-90s).`;
    } else {
      goalText = `Goal: ${goal.title} by ${goal.deadline}. General fitness focus.`;
    }
  }

  const systemPrompt = `You are a certified personal trainer creating a weekly workout plan.

USER PROFILE:
- Weight: ${profile.weight_kg || 75} kg
- Height: ${profile.height_cm || 175} cm
- Age: ${profile.age || 25}
- Sex: ${profile.sex || "M"}
- Fitness level: ${profile.fitness_level || "beginner"}
- Disability: ${profile.disability_desc || "None"}
- Work situation: ${profile.work_situation || "sedentary"}
- ${goalText}

AVAILABLE EQUIPMENT: ${profile.equipment || "body only"}

CRITICAL CONSTRAINT:
${profile.knee_bending ? "" : "The user CANNOT bend their knee. All knee-bending exercises have been filtered out."}
You MUST only select exercises from the provided catalog below. NEVER invent exercises.

READINESS: ${intensityNote}

RULES:
1. Plan 5-6 training days (Monday-Saturday). Sunday is rest.
2. Each day: 4-6 exercises.
3. Every exercise MUST use an exact "id" from the catalog.
4. Output ONLY valid JSON — no explanation text.

OUTPUT FORMAT — a JSON array:
[{"day": "Monday", "focus": "Upper Body Push + Core", "warmup": "5 min light cardio",
  "exercises": [{"exercise_id": "exact_id", "name": "Exercise Name", "sets": 3, "reps": 12, "rest_sec": 45, "modification": null}],
  "cooldown": "5 min stretching"}]`;

  const client = getClient();
  const response = await client.models.generateContent({
    model: MODEL,
    contents: "EXERCISE CATALOG (pick ONLY from these):\n" + JSON.stringify(exerciseCatalog),
    config: {
      systemInstruction: systemPrompt,
      temperature: 0.4,
      maxOutputTokens: 16384,
      responseMimeType: "application/json",
    },
  });

  const plan = parseJson(response.text!) as Array<Record<string, unknown>>;

  // Validate exercise IDs
  for (const day of plan) {
    const exs = day.exercises as Array<Record<string, unknown>>;
    day.exercises = exs.filter((ex) => exerciseIds.has(ex.exercise_id as string));
  }

  return { plan, intensity };
}

export async function selectMealPlan(
  profile: Record<string, unknown>,
  recipes: Record<string, unknown>[],
  liked: string[],
  disliked: string[],
  calorieTarget: number,
  goal: Record<string, unknown> | null
): Promise<unknown[]> {
  const recipeCatalog = recipes.slice(0, 80).map((r) => ({
    id: r.id,
    title: r.title,
    time: r.total_time_min,
    cal: r.calories,
    n_ing: r.ingredient_count,
  }));

  let dietNote = "Balanced nutrition focus.";
  if (goal?.goal_type === "muscle_gain") {
    dietNote = "User is in a muscle-building phase. Prioritize high-protein recipes.";
  } else if (goal?.goal_type === "weight_loss") {
    dietNote = "User is in a weight loss phase. Prioritize low-calorie, high-protein recipes.";
  }

  const systemPrompt = `You are a meal prep planner creating a weekly meal plan.

USER PROFILE:
- Daily calorie target: ${calorieTarget} kcal
- ${dietNote}
- Liked ingredients: ${liked.slice(0, 30).join(", ")}
- Disliked ingredients (NEVER use): ${disliked.slice(0, 30).join(", ")}

RULES:
1. Plan 7 days, 3 meals each (breakfast, lunch, dinner).
2. Select ONLY from the recipe catalog below.
3. No recipe repeated more than twice in the week.
4. Output ONLY valid JSON.

OUTPUT FORMAT:
[{"day": "Monday", "meals": [
  {"meal_type": "breakfast", "recipe_id": 123, "title": "Recipe Name"},
  {"meal_type": "lunch", "recipe_id": 456, "title": "Recipe Name"},
  {"meal_type": "dinner", "recipe_id": 789, "title": "Recipe Name"}
]}]`;

  const client = getClient();
  const response = await client.models.generateContent({
    model: MODEL,
    contents: "RECIPE CATALOG (pick ONLY from these):\n" + JSON.stringify(recipeCatalog),
    config: {
      systemInstruction: systemPrompt,
      temperature: 0.5,
      maxOutputTokens: 16384,
      responseMimeType: "application/json",
    },
  });

  return parseJson(response.text!) as unknown[];
}
