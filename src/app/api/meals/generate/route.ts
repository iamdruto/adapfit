import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { getProfile, getLikedIngredients, getDislikedIngredients, getActiveGoal, createMealPlan, getRecipes } from "@/lib/db";
import { selectMealPlan } from "@/lib/gemini";

export const maxDuration = 120;

function currentWeekStart() {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - today.getDay() + (today.getDay() === 0 ? -6 : 1));
  return monday.toISOString().split("T")[0];
}

export async function POST() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  try {
    const profile = await getProfile(session.user.id);
    if (!profile) return NextResponse.json({ error: "Profile not set up" }, { status: 400 });

    const liked = await getLikedIngredients(session.user.id);
    const disliked = await getDislikedIngredients(session.user.id);
    const recipes = await getRecipes(100);

    if (recipes.length < 10) {
      return NextResponse.json({ error: "Not enough recipes. Scrape some first." }, { status: 400 });
    }

    const goal = await getActiveGoal(session.user.id);
    const calorieTarget = (profile.calorie_target as number) || 1800;

    const plan = await selectMealPlan(
      profile as Record<string, unknown>,
      recipes as Record<string, unknown>[],
      liked, disliked, calorieTarget,
      goal as Record<string, unknown> | null
    );

    const week = currentWeekStart();
    await createMealPlan(session.user.id, week, plan, calorieTarget);

    return NextResponse.json({ plan });
  } catch (e) {
    console.error("Meal generation failed:", e);
    return NextResponse.json({ error: String(e) }, { status: 500 });
  }
}
